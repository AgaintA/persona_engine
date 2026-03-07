"""Tests for style_analyzer module"""

import pytest
from app.services.style_analyzer import StyleAnalyzer


class TestStyleAnalyzer:
    def test_empty_history(self):
        """Test with empty history"""
        analyzer = StyleAnalyzer()
        style = analyzer.analyze_style()

        assert style["style_type"] == "unknown"
        assert style["avg_message_length"] == 0

    def test_add_message(self):
        """Test adding messages"""
        analyzer = StyleAnalyzer()
        analyzer.add_message("hello", {"emotion": {"valence": "positive"}, "shaping_signals": {}})

        assert len(analyzer.history) == 1

    def test_deep_sharer_style(self):
        """Test deep sharer style detection"""
        analyzer = StyleAnalyzer()

        # Add long, disclosure-heavy messages
        for _ in range(3):
            analyzer.add_message(
                "I want to share my deep feelings with you about life and everything.",
                {"emotion": {"valence": "neutral"}, "shaping_signals": {"emotional_disclosure": 0.6}}
            )

        style = analyzer.analyze_style()
        assert style["disclosure_tendency"] > 0.3

    def test_concise_style(self):
        """Test concise style detection"""
        analyzer = StyleAnalyzer()

        # Add short messages
        for _ in range(3):
            analyzer.add_message("ok", {"emotion": {"valence": "neutral"}, "shaping_signals": {}})

        style = analyzer.analyze_style()
        assert style["style_type"] == "concise"

    def test_inquisitive_style(self):
        """Test inquisitive style detection"""
        analyzer = StyleAnalyzer()

        # Add questions
        for _ in range(3):
            analyzer.add_message(
                "what do you think?",
                {"emotion": {"valence": "neutral"}, "shaping_signals": {}}
            )

        style = analyzer.analyze_style()
        assert style["question_frequency"] >= 0.5

    def test_adapt_response_style(self):
        """Test response style adaptation"""
        analyzer = StyleAnalyzer()

        base_response = "This is a test response"

        # Test different styles
        adapted = analyzer.adapt_response_style(base_response, {"style_type": "deep_sharer"})
        assert len(adapted) > 0

        adapted = analyzer.adapt_response_style(base_response, {"style_type": "inquisitive"})
        assert "好问题" in adapted

    def test_get_style_description(self):
        """Test style description"""
        analyzer = StyleAnalyzer()

        # Empty case
        desc = analyzer.get_style_description()
        assert desc is not None
