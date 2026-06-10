"""FastAPI 应用入口。"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.services.bootstrap import bootstrap_application
from app.utils.response import fail_response, success_response

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    """应用启动时初始化运行环境。"""
    bootstrap_application()


@app.get("/health")
def health_check():
    """基础健康检查接口。"""
    return success_response(data={"status": "ok"})


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """统一处理业务异常。"""
    _ = request
    status_text = "Unauthorized" if exc.status_code == 401 else "Fail"
    return JSONResponse(status_code=exc.status_code, content=fail_response(message=str(exc.detail), status=status_text))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """统一处理参数校验异常。"""
    _ = request
    return JSONResponse(status_code=422, content=fail_response(message=str(exc), status="Fail"))


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    """统一处理未预期异常。"""
    _ = request
    return JSONResponse(status_code=500, content=fail_response(message=f"服务异常：{exc}", status="Fail"))


app.include_router(api_router, prefix=settings.api_prefix)
