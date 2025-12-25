"""
IMDRS V2.0 技能实体提取器

本模块提供基于 NLP 的文本技能提取功能。
使用混合方法，结合：
- 预训练的 NER 模型 (spaCy)
- 自定义基于规则的模式
- 技能分类体系匹配
- 基于 embedding 的相似度

功能特性：
- 数学技能术语提取
- 置信度评分
- 上下文提取
- 分类体系对齐
"""

import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

import structlog

from server.config import settings

logger = structlog.get_logger(__name__)


@dataclass
class ExtractedSkill:
    """
    表示提取的技能实体。

    属性：
        text: 提取的技能文本/短语
        start: 在源文本中的起始位置
        end: 在源文本中的结束位置
        confidence: 提取置信度 (0-1)
        skill_id: 从分类体系匹配的技能 ID（如果已匹配）
        skill_name: 规范化的技能名称（如果已匹配）
        context: 周围的文本上下文
        extraction_method: 技能提取方法
    """

    text: str
    start: int
    end: int
    confidence: float
    skill_id: Optional[int] = None
    skill_name: Optional[str] = None
    context: Optional[str] = None
    extraction_method: str = "unknown"


class SkillEntityExtractor:
    """
    混合式技能实体提取器。

    结合多种提取方法：
    1. 基于规则的模式匹配，用于已知技能术语
    2. spaCy NER 进行实体识别
    3. 基于 embedding 的相似度进行模糊匹配
    """

    # 数学技能模式 (regex)
    SKILL_PATTERNS = [
        # ML/AI
        r"\b(machine learning|deep learning|neural network|transformer|reinforcement learning)\b",
        r"\b(natural language processing|NLP|computer vision|CV)\b",
        r"\b(supervised learning|unsupervised learning|semi-supervised)\b",
        r"\b(random forest|decision tree|gradient boosting|XGBoost)\b",
        r"\b(CNN|RNN|LSTM|GRU|attention mechanism)\b",

        # Statistics
        r"\b(statistics|statistical modeling|hypothesis testing)\b",
        r"\b(regression analysis|linear regression|logistic regression)\b",
        r"\b(bayesian|bayesian inference|MCMC|monte carlo)\b",
        r"\b(time series analysis|ARIMA|GARCH|exponential smoothing)\b",
        r"\b(A/B testing|experimental design|causal inference)\b",

        # Mathematics
        r"\b(linear algebra|matrix theory|eigenvalue|singular value)\b",
        r"\b(calculus|differential calculus|integral calculus)\b",
        r"\b(differential equations|ODE|PDE|partial differential)\b",
        r"\b(optimization|convex optimization|gradient descent|stochastic gradient)\b",
        r"\b(numerical analysis|numerical methods|finite element)\b",
        r"\b(probability theory|stochastic processes|markov chain)\b",

        # Applied Math
        r"\b(operations research|linear programming|integer programming)\b",
        r"\b(graph theory|network analysis|graph algorithms)\b",
        r"\b(signal processing|fourier analysis|wavelet)\b",
        r"\b(topology|topological data analysis|persistent homology)\b",
        r"\b(information theory|entropy|mutual information)\b",

        # Data Science
        r"\b(data mining|clustering|dimensionality reduction|PCA)\b",
        r"\b(feature engineering|feature selection|feature extraction)\b",
        r"\b(anomaly detection|outlier detection)\b",
        r"\b(recommendation system|collaborative filtering)\b",

        # Financial Math
        r"\b(quantitative finance|financial modeling|risk modeling)\b",
        r"\b(option pricing|black-scholes|derivatives pricing)\b",
        r"\b(portfolio optimization|markowitz|mean-variance)\b",
    ]

    # 常见技能术语（精确匹配）
    SKILL_TERMS = {
        "machine learning": "Machine Learning",
        "deep learning": "Deep Learning",
        "statistics": "Statistics",
        "linear algebra": "Linear Algebra",
        "calculus": "Calculus",
        "optimization": "Optimization",
        "probability": "Probability Theory",
        "data analysis": "Data Analysis",
        "data science": "Data Science",
        "python": "Python Programming",
        "r programming": "R Programming",
        "sql": "SQL",
        "tensorflow": "TensorFlow",
        "pytorch": "PyTorch",
        "scikit-learn": "Scikit-learn",
    }

    def __init__(
        self,
        use_spacy: bool = True,
        use_embeddings: bool = True,
        confidence_threshold: float = 0.7,
    ):
        """
        初始化技能提取器。

        参数：
            use_spacy: 是否使用 spaCy NER
            use_embeddings: 是否使用 embedding 相似度
            confidence_threshold: 提取的最小置信度阈值
        """
        self.use_spacy = use_spacy
        self.use_embeddings = use_embeddings
        self.confidence_threshold = confidence_threshold

        self._nlp = None
        self._embedding_model = None
        self._compiled_patterns = None

        # 编译 regex 模式
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """编译正则表达式模式以提高效率。"""
        combined_pattern = "|".join(f"({p})" for p in self.SKILL_PATTERNS)
        self._compiled_patterns = re.compile(combined_pattern, re.IGNORECASE)

    async def load_models(self) -> None:
        """加载 NLP 模型（延迟加载）。"""
        if self.use_spacy and self._nlp is None:
            try:
                import spacy

                self._nlp = spacy.load(settings.SPACY_MODEL)
                logger.info("spaCy model loaded", model=settings.SPACY_MODEL)
            except Exception as e:
                logger.warning("Failed to load spaCy model", error=str(e))
                self.use_spacy = False

        if self.use_embeddings and self._embedding_model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
                logger.info("Embedding model loaded", model=settings.EMBEDDING_MODEL)
            except Exception as e:
                logger.warning("Failed to load embedding model", error=str(e))
                self.use_embeddings = False

    def extract(self, text: str) -> List[ExtractedSkill]:
        """
        从文本中提取技能。

        参数：
            text: 待分析的输入文本

        返回：
            提取的技能列表
        """
        if not text or not text.strip():
            return []

        extracted = []
        seen_spans = set()

        # 方法 1：基于模式的提取
        pattern_skills = self._extract_with_patterns(text)
        for skill in pattern_skills:
            span_key = (skill.start, skill.end)
            if span_key not in seen_spans:
                extracted.append(skill)
                seen_spans.add(span_key)

        # 方法 2：精确术语匹配
        term_skills = self._extract_with_terms(text)
        for skill in term_skills:
            span_key = (skill.start, skill.end)
            if span_key not in seen_spans:
                extracted.append(skill)
                seen_spans.add(span_key)

        # 方法 3：spaCy NER（如果启用且已加载）
        if self.use_spacy and self._nlp is not None:
            ner_skills = self._extract_with_ner(text)
            for skill in ner_skills:
                span_key = (skill.start, skill.end)
                if span_key not in seen_spans:
                    extracted.append(skill)
                    seen_spans.add(span_key)

        # 按置信度阈值过滤
        extracted = [s for s in extracted if s.confidence >= self.confidence_threshold]

        # 按文本位置排序
        extracted.sort(key=lambda s: s.start)

        logger.debug("Skills extracted", count=len(extracted))

        return extracted

    def _extract_with_patterns(self, text: str) -> List[ExtractedSkill]:
        """使用正则表达式模式提取技能。"""
        skills = []

        for match in self._compiled_patterns.finditer(text):
            skill_text = match.group(0)
            start = match.start()
            end = match.end()

            # 获取上下文（前后各 50 个字符）
            context_start = max(0, start - 50)
            context_end = min(len(text), end + 50)
            context = text[context_start:context_end]

            skills.append(ExtractedSkill(
                text=skill_text,
                start=start,
                end=end,
                confidence=0.9,  # 模式匹配的高置信度
                context=context,
                extraction_method="pattern",
            ))

        return skills

    def _extract_with_terms(self, text: str) -> List[ExtractedSkill]:
        """使用精确术语匹配提取技能。"""
        skills = []
        text_lower = text.lower()

        for term, canonical_name in self.SKILL_TERMS.items():
            # 查找所有出现位置
            start = 0
            while True:
                idx = text_lower.find(term, start)
                if idx == -1:
                    break

                # 检查词边界
                before_ok = idx == 0 or not text_lower[idx - 1].isalnum()
                after_ok = idx + len(term) >= len(text_lower) or not text_lower[idx + len(term)].isalnum()

                if before_ok and after_ok:
                    # 获取上下文
                    context_start = max(0, idx - 50)
                    context_end = min(len(text), idx + len(term) + 50)
                    context = text[context_start:context_end]

                    skills.append(ExtractedSkill(
                        text=text[idx:idx + len(term)],
                        start=idx,
                        end=idx + len(term),
                        confidence=0.95,  # 精确匹配的极高置信度
                        skill_name=canonical_name,
                        context=context,
                        extraction_method="term_match",
                    ))

                start = idx + 1

        return skills

    def _extract_with_ner(self, text: str) -> List[ExtractedSkill]:
        """使用 spaCy NER 提取技能。"""
        if self._nlp is None:
            return []

        skills = []
        doc = self._nlp(text)

        for ent in doc.ents:
            # 关注相关的实体类型
            if ent.label_ in ["ORG", "PRODUCT", "WORK_OF_ART"]:
                # 检查是否看起来像技能
                if self._is_potential_skill(ent.text):
                    skills.append(ExtractedSkill(
                        text=ent.text,
                        start=ent.start_char,
                        end=ent.end_char,
                        confidence=0.7,  # NER 的较低置信度
                        context=text[max(0, ent.start_char - 50):min(len(text), ent.end_char + 50)],
                        extraction_method="ner",
                    ))

        return skills

    def _is_potential_skill(self, text: str) -> bool:
        """检查文本是否看起来像潜在的技能。"""
        text_lower = text.lower()

        # 必须是合理的长度
        if len(text) < 3 or len(text) > 50:
            return False

        # 检查与技能相关的关键词
        skill_indicators = [
            "learning", "analysis", "processing", "optimization",
            "modeling", "programming", "algorithm", "method",
            "theory", "science", "engineering", "statistics",
        ]

        return any(ind in text_lower for ind in skill_indicators)

    async def match_to_taxonomy(
        self,
        extracted_skills: List[ExtractedSkill],
        taxonomy: List[Dict],
    ) -> List[ExtractedSkill]:
        """
        将提取的技能与技能分类体系匹配。

        参数：
            extracted_skills: 提取的技能列表
            taxonomy: 包含 id、name、aliases 的技能字典列表

        返回：
            带有匹配 ID 的技能列表
        """
        # 构建查找字典
        name_to_id = {}
        for skill in taxonomy:
            name_to_id[skill["name"].lower()] = skill["id"]
            for alias in skill.get("aliases", []):
                name_to_id[alias.lower()] = skill["id"]

        # 匹配技能
        for skill in extracted_skills:
            text_lower = skill.text.lower()
            if text_lower in name_to_id:
                skill.skill_id = name_to_id[text_lower]
                # 查找规范化名称
                for tax_skill in taxonomy:
                    if tax_skill["id"] == skill.skill_id:
                        skill.skill_name = tax_skill["name"]
                        break

        return extracted_skills


# 启动时的预热函数
async def warm_up_models() -> None:
    """在应用程序启动时预加载 ML 模型。"""
    extractor = SkillEntityExtractor()
    await extractor.load_models()
    logger.info("NLP models warmed up")
