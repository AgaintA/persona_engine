"""Regression API tests."""

from app.api import RegressionReplayRequest, run_recorded_regression, run_regression


class TestRegressionApi:
    def test_run_regression_returns_full_summary(self):
        response = run_regression()

        assert response.total_scenarios >= 5
        assert response.passed_scenarios == response.total_scenarios
        assert response.all_passed is True
        assert len(response.results) == response.total_scenarios
        assert all("scenario_id" in item for item in response.results)
        assert all("checks" in item and item["checks"] for item in response.results)

    def test_run_recorded_regression_returns_summary(self):
        response = run_recorded_regression(
            RegressionReplayRequest(
                scenario_id="api_recording_test",
                title="API Recording Test",
                steps=[
                    {
                        "kind": "interaction",
                        "atMs": 0,
                        "payload": {
                            "interactionType": "tap",
                            "target": "head",
                            "intensity": 0.72,
                            "durationMs": 120,
                        },
                    },
                    {
                        "kind": "message",
                        "atMs": 300,
                        "text": "This feels like a small shared ritual.",
                    },
                ],
            )
        )

        assert response.passed is True
        assert response.result["scenario_id"] == "api_recording_test"
        assert response.result["step_count"] == 2
        assert response.result["checks"]
