"""Audio host tests."""

from app.runtime import AudioHost
from app.types.enums import Mood, RelationshipStage
from app.types.schemas import AgentProfile


class TestAudioHost:
    def test_build_speech_intent_reflects_mood_and_stage(self):
        host = AudioHost()
        profile = AgentProfile(agent_id="agent_audio", user_id="user_audio")
        profile.current_state.mood = Mood.PLAYFUL
        profile.relationship.stage = RelationshipStage.STABLE_BONDING
        profile.meta.total_turns = 4

        intent = host.build_speech_intent(profile, "Hello there. <ignore> [meta]")

        assert intent["provider"] == "browser_speech"
        assert intent["behavior"] == "replace"
        assert intent["priority"] == 3
        assert intent["voice_hint"]["mood"] == Mood.PLAYFUL.value
        assert intent["voice_hint"]["rate"] == 0.92
        assert "<ignore>" not in intent["text"]
        assert "[meta]" not in intent["text"]
