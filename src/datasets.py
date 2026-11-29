"""Khởi tạo 3 bộ dữ liệu chuẩn cho Đề tài 11 và xuất dữ liệu JSON, CSV."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import DEFAULT_VEHICLE, Node, RoadEdge, TransportGraph, VehicleProfile


def build_infographic_example_graph() -> TransportGraph:
    """Ví dụ 1 (Infographic trang 33): A -> C -> F, tổng chi phí = 140.000 VNĐ."""
    g = TransportGraph(name="Ví dụ 1 — Infographic (TP.HCM → Vũng Tàu)")
    for n in (
        Node("A", "TP.HCM", "hub", 10.0, 50.0, "TP.HCM"),
        Node("B", "Biên Hòa", "city", 42.0, 82.0, "Đồng Nai"),
        Node("C", "Long Thành", "junction", 42.0, 18.0, "Đồng Nai"),
        Node("D", "Dầu Giây", "junction", 68.0, 62.0, "Đồng Nai"),
        Node("F", "Vũng Tàu", "city", 90.0, 18.0, "BR-VT"),
    ):
        g.add_node(n)

    for e in (
        RoadEdge("A", "B", "QL1A (A–B)", "Quốc lộ", 12.0, 45.0, 1.0, "BOT Xa lộ HN", 20000.0, 60000.0),
        RoadEdge("A", "C", "Cao tốc / QL51A (A–C)", "Quốc lộ", 10.0, 55.0, 1.0, "", 0.0, 50000.0),
        RoadEdge("B", "C", "Đường kết nối (B–C)", "Tỉnh lộ", 6.0, 45.0, 1.0, "", 0.0, 30000.0),
        RoadEdge("B", "D", "QL1A (B–D)", "Quốc lộ", 14.0, 50.0, 1.0, "", 0.0, 70000.0),
        RoadEdge("C", "D", "Cao tốc LT–DG (C–D)", "Cao tốc", 8.0, 80.0, 1.0, "BOT Dầu Giây", 20000.0, 40000.0),
        RoadEdge("C", "F", "QL51 (C–F)", "Quốc lộ", 18.0, 55.0, 1.0, "", 0.0, 90000.0),
        RoadEdge("D", "F", "QL56 – VT (D–F)", "Quốc lộ", 16.0, 50.0, 1.0, "BOT QL56", 30000.0, 80000.0),
    ):
        g.add_edge(e)
    return g


def build_baoloc_example_graph() -> TransportGraph:
    """Ví dụ 2 (Bảng trích đoạn trang 34): QL1A (280.000 đ) rẻ hơn Cao tốc (350.000 đ)."""
    g = TransportGraph(name="Ví dụ 2 — Bảng trích đoạn (TP.HCM → Bảo Lộc)")
    for n in (
        Node("HCM", "TP.HCM", "hub", 10.0, 50.0, "TP.HCM"),
        Node("BOT_LT", "Trạm thu phí Long Thành", "bot", 40.0, 22.0, "Đồng Nai"),
        Node("BOT_DG", "Trạm thu phí Dầu Giây", "bot", 70.0, 22.0, "Đồng Nai"),
        Node("BH_QL1A", "Biên Hòa (QL1A)", "city", 45.0, 78.0, "Đồng Nai"),
        Node("BL", "Bảo Lộc", "city", 92.0, 50.0, "Lâm Đồng"),
    ):
        g.add_node(n)

    for e in (
        RoadEdge("HCM", "BOT_LT", "Cao tốc LT–DG (đoạn 1)", "Cao tốc", 10.0, 90.0, 1.0, "", 0.0, 50000.0),
        RoadEdge("BOT_LT", "BOT_DG", "Cao tốc LT–DG (đoạn 2)", "Cao tốc", 24.0, 100.0, 1.0, "BOT Long Thành – Dầu Giây", 60000.0, 60000.0),
        RoadEdge("BOT_DG", "BL", "Cao tốc / QL20 (đoạn 3)", "Cao tốc", 36.0, 80.0, 1.0, "BOT Dầu Giây – Bảo Lộc", 50000.0, 130000.0),
        RoadEdge("HCM", "BH_QL1A", "QL1A (TP.HCM – Biên Hòa)", "Quốc lộ", 12.0, 45.0, 1.0, "", 0.0, 60000.0),
        RoadEdge("BH_QL1A", "BL", "QL1A – QL20 (Biên Hòa – Bảo Lộc)", "Quốc lộ", 44.0, 50.0, 1.0, "", 0.0, 220000.0),
    ):
        g.add_edge(e)
    return g


def build_main_southeast_graph() -> TransportGraph:
    """Mạng lưới thực nghiệm chính: 24 đỉnh, 36 cạnh, 10 trạm BOT (35.000đ – 145.000đ)."""
    g = TransportGraph(name="Mạng lưới vận tải Đông Nam Bộ – Nam Trung Bộ – Tây Nguyên (24 đỉnh, 36 cạnh, 10 BOT)")
    for n in (
        Node("CL", "Cảng Cát Lái", "port", 8.0, 22.0, "TP.HCM"),
        Node("AP", "Nút giao An Phú", "junction", 13.0, 38.0, "TP.HCM"),
        Node("TD", "Ngã tư Thủ Đức", "junction", 15.0, 54.0, "TP.HCM"),
        Node("DA", "TP. Dĩ An", "city", 11.0, 69.0, "Bình Dương"),
        Node("TDM", "Thủ Dầu Một", "city", 8.0, 84.0, "Bình Dương"),
        Node("CT", "Chơn Thành", "junction", 24.0, 94.0, "Bình Phước"),
        Node("DX", "TP. Đồng Xoài", "city", 43.0, 94.0, "Bình Phước"),
        Node("BH", "TP. Biên Hòa", "hub", 29.0, 58.0, "Đồng Nai"),
        Node("TB", "Trảng Bom", "city", 43.0, 58.0, "Đồng Nai"),
        Node("NT", "Nhơn Trạch", "hub", 21.0, 14.0, "Đồng Nai"),
        Node("LT", "Long Thành", "junction", 33.0, 31.0, "Đồng Nai"),
        Node("PM", "Cảng Phú Mỹ", "port", 34.0, 13.0, "BR-VT"),
        Node("BR", "TP. Bà Rịa", "city", 48.0, 11.0, "BR-VT"),
        Node("VT", "TP. Vũng Tàu", "city", 61.0, 6.0, "BR-VT"),
        Node("DG", "Nút giao Dầu Giây", "junction", 57.0, 51.0, "Đồng Nai"),
        Node("LK", "TP. Long Khánh", "city", 66.0, 39.0, "Đồng Nai"),
        Node("XL", "Xuân Lộc", "city", 77.0, 36.0, "Đồng Nai"),
        Node("HT", "Hàm Tân", "junction", 75.0, 18.0, "Bình Thuận"),
        Node("PT", "TP. Phan Thiết", "city", 93.0, 26.0, "Bình Thuận"),
        Node("DQ", "Định Quán", "city", 59.0, 71.0, "Đồng Nai"),
        Node("TP", "Tân Phú", "city", 70.0, 79.0, "Đồng Nai"),
        Node("BL", "TP. Bảo Lộc", "city", 81.0, 82.0, "Lâm Đồng"),
        Node("DIL", "Di Linh", "city", 89.0, 67.0, "Lâm Đồng"),
        Node("DL", "TP. Đà Lạt", "city", 95.0, 93.0, "Lâm Đồng"),
    ):
        g.add_node(n)

    for e in (
        RoadEdge("CL", "AP", "Đường Đồng Văn Cống – Mai Chí Thọ", "Quốc lộ", 10.0, 42.0),
        RoadEdge("CL", "NT", "Phà Cát Lái – ĐT769", "Tỉnh lộ", 16.0, 34.0),
        RoadEdge("AP", "TD", "Xa lộ Hà Nội (An Phú – Thủ Đức)", "Quốc lộ", 11.0, 45.0),
        RoadEdge("TD", "DA", "QL1K (Thủ Đức – Dĩ An)", "Quốc lộ", 9.0, 48.0),
        RoadEdge("TD", "BH", "QL1A (Thủ Đức – Biên Hòa)", "Quốc lộ", 18.0, 46.0, 1.0, "BOT Cầu Đồng Nai", 45000.0),
        RoadEdge("DA", "BH", "Đường Mỹ Phước – Tân Vạn (Dĩ An – Biên Hòa)", "Tỉnh lộ", 14.0, 52.0),
        RoadEdge("DA", "TDM", "QL13 (Dĩ An – Thủ Dầu Một)", "Quốc lộ", 17.0, 48.0, 1.0, "BOT QL13 (Lái Thiêu)", 35000.0),
        RoadEdge("TDM", "CT", "QL13 (Thủ Dầu Một – Chơn Thành)", "Quốc lộ", 48.0, 65.0, 1.0, "BOT Bàu Bàng", 40000.0),
        RoadEdge("CT", "DX", "QL14 (Chơn Thành – Đồng Xoài)", "Quốc lộ", 32.0, 68.0),
        RoadEdge("BH", "DX", "ĐT768 – ĐT741 (Biên Hòa – Đồng Xoài)", "Tỉnh lộ", 64.0, 56.0, 1.02),
        RoadEdge("AP", "LT", "Cao tốc TP.HCM – Long Thành", "Cao tốc", 27.0, 100.0, 1.0, "BOT Long Phước", 125000.0),
        RoadEdge("LT", "DG", "Cao tốc Long Thành – Dầu Giây", "Cao tốc", 28.0, 105.0, 1.0, "BOT Dầu Giây (CT01)", 135000.0),
        RoadEdge("NT", "LT", "ĐT769 – HL19 (Nhơn Trạch – Long Thành)", "Tỉnh lộ", 18.0, 48.0),
        RoadEdge("BH", "LT", "QL51 (Biên Hòa – Long Thành)", "Quốc lộ", 22.0, 54.0),
        RoadEdge("BH", "TB", "QL1A (Biên Hòa – Trảng Bom)", "Quốc lộ", 19.0, 52.0),
        RoadEdge("TB", "DG", "QL1A (Trảng Bom – Dầu Giây)", "Quốc lộ", 21.0, 56.0, 1.0, "BOT Trảng Bom (QL1A)", 45000.0),
        RoadEdge("LT", "TB", "ĐT769 (Long Thành – Trảng Bom)", "Tỉnh lộ", 24.0, 46.0),
        RoadEdge("NT", "PM", "Đường Liên Cảng Cái Mép – Phước An", "Tỉnh lộ", 22.0, 55.0),
        RoadEdge("LT", "PM", "Cao tốc Biên Hòa – Vũng Tàu (đoạn LT–PM)", "Cao tốc", 23.0, 95.0, 1.0, "BOT Phú Mỹ (CT)", 80000.0),
        RoadEdge("PM", "BR", "QL51 (Phú Mỹ – Bà Rịa)", "Quốc lộ", 21.0, 56.0),
        RoadEdge("BR", "VT", "QL51B (Bà Rịa – Vũng Tàu)", "Quốc lộ", 20.0, 58.0),
        RoadEdge("LT", "BR", "ĐT765 – Ngãi Giao (Long Thành – Bà Rịa)", "Tỉnh lộ", 42.0, 50.0, 1.02),
        RoadEdge("BR", "HT", "QL55 ven biển (Bà Rịa – Hàm Tân)", "Quốc lộ", 64.0, 54.0, 1.03),
        RoadEdge("DG", "LK", "QL1A (Dầu Giây – Long Khánh)", "Quốc lộ", 18.0, 55.0),
        RoadEdge("DG", "PT", "Cao tốc Dầu Giây – Phan Thiết (CT01)", "Cao tốc", 98.0, 108.0, 1.0, "BOT Cao tốc DG–PT", 145000.0),
        RoadEdge("LK", "XL", "QL1A (Long Khánh – Xuân Lộc)", "Quốc lộ", 26.0, 54.0),
        RoadEdge("XL", "HT", "ĐT766 – QL55 (Xuân Lộc – Hàm Tân)", "Tỉnh lộ", 34.0, 48.0, 1.04),
        RoadEdge("XL", "PT", "QL1A (Xuân Lộc – Phan Thiết)", "Quốc lộ", 66.0, 58.0),
        RoadEdge("HT", "PT", "QL55 – ĐT719 (Hàm Tân – Phan Thiết)", "Tỉnh lộ", 46.0, 52.0, 1.02),
        RoadEdge("DG", "DQ", "QL20 (Dầu Giây – Định Quán)", "Quốc lộ", 34.0, 62.0, 1.02),
        RoadEdge("BH", "DQ", "ĐT768 – ĐT762 (Biên Hòa – Trị An – Định Quán)", "Tỉnh lộ", 58.0, 52.0, 1.03),
        RoadEdge("DQ", "TP", "QL20 (Định Quán – Tân Phú)", "Quốc lộ", 22.0, 62.0, 1.02, "BOT Định Quán (QL20)", 45000.0),
        RoadEdge("TP", "BL", "QL20 – Đèo Bảo Lộc (Tân Phú – Bảo Lộc)", "Quốc lộ", 54.0, 46.0, 1.18),
        RoadEdge("DX", "BL", "ĐT741 – Đạ Tẻh – Đèo B40 (Đồng Xoài – Bảo Lộc)", "Tỉnh lộ", 112.0, 52.0, 1.12),
        RoadEdge("BL", "DIL", "QL20 (Bảo Lộc – Di Linh)", "Quốc lộ", 36.0, 60.0, 1.06),
        RoadEdge("DIL", "DL", "Cao tốc Liên Khương – Prenn (Di Linh – Đà Lạt)", "Cao tốc", 72.0, 88.0, 1.08, "BOT Liên Khương – Prenn", 95000.0),
    ):
        g.add_edge(e)
    return g


def export_graph_files(graph: TransportGraph, out_dir: Path, prefix: str, vehicle: VehicleProfile = DEFAULT_VEHICLE) -> None:
    """Xuất dữ liệu đồ thị ra 2 file CSV (nodes, edges) và 1 file JSON."""
    out_dir.mkdir(parents=True, exist_ok=True)

    with (out_dir / f"{prefix}_nodes.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "node_type", "province", "x", "y"])
        w.writerows([[n.id, n.name, n.node_type, n.province, n.x, n.y] for n in graph.nodes.values()])

    edge_rows = [
        {
            "u": e.u, "v": e.v, "road_name": e.road_name, "road_type": e.road_type,
            "length_km": e.length_km, "speed_kmh": e.speed_kmh, "time_min": round(e.time_min(), 2),
            "terrain_factor": e.terrain_factor, "bot_name": e.bot_name,
            "bot_fee_vnd": round(e.effective_bot_fee_vnd(vehicle)),
            "fuel_cost_vnd": round(e.fuel_cost_vnd(vehicle)), "total_cost_vnd": round(e.total_cost_vnd(vehicle)),
        }
        for e in graph.edges
    ]
    with (out_dir / f"{prefix}_edges.csv").open("w", newline="", encoding="utf-8-sig") as f:
        dw = csv.DictWriter(f, fieldnames=list(edge_rows[0].keys()))
        dw.writeheader()
        dw.writerows(edge_rows)

    payload = {
        "name": graph.name, "num_nodes": graph.num_nodes, "num_edges": graph.num_edges,
        "num_bot_stations": len(graph.bot_edges), "default_vehicle": vars(vehicle),
        "nodes": [vars(n) for n in graph.nodes.values()], "edges": edge_rows,
    }
    (out_dir / f"{prefix}_graph.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
