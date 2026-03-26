"""Longitudinal report API tests."""

from app.api import get_longitudinal_report


class TestLongitudinalApi:
    def test_longitudinal_report_endpoint_returns_payload(self, monkeypatch):
        payload = {
            "agent_id": "agent_longitudinal_api",
            "total_logged_turns": 12,
            "observed_days": 4,
            "target_window_days": 7,
            "metrics": {
                "identity_consistency": 100.0,
                "preference_stability": 84.0,
            },
            "summary": {
                "display_name": "小一",
                "relationship_stage": "familiar",
                "mood": "engaged",
            },
            "checks": [
                {
                    "name": "identity_stable",
                    "passed": True,
                    "detail": "identity_consistency=100.0",
                }
            ],
            "timeline": [],
            "trends": {
                "relationship": [],
                "preferences": [],
                "residues": [],
            },
        }

        monkeypatch.setattr(
            "app.api._runtime.build_longitudinal_report",
            lambda agent_id, limit=120, target_window_days=7: payload,
        )

        response = get_longitudinal_report("agent_longitudinal_api")

        assert response.agent_id == "agent_longitudinal_api"
        assert response.total_logged_turns == 12
        assert response.metrics["identity_consistency"] == 100.0
