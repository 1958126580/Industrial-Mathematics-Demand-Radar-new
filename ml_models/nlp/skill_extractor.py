"""
IMDRS V2.0 Skill Entity Extractor

This module provides NLP-based skill extraction from text.
Uses a hybrid approach combining:
- Pre-trained NER models (spaCy)
- Custom rule-based patterns
- Skill taxonomy matching
- Embedding-based similarity

Features:
- Mathematical skill term extraction
- Confidence scoring
- Context extraction
- Taxonomy alignment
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
    Represents an extracted skill entity.

    Attributes:
        text: The extracted skill text/phrase
        start: Start position in source text
        end: End position in source text
        confidence: Extraction confidence (0-1)
        skill_id: Matched skill ID from taxonomy (if matched)
        skill_name: Canonical skill name (if matched)
        context: Surrounding text context
        extraction_method: How the skill was extracted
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
    Hybrid skill entity extractor.

    Combines multiple extraction methods:
    1. Rule-based pattern matching for known skill terms
    2. spaCy NER for entity recognition
    3. Embedding-based similarity for fuzzy matching
    """

    # Mathematical skill patterns (regex)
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

    # Common skill terms (exact match)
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
        Initialize the skill extractor.

        Args:
            use_spacy: Whether to use spaCy NER
            use_embeddings: Whether to use embedding similarity
            confidence_threshold: Minimum confidence for extraction
        """
        self.use_spacy = use_spacy
        self.use_embeddings = use_embeddings
        self.confidence_threshold = confidence_threshold

        self._nlp = None
        self._embedding_model = None
        self._compiled_patterns = None

        # Compile regex patterns
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Compile regex patterns for efficiency."""
        combined_pattern = "|".join(f"({p})" for p in self.SKILL_PATTERNS)
        self._compiled_patterns = re.compile(combined_pattern, re.IGNORECASE)

    async def load_models(self) -> None:
        """Load NLP models (lazy loading)."""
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
        Extract skills from text.

        Args:
            text: Input text to analyze

        Returns:
            List of extracted skills
        """
        if not text or not text.strip():
            return []

        extracted = []
        seen_spans = set()

        # Method 1: Pattern-based extraction
        pattern_skills = self._extract_with_patterns(text)
        for skill in pattern_skills:
            span_key = (skill.start, skill.end)
            if span_key not in seen_spans:
                extracted.append(skill)
                seen_spans.add(span_key)

        # Method 2: Exact term matching
        term_skills = self._extract_with_terms(text)
        for skill in term_skills:
            span_key = (skill.start, skill.end)
            if span_key not in seen_spans:
                extracted.append(skill)
                seen_spans.add(span_key)

        # Method 3: spaCy NER (if enabled and loaded)
        if self.use_spacy and self._nlp is not None:
            ner_skills = self._extract_with_ner(text)
            for skill in ner_skills:
                span_key = (skill.start, skill.end)
                if span_key not in seen_spans:
                    extracted.append(skill)
                    seen_spans.add(span_key)

        # Filter by confidence threshold
        extracted = [s for s in extracted if s.confidence >= self.confidence_threshold]

        # Sort by position in text
        extracted.sort(key=lambda s: s.start)

        logger.debug("Skills extracted", count=len(extracted))

        return extracted

    def _extract_with_patterns(self, text: str) -> List[ExtractedSkill]:
        """Extract skills using regex patterns."""
        skills = []

        for match in self._compiled_patterns.finditer(text):
            skill_text = match.group(0)
            start = match.start()
            end = match.end()

            # Get context (50 chars before and after)
            context_start = max(0, start - 50)
            context_end = min(len(text), end + 50)
            context = text[context_start:context_end]

            skills.append(ExtractedSkill(
                text=skill_text,
                start=start,
                end=end,
                confidence=0.9,  # High confidence for pattern matches
                context=context,
                extraction_method="pattern",
            ))

        return skills

    def _extract_with_terms(self, text: str) -> List[ExtractedSkill]:
        """Extract skills using exact term matching."""
        skills = []
        text_lower = text.lower()

        for term, canonical_name in self.SKILL_TERMS.items():
            # Find all occurrences
            start = 0
            while True:
                idx = text_lower.find(term, start)
                if idx == -1:
                    break

                # Check word boundaries
                before_ok = idx == 0 or not text_lower[idx - 1].isalnum()
                after_ok = idx + len(term) >= len(text_lower) or not text_lower[idx + len(term)].isalnum()

                if before_ok and after_ok:
                    # Get context
                    context_start = max(0, idx - 50)
                    context_end = min(len(text), idx + len(term) + 50)
                    context = text[context_start:context_end]

                    skills.append(ExtractedSkill(
                        text=text[idx:idx + len(term)],
                        start=idx,
                        end=idx + len(term),
                        confidence=0.95,  # Very high for exact matches
                        skill_name=canonical_name,
                        context=context,
                        extraction_method="term_match",
                    ))

                start = idx + 1

        return skills

    def _extract_with_ner(self, text: str) -> List[ExtractedSkill]:
        """Extract skills using spaCy NER."""
        if self._nlp is None:
            return []

        skills = []
        doc = self._nlp(text)

        for ent in doc.ents:
            # Focus on relevant entity types
            if ent.label_ in ["ORG", "PRODUCT", "WORK_OF_ART"]:
                # Check if it looks like a skill
                if self._is_potential_skill(ent.text):
                    skills.append(ExtractedSkill(
                        text=ent.text,
                        start=ent.start_char,
                        end=ent.end_char,
                        confidence=0.7,  # Lower confidence for NER
                        context=text[max(0, ent.start_char - 50):min(len(text), ent.end_char + 50)],
                        extraction_method="ner",
                    ))

        return skills

    def _is_potential_skill(self, text: str) -> bool:
        """Check if text looks like a potential skill."""
        text_lower = text.lower()

        # Must be reasonable length
        if len(text) < 3 or len(text) > 50:
            return False

        # Check for skill-related keywords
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
        Match extracted skills to the skill taxonomy.

        Args:
            extracted_skills: Extracted skills
            taxonomy: List of skill dicts with id, name, aliases

        Returns:
            Skills with matched IDs
        """
        # Build lookup dictionary
        name_to_id = {}
        for skill in taxonomy:
            name_to_id[skill["name"].lower()] = skill["id"]
            for alias in skill.get("aliases", []):
                name_to_id[alias.lower()] = skill["id"]

        # Match skills
        for skill in extracted_skills:
            text_lower = skill.text.lower()
            if text_lower in name_to_id:
                skill.skill_id = name_to_id[text_lower]
                # Find canonical name
                for tax_skill in taxonomy:
                    if tax_skill["id"] == skill.skill_id:
                        skill.skill_name = tax_skill["name"]
                        break

        return extracted_skills


# Warm-up function for startup
async def warm_up_models() -> None:
    """Pre-load ML models during application startup."""
    extractor = SkillEntityExtractor()
    await extractor.load_models()
    logger.info("NLP models warmed up")
