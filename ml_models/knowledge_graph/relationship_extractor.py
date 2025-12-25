"""
IMDRS V2.0 Relationship Extractor

This module extracts relationships between entities for the knowledge graph.
Identifies connections between:
- Skills and industries
- Skills and skills (prerequisites, related)
- Industries and trends
- Companies and skills

Features:
- Co-occurrence analysis
- Dependency extraction
- Semantic similarity
- Temporal relationship tracking
"""

from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

import structlog

logger = structlog.get_logger(__name__)


class RelationType(Enum):
    """Types of relationships that can be extracted."""

    REQUIRES = "requires"  # Skill A requires Skill B
    RELATED_TO = "related_to"  # Skills are related
    PREREQUISITE = "prerequisite"  # Skill A is prerequisite for B
    DEMANDED_BY = "demanded_by"  # Skill demanded by industry
    EMERGING_IN = "emerging_in"  # Skill emerging in industry
    DECLINING_IN = "declining_in"  # Skill declining in industry
    COMPLEMENTS = "complements"  # Skills complement each other
    SUBSTITUTES = "substitutes"  # Skills can substitute each other
    EMPLOYED_AT = "employed_at"  # Skill employed at company


@dataclass
class Relationship:
    """
    Represents an extracted relationship between entities.

    Attributes:
        source_id: Source entity ID
        source_type: Type of source (skill, industry, company)
        target_id: Target entity ID
        target_type: Type of target
        relation_type: Type of relationship
        confidence: Extraction confidence (0-1)
        evidence: Supporting evidence for the relationship
        timestamp: When the relationship was extracted
        metadata: Additional relationship metadata
    """

    source_id: int
    source_type: str
    target_id: int
    target_type: str
    relation_type: RelationType
    confidence: float
    evidence: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert relationship to dictionary representation."""
        return {
            "source_id": self.source_id,
            "source_type": self.source_type,
            "target_id": self.target_id,
            "target_type": self.target_type,
            "relation_type": self.relation_type.value,
            "confidence": self.confidence,
            "evidence": self.evidence,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }


@dataclass
class EntityNode:
    """
    Represents an entity node in the knowledge graph.

    Attributes:
        id: Entity identifier
        type: Entity type (skill, industry, company)
        name: Entity name
        attributes: Additional attributes
        embeddings: Vector embeddings for similarity
    """

    id: int
    type: str
    name: str
    attributes: Dict = field(default_factory=dict)
    embeddings: Optional[List[float]] = None


class RelationshipExtractor:
    """
    Extracts relationships between entities for knowledge graph construction.

    Uses multiple methods:
    1. Co-occurrence analysis in documents
    2. Pattern-based extraction
    3. Semantic similarity between entities
    4. Temporal co-occurrence trends
    """

    # Patterns that indicate skill relationships
    SKILL_RELATIONSHIP_PATTERNS = {
        "requires": [
            r"(?P<skill1>[\w\s]+)\s+requires?\s+(?P<skill2>[\w\s]+)",
            r"(?P<skill1>[\w\s]+)\s+depends?\s+on\s+(?P<skill2>[\w\s]+)",
            r"to\s+learn\s+(?P<skill1>[\w\s]+),?\s+you\s+need\s+(?P<skill2>[\w\s]+)",
        ],
        "complements": [
            r"(?P<skill1>[\w\s]+)\s+and\s+(?P<skill2>[\w\s]+)\s+work\s+together",
            r"(?P<skill1>[\w\s]+)\s+combined\s+with\s+(?P<skill2>[\w\s]+)",
            r"(?P<skill1>[\w\s]+)\s+complements?\s+(?P<skill2>[\w\s]+)",
        ],
    }

    def __init__(
        self,
        min_cooccurrence: int = 3,
        min_confidence: float = 0.5,
        use_embeddings: bool = True,
    ):
        """
        Initialize the relationship extractor.

        Args:
            min_cooccurrence: Minimum co-occurrence count for relationship
            min_confidence: Minimum confidence threshold
            use_embeddings: Whether to use embedding similarity
        """
        self.min_cooccurrence = min_cooccurrence
        self.min_confidence = min_confidence
        self.use_embeddings = use_embeddings

        self._embedding_model = None
        self._cooccurrence_matrix: Dict[Tuple[int, int], int] = {}

    async def load_embedding_model(self) -> None:
        """Load the embedding model for semantic similarity."""
        if self.use_embeddings and self._embedding_model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._embedding_model = SentenceTransformer(
                    "all-MiniLM-L6-v2"
                )
                logger.info("Embedding model loaded for relationship extraction")
            except Exception as e:
                logger.warning("Failed to load embedding model", error=str(e))
                self.use_embeddings = False

    def extract_from_document(
        self,
        document_id: int,
        skills: List[EntityNode],
        industries: List[EntityNode],
        text: str,
    ) -> List[Relationship]:
        """
        Extract relationships from a single document.

        Args:
            document_id: Source document ID
            skills: Skills mentioned in the document
            industries: Industries mentioned in the document
            text: Document text

        Returns:
            List of extracted relationships
        """
        relationships = []

        # Extract skill-skill relationships from co-occurrence
        skill_pairs = self._find_cooccurring_skills(skills, text)
        for skill1, skill2, confidence in skill_pairs:
            relationships.append(Relationship(
                source_id=skill1.id,
                source_type="skill",
                target_id=skill2.id,
                target_type="skill",
                relation_type=RelationType.RELATED_TO,
                confidence=confidence,
                evidence=[f"Co-occurred in document {document_id}"],
                metadata={"document_id": document_id},
            ))

        # Extract skill-industry relationships
        for skill in skills:
            for industry in industries:
                relationships.append(Relationship(
                    source_id=skill.id,
                    source_type="skill",
                    target_id=industry.id,
                    target_type="industry",
                    relation_type=RelationType.DEMANDED_BY,
                    confidence=0.7,  # Base confidence for co-occurrence
                    evidence=[f"Both mentioned in document {document_id}"],
                    metadata={"document_id": document_id},
                ))

        # Extract pattern-based relationships
        pattern_rels = self._extract_pattern_relationships(skills, text)
        relationships.extend(pattern_rels)

        logger.debug(
            "Relationships extracted from document",
            document_id=document_id,
            count=len(relationships),
        )

        return relationships

    def _find_cooccurring_skills(
        self,
        skills: List[EntityNode],
        text: str,
        window_size: int = 200,
    ) -> List[Tuple[EntityNode, EntityNode, float]]:
        """
        Find skills that co-occur within a text window.

        Args:
            skills: Skills to check for co-occurrence
            text: Document text
            window_size: Character window for co-occurrence

        Returns:
            List of (skill1, skill2, confidence) tuples
        """
        # Find positions of each skill in text
        skill_positions: Dict[int, List[int]] = {}
        text_lower = text.lower()

        for skill in skills:
            positions = []
            start = 0
            skill_name_lower = skill.name.lower()

            while True:
                idx = text_lower.find(skill_name_lower, start)
                if idx == -1:
                    break
                positions.append(idx)
                start = idx + 1

            skill_positions[skill.id] = positions

        # Find co-occurring pairs
        cooccurring = []
        seen_pairs: Set[Tuple[int, int]] = set()

        for i, skill1 in enumerate(skills):
            for skill2 in skills[i + 1:]:
                pair_key = (min(skill1.id, skill2.id), max(skill1.id, skill2.id))
                if pair_key in seen_pairs:
                    continue

                # Check if they co-occur within window
                positions1 = skill_positions.get(skill1.id, [])
                positions2 = skill_positions.get(skill2.id, [])

                cooccurrence_count = 0
                for pos1 in positions1:
                    for pos2 in positions2:
                        if abs(pos1 - pos2) <= window_size:
                            cooccurrence_count += 1

                if cooccurrence_count > 0:
                    # Confidence based on co-occurrence frequency
                    confidence = min(0.95, 0.5 + cooccurrence_count * 0.1)
                    cooccurring.append((skill1, skill2, confidence))
                    seen_pairs.add(pair_key)

        return cooccurring

    def _extract_pattern_relationships(
        self,
        skills: List[EntityNode],
        text: str,
    ) -> List[Relationship]:
        """
        Extract relationships using regex patterns.

        Args:
            skills: Skills to match
            text: Document text

        Returns:
            List of pattern-based relationships
        """
        import re

        relationships = []
        skill_name_to_node = {s.name.lower(): s for s in skills}

        for relation_type, patterns in self.SKILL_RELATIONSHIP_PATTERNS.items():
            for pattern in patterns:
                for match in re.finditer(pattern, text, re.IGNORECASE):
                    groups = match.groupdict()
                    skill1_text = groups.get("skill1", "").strip().lower()
                    skill2_text = groups.get("skill2", "").strip().lower()

                    # Check if matched text corresponds to known skills
                    skill1 = skill_name_to_node.get(skill1_text)
                    skill2 = skill_name_to_node.get(skill2_text)

                    if skill1 and skill2:
                        rel_type = (
                            RelationType.REQUIRES if relation_type == "requires"
                            else RelationType.COMPLEMENTS
                        )
                        relationships.append(Relationship(
                            source_id=skill1.id,
                            source_type="skill",
                            target_id=skill2.id,
                            target_type="skill",
                            relation_type=rel_type,
                            confidence=0.85,  # Pattern matches are reliable
                            evidence=[match.group(0)],
                        ))

        return relationships

    async def compute_semantic_similarity(
        self,
        entity1: EntityNode,
        entity2: EntityNode,
    ) -> float:
        """
        Compute semantic similarity between two entities.

        Args:
            entity1: First entity
            entity2: Second entity

        Returns:
            Similarity score (0-1)
        """
        if not self.use_embeddings or self._embedding_model is None:
            return 0.0

        # Use cached embeddings if available
        if entity1.embeddings is None:
            entity1.embeddings = self._embedding_model.encode(
                entity1.name
            ).tolist()
        if entity2.embeddings is None:
            entity2.embeddings = self._embedding_model.encode(
                entity2.name
            ).tolist()

        # Compute cosine similarity
        import numpy as np

        vec1 = np.array(entity1.embeddings)
        vec2 = np.array(entity2.embeddings)

        similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

        return float(max(0.0, similarity))

    def aggregate_relationships(
        self,
        relationships: List[Relationship],
    ) -> List[Relationship]:
        """
        Aggregate multiple relationships between same entities.

        Args:
            relationships: Raw relationships

        Returns:
            Aggregated relationships with updated confidence
        """
        # Group by (source, target, relation_type)
        grouped: Dict[Tuple, List[Relationship]] = {}

        for rel in relationships:
            key = (
                rel.source_id,
                rel.source_type,
                rel.target_id,
                rel.target_type,
                rel.relation_type,
            )
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(rel)

        # Aggregate each group
        aggregated = []
        for key, rels in grouped.items():
            if len(rels) < self.min_cooccurrence:
                continue

            # Combine confidence scores
            combined_confidence = 1 - (
                1 - rels[0].confidence
            )
            for rel in rels[1:]:
                combined_confidence = 1 - (1 - combined_confidence) * (1 - rel.confidence)

            # Combine evidence
            all_evidence = []
            for rel in rels:
                all_evidence.extend(rel.evidence[:2])  # Limit evidence per relationship

            if combined_confidence >= self.min_confidence:
                aggregated.append(Relationship(
                    source_id=key[0],
                    source_type=key[1],
                    target_id=key[2],
                    target_type=key[3],
                    relation_type=key[4],
                    confidence=min(0.99, combined_confidence),
                    evidence=all_evidence[:10],  # Limit total evidence
                    metadata={"occurrence_count": len(rels)},
                ))

        logger.info(
            "Relationships aggregated",
            raw_count=len(relationships),
            aggregated_count=len(aggregated),
        )

        return aggregated

    def detect_emerging_relationships(
        self,
        historical_relationships: List[List[Relationship]],
        time_periods: List[datetime],
    ) -> List[Relationship]:
        """
        Detect emerging skill-industry relationships over time.

        Args:
            historical_relationships: Relationships for each time period
            time_periods: Timestamps for each period

        Returns:
            Relationships showing emerging trends
        """
        if len(historical_relationships) < 2:
            return []

        emerging = []

        # Build relationship count by period
        period_counts: Dict[Tuple, List[int]] = {}

        for period_idx, rels in enumerate(historical_relationships):
            for rel in rels:
                key = (
                    rel.source_id,
                    rel.source_type,
                    rel.target_id,
                    rel.target_type,
                )
                if key not in period_counts:
                    period_counts[key] = [0] * len(historical_relationships)
                period_counts[key][period_idx] += 1

        # Find relationships with increasing trend
        for key, counts in period_counts.items():
            # Simple trend: compare last period to first
            if len(counts) >= 2 and counts[-1] > counts[0] * 1.5:
                # Check for consistent growth
                growth_periods = sum(
                    1 for i in range(1, len(counts)) if counts[i] > counts[i - 1]
                )

                if growth_periods >= len(counts) // 2:
                    emerging.append(Relationship(
                        source_id=key[0],
                        source_type=key[1],
                        target_id=key[2],
                        target_type=key[3],
                        relation_type=RelationType.EMERGING_IN,
                        confidence=min(0.9, 0.5 + growth_periods * 0.1),
                        evidence=[f"Growth observed over {growth_periods} periods"],
                        metadata={
                            "counts_by_period": counts,
                            "growth_rate": counts[-1] / max(1, counts[0]),
                        },
                    ))

        logger.info("Emerging relationships detected", count=len(emerging))

        return emerging
