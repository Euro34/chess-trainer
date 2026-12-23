"""A course's lines merged into one graph keyed by position, so transpositions meet."""

from dataclasses import dataclass, field

from app.chess_core.positions import PlayedMove


@dataclass
class GraphEdge:
	"""A course move from one position to the next, and the lines that play it."""

	uci: str
	san: str
	to_key: str
	line_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class LinePosition:
	"""Where a line passes through a position: before its move number `next_ply`."""

	line_id: str
	next_ply: int


@dataclass
class GraphNode:
	"""A position, the course moves played from it, and the lines that reach it."""

	key: str
	edges: dict[str, GraphEdge] = field(default_factory=dict)
	occurrences: list[LinePosition] = field(default_factory=list)


class CourseGraph:
	"""All positions of a course. Built once at startup; read-only afterwards."""

	def __init__(self) -> None:
		self.nodes: dict[str, GraphNode] = {}

	def add_line(self, line_id: str, played: list[PlayedMove]) -> None:
		"""Add every position and move of a replayed line."""
		for move in played:
			node = self._node(move.key_before)
			node.occurrences.append(LinePosition(line_id, move.ply))
			edge = node.edges.get(move.move.uci())
			if edge is None:
				edge = GraphEdge(move.move.uci(), move.canonical_san, move.key_after)
				node.edges[edge.uci] = edge
			if line_id not in edge.line_ids:
				edge.line_ids.append(line_id)
		if played:
			last = played[-1]
			self._node(last.key_after).occurrences.append(LinePosition(line_id, last.ply + 1))

	def node(self, key: str) -> GraphNode | None:
		"""The node for a position, if any line reaches it."""
		return self.nodes.get(key)

	def course_moves(self, key: str) -> set[str]:
		"""UCI moves that some line of the course plays from this position."""
		node = self.nodes.get(key)
		return set(node.edges) if node else set()

	def _node(self, key: str) -> GraphNode:
		node = self.nodes.get(key)
		if node is None:
			node = GraphNode(key)
			self.nodes[key] = node
		return node
