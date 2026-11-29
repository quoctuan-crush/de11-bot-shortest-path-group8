"""Cài đặt thuật toán Dijkstra chuẩn môn Cấu trúc rời rạc (Min-Heap & Mảng tuyến tính)."""

from __future__ import annotations

import heapq
import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from .models import DEFAULT_VEHICLE, RoadEdge, TransportGraph, VehicleProfile

WeightFn = Callable[[RoadEdge, VehicleProfile], float]
EPS = 1e-12


@dataclass
class RelaxEvent:
    """Thông tin một phép nới lỏng cạnh (Relaxation): d[u] + w(u, v) < d[v]."""

    neighbor: str
    edge_weight: float
    old_dist: float
    new_dist: float
    updated: bool


@dataclass
class StepTrace:
    """Trạng thái tại một bước chốt đỉnh u trong Dijkstra (phục vụ bảng chạy tay)."""

    step: int
    extracted_node: str
    extracted_dist: float
    settled_count: int
    relax_events: List[RelaxEvent]
    dist_snapshot: Dict[str, float]
    parent_snapshot: Dict[str, Optional[str]]


@dataclass
class RouteResult:
    """Kết quả lộ trình tối ưu, chi phí bóc tách, danh sách trạm BOT và vết chạy."""

    algorithm: str
    criterion_name: str
    start: str
    end: str
    path: List[str]
    edges: List[RoadEdge]
    objective_value: float
    total_cost_vnd: float
    fuel_cost_vnd: float
    bot_fee_vnd: float
    total_distance_km: float
    total_time_min: float
    bot_stations: List[Tuple[str, float, str]]
    relax_attempts: int
    relax_successes: int
    elapsed_ms: float
    traces: List[StepTrace] = field(default_factory=list)

    @property
    def num_edges(self) -> int:
        return len(self.edges)

    @property
    def num_bots(self) -> int:
        return len(self.bot_stations)

    def path_str(self, sep: str = " → ") -> str:
        return sep.join(self.path)


def _validate_inputs(
    graph: TransportGraph, start: str, end: str, weight_fn: WeightFn, vehicle: VehicleProfile
) -> None:
    """Kiểm tra điều kiện tiên quyết của Dijkstra: mọi trọng số cạnh phải >= 0."""
    if start not in graph.nodes or end not in graph.nodes:
        raise KeyError(f"Đỉnh '{start}' hoặc '{end}' không thuộc đồ thị")
    for e in graph.edges:
        w = weight_fn(e, vehicle)
        if w < 0 or math.isnan(w) or math.isinf(w):
            raise ValueError(f"Dijkstra yêu cầu trọng số không âm; phát hiện w({e.u}, {e.v}) = {w}")


def _reconstruct_route(
    graph: TransportGraph,
    parent: Dict[str, Optional[str]],
    start: str,
    end: str,
    objective_value: float,
    algorithm: str,
    criterion_name: str,
    vehicle: VehicleProfile,
    stats: Tuple[int, int, float],
    traces: List[StepTrace],
) -> RouteResult:
    """Truy vết ngược mảng parent[] từ đích t về nguồn s và cộng dồn nhiên liệu, phí BOT."""
    if math.isinf(objective_value) or (start != end and parent.get(end) is None):
        raise ValueError(f"Không tồn tại đường đi từ {start} đến {end}")

    path: List[str] = []
    cur: Optional[str] = end
    while cur is not None:
        path.append(cur)
        if cur == start:
            break
        cur = parent.get(cur)
    path.reverse()

    edges: List[RoadEdge] = []
    fuel_cost = bot_fee = total_km = total_min = 0.0
    bot_stations: List[Tuple[str, float, str]] = []

    for u, v in zip(path, path[1:]):
        edge = graph.get_edge(u, v)
        if edge is None:
            raise RuntimeError(f"Lỗi truy vết cạnh ({u}, {v})")
        edges.append(edge)
        f_c, b_f = edge.fuel_cost_vnd(vehicle), edge.effective_bot_fee_vnd(vehicle)
        fuel_cost += f_c
        bot_fee += b_f
        total_km += edge.length_km
        total_min += edge.time_min()
        if edge.has_bot and b_f > 0:
            bot_stations.append((edge.bot_name, b_f, f"{u}–{v} ({edge.road_name})"))

    attempts, successes, elapsed_ms = stats
    return RouteResult(
        algorithm, criterion_name, start, end, path, edges, objective_value,
        fuel_cost + bot_fee, fuel_cost, bot_fee, total_km, total_min,
        bot_stations, attempts, successes, elapsed_ms, traces,
    )


def dijkstra_heap(
    graph: TransportGraph,
    start: str,
    end: str,
    weight_fn: WeightFn,
    vehicle: VehicleProfile = DEFAULT_VEHICLE,
    criterion_name: str = "Tuỳ chỉnh",
    record_trace: bool = False,
    stop_at_end: bool = False,
) -> RouteResult:
    """Giải thuật Dijkstra dùng Binary Min-Heap — Độ phức tạp: O((|V| + |E|) log |V|)."""
    _validate_inputs(graph, start, end, weight_fn, vehicle)
    t0 = time.perf_counter()

    # Bước 1: Khởi tạo nhãn khoảng cách d[v] = +inf, d[start] = 0
    dist: Dict[str, float] = {nid: math.inf for nid in graph.nodes}
    parent: Dict[str, Optional[str]] = {nid: None for nid in graph.nodes}
    visited: set[str] = set()
    dist[start] = 0.0
    pq: List[Tuple[float, str]] = [(0.0, start)]

    attempts = successes = step = 0
    traces: List[StepTrace] = []

    # Bước 2: Rút đỉnh u chưa chốt có nhãn d[u] nhỏ nhất khỏi Min-Heap
    while pq:
        d_u, u = heapq.heappop(pq)
        if u in visited or d_u > dist[u] + EPS:
            continue  # Bỏ qua bản ghi cũ trong Heap (lazy deletion)
        visited.add(u)
        step += 1
        events: List[RelaxEvent] = []

        if not (stop_at_end and u == end):
            # Bước 3: Nới lỏng (Relax) các cạnh kề (u, v) với v chưa chốt
            for v, edge in graph.adj_list[u]:
                if v in visited:
                    continue
                attempts += 1
                w = weight_fn(edge, vehicle)
                cand, old_d = d_u + w, dist[v]
                updated = cand < old_d - EPS
                if updated:
                    dist[v], parent[v] = cand, u
                    successes += 1
                    heapq.heappush(pq, (cand, v))
                if record_trace:
                    events.append(RelaxEvent(v, w, old_d, cand, updated))

        if record_trace:
            traces.append(StepTrace(step, u, d_u, len(visited), events, dict(dist), dict(parent)))
        if stop_at_end and u == end:
            break

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _reconstruct_route(
        graph, parent, start, end, dist[end], "Dijkstra Min-Heap O((V+E)logV)",
        criterion_name, vehicle, (attempts, successes, elapsed_ms), traces,
    )


def dijkstra_array(
    graph: TransportGraph,
    start: str,
    end: str,
    weight_fn: WeightFn,
    vehicle: VehicleProfile = DEFAULT_VEHICLE,
    criterion_name: str = "Tuỳ chỉnh",
    stop_at_end: bool = False,
) -> RouteResult:
    """Giải thuật Dijkstra cổ điển tìm min tuyến tính trên mảng — Độ phức tạp: O(|V|^2)."""
    _validate_inputs(graph, start, end, weight_fn, vehicle)
    t0 = time.perf_counter()

    nodes = graph.node_ids()
    dist: Dict[str, float] = {nid: math.inf for nid in nodes}
    parent: Dict[str, Optional[str]] = {nid: None for nid in nodes}
    visited: set[str] = set()
    dist[start] = 0.0
    attempts = successes = 0

    for _ in range(len(nodes)):
        # Duyệt tuyến tính toàn tập đỉnh để tìm đỉnh u chưa chốt có d[u] nhỏ nhất
        u = min((nid for nid in nodes if nid not in visited), key=lambda nid: dist[nid], default=None)
        if u is None or math.isinf(dist[u]):
            break
        visited.add(u)
        if stop_at_end and u == end:
            break

        for v, edge in graph.adj_list[u]:
            if v in visited:
                continue
            attempts += 1
            cand = dist[u] + weight_fn(edge, vehicle)
            if cand < dist[v] - EPS:
                dist[v], parent[v] = cand, u
                successes += 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return _reconstruct_route(
        graph, parent, start, end, dist[end], "Dijkstra Mảng tuyến tính O(V²)",
        criterion_name, vehicle, (attempts, successes, elapsed_ms), [],
    )


# --- CÁC HÀM TRỌNG SỐ & GIAO DIỆN GỌI THEO YÊU CẦU ĐỀ TÀI 11 ---

def weight_total_cost(edge: RoadEdge, vehicle: VehicleProfile) -> float:
    return edge.total_cost_vnd(vehicle)


def weight_time_min(edge: RoadEdge, vehicle: VehicleProfile) -> float:
    return edge.time_min()


def weight_distance_km(edge: RoadEdge, vehicle: VehicleProfile) -> float:
    return edge.length_km


def find_cheapest_route(
    graph: TransportGraph, start: str, end: str, vehicle: VehicleProfile = DEFAULT_VEHICLE, record_trace: bool = False
) -> RouteResult:
    """Bước 2 đề bài: Tìm lộ trình tổng chi phí thấp nhất (Nhiên liệu + BOT)."""
    return dijkstra_heap(graph, start, end, weight_total_cost, vehicle, "Rẻ nhất (Nhiên liệu + BOT)", record_trace)


def find_fastest_route(
    graph: TransportGraph, start: str, end: str, vehicle: VehicleProfile = DEFAULT_VEHICLE, record_trace: bool = False
) -> RouteResult:
    """Bước 3 đề bài: Tìm lộ trình nhanh nhất trên đồ thị thời gian song song."""
    return dijkstra_heap(graph, start, end, weight_time_min, vehicle, "Nhanh nhất (Thời gian)", record_trace)


def find_shortest_distance_route(
    graph: TransportGraph, start: str, end: str, vehicle: VehicleProfile = DEFAULT_VEHICLE, record_trace: bool = False
) -> RouteResult:
    """Đối chứng mở rộng: Tìm lộ trình ngắn nhất theo khoảng cách km (bỏ qua phí BOT)."""
    return dijkstra_heap(graph, start, end, weight_distance_km, vehicle, "Ngắn nhất (Khoảng cách km)", record_trace)


def get_reference_scales(
    graph: TransportGraph, start: str, end: str, vehicle: VehicleProfile = DEFAULT_VEHICLE
) -> Tuple[float, float]:
    """Lấy cặp giá trị tham chiếu dương (C_ref, T_ref) để chuẩn hoá không lệch số cạnh."""
    c_ref = max(find_cheapest_route(graph, start, end, vehicle).total_cost_vnd, 1.0)
    t_ref = max(find_fastest_route(graph, start, end, vehicle).total_time_min, 1.0)
    return c_ref, t_ref


def find_multicriteria_route(
    graph: TransportGraph,
    start: str,
    end: str,
    alpha: float,
    vehicle: VehicleProfile = DEFAULT_VEHICLE,
    c_ref: Optional[float] = None,
    t_ref: Optional[float] = None,
    record_trace: bool = False,
) -> RouteResult:
    """Bước 4 đề bài: Trọng số tổng hợp w_alpha(u,v) = alpha*(C/C_ref) + (1-alpha)*(T/T_ref)."""
    if not (0.0 <= alpha <= 1.0):
        raise ValueError(f"Hệ số alpha phải thuộc [0, 1], nhận: {alpha}")
    if c_ref is None or t_ref is None:
        c_auto, t_auto = get_reference_scales(graph, start, end, vehicle)
        c_scale = c_ref if c_ref is not None else c_auto
        t_scale = t_ref if t_ref is not None else t_auto
    else:
        c_scale, t_scale = c_ref, t_ref

    def weight_alpha(e: RoadEdge, v: VehicleProfile) -> float:
        return alpha * (e.total_cost_vnd(v) / c_scale) + (1.0 - alpha) * (e.time_min() / t_scale)

    return dijkstra_heap(
        graph, start, end, weight_alpha, vehicle, f"Đa tiêu chí (α={alpha:.2f})", record_trace
    )
