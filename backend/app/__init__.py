from app.core.config import settings
from app.db.session import engine, Base
from app.api.v1.endpoints import (
    users, books, orders, courses, lockers, ocr, recommendations,
    course_mappings, book_lists, deliveries, notifications
)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    version="2.0.0",
    description="校园二手书智能流转平台 - 基于课程图谱的主动式交易闭环系统"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(books.router, prefix=settings.API_V1_STR)
app.include_router(orders.router, prefix=settings.API_V1_STR)
app.include_router(courses.router, prefix=settings.API_V1_STR)
app.include_router(lockers.router, prefix=settings.API_V1_STR)
app.include_router(ocr.router, prefix=settings.API_V1_STR)
app.include_router(recommendations.router, prefix=settings.API_V1_STR)
app.include_router(course_mappings.router, prefix=settings.API_V1_STR)
app.include_router(book_lists.router, prefix=settings.API_V1_STR)
app.include_router(deliveries.router, prefix=settings.API_V1_STR)
app.include_router(notifications.router, prefix=settings.API_V1_STR)


@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)
    logging.info("数据库表已创建")
    logging.info("课程图谱模块已加载")
    logging.info("书单/盲盒模块已加载")
    logging.info("配送/漂流柜模块已加载")
    logging.info("通知模块已加载")


@app.get("/")
def root():
    return {
        "message": "校园二手书智能流转平台 API服务",
        "version": "2.0.0",
        "features": [
            "课程图谱 - ISBN与课程自动映射",
            "毕业季预售 - 一键发布书单",
            "同专业盲盒 - 随机匹配推荐",
            "宿舍楼聚合配送 - 无接触漂流柜",
            "定向推送 - 向低年级学生推送"
        ]
    }
