"""8 Unit Test tự động kiểm chứng toàn diện Đề tài 11 (chạy ngay trên Python chuẩn)."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    import networkx as nx
except ImportError:
    nx = None

from src.datasets import build_baoloc_example_graph, build_infographic_example_graph, build_main_southeast_graph
from src.dijkstra import (
    WeightFn, dijkstra_array, dijkstra_heap, find_cheapest_route,
    find_fastest_route, find_multicriteria_route, find_shortest_distance_route,
    weight_time_min, weight_total_cost,
)
from src.models import DEFAULT_VEHICLE, Node, RoadEdge, TransportGraph
from src.sensitivity import analyze_alpha_sensitivity, demonstrate_minmax_edge_bias


def _bellman_ford_ref(graph: TransportGraph, start: str, end: str, w_fn: WeightFn) -> float:
    """Giải thuật quy hoạch động Bellman-Ford độc lập để đối chiếu kết quả Dijkstra."""
    dist = {nid: math.inf for nid in graph.nodes}
    dist[start] = 0.0
    for _ in range(graph.num_nodes - 1):
        for e in graph.edges:
            w = w_fn(e, DEFAULT_VEHICLE)
            dist[e.v] = min(dist[e.v], dist[e.u] + w)
            dist[e.u] = min(dist[e.u], dist[e.v] + w)
    return dist[end]


class TestDe11BOTShortestPath(unittest.TestCase):
    def test_example_1_infographic(self) -> None:
        """Ví dụ 1 (Infographic trang 33): A -> C -> F = 140.000 đ."""
        res = find_cheapest_route(build_infographic_example_graph(), "A", "F", record_trace=True)
        self.assertEqual(res.path, ["A", "C", "F"])
        self.assertAlmostEqual(res.total_cost_vnd, 140000.0, places=4)
        self.assertEqual(len(res.traces), 5)

    def test_example_2_baoloc(self) -> None:
        """Ví dụ 2 (Bảng trích đoạn trang 34): HCM -> BH_QL1A -> BL = 280.000 đ."""
        res = find_cheapest_route(build_baoloc_example_graph(), "HCM", "BL")
        self.assertEqual(res.path, ["HCM", "BH_QL1A", "BL"])
        self.assertAlmostEqual(res.total_cost_vnd, 280000.0, places=4)

    def test_main_graph_constraints(self) -> None:
        """Mạng chính thoả 24 đỉnh, 36 cạnh, 10 BOT, liên thông và mọi trọng số dương."""
        g = build_main_southeast_graph()
        self.assertEqual((g.num_nodes, g.num_edges, len(g.bot_edges)), (24, 36, 10))
        self.assertTrue(g.is_connected())
        self.assertTrue(all(e.total_cost_vnd() > 0 and e.time_min() > 0 for e in g.edges))

    def test_heap_matches_array_and_networkx_reference(self) -> None:
        """Đối chiếu Dijkstra Min-Heap == Dijkstra Mảng == Bellman-Ford (& NetworkX)."""
        g = build_main_southeast_graph()
        nx_g = (
            nx.Graph((e.u, e.v, {"cost": e.total_cost_vnd(), "time": e.time_min()}) for e in g.edges)
            if nx else None
        )
        pairs = [("CL", "DL"), ("CL", "PT"), ("CL", "VT"), ("CL", "DX"), ("TD", "PT"), ("PM", "DL")]

        for s, t in pairs:
            rh = dijkstra_heap(g, s, t, weight_total_cost)
            ra = dijkstra_array(g, s, t, weight_total_cost)
            self.assertAlmostEqual(rh.total_cost_vnd, ra.total_cost_vnd, places=6)
            self.assertAlmostEqual(rh.total_cost_vnd, _bellman_ford_ref(g, s, t, weight_total_cost), places=6)
            self.assertEqual(rh.path, ra.path)

            th = dijkstra_heap(g, s, t, weight_time_min)
            ta = dijkstra_array(g, s, t, weight_time_min)
            self.assertAlmostEqual(th.total_time_min, ta.total_time_min, places=6)
            self.assertAlmostEqual(th.total_time_min, _bellman_ford_ref(g, s, t, weight_time_min), places=6)
            if nx_g is not None:
                self.assertAlmostEqual(rh.total_cost_vnd, nx.shortest_path_length(nx_g, s, t, weight="cost"), places=6)

    def test_multicriteria_and_sensitivity_breakpoints(self) -> None:
        """Tuyến chính có >= 3 nghiệm Pareto được hỗ trợ và >= 2 ngưỡng gãy alpha*."""
        g = build_main_southeast_graph()
        for s, t in [("CL", "DL"), ("CL", "PT")]:
            rep = analyze_alpha_sensitivity(g, s, t, milestones=[0.0, 0.3, 0.5, 0.7, 1.0])
            self.assertGreaterEqual(len(rep.supported_routes), 3)
            self.assertTrue(all(0.0 < bp.alpha_star < 1.0 for bp in rep.breakpoints))
        self.assertEqual(len({tuple(fn(g, "CL", "PT").path) for fn in (find_cheapest_route, find_fastest_route, find_shortest_distance_route)}), 3)

    def test_minmax_edge_bias_demonstration(self) -> None:
        """Phản chứng chuẩn hoá Min-Max từng cạnh chọn sai đường nhiều cạnh (11 > 8)."""
        comp = demonstrate_minmax_edge_bias(build_main_southeast_graph(), "CL", "DL", alpha=0.5)
        self.assertTrue(comp.differs and comp.minmax_route.num_edges > comp.ref_route.num_edges)
        self.assertGreater(comp.minmax_route_true_obj, comp.ref_route_true_obj)

    def test_negative_weight_rejected(self) -> None:
        """Dijkstra từ chối cạnh có trọng số âm."""
        g = TransportGraph("Neg")
        g.add_node(Node("X", "X", "hub", 0, 0))
        g.add_node(Node("Y", "Y", "hub", 1, 0))
        g.add_edge(RoadEdge("X", "Y", "R", "Quốc lộ", 10.0, 50.0))
        with self.assertRaises(ValueError):
            dijkstra_heap(g, "X", "Y", lambda e, v: -5.0)

    def test_alpha_endpoints_match_single_criteria(self) -> None:
        """Biên alpha=0 khớp Nhanh nhất và alpha=1 khớp Rẻ nhất."""
        g = build_main_southeast_graph()
        self.assertAlmostEqual(find_multicriteria_route(g, "CL", "DL", 0.0).total_time_min, find_fastest_route(g, "CL", "DL").total_time_min, places=6)
        self.assertAlmostEqual(find_multicriteria_route(g, "CL", "DL", 1.0).total_cost_vnd, find_cheapest_route(g, "CL", "DL").total_cost_vnd, places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
