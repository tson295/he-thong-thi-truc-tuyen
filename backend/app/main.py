import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config import settings
from app.controllers import (appeal_controller, auth_controller, exam_controller, exam_paper_controller,
                             grading_controller, proctor_controller, question_controller, schedule_controller,
                             ws_controller)
from app.core import clock
from app.core.errors import AppError, app_error_handler
from app.db import engine
from app.jobs import scheduler
from app.ws.hub import hub

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    hub.start()
    tasks = scheduler.start() if settings.run_jobs else []
    yield
    for t in tasks:
        t.cancel()
    await hub.stop()
    await engine.dispose()


app = FastAPI(title="Hệ thống quản lý thi trực tuyến — Nhóm 19", version="1.0", lifespan=lifespan,
              docs_url="/api/docs", openapi_url="/api/openapi.json")
app.add_exception_handler(AppError, app_error_handler)


@app.exception_handler(RequestValidationError)
async def loi_du_lieu(_, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"ma": "DU_LIEU_SAI", "thongDiep": "Dữ liệu không hợp lệ",
                                                  "chiTiet": [{"truong": ".".join(map(str, e["loc"][1:])),
                                                               "loi": e["msg"]} for e in exc.errors()]})


for r in (auth_controller, question_controller, exam_paper_controller, schedule_controller, exam_controller,
          proctor_controller, grading_controller, appeal_controller):
    app.include_router(r.router, prefix="/api")
app.include_router(ws_controller.router)


@app.get("/api/health")
async def health():
    return {"ok": True, "instance": settings.instance_id, "serverTime": clock.now()}
