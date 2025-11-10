"""
数据库连接管理
"""
import os
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from .models import Base

# 数据库配置
# 优先使用 SQLite 用于开发测试
USE_SQLITE = os.getenv("USE_SQLITE", "true").lower() == "true"

if USE_SQLITE:
    # SQLite 数据库
    DATABASE_URL = "sqlite:///fusion_platform.db"
else:
    # MySQL 数据库
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "root")
    DB_NAME = os.getenv("DB_NAME", "fusion_platform")
    DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"

# 创建数据库引擎
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # 连接池预检查
    pool_recycle=3600,   # 连接回收时间（秒）
    echo=False,          # 不打印 SQL 语句
    max_overflow=10,     # 超过连接池大小的最大连接数
    pool_size=5,         # 连接池大小
)

# 创建会话工厂
SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))


def init_db():
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_db_session():
    """
    获取数据库会话的上下文管理器

    使用示例:
        with get_db_session() as session:
            session.query(ModelRecord).all()
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db():
    """
    获取数据库会话（用于 Flask 路由）

    使用示例:
        @app.route('/api/models')
        def get_models():
            db = next(get_db())
            models = db.query(ModelRecord).all()
            return jsonify([m.to_dict() for m in models])
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_session():
    """
    获取数据库会话（用于服务层）

    使用示例:
        session = get_session()
        try:
            models = session.query(ModelRecord).all()
            session.commit()
        finally:
            session.close()
    """
    return SessionLocal()
