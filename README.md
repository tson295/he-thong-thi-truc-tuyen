# Hệ thống quản lý thi trực tuyến cho sinh viên

Cài đặt theo slide báo cáo *"Hệ thống quản lý thi trực tuyến cho sinh viên – bản sửa 3"* của nhóm 19, IT3120 (chuẩn) và *"Đặc tả triển khai (1)"*.
10 use case: UC01–UC09 và UC10 Quản lý tài khoản (FR14).

| Thành phần | Công nghệ |
|---|---|
| Frontend | React 19 SPA (Vite), JSX + CSS thuần |
| Backend | Python 3.13, FastAPI, SQLAlchemy 2 async (asyncpg) — slide ghi Node.js, nhóm đổi sang Python |
| CSDL | PostgreSQL 17 trên Supabase, schema riêng `thi` (bật RLS, không mở qua REST công khai) |
| Cache / realtime | Redis 7: bản nháp câu trả lời, phiên thi (QT05), khóa job, Pub/Sub cho WebSocket |
| Hạ tầng tự host | **4 server**: Nginx (SPA + load balancer) · `be1` · `be2` · Redis |

```
Trình duyệt ──HTTP/WS──▶ Nginx :8080 ──least_conn──▶ be1 ┐
                         (SPA tĩnh)               └─▶ be2 ┼──▶ Redis (cache, phiên, Pub/Sub, khóa job)
                                                          └──▶ PostgreSQL (Supabase)
```

## Chạy nhanh trên máy local

Chỉ cần **Docker** (Docker Desktop trên macOS/Windows, Docker Engine + compose plugin trên Linux) và **bash**
(Windows: Git Bash hoặc WSL).

```bash
git clone <địa chỉ repo này>
cd <thư mục repo>
./run.sh            # lần đầu: tạo .env, build image, tạo 17 bảng + dữ liệu mẫu (vài phút)
```

Mở **http://localhost:8080** (đổi cổng bằng `PORT=` trong `.env`). Các lệnh khác:

| Lệnh | Việc |
|---|---|
| `./run.sh demo-ca` | tạo ca thi IT3120 bắt đầu sau 3 phút để thử làm bài (SV) và giám sát (`giamthi01`) |
| `./run.sh stop` | dừng, giữ dữ liệu |
| `./run.sh status` / `./run.sh logs` | trạng thái container / log hai backend |
| `./run.sh reset` | xóa và tạo lại dữ liệu mẫu |
| `./run.sh clean` | dừng và xóa dữ liệu Postgres/Redis trong Docker |

Mặc định PostgreSQL chạy trong Docker (`DATABASE_URL=...@postgres:5432/thi` trong `.env`). Muốn dùng PostgreSQL ngoài
(ví dụ Supabase), sửa `DATABASE_URL` trong `.env` theo mẫu ở `.env.example`; `run.sh` sẽ không bật container postgres.

Thử nhanh kịch bản UC04 + UC05: `./run.sh demo-ca` → mở một cửa sổ thường đăng nhập `20235001`, một cửa sổ ẩn danh
đăng nhập `giamthi01` (token lưu theo trình duyệt, nên hai vai trò cần hai cửa sổ khác hồ sơ) → SV vào phòng thi,
giám thị mở *Ca thi của tôi* → ca vừa tạo.

## Chạy khi phát triển

```bash
docker run -d --name thi-pg-dev -p 55432:5432 -e POSTGRES_PASSWORD=dev -e POSTGRES_DB=thi postgres:17-alpine
docker run -d --name thi-redis-dev -p 56379:6379 redis:7-alpine

cd backend
uv venv && uv pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+asyncpg://postgres:dev@localhost:55432/thi REDIS_URL=redis://localhost:56379/0
.venv/bin/python -m app.cli seed
.venv/bin/uvicorn app.main:app --port 8000      # API docs: http://localhost:8000/api/docs

cd ../frontend && npm install && npm run dev     # http://localhost:5173 (proxy /api, /ws → :8000)
```

Kiểm thử (luôn dùng Postgres/Redis local, không đụng Supabase): `cd backend && .venv/bin/python -m pytest -q` → 24 test.

## Tài khoản mẫu (mật khẩu `123456`)

| Vai trò | Tài khoản |
|---|---|
| Sinh viên | `20235001` … `20235010` |
| Giảng viên | `gv01`, `gv02` |
| Trưởng bộ môn (giảng viên có cờ) | `tbm01` |
| Giám thị | `giamthi01`, `giamthi02` |
| Cán bộ khảo thí | `khaothi` |
| Quản trị viên | `admin` |

Dữ liệu mẫu: IT3120 (36 câu, 4 mã đề đã duyệt), IT3080 (10 câu, 2 mã đề đã duyệt + 1 bộ chờ duyệt);
3 ca: ca IT3120 bắt đầu 3 phút sau khi seed, ca IT3080 ngày mai, ca IT3080 đã thi xong và đã công bố điểm.

## Ánh xạ thiết kế → mã nguồn

| Slide | Mã nguồn |
|---|---|
| Controller (8) | `backend/app/controllers/*_controller.py` |
| Service (8): Auth, Question, ExamPaper, Schedule, Exam, Proctor, Grading, Appeal | `backend/app/services/` |
| Repository (8) + AnswerCache + PhienCache (Redis) | `backend/app/repositories/` |
| Entity `BaiLam` — máy trạng thái 9 trạng thái | `backend/app/models/bai_lam.py` |
| Strategy `BoCham` + registry (NFR06: thêm loại câu = thêm 1 lớp) | `backend/app/grading/` |
| `ITrainingSystem`, `IEmailService` (giả lập, ghi `logs/integration.jsonl`) | `backend/app/adapters/` |
| WebSocket hub (Redis Pub/Sub — client ở instance nào cũng nhận) | `backend/app/ws/hub.py` |
| Job nền: mở ca, vắng thi, tự nộp khi hết giờ, tạm ngắt, đồng bộ nháp, kết thúc ca (khóa Redis, chỉ 1 instance chạy) | `backend/app/jobs/scheduler.py` |
| Màn hình: phòng thi [S28], giám sát [UC05], … | `frontend/src/pages/<vai trò>/` |

Quy tắc nghiệp vụ: QT01 khóa đề khi ca bắt đầu · QT02 ma trận đủ câu · QT03 trùng lịch SV · QT05 một phiên/SV
(đăng nhập máy khác khóa phiên cũ) · QT07 vi phạm từ lần 3 báo giám thị · QT08 phúc khảo trong 3 ngày, 1 lần.
UC10: khóa tài khoản / đổi vai trò thu hồi token ngay (Redis `khoa:*`, `thu_hoi:*`); admin không tự khóa hay tự hạ quyền.

## NFR

| NFR | Cách làm |
|---|---|
| NFR02 Bảo mật | bcrypt, JWT, phân quyền theo vai trò ở từng endpoint, đề gửi SV không có đáp án, RLS trên Supabase |
| NFR05 Dễ dùng | thẻ đáp án lớn, bảng câu xanh/cam/trắng, đồng hồ đổi màu, tự lưu 10 giây + lưu khi chọn đáp án, hàng đợi offline |
| NFR06 Mở rộng | Strategy `BoCham` (có test thêm loại câu mới không sửa service) |
| NFR01/03/04 | Theo yêu cầu nhóm (BTL) không tối ưu sâu; có sẵn 2 instance + Nginx failover, Redis cho phần nóng |

## Đối chiếu với slide và đặc tả

Những điểm code làm theo đúng slide / đặc tả mà dễ bị hỏi:

- Nộp bài idempotent [S24]: khóa dòng `BaiLam` bằng `SELECT … FOR UPDATE` (đặc tả mục 10 cho phép chọn cách này hoặc khóa Redis);
  gọi lần hai trả kết quả cũ. Luồng trong `ExamService.nop_bai` đi đúng thứ tự biểu đồ trình tự:
  `tim_theo_ma` → `lay_nhap` → `bl.nop` → `BoCham.cham` → `luu` → `thong_bao_giam_thi`.
- Redis chỉ giữ nháp (AnswerCache) và phiên (QT05), đúng slide 20/22. Nháp được chép định kỳ xuống `TraLoi` mỗi 60 giây
  (đặc tả 7.3), nên mất Redis vẫn còn phần đã đồng bộ.
- Tạm ngắt (QT06): mất WebSocket quá 30 giây mà không lưu bài → `TAM_NGAT`; nối lại còn giờ → `DANG_LAM` (đặc tả mục 9).
- QT04: vào phòng trong ±15 phút quanh giờ bắt đầu; đề chỉ gửi xuống khi ca bắt đầu (NFR02).

Khác với slide:

- Backend viết bằng **Python/FastAPI** thay cho Node.js (slide 22 *Triển khai* và đặc tả mục 8 ghi Node.js). Kiến trúc,
  tên lớp và luồng giữ nguyên; tên hàm theo kiểu Python (`con_thoi_gian` ứng với `conThoiGian`).
- Slide 22 vẽ PostgreSQL có bản sao + sao lưu; bản chạy local chỉ có một PostgreSQL (Supabase thì sao lưu do Supabase lo).
- Bổ sung: bài có câu tự luận nhưng SV bỏ trống hết thì tự luận được 0 và bài chuyển `DA_CHAM` ngay (không chờ GV).
