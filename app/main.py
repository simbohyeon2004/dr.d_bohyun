"""
서버 시작점
실행: uvicorn app.main:app --reload  →  http://127.0.0.1:8000/docs (Swagger)
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.db.database import close_pool, init_pool
from app.routers import member_router
from app.utils.exceptions import register_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_pool()     # 서버 켜질 때
    yield
    close_pool()    # 서버 꺼질 때


app = FastAPI(
    title="dr.drone",
    description="보급 드론 관제 시스템 · 회원 기능 (팀 DB의 MEMBER 테이블)",
    version="0.3.0",
    lifespan=lifespan,
)
register_exception_handlers(app)
app.include_router(member_router.router)


@app.get("/", include_in_schema=False)
def root():
    """http://127.0.0.1:8000 으로 들어오면 /docs로 보내기"""
    return RedirectResponse(url="/docs")