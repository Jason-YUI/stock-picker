"""FastAPI主程序"""
import os
import sys
import logging
from contextlib import asynccontextmanager
from datetime import datetime
import schedule
import time
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.routes import router
from services import get_selector, get_notifier

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("StockPicker 启动...")

    # 初始化配置
    # 从环境变量读取微信推送配置
    webhook_url = os.getenv('WECHAT_WEBHOOK', '')
    serverchan_sckey = os.getenv('SERVERCHAN_SCKEY', '')

    if webhook_url:
        logger.info("已配置企业微信推送")
    if serverchan_sckey:
        logger.info("已配置Server酱推送")

    # 启动定时任务
    start_scheduler()

    yield

    # 关闭时执行
    logger.info("StockPicker 关闭...")


def start_scheduler():
    """启动定时任务"""
    def run_daily_job():
        """每日14:30执行选股并推送"""
        now = datetime.now()
        logger.info(f"定时任务触发: {now}")

        try:
            selector = get_selector()
            recommendations = selector.select_all_strategies()

            if recommendations:
                notifier = get_notifier()
                notifier.send_recommendations(recommendations, now.strftime('%Y-%m-%d'))
                logger.info(f"推送成功: {len(recommendations)}只股票")
            else:
                logger.warning("今日无推荐股票")

        except Exception as e:
            logger.error(f"定时任务执行失败: {e}")

    # 设置每日14:30执行
    schedule.every().day.at("14:30").do(run_daily_job)

    # 在后台线程运行schedule
    def run_schedule():
        while True:
            schedule.run_pending()
            time.sleep(60)

    thread = threading.Thread(target=run_schedule, daemon=True)
    thread.start()

    logger.info("定时任务已启动 (每日14:30)")


# 创建FastAPI应用
app = FastAPI(
    title="StockPicker API",
    description="A股短线量化选股工具 API",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(router)


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "StockPicker API",
        "version": "1.0.0",
        "description": "A股短线量化选股工具",
        "docs": "/docs"
    }