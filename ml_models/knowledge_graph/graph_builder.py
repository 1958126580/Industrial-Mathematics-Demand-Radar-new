"""
IMDRS V2.0 知识图谱构建器

本模块构建和管理技能、行业、公司及其关系的知识图谱。

功能特性：
- 从提取的实体构建图谱
- 关系聚合
- 图谱查询和遍历
- 图谱持久化
- 子图提取
"""

from typing import List, Dict, Optional, Set, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict

import structlog

from ml_models.knowledge_graph.relationship_extractor import (
    Relationship,
    RelationType,
    EntityNode,
)

logger = structlog.get_logger(__name__)


@dataclass
class GraphNode:
    """
    知识图谱中的节点。

    属性：
        id: 唯一节点标识符
        type: 节点类型（skill、industry、company）
        name: 节点名称
        properties: 额外的节点属性
        created_at: 创建时间戳
        updated_at: 最后更新时间戳
    """

    id: int
    type: str
    name: str
    properties: Dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def __hash__(self):
        return hash((self.id, self.type))

    def __eq__(self, other):
        if not isinstance(other, GraphNode):
            return False
        return self.id == other.id and self.type == other.type


@dataclass
class GraphEdge:
    """
    知识图谱中的边。

    属性：
        source_id: 源节点 ID
        source_type: 源节点类型
        target_id: 目标节点 ID
        target_type: 目标节点类型
        relation_type: 关系类型
        weight: 边权重（基于置信度）
        properties: 额外的边属性
        created_at: 创建时间戳
    """

    source_id: int
    source_type: str
    target_id: int
    target_type: str
    relation_type: RelationType
    weight: float = 1.0
    properties: Dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def __hash__(self):
        return hash((
            self.source_id,
            self.source_type,
            self.target_id,
            self.target_type,
            self.relation_type,
        ))


@dataclass
class GraphStats:
    """关于知识图谱的统计信息。"""

    total_nodes: int
    total_edges: int
    nodes_by_type: Dict[str, int]
    edges_by_type: Dict[str, int]
    avg_degree: float
    density: float


class KnowledgeGraphBuilder:
    """
    构建和管理知识图谱。

    图谱包含：
    - 技能节点：数学和技术技能
    - 行业节点：行业领域
    - 公司节点：组织
    - 边：实体之间的关系
    """

    def __init__(self):
        """初始化知识图谱构建器。"""
        # 节点存储：{(id, type): GraphNode}
        self._nodes: Dict[Tuple[int, str], GraphNode] = {}

        # 边存储：{(source_id, source_type, target_id, target_type, rel_type): GraphEdge}
        self._edges: Dict[Tuple, GraphEdge] = {}

        # 邻接表用于高效遍历
        self._outgoing: Dict[Tuple[int, str], List[GraphEdge]] = defaultdict(list)
        self._incoming: Dict[Tuple[int, str], List[GraphEdge]] = defaultdict(list)

        # 类型索引用于高效的基于类型的查找
        self._nodes_by_type: Dict[str, Set[int]] = defaultdict(set)

    def add_node(
        self,
        node_id: int,
        node_type: str,
        name: str,
        properties: Dict = None,
    ) -> GraphNode:
        """
        向图谱添加节点。

        参数：
            node_id: 唯一节点标识符
            node_type: 节点类型（skill、industry、company）
            name: 节点名称
            properties: 额外属性

        返回：
            创建或更新的 GraphNode
        """
        key = (node_id, node_type)

        if key in self._nodes:
            # 更新现有节点
            node = self._nodes[key]
            node.name = name
            if properties:
                node.properties.update(properties)
            node.updated_at = datetime.utcnow()
        else:
            # 创建新节点
            node = GraphNode(
                id=node_id,
                type=node_type,
                name=name,
                properties=properties or {},
            )
            self._nodes[key] = node
            self._nodes_by_type[node_type].add(node_id)

        return node

    def add_edge(
        self,
        source_id: int,
        source_type: str,
        target_id: int,
        target_type: str,
        relation_type: RelationType,
        weight: float = 1.0,
        properties: Dict = None,
    ) -> GraphEdge:
        """
        向图谱添加边。

        参数：
            source_id: 源节点 ID
            source_type: 源节点类型
            target_id: 目标节点 ID
            target_type: 目标节点类型
            relation_type: 关系类型
            weight: 边权重
            properties: 额外属性

        返回：
            创建或更新的 GraphEdge
        """
        edge_key = (source_id, source_type, target_id, target_type, relation_type)

        if edge_key in self._edges:
            # 更新现有边（累积权重）
            edge = self._edges[edge_key]
            edge.weight = min(2.0, edge.weight + weight * 0.1)  # 阻尼累积
            if properties:
                edge.properties.update(properties)
        else:
            # 创建新边
            edge = GraphEdge(
                source_id=source_id,
                source_type=source_type,
                target_id=target_id,
                target_type=target_type,
                relation_type=relation_type,
                weight=weight,
                properties=properties or {},
            )
            self._edges[edge_key] = edge

            # 更新邻接表
            source_key = (source_id, source_type)
            target_key = (target_id, target_type)
            self._outgoing[source_key].append(edge)
            self._incoming[target_key].append(edge)

        return edge

    def add_relationship(self, relationship: Relationship) -> GraphEdge:
        """
        将关系添加为边。

        参数：
            relationship: 提取的关系

        返回：
            创建的图边
        """
        return self.add_edge(
            source_id=relationship.source_id,
            source_type=relationship.source_type,
            target_id=relationship.target_id,
            target_type=relationship.target_type,
            relation_type=relationship.relation_type,
            weight=relationship.confidence,
            properties={
                "evidence": relationship.evidence,
                "metadata": relationship.metadata,
            },
        )

    def get_node(
        self,
        node_id: int,
        node_type: str,
    ) -> Optional[GraphNode]:
        """
        通过 ID 和类型获取节点。

        参数：
            node_id: 节点标识符
            node_type: 节点类型

        返回：
            GraphNode 或 None
        """
        return self._nodes.get((node_id, node_type))

    def get_nodes_by_type(self, node_type: str) -> List[GraphNode]:
        """
        获取特定类型的所有节点。

        参数：
            node_type: 要过滤的类型

        返回：
            节点列表
        """
        node_ids = self._nodes_by_type.get(node_type, set())
        return [self._nodes[(nid, node_type)] for nid in node_ids]

    def get_neighbors(
        self,
        node_id: int,
        node_type: str,
        direction: str = "both",
        relation_types: List[RelationType] = None,
    ) -> List[Tuple[GraphNode, GraphEdge]]:
        """
        获取邻居节点。

        参数：
            node_id: 节点标识符
            node_type: 节点类型
            direction: "outgoing"、"incoming" 或 "both"
            relation_types: 按关系类型过滤

        返回：
            (neighbor_node, edge) 元组列表
        """
        neighbors = []
        node_key = (node_id, node_type)

        if direction in ("outgoing", "both"):
            for edge in self._outgoing.get(node_key, []):
                if relation_types and edge.relation_type not in relation_types:
                    continue
                target_key = (edge.target_id, edge.target_type)
                if target_key in self._nodes:
                    neighbors.append((self._nodes[target_key], edge))

        if direction in ("incoming", "both"):
            for edge in self._incoming.get(node_key, []):
                if relation_types and edge.relation_type not in relation_types:
                    continue
                source_key = (edge.source_id, edge.source_type)
                if source_key in self._nodes:
                    neighbors.append((self._nodes[source_key], edge))

        return neighbors

    def get_related_skills(
        self,
        skill_id: int,
        max_depth: int = 2,
        min_weight: float = 0.5,
    ) -> List[Tuple[GraphNode, float]]:
        """
        获取与给定技能相关的技能。

        参数：
            skill_id: 源技能 ID
            max_depth: 最大遍历深度
            min_weight: 要跟随的最小边权重

        返回：
            (skill_node, relevance_score) 元组列表
        """
        related = {}
        visited = set()

        def traverse(current_id: int, depth: int, accumulated_weight: float):
            if depth > max_depth:
                return
            if current_id in visited:
                return

            visited.add(current_id)

            neighbors = self.get_neighbors(
                current_id,
                "skill",
                direction="both",
                relation_types=[
                    RelationType.RELATED_TO,
                    RelationType.REQUIRES,
                    RelationType.COMPLEMENTS,
                ],
            )

            for neighbor, edge in neighbors:
                if neighbor.type != "skill":
                    continue
                if edge.weight < min_weight:
                    continue

                # 计算相关性分数
                relevance = accumulated_weight * edge.weight

                if neighbor.id not in related or related[neighbor.id] < relevance:
                    related[neighbor.id] = relevance

                # 继续遍历
                traverse(neighbor.id, depth + 1, relevance)

        traverse(skill_id, 0, 1.0)

        # 按相关性排序
        results = []
        for nid, relevance in sorted(related.items(), key=lambda x: -x[1]):
            node = self.get_node(nid, "skill")
            if node and node.id != skill_id:
                results.append((node, relevance))

        return results

    def get_skills_for_industry(
        self,
        industry_id: int,
        min_weight: float = 0.3,
    ) -> List[Tuple[GraphNode, float]]:
        """
        获取行业需求的技能。

        参数：
            industry_id: 行业标识符
            min_weight: 最小关系权重

        返回：
            (skill_node, demand_score) 元组列表
        """
        skills = []

        neighbors = self.get_neighbors(
            industry_id,
            "industry",
            direction="incoming",
            relation_types=[
                RelationType.DEMANDED_BY,
                RelationType.EMERGING_IN,
            ],
        )

        for neighbor, edge in neighbors:
            if neighbor.type == "skill" and edge.weight >= min_weight:
                skills.append((neighbor, edge.weight))

        # 按权重排序
        skills.sort(key=lambda x: -x[1])

        return skills

    def get_industries_for_skill(
        self,
        skill_id: int,
        min_weight: float = 0.3,
    ) -> List[Tuple[GraphNode, float]]:
        """
        获取需求某技能的行业。

        参数：
            skill_id: 技能标识符
            min_weight: 最小关系权重

        返回：
            (industry_node, demand_score) 元组列表
        """
        industries = []

        neighbors = self.get_neighbors(
            skill_id,
            "skill",
            direction="outgoing",
            relation_types=[
                RelationType.DEMANDED_BY,
                RelationType.EMERGING_IN,
            ],
        )

        for neighbor, edge in neighbors:
            if neighbor.type == "industry" and edge.weight >= min_weight:
                industries.append((neighbor, edge.weight))

        # 按权重排序
        industries.sort(key=lambda x: -x[1])

        return industries

    def find_skill_path(
        self,
        source_skill_id: int,
        target_skill_id: int,
        max_depth: int = 5,
    ) -> Optional[List[GraphNode]]:
        """
        查找两个技能之间的路径（学习路径）。

        参数：
            source_skill_id: 起始技能 ID
            target_skill_id: 目标技能 ID
            max_depth: 最大路径长度

        返回：
            路径中的节点列表，如果不存在路径则返回 None
        """
        if source_skill_id == target_skill_id:
            return [self.get_node(source_skill_id, "skill")]

        # BFS 寻找最短路径
        from collections import deque

        visited = {source_skill_id}
        queue = deque([(source_skill_id, [source_skill_id])])

        while queue:
            current_id, path = queue.popleft()

            if len(path) > max_depth:
                continue

            neighbors = self.get_neighbors(
                current_id,
                "skill",
                direction="both",
                relation_types=[
                    RelationType.REQUIRES,
                    RelationType.PREREQUISITE,
                    RelationType.RELATED_TO,
                ],
            )

            for neighbor, edge in neighbors:
                if neighbor.type != "skill":
                    continue

                if neighbor.id == target_skill_id:
                    # 找到路径
                    full_path = path + [neighbor.id]
                    return [self.get_node(nid, "skill") for nid in full_path]

                if neighbor.id not in visited:
                    visited.add(neighbor.id)
                    queue.append((neighbor.id, path + [neighbor.id]))

        return None

    def extract_subgraph(
        self,
        node_ids: List[Tuple[int, str]],
        include_neighbors: bool = True,
    ) -> "KnowledgeGraphBuilder":
        """
        提取包含指定节点的子图。

        参数：
            node_ids: (node_id, node_type) 元组列表
            include_neighbors: 是否包含直接邻居

        返回：
            包含子图的新 KnowledgeGraphBuilder
        """
        subgraph = KnowledgeGraphBuilder()
        nodes_to_include = set(node_ids)

        if include_neighbors:
            for node_id, node_type in node_ids:
                neighbors = self.get_neighbors(node_id, node_type)
                for neighbor, _ in neighbors:
                    nodes_to_include.add((neighbor.id, neighbor.type))

        # 添加节点
        for node_id, node_type in nodes_to_include:
            node = self.get_node(node_id, node_type)
            if node:
                subgraph.add_node(
                    node.id,
                    node.type,
                    node.name,
                    node.properties,
                )

        # 添加包含节点之间的边
        for edge_key, edge in self._edges.items():
            source_key = (edge.source_id, edge.source_type)
            target_key = (edge.target_id, edge.target_type)

            if source_key in nodes_to_include and target_key in nodes_to_include:
                subgraph.add_edge(
                    edge.source_id,
                    edge.source_type,
                    edge.target_id,
                    edge.target_type,
                    edge.relation_type,
                    edge.weight,
                    edge.properties,
                )

        return subgraph

    def get_stats(self) -> GraphStats:
        """
        获取关于图谱的统计信息。

        返回：
            GraphStats 对象
        """
        total_nodes = len(self._nodes)
        total_edges = len(self._edges)

        # 按类型计数
        nodes_by_type = {}
        for node_type, node_ids in self._nodes_by_type.items():
            nodes_by_type[node_type] = len(node_ids)

        edges_by_type = defaultdict(int)
        for edge in self._edges.values():
            edges_by_type[edge.relation_type.value] += 1

        # 计算平均度
        avg_degree = 0.0
        if total_nodes > 0:
            total_degree = sum(
                len(edges) for edges in self._outgoing.values()
            )
            avg_degree = total_degree / total_nodes

        # 计算密度
        density = 0.0
        if total_nodes > 1:
            max_edges = total_nodes * (total_nodes - 1)
            density = total_edges / max_edges

        return GraphStats(
            total_nodes=total_nodes,
            total_edges=total_edges,
            nodes_by_type=nodes_by_type,
            edges_by_type=dict(edges_by_type),
            avg_degree=avg_degree,
            density=density,
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        将图谱转换为字典以进行序列化。

        返回：
            字典表示
        """
        return {
            "nodes": [
                {
                    "id": node.id,
                    "type": node.type,
                    "name": node.name,
                    "properties": node.properties,
                }
                for node in self._nodes.values()
            ],
            "edges": [
                {
                    "source_id": edge.source_id,
                    "source_type": edge.source_type,
                    "target_id": edge.target_id,
                    "target_type": edge.target_type,
                    "relation_type": edge.relation_type.value,
                    "weight": edge.weight,
                    "properties": edge.properties,
                }
                for edge in self._edges.values()
            ],
            "stats": {
                "total_nodes": len(self._nodes),
                "total_edges": len(self._edges),
            },
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        """
        从字典加载图谱。

        参数：
            data: 字典表示
        """
        # 清除现有数据
        self._nodes.clear()
        self._edges.clear()
        self._outgoing.clear()
        self._incoming.clear()
        self._nodes_by_type.clear()

        # 加载节点
        for node_data in data.get("nodes", []):
            self.add_node(
                node_data["id"],
                node_data["type"],
                node_data["name"],
                node_data.get("properties", {}),
            )

        # 加载边
        for edge_data in data.get("edges", []):
            self.add_edge(
                edge_data["source_id"],
                edge_data["source_type"],
                edge_data["target_id"],
                edge_data["target_type"],
                RelationType(edge_data["relation_type"]),
                edge_data.get("weight", 1.0),
                edge_data.get("properties", {}),
            )

        logger.info(
            "Graph loaded from dictionary",
            nodes=len(self._nodes),
            edges=len(self._edges),
        )

    def clear(self) -> None:
        """清除图谱中的所有节点和边。"""
        self._nodes.clear()
        self._edges.clear()
        self._outgoing.clear()
        self._incoming.clear()
        self._nodes_by_type.clear()
        logger.info("Knowledge graph cleared")
