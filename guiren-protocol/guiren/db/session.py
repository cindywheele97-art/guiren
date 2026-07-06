"""
guiren.db.session — 数据库会话管理

默认使用 SQLite (guiren_data.db)，
可通过环境变量 GUIREN_DATABASE_URL 切换 PostgreSQL。

用法:
    from guiren.db.session import get_session, init_db
    
    init_db()  # 创建表
    with get_session() as session:
        session.add(User(name="test"))
        session.commit()
"""

import os
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from guiren.db.models import Base


def _get_database_url() -> str:
    """获取数据库连接 URL"""
    url = os.environ.get("GUIREN_DATABASE_URL")
    if url:
        return url
    # 默认 SQLite
    db_path = os.environ.get("GUIREN_DB_PATH", "guiren_data.db")
    return f"sqlite:///{db_path}"


_engine = None
_SessionFactory = None


def _get_engine():
    global _engine
    if _engine is None:
        url = _get_database_url()
        connect_args = {}
        if url.startswith("sqlite"):
            connect_args["check_same_thread"] = False
        _engine = create_engine(url, connect_args=connect_args, echo=False)
    return _engine


def _get_session_factory():
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = sessionmaker(bind=_get_engine(), expire_on_commit=False)
    return _SessionFactory


def init_db():
    """创建所有表 (幂等)"""
    engine = _get_engine()
    Base.metadata.create_all(engine)


def reset_engine():
    """重置引擎 (用于测试)"""
    global _engine, _SessionFactory
    _engine = None
    _SessionFactory = None


@contextmanager
def get_session() -> Session:
    """获取数据库会话 (context manager)"""
    init_db()  # 幂等，确保表已创建
    factory = _get_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# Backward-compatible alias — CLI agent commands 使用 `with SessionLocal() as db:`
SessionLocal = get_session
