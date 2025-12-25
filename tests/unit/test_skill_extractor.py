"""
IMDRS V2.0 Skill Extractor Tests

Unit tests for the NLP skill extraction module.
"""

import pytest
from ml_models.nlp.skill_extractor import SkillEntityExtractor, ExtractedSkill


class TestSkillPatternMatching:
    """Test skill extraction via pattern matching."""

    @pytest.fixture
    def extractor(self):
        """Create a skill extractor instance."""
        return SkillEntityExtractor(use_spacy=False, use_embeddings=False)

    def test_extract_machine_learning(self, extractor):
        """Test extraction of machine learning skills."""
        text = "We are looking for candidates with machine learning experience."
        skills = extractor.extract(text)

        assert len(skills) >= 1
        skill_texts = [s.text.lower() for s in skills]
        assert "machine learning" in skill_texts

    def test_extract_multiple_skills(self, extractor):
        """Test extraction of multiple skills."""
        text = """
        Required skills: machine learning, deep learning, statistics,
        linear algebra, and Python programming experience.
        """
        skills = extractor.extract(text)

        assert len(skills) >= 3
        skill_texts = [s.text.lower() for s in skills]
        assert "machine learning" in skill_texts
        assert "deep learning" in skill_texts

    def test_extract_empty_text(self, extractor):
        """Test extraction from empty text."""
        skills = extractor.extract("")
        assert skills == []

    def test_extract_no_skills(self, extractor):
        """Test extraction from text without skills."""
        text = "The weather is nice today."
        skills = extractor.extract(text)
        assert len(skills) == 0

    def test_extraction_confidence(self, extractor):
        """Test that extracted skills have confidence scores."""
        text = "Experience with neural network architectures required."
        skills = extractor.extract(text)

        for skill in skills:
            assert 0 <= skill.confidence <= 1

    def test_extraction_positions(self, extractor):
        """Test that extracted skills have valid positions."""
        text = "Looking for machine learning expert."
        skills = extractor.extract(text)

        for skill in skills:
            assert skill.start >= 0
            assert skill.end > skill.start
            assert skill.end <= len(text)


class TestSkillTermMatching:
    """Test skill extraction via term matching."""

    @pytest.fixture
    def extractor(self):
        """Create a skill extractor instance."""
        return SkillEntityExtractor(
            use_spacy=False,
            use_embeddings=False,
            confidence_threshold=0.5,
        )

    def test_exact_term_match(self, extractor):
        """Test exact term matching."""
        text = "Proficiency in Python is required."
        skills = extractor.extract(text)

        skill_names = [s.skill_name for s in skills if s.skill_name]
        assert "Python Programming" in skill_names

    def test_case_insensitive_match(self, extractor):
        """Test case-insensitive matching."""
        text = "PYTHON and SQL skills needed."
        skills = extractor.extract(text)

        assert len(skills) >= 1

    def test_word_boundary_matching(self, extractor):
        """Test that word boundaries are respected."""
        text = "optimization_tool is a Python package."
        skills = extractor.extract(text)

        # Should match "Python" but not "optimization" as part of compound word
        skill_texts = [s.text.lower() for s in skills]
        assert "python" in skill_texts


class TestExtractedSkillDataclass:
    """Test ExtractedSkill dataclass."""

    def test_create_extracted_skill(self):
        """Test creating an ExtractedSkill instance."""
        skill = ExtractedSkill(
            text="machine learning",
            start=0,
            end=16,
            confidence=0.95,
            skill_id=1,
            skill_name="Machine Learning",
            context="Looking for machine learning expert",
            extraction_method="pattern",
        )

        assert skill.text == "machine learning"
        assert skill.confidence == 0.95
        assert skill.skill_name == "Machine Learning"

    def test_default_values(self):
        """Test default values in ExtractedSkill."""
        skill = ExtractedSkill(
            text="test",
            start=0,
            end=4,
            confidence=0.8,
        )

        assert skill.skill_id is None
        assert skill.skill_name is None
        assert skill.context is None
        assert skill.extraction_method == "unknown"
