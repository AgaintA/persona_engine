"""Tests for drift_detector module"""

import pytest
from app.services.drift_detector import DriftDetector


class TestDriftDetector:
    def test_detect_drift_empty(self):
        """Test empty history returns empty dict"""
        detector = DriftDetector()
        result = detector.detect_drift()
        assert result == {}

    def test_add_signal(self):
        """Test adding signals"""
        detector = DriftDetector()
        detector.add_signal({"shaping_signals": {"encouragement": 0.5}})
        assert len(detector.signal_history) == 1

    def test_detect_drift_with_signals(self):
        """Test drift detection with multiple signals"""
        detector = DriftDetector(history_window=10)

        # Add multiple encouragement signals
        for _ in range(3):
            detector.add_signal({"shaping_signals": {"encouragement": 0.6}})

        result = detector.detect_drift()
        assert "warmth" in result  # encouragement maps to warmth
        assert result["warmth"] > 0

    def test_is_dominant_drift(self):
        """Test dominant drift detection"""
        detector = DriftDetector()

        # Add strong signals for one trait
        for _ in range(5):
            detector.add_signal({"shaping_signals": {"humor_invitation": 0.8}})

        # Should detect dominant drift in humor
        assert detector.is_dominant_drift("humor", threshold=0.3) == True

    def test_get_drift_summary(self):
        """Test drift summary generation"""
        detector = DriftDetector()

        # Empty case
        summary = detector.get_drift_summary()
        assert "未检测到" in summary or "自然" in summary

        # With signals
        for _ in range(5):
            detector.add_signal({"shaping_signals": {"acceptance_of_difference": 0.7}})

        summary = detector.get_drift_summary()
        assert "正在" in summary or "发展" in summary
