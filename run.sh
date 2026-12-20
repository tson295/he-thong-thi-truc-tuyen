#!/usr/bin/env bash
# Chạy Hệ thống quản lý thi trực tuyến trên máy local bằng Docker:
#   nginx (SPA + cân bằng tải) · be1 · be2 · redis  (+ postgres nếu dùng CSDL trong Docker — mặc định)
#
#   ./run.sh            khởi động; lần đầu tự build image và tạo dữ liệu mẫu
#   ./run.sh stop       dừng (giữ nguyên dữ liệu)
#   ./run.sh status     xem trạng thái các container
#   ./run.sh logs       xem log hai backend (Ctrl+C để thoát)
#   ./run.sh demo-ca    tạo ca thi IT3120 bắt đầu sau 3 phút để thử làm bài / giám sát
#   ./run.sh reset      xóa và tạo lại dữ liệu mẫu
#   ./run.sh clean      dừng và xóa luôn dữ liệu Postgres/Redis trong Docker
#
# Yêu cầu: Docker Desktop (macOS/Windows) hoặc Docker Engine + compose plugin (Linux).
# Windows: chạy trong Git Bash hoặc WSL.
set -euo pipefail
cd "$(dirname "$0")"

xanh() { printf '\033[32m%s\033[0m\n' "$*"; }
vang() { printf '\033[33m%s\033[0m\n' "$*"; }
loi()  { printf '\033[31m%s\033[0m\n' "$*" >&2; exit 1; }

if docker compose version >/dev/null 2>&1; then DC=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then DC=(docker-compose)
else loi "Chưa có Docker. Cài Docker Desktop: https://docs.docker.com/get-docker/"; fi
docker info >/dev/null 2>&1 || loi "Docker chưa chạy. Mở Docker Desktop rồi chạy lại."

# ---- .env ----
if [ ! -f .env ]; then
  cp .env.example .env
  bi_mat=$(openssl rand -hex 32 2>/dev/null || LC_ALL=C tr -dc 'a-f0-9' </dev/urandom | head -c 64)
  sed "s/^JWT_SECRET=.*/JWT_SECRET=${bi_mat}/" .env > .env.tmp && mv .env.tmp .env
  xanh "Đã tạo .env từ .env.example (PostgreSQL chạy trong Docker, JWT_SECRET ngẫu nhiên)."
fi
doc_env() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- || true; }  # đọc một biến, không in cả file

PORT=$(doc_env PORT); PORT=${PORT:-8080}
if doc_env DATABASE_URL | grep -q '@postgres:'; then DB_LOCAL=1; else DB_LOCAL=; fi
dc()     { if [ -n "$DB_LOCAL" ]; then "${DC[@]}" --profile local-db "$@"; else "${DC[@]}" "$@"; fi; }
dc_all() { "${DC[@]}" --profile local-db "$@"; }  # dừng / xóa: luôn tính cả postgres

cho() {  # cho <mô tả> <số giây> <lệnh...>: lặp tới khi lệnh chạy được
  local mo_ta=$1 han=$2; shift 2
  printf 'Chờ %s' "$mo_ta"
  for _ in $(seq 1 "$han"); do
    if "$@" >/dev/null 2>&1; then echo " ✓"; return 0; fi
    printf '.'; sleep 1
  done
  echo; loi "Quá thời gian chờ $mo_ta. Xem log: ./run.sh logs"
}

be_dang_chay() { dc exec -T be1 true >/dev/null 2>&1 || loi "Hệ thống chưa chạy. Chạy ./run.sh trước."; }

xac_nhan() {
  [ "${2:-}" = "-y" ] && return 0
  printf '%s [y/N] ' "$1"; read -r tl
  [ "$tl" = "y" ] || [ "$tl" = "Y" ] || { echo "Đã hủy."; exit 0; }
}

thong_tin() {
  cat <<EOF

$(xanh "Hệ thống đã chạy:  http://localhost:${PORT}")
  API docs:          http://localhost:${PORT}/api/docs
  Tài khoản mẫu (mật khẩu 123456):
    Sinh viên        20235001 … 20235010
    Giảng viên       gv01, gv02        Trưởng bộ môn   tbm01
    Giám thị         giamthi01, giamthi02
    Cán bộ khảo thí  khaothi           Quản trị viên   admin
  Muốn thử làm bài ngay:  ./run.sh demo-ca   (ca IT3120 bắt đầu sau 3 phút, giám thị giamthi01)
  Dừng:                   ./run.sh stop
EOF
}

khoi_dong() {
  if [ -n "$DB_LOCAL" ]; then
    xanh "Khởi động PostgreSQL và Redis..."
    dc up -d postgres redis
    cho "PostgreSQL" 60 dc exec -T postgres pg_isready -U postgres -d thi
  else
    vang "Dùng PostgreSQL ngoài theo DATABASE_URL trong .env"
  fi
  xanh "Build và khởi động nginx, be1, be2, redis (lần đầu mất vài phút)..."
  dc up -d --build
  cho "backend" 90 dc exec -T be1 python -c \
    "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"
  dc exec -T be1 python -m app.cli seed-neu-trong
  thong_tin
}

case "${1:-up}" in
  up|start) khoi_dong ;;
  stop|down) dc_all down ;;
  status|ps) dc_all ps ;;
  logs) dc logs -f --tail=100 be1 be2 ;;
  demo-ca) be_dang_chay; dc exec -T be1 python -m app.cli demo-ca ;;
  reset)
    be_dang_chay
    if [ -n "$DB_LOCAL" ]; then xac_nhan "Xóa và tạo lại toàn bộ dữ liệu mẫu?" "${2:-}"
    else xac_nhan "CSDL đang là DB ngoài trong .env. Xóa schema thi trên DB đó và tạo lại dữ liệu mẫu?" "${2:-}"; fi
    dc exec -T be1 python -m app.cli seed
    dc exec -T redis redis-cli flushall >/dev/null
    xanh "Đã tạo lại dữ liệu mẫu." ;;
  clean)
    xac_nhan "Dừng hệ thống và xóa dữ liệu Postgres/Redis trong Docker?" "${2:-}"
    dc_all down -v ;;
  -h|--help|help) sed -n 2,14p "$0" | sed 's/^# \{0,1\}//' ;;
  *) loi "Lệnh không hợp lệ: $1 (xem ./run.sh help)" ;;
esac
