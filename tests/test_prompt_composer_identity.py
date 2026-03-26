"""Prompt identity boundary tests."""

from app.services.prompt_composer import PromptComposer
from app.types.schemas import AgentProfile, BehaviorPolicy


class TestPromptComposerIdentity:
    def test_persona_card_metadata_is_not_injected_into_prompt(self):
        profile = AgentProfile(agent_id="agent_prompt", user_id="user_prompt", display_name="小一")
        profile.persona_card.age = 25
        profile.persona_card.occupation = "设计师"

        prompt = PromptComposer().compose(
            profile=profile,
            policy=BehaviorPolicy(turn_id="turn_prompt"),
            memories=[],
            user_input="你是谁？",
        )

        assert "display_name" in prompt
        assert "occupation" not in prompt
        assert "设计师" not in prompt
        assert "- age:" not in prompt
