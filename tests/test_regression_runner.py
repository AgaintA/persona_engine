"""Regression suite tests."""

from app.evaluation import (
    RegressionRunner,
    build_recording_regression_scenario,
    build_standard_regression_scenarios,
)


class TestRegressionRunner:
    def test_standard_regression_scenarios_all_pass(self):
        runner = RegressionRunner()
        results = runner.run_all(build_standard_regression_scenarios())

        assert results
        assert all(result.checks for result in results)
        assert all(result.passed for result in results), [
            {
                "scenario_id": result.scenario_id,
                "checks": [(check.name, check.passed, check.detail) for check in result.checks],
            }
            for result in results
            if not result.passed
        ]

    def test_ritual_memory_cycle_contains_event_and_memory_checks(self):
        runner = RegressionRunner()
        scenario = next(
            scenario
            for scenario in build_standard_regression_scenarios()
            if scenario.scenario_id == "ritual_memory_cycle"
        )

        result = runner.run_scenario(scenario)

        check_map = {check.name: check for check in result.checks}
        assert check_map["ritual_event_seen"].passed is True
        assert check_map["ritual_memory_cycle"].passed is True

    def test_recording_scenario_replays_mixed_steps(self):
        runner = RegressionRunner()
        scenario = build_recording_regression_scenario(
            [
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
                    "atMs": 400,
                    "text": "This rhythm feels like it belongs to us.",
                },
            ],
            scenario_id="recording_test",
            title="Recording Test",
        )

        result = runner.run_scenario(scenario)
        check_map = {check.name: check for check in result.checks}

        assert len(result.steps) == 2
        assert result.steps[0].kind == "interaction"
        assert result.steps[1].kind == "message"
        assert check_map["recording_steps_processed"].passed is True
        assert check_map["recording_trace_visible"].passed is True
