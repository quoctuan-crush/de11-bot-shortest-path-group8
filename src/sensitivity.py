"""Phân tích độ nhạy theo hệ số alpha, phản ví dụ chuẩn hoá Min-Max, Pareto và Benchmark."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .dijkstra import (
    RouteResult,
    dijkstra_array,
    dijkstra_heap,
    find_multicriteria_route,
    get_reference_scales,
    weight_total_cost,
)
from .models import DEFAULT_VEHICLE, Node, RoadEdge, TransportGraph, VehicleProfile


@dataclass
class AlphaBreakpoint:
    """Ngưỡng tới hạn alpha* nơi lộ trình tối ưu chuyển đổi đột ngột."""

    alpha_star: float
    from_route_id: str
    to_route_id: str
    from_path: List[str]
    to_path: List[str]
    from_cost_vnd: float
    from_time_min: float
    to_cost_vnd: float
    to_time_min: float
    objective_at_alpha_star: float


@dataclass
class SupportedRouteInfo:
    """Một lộ trình Pareto tối ưu trên đoạn [alpha_min, alpha_max]."""

    route_id: str
    route: RouteResult
    alpha_min: float
    alpha_max: float
    norm_cost: float
    norm_time: float

    def objective_at(self, alpha: float) -> float:
        return alpha * self.norm_cost + (1.0 - alpha) * self.norm_time


@dataclass
class SensitivityReport:
    """Kết quả phân tích độ nhạy đa tiêu chí theo hệ số alpha thuộc [0, 1]."""

    start: str
    end: str
    c_ref: float
    t_ref: float
    milestone_results: List[Tuple[float, RouteResult]]
    supported_routes: List[SupportedRouteInfo]
    breakpoints: List[AlphaBreakpoint]
    fine_alphas: List[float]
    fine_costs: List[float]
    fine_times: List[float]
    fine_route_ids: List[str]


def _solve_intersection_alpha(r1: RouteResult, r2: RouteResult, c_ref: float, t_ref: float) -> Optional[float]:
    """Giải phương trình W(alpha; r1) = W(alpha; r2) tìm giao điểm alpha* thuộc [0, 1]."""
    dc = (r1.total_cost_vnd - r2.total_cost_vnd) / c_ref
    dt = (r1.total_time_min - r2.total_time_min) / t_ref
    if abs(dc - dt) < 1e-12:
        return None
    alpha = -dt / (dc - dt)
    return min(max(alpha, 0.0), 1.0) if -1e-9 <= alpha <= 1.0 + 1e-9 else None


def _exact_supported_routes_dicho(
    graph: TransportGraph, start: str, end: str, vehicle: VehicleProfile, c_ref: float, t_ref: float
) -> List[RouteResult]:
    """Chia đôi tham số (Dichotomic Search) tìm chính xác tập lộ trình trên đường bao dưới."""
    r0 = find_multicriteria_route(graph, start, end, 0.0, vehicle, c_ref, t_ref)
    r1 = find_multicriteria_route(graph, start, end, 1.0, vehicle, c_ref, t_ref)
    found: Dict[Tuple[str, ...], RouteResult] = {tuple(r0.path): r0, tuple(r1.path): r1}

    def recurse(ra: RouteResult, rb: RouteResult) -> None:
        if ra.path == rb.path:
            return
        a_star = _solve_intersection_alpha(ra, rb, c_ref, t_ref)
        if a_star is None or not (1e-6 < a_star < 1.0 - 1e-6):
            return
        rmid = find_multicriteria_route(graph, start, end, a_star, vehicle, c_ref, t_ref)
        obj_line = a_star * (ra.total_cost_vnd / c_ref) + (1.0 - a_star) * (ra.total_time_min / t_ref)
        if rmid.objective_value < obj_line - 1e-8 and tuple(rmid.path) not in found:
            found[tuple(rmid.path)] = rmid
            recurse(ra, rmid)
            recurse(rmid, rb)

    recurse(r0, r1)
    return sorted(found.values(), key=lambda r: (-r.total_cost_vnd, r.total_time_min))


def analyze_alpha_sensitivity(
    graph: TransportGraph,
    start: str,
    end: str,
    vehicle: VehicleProfile = DEFAULT_VEHICLE,
    milestones: Optional[List[float]] = None,
    fine_steps: int = 201,
) -> SensitivityReport:
    """Bước 5 đề bài: Quét các mốc alpha và xác định chính xác ngưỡng gãy alpha*."""
    milestones = milestones or [0.0, 0.15, 0.30, 0.50, 0.70, 0.85, 1.0]
    c_ref, t_ref = get_reference_scales(graph, start, end, vehicle)

    clean: List[RouteResult] = []
    for r in _exact_supported_routes_dicho(graph, start, end, vehicle, c_ref, t_ref):
        if clean and abs(r.total_cost_vnd - clean[-1].total_cost_vnd) < 1e-6 and abs(r.total_time_min - clean[-1].total_time_min) < 1e-6:
            continue
        clean.append(r)

    supported: List[SupportedRouteInfo] = []
    breakpoints: List[AlphaBreakpoint] = []
    prev_a = 0.0

    for i, r in enumerate(clean):
        rid = f"P{i + 1}"
        a_max = 1.0
        if i < len(clean) - 1:
            nxt = clean[i + 1]
            a_max = _solve_intersection_alpha(r, nxt, c_ref, t_ref) or 1.0
            obj_star = a_max * (r.total_cost_vnd / c_ref) + (1.0 - a_max) * (r.total_time_min / t_ref)
            breakpoints.append(
                AlphaBreakpoint(a_max, rid, f"P{i + 2}", r.path, nxt.path, r.total_cost_vnd, r.total_time_min, nxt.total_cost_vnd, nxt.total_time_min, obj_star)
            )
        supported.append(SupportedRouteInfo(rid, r, prev_a, a_max, r.total_cost_vnd / c_ref, r.total_time_min / t_ref))
        prev_a = a_max

    milestone_results = [(a, find_multicriteria_route(graph, start, end, a, vehicle, c_ref, t_ref)) for a in milestones]
    fine_alphas = [i / (fine_steps - 1) for i in range(fine_steps)]
    best_per_a = [min(supported, key=lambda sr: sr.objective_at(a)) for a in fine_alphas]

    return SensitivityReport(
        start, end, c_ref, t_ref, milestone_results, supported, breakpoints, fine_alphas,
        [b.route.total_cost_vnd for b in best_per_a],
        [b.route.total_time_min for b in best_per_a],
        [b.route_id for b in best_per_a],
    )


@dataclass
class NormalizationComparison:
    """Đối chiếu chuẩn hoá chia tham chiếu vs chuẩn hoá Min-Max từng cạnh (Câu hỏi 2)."""

    start: str
    end: str
    alpha: float
    c_ref: float
    t_ref: float
    c_min_edge: float
    c_max_edge: float
    t_min_edge: float
    t_max_edge: float
    ref_route: RouteResult
    minmax_route: RouteResult
    differs: bool
    ref_route_true_obj: float
    minmax_route_true_obj: float
    ref_route_minmax_score: float
    minmax_route_minmax_score: float


def demonstrate_minmax_edge_bias(
    graph: TransportGraph, start: str, end: str, vehicle: VehicleProfile = DEFAULT_VEHICLE, alpha: float = 0.5
) -> NormalizationComparison:
    """Chứng minh định lượng chuẩn hoá Min-Max từng cạnh gây thiên lệch chọn lộ trình nhiều cạnh."""
    c_ref, t_ref = get_reference_scales(graph, start, end, vehicle)
    costs = [e.total_cost_vnd(vehicle) for e in graph.edges]
    times = [e.time_min() for e in graph.edges]
    c_min, c_max = min(costs), max(costs)
    t_min, t_max = min(times), max(times)

    ref_route = find_multicriteria_route(graph, start, end, alpha, vehicle, c_ref, t_ref)
    def minmax_w(e: RoadEdge, v: VehicleProfile) -> float:
        c_norm = (e.total_cost_vnd(v) - c_min) / max(c_max - c_min, 1e-9)
        t_norm = (e.time_min() - t_min) / max(t_max - t_min, 1e-9)
        return alpha * c_norm + (1.0 - alpha) * t_norm

    mm_route = dijkstra_heap(
        graph, start, end, minmax_w, vehicle, f"Min-Max từng cạnh (α={alpha:.2f})"
    )

    true_obj = lambda r: alpha * (r.total_cost_vnd / c_ref) + (1.0 - alpha) * (r.total_time_min / t_ref)
    mm_score = lambda r: sum(minmax_w(e, vehicle) for e in r.edges)

    return NormalizationComparison(
        start, end, alpha, c_ref, t_ref, c_min, c_max, t_min, t_max,
        ref_route, mm_route, ref_route.path != mm_route.path,
        true_obj(ref_route), true_obj(mm_route), mm_score(ref_route), mm_score(mm_route),
    )


def enumerate_all_simple_paths(
    graph: TransportGraph,
    start: str,
    end: str,
    vehicle: VehicleProfile = DEFAULT_VEHICLE,
    max_hops: Optional[int] = None,
    max_paths: int = 100_000,
) -> List[Dict[str, object]]:
    """Liệt kê đường đi đơn bằng DFS quay lui để kiểm chứng tập nghiệm Pareto."""
    hop_limit = max_hops if max_hops is not None else max(graph.num_nodes - 1, 0)
    results: List[Dict[str, object]] = []
    visited, path = {start}, [start]

    def dfs(u: str, cost: float, minutes: float, km: float, bot: float) -> None:
        if len(results) >= max_paths:
            return
        if u == end:
            results.append({"path": list(path), "cost_vnd": cost, "time_min": minutes, "km": km, "bot_vnd": bot, "hops": len(path) - 1})
            return
        if len(path) - 1 >= hop_limit:
            return
        for v, e in graph.adj_list[u]:
            if v not in visited:
                visited.add(v)
                path.append(v)
                dfs(v, cost + e.total_cost_vnd(vehicle), minutes + e.time_min(), km + e.length_km, bot + e.effective_bot_fee_vnd(vehicle))
                path.pop()
                visited.remove(v)

    dfs(start, 0.0, 0.0, 0.0, 0.0)
    return results


@dataclass
class BenchmarkRow:
    num_nodes: int
    num_edges: int
    heap_ms: float
    array_ms: float
    speedup: float


def _build_random_sparse_road_graph(n: int, avg_degree: int = 4, seed: int = 42) -> TransportGraph:
    """Sinh đồ thị giao thông thưa liên thông ngẫu nhiên có bậc trung bình = avg_degree."""
    rng = random.Random(seed + n)
    g = TransportGraph(name=f"Synthetic_{n}")
    for i in range(n):
        g.add_node(Node(f"N{i}", f"Nút {i}", "junction", float(i), 0.0))

    added = set()

    def add_pair(i: int, j: int) -> None:
        a, b = (i, j) if i < j else (j, i)
        added.add((a, b))
        u, v = f"N{a}", f"N{b}"
        has_bot = rng.random() < 0.25
        g.add_edge(RoadEdge(
            u, v, f"R_{u}_{v}", "Cao tốc" if has_bot else "Quốc lộ",
            round(rng.uniform(8.0, 45.0), 1), 100.0 if has_bot else 55.0,
            bot_name=f"BOT_{u}_{v}" if has_bot else "",
            bot_fee_vnd=float(rng.choice([45000, 65000, 95000])) if has_bot else 0.0,
        ))

    for i in range(1, n):  # Cây khung nối liền đảm bảo liên thông
        add_pair(i, rng.randrange(0, i))

    target = (n * avg_degree) // 2
    while g.num_edges < target:
        i, j = rng.randrange(0, n), rng.randrange(0, n)
        if i != j and (min(i, j), max(i, j)) not in added:
            add_pair(i, j)
    return g


def benchmark_heap_vs_array(sizes: Optional[List[int]] = None, repeats: int = 5) -> List[BenchmarkRow]:
    """Đo tốc độ thực thi giữa Dijkstra Min-Heap O((V+E)logV) và Mảng tuyến tính O(V^2)."""
    rows: List[BenchmarkRow] = []
    for n in sizes or [24, 100, 250, 500, 800, 1200]:
        g = _build_random_sparse_road_graph(n)
        s, t = "N0", f"N{n - 1}"
        dijkstra_heap(g, s, t, weight_total_cost)  # Warm-up
        dijkstra_array(g, s, t, weight_total_cost)
        h_avg = sum(dijkstra_heap(g, s, t, weight_total_cost).elapsed_ms for _ in range(repeats)) / repeats
        a_avg = sum(dijkstra_array(g, s, t, weight_total_cost).elapsed_ms for _ in range(repeats)) / repeats
        rows.append(BenchmarkRow(g.num_nodes, g.num_edges, h_avg, a_avg, a_avg / max(h_avg, 1e-6)))
    return rows
