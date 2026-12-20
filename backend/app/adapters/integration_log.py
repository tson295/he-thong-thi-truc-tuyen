import json

from app.config import settings
from app.core import clock


def ghi_log(he_thong: str, thao_tac: str, du_lieu: dict) -> None:
    """Bản mô phỏng: ghi lời gọi ra hệ thống ngoài vào file JSONL để demo."""
    settings.integration_log.parent.mkdir(parents=True, exist_ok=True)
    dong = {"luc": clock.now().isoformat(), "instance": settings.instance_id,
            "heThong": he_thong, "thaoTac": thao_tac, **du_lieu}
    with settings.integration_log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(dong, ensure_ascii=False, default=str) + "\n")
