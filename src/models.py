"""Mô hình hoá toán học mạng lưới đường bộ có trạm thu phí BOT."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class VehicleProfile:
    """Cấu hình phương tiện vận tải để quy đổi chi phí nhiên liệu và phí BOT."""

    id: str
    name: str
    fuel_l_per_100km: float
    fuel_price_vnd: float
    toll_multiplier: float = 1.0  # Hệ số phí BOT theo tải trọng (xe chuẩn = 1.0)
    description: str = ""

    def __post_init__(self) -> None:
        if self.fuel_l_per_100km <= 0 or self.fuel_price_vnd <= 0 or self.toll_multiplier < 0:
            raise ValueError("Thông số định mức nhiên liệu, đơn giá và hệ số BOT không hợp lệ")

    @property
    def base_cost_per_km_vnd(self) -> float:
        """Đơn giá nhiên liệu trên 1 km đường bằng: (q / 100) * p_fuel (VNĐ/km)."""
        return (self.fuel_l_per_100km / 100.0) * self.fuel_price_vnd


DEFAULT_VEHICLE = VehicleProfile(
    "truck_15t", "Xe tải hạng trung 15 tấn (Diesel 0.05S)", 24.0, 20000.0, 1.0, "Chuẩn: 4.800 đ/km"
)

VEHICLE_PRESETS: Dict[str, VehicleProfile] = {
    "truck_1_5t": VehicleProfile("truck_1_5t", "Xe tải nhẹ 1.5 tấn", 10.5, 20000.0, 0.55),
    "truck_8t": VehicleProfile("truck_8t", "Xe tải 8 tấn", 17.5, 20000.0, 0.80),
    "truck_15t": DEFAULT_VEHICLE,
    "container_40ft": VehicleProfile("container_40ft", "Xe đầu kéo Container 40ft", 34.0, 20000.0, 1.45),
}


@dataclass(frozen=True)
class Node:
    """Một đỉnh (thành phố / cảng / nút giao / trạm BOT) trong đồ thị G = (V, E)."""

    id: str
    name: str
    node_type: str
    x: float
    y: float
    province: str = ""


@dataclass(frozen=True)
class RoadEdge:
    """Một cạnh vô hướng (u, v) biểu diễn đoạn đường bộ kèm công thức quy đổi chi phí."""

    u: str
    v: str
    road_name: str
    road_type: str  # 'Cao tốc', 'Quốc lộ', 'Tỉnh lộ'
    length_km: float
    speed_kmh: float
    terrain_factor: float = 1.0
    bot_name: str = ""
    bot_fee_vnd: float = 0.0
    override_fuel_cost_vnd: Optional[float] = None

    def __post_init__(self) -> None:
        if self.length_km <= 0 or self.speed_kmh <= 0 or self.terrain_factor < 1.0 or self.bot_fee_vnd < 0:
            raise ValueError(f"Thông số vật lý/chi phí của cạnh ({self.u}, {self.v}) không hợp lệ")

    @property
    def has_bot(self) -> bool:
        return bool(self.bot_name.strip()) and self.bot_fee_vnd > 0

    def time_min(self) -> float:
        """Thời gian di chuyển: t(u, v) = (d_uv / v_uv) * 60 (phút)."""
        return (self.length_km / self.speed_kmh) * 60.0

    def fuel_cost_vnd(self, vehicle: VehicleProfile = DEFAULT_VEHICLE) -> float:
        """Chi phí nhiên liệu: c_fuel(u, v) = d_uv * (q/100) * p_fuel * gamma_uv (VNĐ)."""
        if self.override_fuel_cost_vnd is not None:
            return self.override_fuel_cost_vnd
        return self.length_km * vehicle.base_cost_per_km_vnd * self.terrain_factor

    def effective_bot_fee_vnd(self, vehicle: VehicleProfile = DEFAULT_VEHICLE) -> float:
        """Phí cầu đường BOT thực trả theo nhóm tải trọng xe (VNĐ)."""
        if self.override_fuel_cost_vnd is not None:
            return self.bot_fee_vnd
        return round(self.bot_fee_vnd * vehicle.toll_multiplier)

    def total_cost_vnd(self, vehicle: VehicleProfile = DEFAULT_VEHICLE) -> float:
        """Trọng số phức hợp: w_cost(u, v) = c_fuel(u, v) + b_BOT(u, v) (VNĐ)."""
        return self.fuel_cost_vnd(vehicle) + self.effective_bot_fee_vnd(vehicle)


@dataclass
class TransportGraph:
    """Đồ thị vô hướng có trọng số G = (V, E, W) lưu bằng danh sách kề hai chiều."""

    name: str
    nodes: Dict[str, Node] = field(default_factory=dict)
    edges: List[RoadEdge] = field(default_factory=list)
    adj_list: Dict[str, List[Tuple[str, RoadEdge]]] = field(default_factory=dict)
    _edge_map: Dict[Tuple[str, str], RoadEdge] = field(default_factory=dict, init=False, repr=False)

    def add_node(self, node: Node) -> None:
        if node.id in self.nodes:
            raise ValueError(f"Trùng mã đỉnh: {node.id}")
        self.nodes[node.id] = node
        self.adj_list[node.id] = []

    def add_edge(self, edge: RoadEdge) -> None:
        if edge.u not in self.nodes or edge.v not in self.nodes:
            raise ValueError(f"Đỉnh của cạnh ({edge.u}, {edge.v}) chưa tồn tại")
        if edge.u == edge.v or (edge.u, edge.v) in self._edge_map:
            raise ValueError(f"Cạnh ({edge.u}, {edge.v}) bị khuyên hoặc trùng lặp")

        self.edges.append(edge)
        self.adj_list[edge.u].append((edge.v, edge))
        self.adj_list[edge.v].append((edge.u, edge))
        self._edge_map[(edge.u, edge.v)] = edge
        self._edge_map[(edge.v, edge.u)] = edge

    @property
    def num_nodes(self) -> int:
        return len(self.nodes)

    @property
    def num_edges(self) -> int:
        return len(self.edges)

    @property
    def bot_edges(self) -> List[RoadEdge]:
        return [e for e in self.edges if e.has_bot]

    def node_ids(self) -> List[str]:
        return list(self.nodes.keys())

    def get_edge(self, u: str, v: str) -> Optional[RoadEdge]:
        return self._edge_map.get((u, v))

    def is_connected(self) -> bool:
        """Kiểm tra đồ thị liên thông bằng duyệt chiều rộng BFS O(|V| + |E|)."""
        if not self.nodes:
            return True
        start = next(iter(self.nodes))
        visited = {start}
        queue = deque([start])
        while queue:
            cur = queue.popleft()
            for nbr, _ in self.adj_list[cur]:
                if nbr not in visited:
                    visited.add(nbr)
                    queue.append(nbr)
        return len(visited) == len(self.nodes)

    def to_adjacency_matrix(
        self, metric: str = "cost", vehicle: VehicleProfile = DEFAULT_VEHICLE
    ) -> Tuple[List[str], List[List[Optional[float]]]]:
        """Xuất ma trận kề trọng số N×N (None biểu diễn vô cực)."""
        ids = self.node_ids()
        idx = {nid: i for i, nid in enumerate(ids)}
        n = len(ids)
        mat: List[List[Optional[float]]] = [[0.0 if i == j else None for j in range(n)] for i in range(n)]
        for e in self.edges:
            w = e.total_cost_vnd(vehicle) if metric == "cost" else (e.time_min() if metric == "time" else e.length_km)
            i, j = idx[e.u], idx[e.v]
            mat[i][j] = mat[j][i] = w
        return ids, mat
