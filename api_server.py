"""FastAPI Server gọn nhẹ phục vụ REST API Dijkstra và giao diện Web Demo."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse, HTMLResponse
    from fastapi.staticfiles import StaticFiles
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Chưa cài FastAPI. Chạy: pip install fastapi uvicorn (hoặc mở thẳng web_demo.html).") from exc

from src.datasets import build_baoloc_example_graph, build_infographic_example_graph, build_main_southeast_graph
from src.dijkstra import find_cheapest_route, find_fastest_route, find_multicriteria_route, find_shortest_distance_route
from src.models import DEFAULT_VEHICLE, VEHICLE_PRESETS, VehicleProfile
from src.sensitivity import analyze_alpha_sensitivity, demonstrate_minmax_edge_bias

app = FastAPI(title="Đề tài 11 — API Dijkstra BOT", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

for folder in ("assets", "output"):
    if (ROOT_DIR / folder).exists():
        app.mount(f"/{folder}", StaticFiles(directory=str(ROOT_DIR / folder)), name=folder)

GRAPHS = {
    "main_24": build_main_southeast_graph,
    "ex1_infographic": build_infographic_example_graph,
    "ex2_baoloc": build_baoloc_example_graph,
}


def _serve_html(name: str):
    path = ROOT_DIR / name
    return FileResponse(path) if path.exists() else HTMLResponse(f"<h1>Thiếu {name}</h1>", status_code=404)


@app.get("/", response_class=HTMLResponse)
@app.get("/web_demo.html", response_class=HTMLResponse)
def web_demo():
    return _serve_html("web_demo.html")


@app.get("/bao_cao_truc_quan.html", response_class=HTMLResponse)
def web_report():
    return _serve_html("bao_cao_truc_quan.html")


@app.get("/api/graph/{dataset}")
def api_graph(dataset: str):
    if dataset not in GRAPHS:
        raise HTTPException(status_code=404, detail="Không tìm thấy bộ dữ liệu")
    g = GRAPHS[dataset]()
    return {"name": g.name, "num_nodes": g.num_nodes, "num_edges": g.num_edges, "nodes": [vars(n) for n in g.nodes.values()], "edges": [vars(e) for e in g.edges]}


@app.get("/api/route")
def api_route(
    dataset: str = Query("main_24"),
    start: str = Query("CL"),
    end: str = Query("DL"),
    alpha: float = Query(0.7, ge=0.0, le=1.0),
    vehicle_id: str = Query("truck_15t"),
    fuel_l_per_100km: Optional[float] = Query(None, gt=0),
    fuel_price_vnd: Optional[float] = Query(None, gt=0),
):
    if dataset not in GRAPHS:
        raise HTTPException(status_code=404, detail="Không tìm thấy bộ dữ liệu")
    g = GRAPHS[dataset]()
    if start not in g.nodes or end not in g.nodes:
        raise HTTPException(status_code=400, detail="Mã đỉnh không hợp lệ")

    base = VEHICLE_PRESETS.get(vehicle_id, DEFAULT_VEHICLE)
    veh = VehicleProfile(
        base.id, base.name,
        fuel_l_per_100km or base.fuel_l_per_100km,
        fuel_price_vnd or base.fuel_price_vnd,
        base.toll_multiplier,
    )
    sens = analyze_alpha_sensitivity(g, start, end, veh)
    cur = find_multicriteria_route(g, start, end, alpha, veh, sens.c_ref, sens.t_ref, record_trace=True)
    cheap = find_cheapest_route(g, start, end, veh)
    fast = find_fastest_route(g, start, end, veh)
    short = find_shortest_distance_route(g, start, end, veh)
    mm = demonstrate_minmax_edge_bias(g, start, end, veh, alpha)

    return {
        "path": cur.path,
        "total_cost_vnd": round(cur.total_cost_vnd),
        "total_time_min": round(cur.total_time_min, 2),
        "bot_stations": cur.bot_stations,
        "comparison": {"cheapest": cheap.path, "fastest": fast.path, "shortest": short.path},
        "breakpoints": [round(b.alpha_star, 4) for b in sens.breakpoints],
        "minmax_differs": mm.differs,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8766)
