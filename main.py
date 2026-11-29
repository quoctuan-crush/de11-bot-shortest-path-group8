"""Điểm chạy chính của Đề tài 11 — Tìm lộ trình rẻ nhất qua các trạm thu phí BOT."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.datasets import (
    build_baoloc_example_graph,
    build_infographic_example_graph,
    build_main_southeast_graph,
    export_graph_files,
)
from src.dijkstra import (
    find_cheapest_route,
    find_fastest_route,
    find_multicriteria_route,
    find_shortest_distance_route,
)
from src.models import DEFAULT_VEHICLE, VEHICLE_PRESETS
from src.sensitivity import analyze_alpha_sensitivity, demonstrate_minmax_edge_bias


def _fmt(vnd: float) -> str:
    return f"{round(vnd):,}".replace(",", ".") + " đ"


def run_all_pipeline() -> None:
    """Xuất dữ liệu đồ thị CSV/JSON và in toàn bộ kết quả kiểm chứng chuẩn theo Đề tài 11."""
    data_dir = ROOT_DIR / "data"
    g1 = build_infographic_example_graph()
    g2 = build_baoloc_example_graph()
    g = build_main_southeast_graph()

    export_graph_files(g1, data_dir, "ex1_infographic")
    export_graph_files(g2, data_dir, "ex2_baoloc")
    export_graph_files(g, data_dir, "main_southeast_24v_36e")

    r1 = find_cheapest_route(g1, "A", "F", record_trace=True)
    r2 = find_cheapest_route(g2, "HCM", "BL", record_trace=True)
    print("=== 1. KIỂM CHỨNG ĐỒ THỊ & HAI VÍ DỤ ĐỀ BÀI ===")
    print(f"  • Ví dụ 1 (Infographic A → F) : {r1.path_str()} | Tổng = {_fmt(r1.total_cost_vnd)}")
    print(f"  • Ví dụ 2 (TP.HCM → Bảo Lộc)  : {r2.path_str()} | Tổng = {_fmt(r2.total_cost_vnd)}")
    print(f"  • Mạng chính: {g.num_nodes} đỉnh, {g.num_edges} cạnh, {len(g.bot_edges)} BOT, liên thông = {g.is_connected()}")

    rep = analyze_alpha_sensitivity(g, "CL", "DL", DEFAULT_VEHICLE, milestones=[0.0, 0.3, 0.5, 0.7, 1.0])
    mm = demonstrate_minmax_edge_bias(g, "CL", "DL", DEFAULT_VEHICLE, alpha=0.5)
    print("\n=== 2. PHÂN TÍCH ĐA TIÊU CHÍ & ĐỘ NHẠY α (CẢNG CÁT LÁI → ĐÀ LẠT) ===")
    for sr in rep.supported_routes:
        print(
            f"  • {sr.route_id} [α ∈ {sr.alpha_min:.4f}..{sr.alpha_max:.4f}]: {sr.route.path_str()} | "
            f"{_fmt(sr.route.total_cost_vnd)} (BOT: {_fmt(sr.route.bot_fee_vnd)}) | {sr.route.total_time_min:.1f} phút"
        )
    print(f"  • Ngưỡng gãy α*: {[round(b.alpha_star, 4) for b in rep.breakpoints]}")
    print(
        f"  • Phản chứng Min-Max (α=0.5): Chia tham chiếu chọn {mm.ref_route.num_edges} cạnh ({_fmt(mm.ref_route.total_cost_vnd)}) "
        f"vs Min-Max chọn nhầm {mm.minmax_route.num_edges} cạnh ({_fmt(mm.minmax_route.total_cost_vnd)})."
    )


def run_interactive() -> None:
    """Tra cứu lộ trình trực tiếp từ bàn phím phục vụ demo vấn đáp."""
    g = build_main_southeast_graph()
    print("\n=== TRA CỨU LỘ TRÌNH QUA TRẠM THU PHÍ BOT ===")
    for nid, n in g.nodes.items():
        print(f"  {nid:4s} : {n.name} ({n.province})")

    start = input("\nNhập mã đỉnh xuất phát [mặc định CL]: ").strip().upper() or "CL"
    end = input("Nhập mã đỉnh đích [mặc định DL]: ").strip().upper() or "DL"
    if start not in g.nodes or end not in g.nodes:
        print(f"[Lỗi] Mã đỉnh '{start}' hoặc '{end}' không tồn tại!")
        return

    keys = list(VEHICLE_PRESETS.keys())
    for i, k in enumerate(keys, 1):
        print(f"  {i}. {VEHICLE_PRESETS[k].name}")
    raw_v = input("Chọn loại xe [1-4, mặc định 3]: ").strip() or "3"
    vehicle = VEHICLE_PRESETS[keys[int(raw_v) - 1 if raw_v.isdigit() and 1 <= int(raw_v) <= 4 else 2]]

    raw_a = input("Nhập hệ số ưu tiên chi phí α ∈ [0, 1] [mặc định 0.7]: ").strip()
    alpha = min(max(float(raw_a), 0.0), 1.0) if raw_a else 0.7

    for res in (
        find_cheapest_route(g, start, end, vehicle),
        find_multicriteria_route(g, start, end, alpha, vehicle),
        find_fastest_route(g, start, end, vehicle),
        find_shortest_distance_route(g, start, end, vehicle),
    ):
        bots = ", ".join(f"{b[0]} ({_fmt(b[1])})" for b in res.bot_stations) or "Không qua BOT"
        print(
            f"\n[{res.criterion_name}]\n"
            f"  Lộ trình : {res.path_str()}\n"
            f"  Chi phí  : {_fmt(res.total_cost_vnd)} (Dầu {_fmt(res.fuel_cost_vnd)} + BOT {_fmt(res.bot_fee_vnd)})\n"
            f"  Thời gian: {res.total_time_min:.1f} phút | Quãng đường: {res.total_distance_km:.1f} km\n"
            f"  Trạm BOT : {bots}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Đề tài 11 - Tìm lộ trình rẻ nhất qua các trạm BOT")
    parser.add_argument("--all", action="store_true", help="Xuất dữ liệu CSV/JSON và in kết quả kiểm chứng")
    parser.add_argument("--interactive", action="store_true", help="Tra cứu lộ trình trực tiếp trên dòng lệnh")
    args = parser.parse_args()
    run_interactive() if args.interactive else run_all_pipeline()


if __name__ == "__main__":
    main()
