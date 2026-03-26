"""Tests for embodied ritual detection."""

from datetime import timedelta

from app.services.embodied_ritual_tracker import EmbodiedRitualTracker
from app.time_utils import utc_now
from app.types.schemas import EmbodiedInteraction


class TestEmbodiedRitualTracker:
    def test_detects_repeated_head_tap_ritual(self):
        tracker = EmbodiedRitualTracker()
        history = []
        start = utc_now()

        evidence = {}
        for offset_ms in (0, 1800, 3600):
            evidence = tracker.record(
                history=history,
                interaction=EmbodiedInteraction(
                    interaction_type="tap",
                    target="head",
                    intensity=0.7,
                    duration_ms=120,
                ),
                timestamp=start + timedelta(milliseconds=offset_ms),
            )

        assert evidence["label"] == "head_tap_ritual"
        assert evidence["count"] >= 3
        assert evidence["strength"] >= 0.62

    def test_ignores_rough_drag_for_rituals(self):
        tracker = EmbodiedRitualTracker()
        history = []
        start = utc_now()

        evidence = {}
        for offset_ms in (0, 1400, 2800):
            evidence = tracker.record(
                history=history,
                interaction=EmbodiedInteraction(
                    interaction_type="drag",
                    target="body",
                    intensity=0.9,
                    duration_ms=1800,
                ),
                timestamp=start + timedelta(milliseconds=offset_ms),
            )

        assert evidence == {}

    def test_detects_dialogue_check_in_ritual(self):
        tracker = EmbodiedRitualTracker()
        history = []
        start = utc_now()

        evidence = {}
        for offset_ms, message in (
            (0, "我来了"),
            (1800, "我回来啦"),
        ):
            evidence = tracker.record_message(
                history=history,
                message=message,
                timestamp=start + timedelta(milliseconds=offset_ms),
            )

        assert evidence["ritual_type"] == "dialogue"
        assert evidence["label"] == "check_in_ritual"
        assert evidence["count"] >= 2

    def test_detects_repair_ritual_from_repeated_soft_repair(self):
        tracker = EmbodiedRitualTracker()
        history = []
        start = utc_now()

        evidence = {}
        for offset_ms, message in (
            (0, "对不起"),
            (2100, "抱歉，刚刚太急了"),
        ):
            evidence = tracker.record_message(
                history=history,
                message=message,
                timestamp=start + timedelta(milliseconds=offset_ms),
            )

        assert evidence["ritual_type"] == "repair"
        assert evidence["label"] == "repair_ritual"
