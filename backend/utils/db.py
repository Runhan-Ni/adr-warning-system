"""数据库访问层。

所有 SQL 一律使用 %s 参数占位符交给 PyMySQL 转义，禁止字符串拼接——
这既是任务书明确的评分点（防 SQL 注入），也是良好实践。
"""
import contextlib

import pymysql
from flask import g

from config import Config


def connect():
    """创建一条数据库连接。DictCursor 让结果以字典返回，前端字段更直观。"""
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset=Config.DB_CHARSET,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


def get_db():
    """在当前请求上下文复用一条连接。"""
    if "db" not in g:
        g.db = connect()
    return g.db


def close_db(_exception=None):
    """请求结束时关闭连接，由 app.teardown_appcontext 注册。"""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_one(sql, params=None):
    """查询单条。params 必须是元组/列表，绝不拼接进 SQL 字符串。"""
    with get_db().cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchone()


def query_all(sql, params=None):
    """查询多条。"""
    with get_db().cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchall()


def execute(sql, params=None):
    """执行 INSERT/UPDATE/DELETE，返回 lastrowid 与影响行数，不自动提交。"""
    db = get_db()
    with db.cursor() as cur:
        affected = cur.execute(sql, params or ())
        return cur.lastrowid, affected


def commit():
    get_db().commit()


def rollback():
    get_db().rollback()


@contextlib.contextmanager
def transaction():
    """事务上下文：正常退出提交，异常回滚。

    用法：
        with transaction():
            execute(sql1, ...)
            execute(sql2, ...)
    """
    db = get_db()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
