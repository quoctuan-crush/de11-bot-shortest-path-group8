<p align="center">
  <img src="./assets/logoUTH.png" alt="Logo Trường ĐH Giao thông Vận tải TP.HCM" width="420" />
</p>

# Đề tài 11: Tìm lộ trình rẻ nhất có xét phí cầu đường qua các trạm thu phí BOT

- **Trường / Viện:** Trường Đại học Giao thông Vận tải TP.HCM (UTH) — Viện Công nghệ Thông tin và Điện, Điện tử
- **Học phần:** Cấu trúc rời rạc (Chương 8: Thuật toán Dijkstra trên trọng số phức hợp, Đa tiêu chí và Phân tích độ nhạy)
- **Giảng viên hướng dẫn:** Bùi Trọng Hiếu · SĐT: `0913156900` · Email: `hieu.bui@ut.edu.vn`
- **Nhóm thực hiện:** **Nhóm 8** (Phạm Quốc Tuấn, Nguyễn Đình Minh Trọng, Trương Đức Tài, Nguyễn Thị Ngọc Ánh, Nguyễn Quốc Trung)
- **Liên kết GitHub Repository:** [https://github.com/quoctuan-crush/de11-bot-shortest-path-group8](https://github.com/quoctuan-crush/de11-bot-shortest-path-group8)

## 1. Cấu trúc dự án (Khớp 100% Bảng 4 & Phụ lục Báo cáo Word)
```text
De11_BOT_ShortestPath/
├── BÁO CÁO ĐỀ 11.docx                   # Báo cáo chính thức mẫu UTH (Nhóm 8, 19 bảng, 11 hình & 5 sơ đồ)
├── web_demo.html                        # Ứng dụng Web tương tác đóng gói 1 file chạy offline (hỗ trợ LaTeX)
├── bao_cao_truc_quan.html               # Báo cáo Web trực quan chuẩn công thức LaTeX kèm phóng to ảnh
├── main.py                              # Chương trình chính (--all / --interactive)
├── api_server.py                        # FastAPI server phục vụ REST API Dijkstra
├── requirements.txt                     # Thư viện tuỳ chọn (không bắt buộc để chạy main & test)
├── src/                                 # 4 tệp mã nguồn thuật toán cốt lõi (đúng Bảng 4 Báo cáo)
│   ├── models.py                        # Lớp VehicleProfile, Node, RoadEdge, TransportGraph
│   ├── dijkstra.py                      # Tự cài đặt Dijkstra Binary Min-Heap & Mảng tuyến tính
│   ├── datasets.py                      # 2 ví dụ đề bài (140k, 280k) & mạng 24 đỉnh, 36 cạnh, 10 BOT
│   └── sensitivity.py                   # Dichotomic Search tìm α*, phản chứng Min-Max & Benchmark
├── tests/test_all.py                    # 8 unit test kiểm chứng tự động (chạy ngay trên Python chuẩn)
├── data/                                # Dữ liệu CSV & JSON của 3 đồ thị thực nghiệm
├── output/                              # Sổ tính Excel 6 sheets và 7 biểu đồ PNG 300 DPI
└── assets/logoUTH.png                   # Logo UTH
```

## 2. Đóng góp mới nổi bật so với ứng dụng dẫn đường hiện có
- **Tối ưu tổng chi phí thực trả (Nhiên liệu + BOT) theo tải trọng xe & địa hình:** Khác với Google Maps / Apple Maps chỉ cho bật/tắt nhị phân *"Tránh trạm thu phí"*, chương trình tính gộp tiền dầu (theo định mức $\text{L/100 km}$, giá nhiên liệu và hệ số đèo dốc $\gamma_{uv}$) cộng phí BOT theo 4 nhóm tải trọng xe ($1{,}5$ tấn, $8$ tấn, $15$ tấn, Container $40\text{ft}$), kèm bóc tách chi tiết từng trạm BOT đi qua.
- **Điều chỉnh liên tục hệ số đánh đổi $\alpha \in [0, 1]$ & giải chính xác ngưỡng gãy $\alpha^*$:** Dùng tìm kiếm phân đôi (*Dichotomic Search*) tìm toàn bộ tập nghiệm được hỗ trợ trên đường bao dưới và giải tọa độ giao điểm $\alpha^*$, đồng thời phân biệt nghiệm Pareto được hỗ trợ và nghiệm bị khuất lõm.
- **Chứng minh toán học & thực nghiệm sai lệch chuẩn hóa Min–Max từng cạnh:** Đối chứng trực tiếp chỉ ra chuẩn hóa Min–Max từng cạnh sinh số hạng phạt theo số chặng $|P|$ (chọn sai lộ trình 11 cạnh thay vì 8 cạnh).
- **Trực quan hóa hộp trắng (White-box) từng bước giải thuật:** Giao diện độc lập `web_demo.html` mô phỏng trực tiếp từng bước rút đỉnh khỏi `Binary Min-Heap`, nới lỏng cạnh (*Relax*), bảng nhãn $d[v]$ và vẽ song song kiểu Metro.

## 3. Lệnh tải từ GitHub và chạy nhanh khi lên bảo vệ / vấn đáp
```bash
git clone https://github.com/quoctuan-crush/de11-bot-shortest-path-group8.git
cd de11-bot-shortest-path-group8
python tests/test_all.py      # Chạy 8 bài kiểm thử tự động (0.01s -> OK)
python main.py --all          # Kiểm chứng 2 ví dụ đề bài + phân tích tuyến Cát Lái → Đà Lạt
python main.py --interactive  # Nhập điểm đi, điểm đến, loại xe và hệ số α trực tiếp từ bàn phím
```
- **Mở giao diện trực quan & Báo cáo Web:** Nháy đúp mở trực tiếp `web_demo.html` và `bao_cao_truc_quan.html` trên trình duyệt.

## 4. Bản đồ chỉ dẫn nhanh khi Giảng viên hỏi Code (Vấn đáp)
| Câu hỏi của Giảng viên | Mở file nào? | Hàm / Vị trí cần chỉ |
| :--- | :--- | :--- |
| **1. Công thức quy đổi chi phí nhiên liệu + BOT nằm ở đâu?** | `src/models.py` | Lớp `RoadEdge`: `fuel_cost_vnd()`, `total_cost_vnd()` |
| **2. Đồ thị lưu bằng cấu trúc gì? Kiểm tra liên thông thế nào?** | `src/models.py` | Lớp `TransportGraph`: danh sách kề `adj_list` + BFS `is_connected()` dùng `deque` |
| **3. Thuật toán Dijkstra tự cài đặt ở đâu? Khác gì giữa Heap và Mảng?** | `src/dijkstra.py` | `dijkstra_heap()` $\mathcal{O}((V+E)\log V)$ và `dijkstra_array()` $\mathcal{O}(V^2)$ |
| **4. Truy vết đường đi & lọc danh sách trạm BOT thế nào?** | `src/dijkstra.py` | `_reconstruct_route()` lần ngược mảng `parent[cur]` từ đích về nguồn |
| **5. Công thức chuẩn hoá đa tiêu chí $\alpha$ nằm ở đâu?** | `src/dijkstra.py` | `get_reference_scales()` lấy $(C_{\text{ref}}, T_{\text{ref}})$ và `find_multicriteria_route()` |
| **6. Chứng minh lỗi chuẩn hoá Min–Max từng cạnh ở đâu?** | `src/sensitivity.py` | `demonstrate_minmax_edge_bias()` (chỉ ra lỗi chọn 11 cạnh thay vì 8 cạnh) |
| **7. Làm sao tìm chính xác ngưỡng gãy $\alpha^*$ (`0.4769`, `0.5947`)?** | `src/sensitivity.py` | `_solve_intersection_alpha()` và `_exact_supported_routes_dicho()` |
