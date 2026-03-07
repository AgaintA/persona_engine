"""Tests for emotional_contagion module"""

import pytest
from app.services.emotional_contagion import EmotionalContagion
from app.types.enums import Mood, EmotionalValence


class TestEmotionalContagion:
    def test_apply_contagion_positive(self):
        """Test positive emotion contagion"""
        contagion = EmotionalContagion(contagion_strength=0.4)

        result = contagion.apply_contagion(
            current_mood=Mood.CALM,
            user_emotion_valence=EmotionalValence.POSITIVE,
            user_emotion_type="happy",
            intensity=0.8,
        )

        assert "energy_delta" in result
        assert result["energy_delta"] > 0  # positive boosts energy

    def test_apply_contagion_negative(self):
        """Test negative emotion contagion"""
        contagion = EmotionalContagion(contagion_strength=0.4)

        result = contagion.apply_contagion(
            current_mood=Mood.CALM,
            user_emotion_valence=EmotionalValence.NEGATIVE,
            user_emotion_type="sad",
            intensity=0.8,
        )

        # sadness should trigger mood shift
        assert "mood_shift" in result

    def test_get_empathy_response(self):
        """Test empathy response generation"""
        contagion = EmotionalContagion()

        # Happy
        response = contagion.get_empathy_response(EmotionalValence.POSITIVE, "happy")
        assert "开心" in response

        # Sad
        response = contagion.get_empathy_response(EmotionalValence.NEGATIVE, "sad")
        assert "难过" in response or "感受" in response

    def test_contagion_strength(self):
        """Test contagion strength affects output"""
        weak_contagion = EmotionalContagion(contagion_strength=0.1)
        strong_contagion = EmotionalContagion(contagion_strength=0.9)

        weak_result = weak_contagion.apply_contagion(
            Mood.CALM, EmotionalValence.POSITIVE, "happy", 0.8
        )

        strong_result = strong_contagion.apply_contagion(
            Mood.CALM, EmotionalValence.POSITIVE, "happy", 0.8
        )

        assert abs(weak_result.get("energy_delta", 0)) < abs(strong_result.get("energy_delta", 0))
