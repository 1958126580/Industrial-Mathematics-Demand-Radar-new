"""
IMDRS V2.0 关系提取器

本模块为知识图谱提取实体之间的关系。
识别以下实体之间的连接：
- 技能与行业
- 技能与技能（前置条件、相关）
- 行业与趋势
- 公司与技能

功能特性：
- 共现分析
- 依赖关系提取
- 语义相似度
- 时间关系跟踪
"""

from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

import structlog

logger = structlog.get_logger(__name__)


class RelationType(Enum):
    """可提取的关系类型。"""

    REQUIRES = "requires"  # 技能 A 需要技能 B
    RELATED_TO = "related_to"  # 技能相关
    PREREQUISITE = "prerequisite"  # 技能 A 是 B 的前置条件
    DEMANDED_BY = "demanded_by"  # 技能被行业需求
    EMERGING_IN = "emerging_in"  # 技能在行业中新兴
    DECLINING_IN = "declining_in"  # 技能在行业中衰退
    COMPLEMENTS = "complements"  # 技能互补
    SUBSTITUTES = "substitutes"  # 技能可相互替代
    EMPLOYED_AT = "employed_at"  # 技能在公司中使用


@dataclass
class Relationship:
    """
    表示提取的实体间关系。

    属性：
        source_id: 源实体 ID
        source_type: 源类型（skill、industry、company）
        target_id: 目标实体 ID
        target_type: 目标类型
        relation_type: 关系类型
        confidence: 提取置信度 (0-1)
        evidence: 关系的支持证据
        timestamp: 关系提取时间
        metadata: 额外的关系元数据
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
        """将关系转换为字典表示。"""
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
    表示知识图谱中的实体节点。

    属性：
        id: 实体标识符
        type: 实体类型（skill、industry、company）
        name: 实体名称
        attributes: 额外属性
        embeddings: 用于相似度计算的向量 embedding
    """

    id: int
    type: str
    name: str
    attributes: Dict = field(default_factory=dict)
    embeddings: Optional[List[float]] = None


class RelationshipExtractor:
    """
    为知识图谱构建提取实体间关系。

    使用多种方法：
    1. 文档中的共现分析
    2. 基于模式的提取
    3. 实体间的语义相似度
    4. 时间共现趋势
    """

    # 表明技能关系的模式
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
        初始化关系提取器。

        参数：
            min_cooccurrence: 关系的最小共现次数
            min_confidence: 最小置信度阈值
            use_embeddings: 是否使用 embedding 相似度
        """
        self.min_cooccurrence = min_cooccurrence
        self.min_confidence = min_confidence
        self.use_embeddings = use_embeddings

        self._embedding_model = None
        self._cooccurrence_matrix: Dict[Tuple[int, int], int] = {}

    async def load_embedding_model(self) -> None:
        """加载用于语义相似度的 embedding 模型。"""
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
        从单个文档中提取关系。

        参数：
            document_id: 源文档 ID
            skills: 文档中提到的技能
            industries: 文档中提到的行业
            text: 文档文本

        返回：
            提取的关系列表
        """
        relationships = []

        # 从共现中提取技能-技能关系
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

        # 提取技能-行业关系
        for skill in skills:
            for industry in industries:
                relationships.append(Relationship(
                    source_id=skill.id,
                    source_type="skill",
                    target_id=industry.id,
                    target_type="industry",
                    relation_type=RelationType.DEMANDED_BY,
                    confidence=0.7,  # 共现的基础置信度
                    evidence=[f"Both mentioned in document {document_id}"],
                    metadata={"document_id": document_id},
                ))

        # 提取基于模式的关系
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
        查找在文本窗口内共现的技能。

        参数：
            skills: 要检查共现的技能
            text: 文档文本
            window_size: 共现的字符窗口大小

        返回：
            (skill1, skill2, confidence) 元组列表
        """
        # 查找每个技能在文本中的位置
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

        # 查找共现对
        cooccurring = []
        seen_pairs: Set[Tuple[int, int]] = set()

        for i, skill1 in enumerate(skills):
            for skill2 in skills[i + 1:]:
                pair_key = (min(skill1.id, skill2.id), max(skill1.id, skill2.id))
                if pair_key in seen_pairs:
                    continue

                # 检查它们是否在窗口内共现
                positions1 = skill_positions.get(skill1.id, [])
                positions2 = skill_positions.get(skill2.id, [])

                cooccurrence_count = 0
                for pos1 in positions1:
                    for pos2 in positions2:
                        if abs(pos1 - pos2) <= window_size:
                            cooccurrence_count += 1

                if cooccurrence_count > 0:
                    # 基于共现频率的置信度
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
        使用正则表达式模式提取关系。

        参数：
            skills: 要匹配的技能
            text: 文档文本

        返回：
            基于模式的关系列表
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

                    # 检查匹配的文本是否对应已知技能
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
                            confidence=0.85,  # 模式匹配是可靠的
                            evidence=[match.group(0)],
                        ))

        return relationships

    async def compute_semantic_similarity(
        self,
        entity1: EntityNode,
        entity2: EntityNode,
    ) -> float:
        """
        计算两个实体之间的语义相似度。

        参数：
            entity1: 第一个实体
            entity2: 第二个实体

        返回：
            相似度分数 (0-1)
        """
        if not self.use_embeddings or self._embedding_model is None:
            return 0.0

        # 使用缓存的 embedding（如果可用）
        if entity1.embeddings is None:
            entity1.embeddings = self._embedding_model.encode(
                entity1.name
            ).tolist()
        if entity2.embeddings is None:
            entity2.embeddings = self._embedding_model.encode(
                entity2.name
            ).tolist()

        # 计算余弦相似度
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
        聚合相同实体间的多个关系。

        参数：
            relationships: 原始关系

        返回：
            带有更新置信度的聚合关系
        """
        # 按 (source, target, relation_type) 分组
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

        # 聚合每组
        aggregated = []
        for key, rels in grouped.items():
            if len(rels) < self.min_cooccurrence:
                continue

            # 合并置信度分数
            combined_confidence = 1 - (
                1 - rels[0].confidence
            )
            for rel in rels[1:]:
                combined_confidence = 1 - (1 - combined_confidence) * (1 - rel.confidence)

            # 合并证据
            all_evidence = []
            for rel in rels:
                all_evidence.extend(rel.evidence[:2])  # 限制每个关系的证据数量

            if combined_confidence >= self.min_confidence:
                aggregated.append(Relationship(
                    source_id=key[0],
                    source_type=key[1],
                    target_id=key[2],
                    target_type=key[3],
                    relation_type=key[4],
                    confidence=min(0.99, combined_confidence),
                    evidence=all_evidence[:10],  # 限制总证据数量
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
        检测随时间变化的新兴技能-行业关系。

        参数：
            historical_relationships: 每个时间段的关系
            time_periods: 每个时期的时间戳

        返回：
            显示新兴趋势的关系
        """
        if len(historical_relationships) < 2:
            return []

        emerging = []

        # 按时期构建关系计数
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

        # 查找具有增长趋势的关系
        for key, counts in period_counts.items():
            # 简单趋势：比较最后一个时期与第一个时期
            if len(counts) >= 2 and counts[-1] > counts[0] * 1.5:
                # 检查持续增长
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
