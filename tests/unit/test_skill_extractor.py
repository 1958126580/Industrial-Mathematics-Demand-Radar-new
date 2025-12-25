"""
IMDRS V2.0 技能提取器测试

NLP 技能提取模块的单元测试。
"""

import pytest
from ml_models.nlp.skill_extractor import SkillEntityExtractor, ExtractedSkill


class TestSkillPatternMatching:
    """测试通过模式匹配进行技能提取。"""

    @pytest.fixture
    def extractor(self):
        """创建技能提取器实例。"""
        return SkillEntityExtractor(use_spacy=False, use_embeddings=False)

    def test_extract_machine_learning(self, extractor):
        """测试机器学习技能的提取。"""
        text = "We are looking for candidates with machine learning experience."
        skills = extractor.extract(text)

        assert len(skills) >= 1
        skill_texts = [s.text.lower() for s in skills]
        assert "machine learning" in skill_texts

    def test_extract_multiple_skills(self, extractor):
        """测试多个技能的提取。"""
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
        """测试从空文本中提取。"""
        skills = extractor.extract("")
        assert skills == []

    def test_extract_no_skills(self, extractor):
        """测试从不包含技能的文本中提取。"""
        text = "The weather is nice today."
        skills = extractor.extract(text)
        assert len(skills) == 0

    def test_extraction_confidence(self, extractor):
        """测试提取的技能具有置信度分数。"""
        text = "Experience with neural network architectures required."
        skills = extractor.extract(text)

        for skill in skills:
            assert 0 <= skill.confidence <= 1

    def test_extraction_positions(self, extractor):
        """测试提取的技能具有有效的位置信息。"""
        text = "Looking for machine learning expert."
        skills = extractor.extract(text)

        for skill in skills:
            assert skill.start >= 0
            assert skill.end > skill.start
            assert skill.end <= len(text)


class TestSkillTermMatching:
    """测试通过术语匹配进行技能提取。"""

    @pytest.fixture
    def extractor(self):
        """创建技能提取器实例。"""
        return SkillEntityExtractor(
            use_spacy=False,
            use_embeddings=False,
            confidence_threshold=0.5,
        )

    def test_exact_term_match(self, extractor):
        """测试精确术语匹配。"""
        text = "Proficiency in Python is required."
        skills = extractor.extract(text)

        skill_names = [s.skill_name for s in skills if s.skill_name]
        assert "Python Programming" in skill_names

    def test_case_insensitive_match(self, extractor):
        """测试不区分大小写的匹配。"""
        text = "PYTHON and SQL skills needed."
        skills = extractor.extract(text)

        assert len(skills) >= 1

    def test_word_boundary_matching(self, extractor):
        """测试单词边界是否被正确识别。"""
        text = "optimization_tool is a Python package."
        skills = extractor.extract(text)

        # 应该匹配 "Python" 但不匹配复合词中的 "optimization"
        skill_texts = [s.text.lower() for s in skills]
        assert "python" in skill_texts


class TestExtractedSkillDataclass:
    """测试 ExtractedSkill 数据类。"""

    def test_create_extracted_skill(self):
        """测试创建 ExtractedSkill 实例。"""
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
        """测试 ExtractedSkill 中的默认值。"""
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
