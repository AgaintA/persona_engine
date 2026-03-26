"""Tests for hybrid memory retrieval."""

from app.services.memory_engine import MemoryEngine
from app.types.enums import MemoryType
from app.types.schemas import InteractionSignal, MemoryItem, ShapingSignals


class TestMemoryHybridRetrieval:
    def test_populates_embedding_cache_on_retrieval(self):
        engine = MemoryEngine()
        signal = InteractionSignal(
            turn_id="turn_cache",
            agent_id="agent_cache",
            user_input="Remember our shared ritual.",
            semantic_topic=["ritual"],
            shaping_signals=ShapingSignals(co_creation_intent=0.7),
        )
        memory = MemoryItem(
            memory_id="mem_cache",
            agent_id="agent_cache",
            type=MemoryType.RELATIONSHIP_MEMORY,
            summary="We have a small ritual together.",
            detail="A recurring shared check in.",
            retrieval_tags=["relationship", "ritual"],
            salience=0.7,
            recency=0.9,
        )

        selected = engine.retrieve("agent_cache", signal, [memory], limit=1)

        assert selected[0].embedding_text
        assert selected[0].embedding_vector
        assert selected[0].embedding_updated_at is not None
        assert engine.get_last_cached_memory_ids() == ["mem_cache"]

    def test_prefers_semantically_related_memory(self):
        engine = MemoryEngine()
        signal = InteractionSignal(
            turn_id="turn_semantic",
            agent_id="agent_semantic",
            user_input="Let's keep our evening check in ritual going.",
            semantic_topic=["ritual", "shared style"],
            shaping_signals=ShapingSignals(
                co_creation_intent=0.8,
                emotional_disclosure=0.45,
            ),
        )
        memories = [
            MemoryItem(
                memory_id="mem_ritual",
                agent_id="agent_semantic",
                type=MemoryType.RELATIONSHIP_MEMORY,
                summary="We formed a nightly check-in ritual together.",
                detail="The ritual helps us feel steady and connected.",
                retrieval_tags=["relationship", "ritual", "nightly"],
                salience=0.82,
                recency=0.75,
            ),
            MemoryItem(
                memory_id="mem_unrelated",
                agent_id="agent_semantic",
                type=MemoryType.USER_FACT,
                summary="The user asked for concise shell-command answers.",
                detail="Helpful but unrelated preference memory.",
                retrieval_tags=["preference", "tooling"],
                salience=0.8,
                recency=0.8,
            ),
        ]

        selected = engine.retrieve("agent_semantic", signal, memories, limit=2)

        assert selected[0].memory_id == "mem_ritual"
        traces = engine.get_last_retrieval_trace()
        top_trace = next(trace for trace in traces if trace.memory_id == "mem_ritual")
        assert top_trace.semantic_score > 0.2
        assert top_trace.selected is True

    def test_limits_overconcentration_from_single_memory_type(self):
        engine = MemoryEngine()
        signal = InteractionSignal(
            turn_id="turn_diverse",
            agent_id="agent_diverse",
            user_input="I want to keep building something shared with you.",
            semantic_topic=["shared world", "co creation"],
            shaping_signals=ShapingSignals(
                encouragement=0.7,
                co_creation_intent=0.9,
                acceptance_of_difference=0.6,
            ),
        )
        memories = [
            MemoryItem(
                memory_id=f"mem_shape_{index}",
                agent_id="agent_diverse",
                type=MemoryType.SHAPING_MEMORY,
                summary=f"Shaping memory {index} about collaborative growth.",
                detail="A shaping-oriented memory.",
                retrieval_tags=["shaping", "co_creation"],
                salience=0.8 - index * 0.03,
                recency=0.85,
            )
            for index in range(3)
        ]
        memories.append(
            MemoryItem(
                memory_id="mem_relationship",
                agent_id="agent_diverse",
                type=MemoryType.RELATIONSHIP_MEMORY,
                summary="We built a shared pattern that felt mutual and safe.",
                detail="A relationship memory that should still surface.",
                retrieval_tags=["relationship", "shared_worldness"],
                salience=0.79,
                recency=0.8,
            )
        )

        selected = engine.retrieve("agent_diverse", signal, memories, limit=3)

        selected_types = [memory.type for memory in selected]
        assert selected_types.count(MemoryType.SHAPING_MEMORY) <= 2
        assert MemoryType.RELATIONSHIP_MEMORY in selected_types

    def test_reactivates_selected_relationship_memory(self):
        engine = MemoryEngine()
        signal = InteractionSignal(
            turn_id="turn_reactivate",
            agent_id="agent_reactivate",
            user_input="This evening ritual still matters to me.",
            semantic_topic=["ritual", "evening"],
            shaping_signals=ShapingSignals(co_creation_intent=0.75),
        )
        memory = MemoryItem(
            memory_id="mem_reactivate",
            agent_id="agent_reactivate",
            type=MemoryType.RELATIONSHIP_MEMORY,
            summary="We built a gentle evening ritual together.",
            detail="It became a steady part of how we reconnect.",
            retrieval_tags=["relationship", "ritual", "evening"],
            salience=0.72,
            recency=0.42,
            confidence=0.55,
        )

        selected = engine.retrieve("agent_reactivate", signal, [memory], limit=1)
        reactivated = engine.reactivate_memories(selected)

        assert reactivated[0].activation_count == 1
        assert reactivated[0].recency > 0.42
        assert reactivated[0].salience > 0.72
        assert reactivated[0].last_activated_at is not None
        traces = engine.get_last_write_trace()
        assert any(trace.action == "reactivate" and trace.memory_id == "mem_reactivate" for trace in traces)

    def test_merges_similar_relationship_memories_into_existing_cluster(self):
        engine = MemoryEngine()
        existing = MemoryItem(
            memory_id="mem_existing",
            agent_id="agent_merge",
            type=MemoryType.RELATIONSHIP_MEMORY,
            summary="Relationship event: Evening check-in ritual formed",
            detail="A repeated night greeting became part of the relationship.",
            retrieval_tags=["relationship", "ritual_formation", "evening"],
            salience=0.74,
            recency=0.68,
            confidence=0.58,
            source_turns=["turn_1"],
        )
        candidate = MemoryItem(
            memory_id="mem_candidate",
            agent_id="agent_merge",
            type=MemoryType.RELATIONSHIP_MEMORY,
            summary="Relationship event: Evening check-in ritual deepened",
            detail="The same night ritual showed up again with stable warmth.",
            retrieval_tags=["relationship", "ritual_formation", "evening"],
            salience=0.81,
            recency=1.0,
            confidence=0.63,
            source_turns=["turn_2"],
        )

        creates, updates = engine.govern_candidates(
            agent_id="agent_merge",
            candidates=[candidate],
            existing_memories=[existing],
        )

        assert creates == []
        assert len(updates) == 1
        merged = updates[0]
        assert merged.memory_id == "mem_existing"
        assert merged.merge_count == 1
        assert merged.activation_count >= 1
        assert "turn_2" in merged.source_turns
        traces = engine.get_last_write_trace()
        assert any(
            trace.action == "merge"
            and trace.memory_id == "mem_existing"
            and trace.matched_memory_id == "mem_existing"
            for trace in traces
        )
