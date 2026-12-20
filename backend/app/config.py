"""Cấu hình đọc từ biến môi trường / file .env ở thư mục gốc dự án."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:dev@localhost:55432/thi"
    db_schema: str = "thi"
    db_pool_size: int = 5
    redis_url: str = "redis://localhost:56379/0"
    jwt_secret: str = "dev-secret-chi-dung-khi-phat-trien-local"
    jwt_expire_minutes: int = 8 * 60
    instance_id: str = "be-local"
    run_jobs: bool = True
    integration_log: Path = ROOT / "logs" / "integration.jsonl"
    training_seed: Path = Path(__file__).parent / "seed" / "training_system.json"

    # Ngưỡng nghiệp vụ lấy từ slide [S9]
    vao_phong_truoc_phut: int = 15   # QT04: mở phòng 15 phút trước giờ bắt đầu
    vao_phong_sau_phut: int = 15     # QT04: quá 15 phút → Vắng thi
    tu_luu_giay: int = 10            # QT06
    canh_bao_tu_lan: int = 3         # QT07: từ lần thứ 3 → cảnh báo giám thị
    cong_gio_toi_da_phut: int = 15   # QT07
    phuc_khao_ngay: int = 3          # QT08
    tam_ngat_sau_giay: int = 30      # QT06: mất WebSocket quá N giây mà không lưu → Tạm ngắt (đặc tả mục 9)
    dong_bo_nhap_giay: int = 60      # đặc tả 7.3: chép nháp Redis xuống TraLoi định kỳ


settings = Settings()
