"""
IMDRS V2.0 Knowledge Graph Builder

This module constructs and manages the knowledge graph of skills,
industries, companies, and their relationships.

Features:
- Graph construction from extracted entities
- Relationship aggregation
- Graph querying and traversal
- Graph persistence
- Subgraph extraction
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
    A node in the knowledge graph.

    Attributes:
        id: Unique node identifier
        type: Node type (skill, industry, company)
        name: Node name
        properties: Additional node properties
        created_at: Creation timestamp
        updated_at: Last update timestamp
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
    An edge in the knowledge graph.

    Attributes:
        source_id: Source node ID
        source_type: Source node type
        target_id: Target node ID
        target_type: Target node type
        relation_type: Type of relationship
        weight: Edge weight (based on confidence)
        properties: Additional edge properties
        created_at: Creation timestamp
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
    """Statistics about the knowledge graph."""

    total_nodes: int
    total_edges: int
    nodes_by_type: Dict[str, int]
    edges_by_type: Dict[str, int]
    avg_degree: float
    density: float


class KnowledgeGraphBuilder:
    """
    Builds and manages the knowledge graph.

    The graph contains:
    - Skill nodes: Mathematical and technical skills
    - Industry nodes: Industry sectors
    - Company nodes: Organizations
    - Edges: Relationships between entities
    """

    def __init__(self):
        """Initialize the knowledge graph builder."""
        # Node storage: {(id, type): GraphNode}
        self._nodes: Dict[Tuple[int, str], GraphNode] = {}

        # Edge storage: {(source_id, source_type, target_id, target_type, rel_type): GraphEdge}
        self._edges: Dict[Tuple, GraphEdge] = {}

        # Adjacency lists for efficient traversal
        self._outgoing: Dict[Tuple[int, str], List[GraphEdge]] = defaultdict(list)
        self._incoming: Dict[Tuple[int, str], List[GraphEdge]] = defaultdict(list)

        # Type indices for efficient type-based lookups
        self._nodes_by_type: Dict[str, Set[int]] = defaultdict(set)

    def add_node(
        self,
        node_id: int,
        node_type: str,
        name: str,
        properties: Dict = None,
    ) -> GraphNode:
        """
        Add a node to the graph.

        Args:
            node_id: Unique node identifier
            node_type: Type of node (skill, industry, company)
            name: Node name
            properties: Additional properties

        Returns:
            Created or updated GraphNode
        """
        key = (node_id, node_type)

        if key in self._nodes:
            # Update existing node
            node = self._nodes[key]
            node.name = name
            if properties:
                node.properties.update(properties)
            node.updated_at = datetime.utcnow()
        else:
            # Create new node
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
        Add an edge to the graph.

        Args:
            source_id: Source node ID
            source_type: Source node type
            target_id: Target node ID
            target_type: Target node type
            relation_type: Type of relationship
            weight: Edge weight
            properties: Additional properties

        Returns:
            Created or updated GraphEdge
        """
        edge_key = (source_id, source_type, target_id, target_type, relation_type)

        if edge_key in self._edges:
            # Update existing edge (accumulate weight)
            edge = self._edges[edge_key]
            edge.weight = min(2.0, edge.weight + weight * 0.1)  # Damped accumulation
            if properties:
                edge.properties.update(properties)
        else:
            # Create new edge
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

            # Update adjacency lists
            source_key = (source_id, source_type)
            target_key = (target_id, target_type)
            self._outgoing[source_key].append(edge)
            self._incoming[target_key].append(edge)

        return edge

    def add_relationship(self, relationship: Relationship) -> GraphEdge:
        """
        Add a relationship as an edge.

        Args:
            relationship: Extracted relationship

        Returns:
            Created graph edge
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
        Get a node by ID and type.

        Args:
            node_id: Node identifier
            node_type: Node type

        Returns:
            GraphNode or None
        """
        return self._nodes.get((node_id, node_type))

    def get_nodes_by_type(self, node_type: str) -> List[GraphNode]:
        """
        Get all nodes of a specific type.

        Args:
            node_type: Type to filter by

        Returns:
            List of nodes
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
        Get neighboring nodes.

        Args:
            node_id: Node identifier
            node_type: Node type
            direction: "outgoing", "incoming", or "both"
            relation_types: Filter by relationship types

        Returns:
            List of (neighbor_node, edge) tuples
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
        Get skills related to a given skill.

        Args:
            skill_id: Source skill ID
            max_depth: Maximum traversal depth
            min_weight: Minimum edge weight to follow

        Returns:
            List of (skill_node, relevance_score) tuples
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

                # Calculate relevance score
                relevance = accumulated_weight * edge.weight

                if neighbor.id not in related or related[neighbor.id] < relevance:
                    related[neighbor.id] = relevance

                # Continue traversal
                traverse(neighbor.id, depth + 1, relevance)

        traverse(skill_id, 0, 1.0)

        # Sort by relevance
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
        Get skills demanded by an industry.

        Args:
            industry_id: Industry identifier
            min_weight: Minimum relationship weight

        Returns:
            List of (skill_node, demand_score) tuples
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

        # Sort by weight
        skills.sort(key=lambda x: -x[1])

        return skills

    def get_industries_for_skill(
        self,
        skill_id: int,
        min_weight: float = 0.3,
    ) -> List[Tuple[GraphNode, float]]:
        """
        Get industries that demand a skill.

        Args:
            skill_id: Skill identifier
            min_weight: Minimum relationship weight

        Returns:
            List of (industry_node, demand_score) tuples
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

        # Sort by weight
        industries.sort(key=lambda x: -x[1])

        return industries

    def find_skill_path(
        self,
        source_skill_id: int,
        target_skill_id: int,
        max_depth: int = 5,
    ) -> Optional[List[GraphNode]]:
        """
        Find a path between two skills (learning path).

        Args:
            source_skill_id: Starting skill ID
            target_skill_id: Target skill ID
            max_depth: Maximum path length

        Returns:
            List of nodes in path, or None if no path exists
        """
        if source_skill_id == target_skill_id:
            return [self.get_node(source_skill_id, "skill")]

        # BFS for shortest path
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
                    # Found path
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
        Extract a subgraph containing specified nodes.

        Args:
            node_ids: List of (node_id, node_type) tuples
            include_neighbors: Whether to include direct neighbors

        Returns:
            New KnowledgeGraphBuilder with subgraph
        """
        subgraph = KnowledgeGraphBuilder()
        nodes_to_include = set(node_ids)

        if include_neighbors:
            for node_id, node_type in node_ids:
                neighbors = self.get_neighbors(node_id, node_type)
                for neighbor, _ in neighbors:
                    nodes_to_include.add((neighbor.id, neighbor.type))

        # Add nodes
        for node_id, node_type in nodes_to_include:
            node = self.get_node(node_id, node_type)
            if node:
                subgraph.add_node(
                    node.id,
                    node.type,
                    node.name,
                    node.properties,
                )

        # Add edges between included nodes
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
        Get statistics about the graph.

        Returns:
            GraphStats object
        """
        total_nodes = len(self._nodes)
        total_edges = len(self._edges)

        # Count by type
        nodes_by_type = {}
        for node_type, node_ids in self._nodes_by_type.items():
            nodes_by_type[node_type] = len(node_ids)

        edges_by_type = defaultdict(int)
        for edge in self._edges.values():
            edges_by_type[edge.relation_type.value] += 1

        # Calculate average degree
        avg_degree = 0.0
        if total_nodes > 0:
            total_degree = sum(
                len(edges) for edges in self._outgoing.values()
            )
            avg_degree = total_degree / total_nodes

        # Calculate density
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
        Convert graph to dictionary for serialization.

        Returns:
            Dictionary representation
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
        Load graph from dictionary.

        Args:
            data: Dictionary representation
        """
        # Clear existing data
        self._nodes.clear()
        self._edges.clear()
        self._outgoing.clear()
        self._incoming.clear()
        self._nodes_by_type.clear()

        # Load nodes
        for node_data in data.get("nodes", []):
            self.add_node(
                node_data["id"],
                node_data["type"],
                node_data["name"],
                node_data.get("properties", {}),
            )

        # Load edges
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
        """Clear all nodes and edges from the graph."""
        self._nodes.clear()
        self._edges.clear()
        self._outgoing.clear()
        self._incoming.clear()
        self._nodes_by_type.clear()
        logger.info("Knowledge graph cleared")
