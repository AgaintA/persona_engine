"""Lazy exports for evaluation utilities."""

from __future__ import annotations

from importlib import import_module

__all__ = [
    "LongitudinalReportBuilder",
    "LongitudinalTracker",
    "RegressionRunner",
    "RegressionScenario",
    "RegressionScenarioStep",
    "ScenarioCheckResult",
    "ScenarioRunResult",
    "build_recording_regression_scenario",
    "build_standard_regression_scenarios",
    "summarize_scenario_result",
]


def __getattr__(name: str):
    if name in {"LongitudinalReportBuilder", "LongitudinalTracker"}:
        module = import_module(".longitudinal", __name__)
        return getattr(module, name)

    if name in {
        "RegressionRunner",
        "RegressionScenario",
        "RegressionScenarioStep",
        "ScenarioCheckResult",
        "ScenarioRunResult",
        "build_recording_regression_scenario",
        "build_standard_regression_scenarios",
        "summarize_scenario_result",
    }:
        module = import_module(".regression", __name__)
        return getattr(module, name)

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
