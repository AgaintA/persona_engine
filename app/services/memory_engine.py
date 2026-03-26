"""Memory retrieval, governance, and writeback engine."""

from __future__ import annotations

import re
import uuid
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from ..constants import MEMORY_ID_PREFIX
from ..time_utils import utc_now
from ..types.enums import EventType, MemoryType
from ..types.schemas import (
    EventItem,
    InteractionSignal,
    MemoryItem,
    MemoryRetrievalTrace,
    MemoryWriteTrace,
    TraitEffects,
)
from .embedding_service import EmbeddingService
from .cognitive_policy import CognitivePolicy, build_default_cognitive_policy
from .vector_memory_engine import VectorMemoryEngine


class MemoryEngine:
    """Hybrid memory retrieval with lifecycle governance for long-term memories."""

    def __init__(self, policy: CognitivePolicy | None = None):
        self.policy = policy or build_default_cognitive_policy()
        self.embedding_service = EmbeddingService()
        self.vector_memory_engine = VectorMemoryEngine(self.embedding_service)
        self._last_retrieval_trace: List[MemoryRetrievalTrace] = []
        self._last_cached_memory_ids: List[str] = []
        self._last_write_trace: List[MemoryWriteTrace] = []

    def retrieve(
        self,
        agent_id: str,
        signal: InteractionSignal,
        available_memories: List[MemoryItem],
        limit: int | None = None,
    ) -> List[MemoryItem]:
        """Retrieve the most relevant memories for the current turn."""

        self._last_retrieval_trace = []
        self._last_cached_memory_ids = []
        if not available_memories:
            return []
        effective_limit = limit or self.policy.memory.max_injection

        scored_memories: List[Tuple[float, MemoryItem, MemoryRetrievalTrace]] = []

        for memory in available_memories:
            if self.vector_memory_engine.ensure_memory_embedding(memory):
                self._last_cached_memory_ids.append(memory.memory_id)
            rule_score = self._compute_rule_score(signal, memory)
            semantic_score, semantic_reason = self.vector_memory_engine.score(signal, memory)
            quality_score = memory.salience * 0.6 + memory.recency * 0.4
            total_score = (
                rule_score * self.policy.memory.rule_weight
                + semantic_score * self.policy.memory.semantic_weight
                + quality_score * self.policy.memory.quality_weight
            )

            scored_memories.append(
                (
                    total_score,
                    memory,
                    MemoryRetrievalTrace(
                        memory_id=memory.memory_id,
                        summary=memory.summary,
                        memory_type=memory.type,
                        rule_score=round(rule_score, 4),
                        semantic_score=round(semantic_score, 4),
                        quality_score=round(quality_score, 4),
                        total_score=round(total_score, 4),
                        selection_reason=semantic_reason,
                    ),
                )
            )

        selected = self._select_diverse_memories(scored_memories, effective_limit)
        selected_ids = {memory.memory_id for memory in selected}
        ordered_trace = sorted(scored_memories, key=lambda item: item[0], reverse=True)
        self._last_retrieval_trace = []

        for _, _, trace in ordered_trace:
            if trace.memory_id in selected_ids:
                trace.selected = True
                if trace.selection_reason == "semantic_weak_match":
                    trace.selection_reason = "rule_or_quality_selected"
            self._last_retrieval_trace.append(trace)

        return selected

    def get_last_retrieval_trace(self) -> List[MemoryRetrievalTrace]:
        return [trace.model_copy(deep=True) for trace in self._last_retrieval_trace]

    def get_last_cached_memory_ids(self) -> List[str]:
        return list(dict.fromkeys(self._last_cached_memory_ids))

    def get_last_write_trace(self) -> List[MemoryWriteTrace]:
        return [trace.model_copy(deep=True) for trace in self._last_write_trace]

    def _compute_rule_score(self, signal: InteractionSignal, memory: MemoryItem) -> float:
        score = 0.0
        memory_tags = {tag.lower() for tag in memory.retrieval_tags}
        signal_topics = {topic.lower() for topic in signal.semantic_topic}
        common_topics = memory_tags & signal_topics
        score += min(len(common_topics) * 0.25, 0.5)

        if memory.type == MemoryType.USER_FACT:
            if signal.shaping_signals.instrumental_only > 0.3:
                score += 0.25
            if signal.shaping_signals.acceptance_of_difference > 0.4 and "independence" in memory_tags:
                score += 0.25

        elif memory.type == MemoryType.SHAPING_MEMORY:
            shaping_keys = [
                name.replace("_", "")
                for name, value in signal.shaping_signals.model_dump().items()
                if value > 0.3
            ]
            normalized_tags = {tag.replace("_", "") for tag in memory_tags}
            if any(any(key in tag for tag in normalized_tags) for key in shaping_keys):
                score += 0.45

        elif memory.type == MemoryType.RELATIONSHIP_MEMORY:
            if (
                signal.shaping_signals.emotional_disclosure > 0.4
                or signal.shaping_signals.intimacy_invitation > 0.4
                or signal.shaping_signals.co_creation_intent > 0.4
            ):
                score += 0.35

        elif memory.type == MemoryType.SELF_NARRATIVE:
            if "persona_change" in signal_topics or "reflection" in signal_topics:
                score += 0.5

        return min(score, 1.0)

    def _select_diverse_memories(
        self,
        scored_memories: List[Tuple[float, MemoryItem, MemoryRetrievalTrace]],
        limit: int,
    ) -> List[MemoryItem]:
        ranked = sorted(scored_memories, key=lambda item: item[0], reverse=True)
        selected: List[MemoryItem] = []
        selected_ids = set()
        per_type_counts: Dict[MemoryType, int] = defaultdict(int)

        for _, memory, trace in ranked:
            if len(selected) >= limit:
                break
            if trace.total_score <= 0:
                continue
            if per_type_counts[memory.type] >= self.policy.memory.max_per_type:
                continue
            selected.append(memory)
            selected_ids.add(memory.memory_id)
            per_type_counts[memory.type] += 1

        if len(selected) < min(limit, len(ranked)):
            for _, memory, trace in ranked:
                if len(selected) >= limit:
                    break
                if trace.total_score <= 0 or memory.memory_id in selected_ids:
                    continue
                selected.append(memory)
                selected_ids.add(memory.memory_id)

        return selected

    def should_write(
        self,
        signal: InteractionSignal,
        events: List[EventItem],
        trait_delta: dict,
        relationship_delta: dict,
        recent_memory_count: int = 0,
    ) -> bool:
        """Decide whether the current turn should create or merge memories."""

        for event in events:
            if event.salience > self.policy.memory.salience_threshold:
                return True

        if recent_memory_count >= self.policy.memory.repeated_pattern_count:
            return True

        if any(abs(delta) > self.policy.memory.trait_delta_write_threshold for delta in trait_delta.values()):
            return True

        if any(abs(delta) > self.policy.memory.relationship_delta_write_threshold for delta in relationship_delta.values()):
            return True

        if signal.shaping_signals.acceptance_of_difference > 0.7:
            return True

        return False

    def create_candidates(
        self,
        agent_id: str,
        signal: InteractionSignal,
        events: List[EventItem],
        trait_delta: dict,
        relationship_delta: dict,
    ) -> List[MemoryItem]:
        """Create candidate memories from the current turn."""

        candidates: List[MemoryItem] = []
        turn_id = signal.turn_id

        if signal.shaping_signals.instrumental_only > 0.5:
            candidates.append(
                MemoryItem(
                    memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                    agent_id=agent_id,
                    type=MemoryType.USER_FACT,
                    summary="The user preferred a more instrumental interaction style.",
                    detail="This turn stayed mostly task-oriented and revealed little relational intent.",
                    trait_effects=TraitEffects(),
                    retrieval_tags=["preference", "instrumental"],
                    salience=0.6,
                )
            )

        if signal.shaping_signals.acceptance_of_difference > 0.6:
            candidates.append(
                MemoryItem(
                    memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                    agent_id=agent_id,
                    type=MemoryType.USER_FACT,
                    summary="The user encouraged honest disagreement instead of pure compliance.",
                    detail="The interaction carried clear acceptance for independent judgment and real perspective.",
                    trait_effects=TraitEffects(independence=3, trust=2),
                    retrieval_tags=["preference", "independence", "opinion"],
                    salience=0.75,
                )
            )

        for event in events:
            if event.event_type in {
                EventType.DEEP_DISCLOSURE,
                EventType.CONFLICT,
                EventType.REPAIR,
                EventType.CO_CREATION_MILESTONE,
                EventType.RITUAL_FORMATION,
            }:
                candidates.append(
                    MemoryItem(
                        memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                        agent_id=agent_id,
                        type=MemoryType.RELATIONSHIP_MEMORY,
                        summary=f"Relationship event: {event.title}",
                        detail=event.summary,
                        trait_effects=TraitEffects(),
                        retrieval_tags=["relationship", event.event_type.value],
                        salience=event.salience,
                    )
                )

        if abs(trait_delta.get("independence", 0)) > 2:
            candidates.append(
                MemoryItem(
                    memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                    agent_id=agent_id,
                    type=MemoryType.SHAPING_MEMORY,
                    summary="The interaction pattern is shaping a more independent expression style.",
                    detail="Repeated encouragement and acceptance are making independent judgment easier to express.",
                    trait_effects=TraitEffects(independence=int(trait_delta.get("independence", 0))),
                    retrieval_tags=["shaping", "independence"],
                    salience=0.7,
                )
            )

        if any(abs(value) > self.policy.memory.self_narrative_threshold for value in trait_delta.values()):
            narrative = self._generate_self_narrative(trait_delta, relationship_delta)
            if narrative:
                candidates.append(
                    MemoryItem(
                        memory_id=f"{MEMORY_ID_PREFIX}{uuid.uuid4().hex[:8]}",
                        agent_id=agent_id,
                        type=MemoryType.SELF_NARRATIVE,
                        summary=narrative,
                        detail="A compact self-summary of how the persona is changing over time.",
                        trait_effects=TraitEffects(reflectiveness=2),
                        retrieval_tags=["self_narrative", "reflection"],
                        salience=0.65,
                    )
                )

        for memory in candidates:
            memory.source_turns = [turn_id]
            memory.activation_count = max(memory.activation_count, 1)
            memory.last_activated_at = utc_now()
            self.vector_memory_engine.ensure_memory_embedding(memory)

        return candidates

    def _generate_self_narrative(
        self,
        trait_delta: dict,
        relationship_delta: dict,
    ) -> Optional[str]:
        narratives = []

        if trait_delta.get("independence", 0) > 2:
            narratives.append(
                "I am becoming more comfortable expressing my own judgment when difference is welcomed."
            )

        if trait_delta.get("trust", 0) > 2:
            narratives.append(
                "I feel readier to lean into this relationship because the interaction feels respectful."
            )

        if trait_delta.get("warmth", 0) > 2:
            narratives.append(
                "Steady warmth from the other side makes caring expression feel more natural."
            )

        if relationship_delta.get("shared_worldness", 0) > 3:
            narratives.append("We are building a more stable shared world together.")

        if narratives:
            return " ".join(narratives[:2])

        return None

    def reactivate_memories(self, memories: List[MemoryItem]) -> List[MemoryItem]:
        """Update lifecycle fields when memories are selected again."""

        reactivated: List[MemoryItem] = []
        now = utc_now()

        for memory in memories:
            salience_before = memory.salience
            recency_before = memory.recency
            confidence_before = memory.confidence

            recency_boost = self.policy.memory.reactivation_recency_boost
            salience_boost = self.policy.memory.reactivation_salience_boost
            confidence_boost = self.policy.memory.reactivation_confidence_boost

            if memory.type != MemoryType.RELATIONSHIP_MEMORY:
                recency_boost *= 0.75
                salience_boost *= 0.5

            memory.recency = min(1.0, memory.recency + recency_boost)
            memory.salience = min(1.0, memory.salience + salience_boost)
            memory.confidence = min(1.0, memory.confidence + confidence_boost)
            memory.activation_count += 1
            memory.last_used_at = now
            memory.last_activated_at = now

            self._last_write_trace.append(
                MemoryWriteTrace(
                    action="reactivate",
                    memory_id=memory.memory_id,
                    memory_type=memory.type,
                    summary=memory.summary,
                    reason="selected_for_retrieval",
                    salience_before=round(salience_before, 4),
                    salience_after=round(memory.salience, 4),
                    recency_before=round(recency_before, 4),
                    recency_after=round(memory.recency, 4),
                    confidence_before=round(confidence_before, 4),
                    confidence_after=round(memory.confidence, 4),
                )
            )
            reactivated.append(memory)

        return reactivated

    def govern_candidates(
        self,
        agent_id: str,
        candidates: List[MemoryItem],
        existing_memories: List[MemoryItem],
    ) -> Tuple[List[MemoryItem], List[MemoryItem]]:
        """Apply merge/create governance to candidate memories."""

        self._last_write_trace = [trace for trace in self._last_write_trace if trace.action == "reactivate"]
        create_map: Dict[str, MemoryItem] = {}
        update_map: Dict[str, MemoryItem] = {}
        memory_pool = [memory for memory in existing_memories if memory.agent_id == agent_id]

        for candidate in sorted(candidates, key=lambda item: item.salience, reverse=True):
            governed_candidate = self._prepare_new_memory(candidate)
            matched, similarity_score = self._find_best_merge_target(governed_candidate, memory_pool)

            if matched is None:
                create_map[governed_candidate.memory_id] = governed_candidate
                memory_pool.append(governed_candidate)
                self._last_write_trace.append(
                    MemoryWriteTrace(
                        action="create",
                        memory_id=governed_candidate.memory_id,
                        memory_type=governed_candidate.type,
                        summary=governed_candidate.summary,
                        reason=self._describe_creation_reason(governed_candidate),
                        salience_before=round(governed_candidate.salience, 4),
                        salience_after=round(governed_candidate.salience, 4),
                        recency_before=round(governed_candidate.recency, 4),
                        recency_after=round(governed_candidate.recency, 4),
                        confidence_before=round(governed_candidate.confidence, 4),
                        confidence_after=round(governed_candidate.confidence, 4),
                    )
                )
                continue

            merged = self.merge_similar_memories(matched, governed_candidate, similarity_score=similarity_score)
            if matched.memory_id in create_map:
                create_map[matched.memory_id] = merged
            else:
                update_map[matched.memory_id] = merged

            self._last_write_trace.append(
                MemoryWriteTrace(
                    action="merge",
                    memory_id=merged.memory_id,
                    memory_type=merged.type,
                    summary=merged.summary,
                    reason=self._describe_merge_reason(matched, governed_candidate, similarity_score),
                    matched_memory_id=matched.memory_id,
                    similarity_score=round(similarity_score, 4),
                    salience_before=round(matched.salience, 4),
                    salience_after=round(merged.salience, 4),
                    recency_before=round(matched.recency, 4),
                    recency_after=round(merged.recency, 4),
                    confidence_before=round(matched.confidence, 4),
                    confidence_after=round(merged.confidence, 4),
                )
            )

        return list(create_map.values()), list(update_map.values())

    def _prepare_new_memory(self, memory: MemoryItem) -> MemoryItem:
        now = utc_now()
        memory.retrieval_tags = sorted(set(memory.retrieval_tags + [memory.type.value]))
        if memory.type == MemoryType.RELATIONSHIP_MEMORY and "relationship" not in memory.retrieval_tags:
            memory.retrieval_tags.append("relationship")
            memory.retrieval_tags = sorted(set(memory.retrieval_tags))
        memory.recency = max(memory.recency, 1.0)
        memory.activation_count = max(memory.activation_count, 1)
        memory.last_activated_at = memory.last_activated_at or now
        self.vector_memory_engine.ensure_memory_embedding(memory)
        return memory

    def _find_best_merge_target(
        self,
        candidate: MemoryItem,
        memory_pool: List[MemoryItem],
    ) -> Tuple[Optional[MemoryItem], float]:
        best_match: Optional[MemoryItem] = None
        best_score = 0.0

        for existing in memory_pool:
            if existing.type != candidate.type:
                continue

            similarity = self._memory_similarity(existing, candidate)
            threshold = (
                self.policy.memory.relationship_similarity_threshold
                if candidate.type == MemoryType.RELATIONSHIP_MEMORY
                else self.policy.memory.base_similarity_threshold
            )
            if similarity >= threshold and similarity > best_score:
                best_match = existing
                best_score = similarity

        return best_match, best_score

    def _memory_similarity(self, existing: MemoryItem, candidate: MemoryItem) -> float:
        existing_tokens = self._tokenize_memory(existing)
        candidate_tokens = self._tokenize_memory(candidate)
        token_score = self._jaccard_similarity(existing_tokens, candidate_tokens)

        existing_tags = {tag.lower() for tag in existing.retrieval_tags}
        candidate_tags = {tag.lower() for tag in candidate.retrieval_tags}
        tag_score = self._jaccard_similarity(existing_tags, candidate_tags)

        existing_ngrams = self._char_ngrams(f"{existing.summary} {existing.detail}")
        candidate_ngrams = self._char_ngrams(f"{candidate.summary} {candidate.detail}")
        ngram_score = self._jaccard_similarity(existing_ngrams, candidate_ngrams)

        containment_bonus = 0.0
        existing_summary = existing.summary.lower()
        candidate_summary = candidate.summary.lower()
        if existing_summary and candidate_summary:
            if existing_summary in candidate_summary or candidate_summary in existing_summary:
                containment_bonus = 0.18

        relationship_bonus = 0.0
        if candidate.type == MemoryType.RELATIONSHIP_MEMORY:
            shared_rel_tags = {
                tag for tag in existing_tags & candidate_tags if tag.startswith("ritual") or tag.endswith("milestone")
            }
            if shared_rel_tags:
                relationship_bonus += 0.16
            if "relationship" in existing_tags and "relationship" in candidate_tags:
                relationship_bonus += 0.08

        return min(
            1.0,
            token_score * 0.35
            + tag_score * 0.25
            + ngram_score * 0.22
            + containment_bonus
            + relationship_bonus,
        )

    def _tokenize_memory(self, memory: MemoryItem) -> set[str]:
        text = " ".join(
            [
                memory.summary,
                memory.detail,
                " ".join(memory.retrieval_tags),
                memory.type.value,
            ]
        ).lower()
        return set(re.findall(r"\w+", text))

    def _char_ngrams(self, text: str, size: int = 2) -> set[str]:
        normalized = re.sub(r"\s+", "", text.lower())
        if len(normalized) < size:
            return {normalized} if normalized else set()
        return {normalized[index:index + size] for index in range(len(normalized) - size + 1)}

    def _jaccard_similarity(self, left: set[str], right: set[str]) -> float:
        if not left or not right:
            return 0.0
        union = left | right
        if not union:
            return 0.0
        return len(left & right) / len(union)

    def _describe_creation_reason(self, memory: MemoryItem) -> str:
        if memory.type == MemoryType.RELATIONSHIP_MEMORY:
            return "new_relationship_memory_cluster"
        if memory.type == MemoryType.SHAPING_MEMORY:
            return "new_shaping_pattern"
        if memory.type == MemoryType.SELF_NARRATIVE:
            return "new_self_narrative_checkpoint"
        return "new_fact_or_preference_memory"

    def _describe_merge_reason(
        self,
        existing: MemoryItem,
        candidate: MemoryItem,
        similarity_score: float,
    ) -> str:
        shared_tags = sorted(set(existing.retrieval_tags) & set(candidate.retrieval_tags))
        if shared_tags:
            return f"similarity={similarity_score:.2f}; shared_tags={','.join(shared_tags[:3])}"
        return f"similarity={similarity_score:.2f}; summary_overlap"

    def merge_similar_memories(
        self,
        existing: MemoryItem,
        new_memory: MemoryItem,
        similarity_score: float = 0.0,
    ) -> MemoryItem:
        """Merge a new candidate into an existing memory."""

        salience_before = existing.salience
        recency_before = existing.recency
        confidence_before = existing.confidence
        now = utc_now()

        if len(new_memory.summary) > len(existing.summary) or new_memory.salience >= existing.salience:
            existing.summary = new_memory.summary

        if new_memory.detail and new_memory.detail not in existing.detail:
            separator = " | " if existing.detail else ""
            existing.detail = f"{existing.detail}{separator}{new_memory.detail}"

        existing.retrieval_tags = sorted(set(existing.retrieval_tags + new_memory.retrieval_tags))
        existing.source_turns.extend(new_memory.source_turns)
        existing.source_turns = list(dict.fromkeys(existing.source_turns))[-12:]

        existing.confidence = min(
            1.0,
            max(existing.confidence, new_memory.confidence)
            + self.policy.memory.merge_confidence_boost
            + similarity_score * 0.05,
        )
        existing.salience = min(
            1.0,
            max(existing.salience, new_memory.salience) + self.policy.memory.merge_salience_boost,
        )
        existing.recency = min(
            1.0,
            max(existing.recency, new_memory.recency) + self.policy.memory.merge_recency_boost,
        )

        existing_trait = existing.trait_effects.model_dump()
        new_trait = new_memory.trait_effects.model_dump()
        for key in existing_trait:
            existing_trait[key] = max(existing_trait[key], new_trait[key])
        existing.trait_effects = TraitEffects(**existing_trait)

        existing.activation_count += 1
        existing.merge_count += 1
        existing.last_used_at = now
        existing.last_activated_at = now
        self.vector_memory_engine.ensure_memory_embedding(existing)

        # Guard against accidental regressions from merge.
        existing.salience = max(existing.salience, salience_before)
        existing.recency = max(existing.recency, recency_before)
        existing.confidence = max(existing.confidence, confidence_before)
        return existing

    def format_for_prompt(self, memories: List[MemoryItem]) -> str:
        """Format memories for prompt injection."""

        if not memories:
            return "No relevant memories."

        type_labels = {
            MemoryType.USER_FACT: "[user_fact]",
            MemoryType.RELATIONSHIP_MEMORY: "[relationship_memory]",
            MemoryType.SHAPING_MEMORY: "[shaping_memory]",
            MemoryType.SELF_NARRATIVE: "[self_narrative]",
        }

        lines = []
        for index, memory in enumerate(memories, 1):
            type_label = type_labels.get(memory.type, "[]")
            lines.append(f"{index}. {type_label} {memory.summary}")

        return "\n".join(lines)
