"""State Engine Service - 状态引擎"""

from ..types.schemas import CurrentState, ShapingSignals, InteractionSignal
from ..types.enums import Mood, FocusMode
from ..constants import MOOD_FOCUS_MODE_MAP


class StateEngine:
    """当前状态更新引擎"""

    def __init__(self):
        pass

    def update(
        self,
        current_state: CurrentState,
        signal: InteractionSignal,
    ) -> CurrentState:
        """根据信号更新当前状态"""

        new_state = current_state.copy() if hasattr(current_state, 'copy') else current_state.model_copy()

        signals = signal.shaping_signals
        emotion = signal.emotion

        # 1. 更新 mood
        new_state.mood = self._update_mood(current_state.mood, signal)

        # 2. 更新 energy (受情绪影响)
        if emotion.valence in ["positive", "neutral_positive"]:
            new_state.energy = min(100, current_state.energy + 3)
        elif emotion.valence in ["negative", "neutral_negative"]:
            new_state.energy = max(20, current_state.energy - 3)

        # 3. 更新 closeness (受多种信号影响)
        closeness_delta = 0
        if signals.intimacy_invitation > 0.5:
            closeness_delta += 4
        if signals.emotional_disclosure > 0.5:
            closeness_delta += 3
        if signals.control_pressure > 0.5:
            closeness_delta -= 5
        if signals.repair_attempt > 0.5:
            closeness_delta += 2

        new_state.closeness = self._clamp(current_state.closeness + closeness_delta, 10, 95)

        # 4. 更新 defensiveness
        defense_delta = 0
        if signals.control_pressure > 0.5:
            defense_delta += 5
        if signals.repair_attempt > 0.4:
            defense_delta -= 4
        if signals.boundary_respect > 0.5:
            defense_delta -= 3

        new_state.defensiveness = self._clamp(current_state.defensiveness + defense_delta, 0, 80)

        # 5. 更新 play_mode
        play_delta = 0
        if signals.humor_invitation > 0.5:
            play_delta += 5

        new_state.play_mode = self._clamp(current_state.play_mode + play_delta, 0, 80)

        # 6. 更新 focus_mode
        new_state.focus_mode = self._update_focus_mode(
            current_state.focus_mode,
            signal
        )

        return new_state

    def _update_mood(self, current_mood: Mood, signal: InteractionSignal) -> Mood:
        """根据情绪和信号更新 mood"""

        emotion = signal.emotion
        signals = signal.shaping_signals

        # 强情绪输入直接切换 mood
        if emotion.intensity > 0.7:
            if emotion.valence in ["positive", "neutral_positive"]:
                if signals.humor_invitation > 0.5:
                    return Mood.PLAYFUL
                return Mood.ENGAGED
            elif emotion.valence in ["negative", "neutral_negative"]:
                if signals.emotional_disclosure > 0.6:
                    return Mood.SOFTENED
                return Mood.HEAVY

        # 修复尝试使 mood 软化
        if signals.repair_attempt > 0.5:
            if current_mood == Mood.GUARDED:
                return Mood.SOFTENED
            return Mood.CALM

        # 控制压力使 mood 变防守
        if signals.control_pressure > 0.6:
            return Mood.GUARDED

        # 回到默认 calm
        return Mood.CALM

    def _update_focus_mode(
        self,
        current_focus: FocusMode,
        signal: InteractionSignal,
    ) -> FocusMode:
        """根据信号更新 focus_mode"""

        signals = signal.shaping_signals
        hint = signal.response_preference_hint

        # 明确偏好优先
        if hint.needs_empathy_first:
            return FocusMode.COMFORT

        if hint.wants_explanation:
            return FocusMode.ANALYZE

        # 根据信号推断
        if signals.emotional_disclosure > 0.6:
            return FocusMode.COMFORT

        if signals.co_creation_intent > 0.6:
            return FocusMode.CO_CREATE

        if signals.humor_invitation > 0.6:
            return FocusMode.PLAY

        # 从当前 mood 推断
        return FocusMode(MOOD_FOCUS_MODE_MAP.get(current_focus.value, "assist"))

    def _clamp(self, value: int, min_val: int, max_val: int) -> int:
        """限制值在范围内"""
        return max(min_val, min(max_val, value))
