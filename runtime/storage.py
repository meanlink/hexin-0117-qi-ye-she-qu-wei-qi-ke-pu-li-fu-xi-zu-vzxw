"""Open the small SQLite store and apply local migrations atomically."""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
import threading

from runtime.errors import BusinessError

BASE = Path(__file__).resolve().parents[1]
DOMAIN = BASE / "domain"

# 每个工作线程复用自己的连接：重新打开一个 WAL 连接要在文件系统上协调
# 多个毫秒，毫秒级排课命令需要摊薄这笔固定开销。连接绝不跨线程共享。
_THREAD_STATE = threading.local()


def location():
    return Path(os.environ.get("SERVICE_DATABASE", "./data/service.sqlite3"))


def statements(path):
    buffer = []
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        buffer.append(line)
        value = "".join(buffer)
        if sqlite3.complete_statement(value):
            yield value.strip()
            buffer.clear()
    if any(line.strip() and not line.lstrip().startswith("--") for line in buffer):
        raise RuntimeError(f"Incomplete SQL in {path.name}")


def initialize(conn):
    schema = DOMAIN / "schema.sql"
    migrations = sorted((DOMAIN / "migrations").glob("*.sql"))
    known = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='service_metadata'"
    ).fetchone()
    if known and not migrations and conn.execute(
        "SELECT 1 FROM service_metadata WHERE name='schema:domain'"
    ).fetchone():
        return
    conn.execute("BEGIN IMMEDIATE")
    try:
        for sql in statements(BASE / "runtime" / "schema.sql"):
            conn.execute(sql)
        for key, path in [("schema:domain", schema), *((f"schema:{p.name}", p) for p in migrations)]:
            if not path.is_file() or conn.execute(
                "SELECT 1 FROM service_metadata WHERE name=?", (key,),
            ).fetchone():
                continue
            for sql in statements(path):
                conn.execute(sql)
            conn.execute("INSERT INTO service_metadata VALUES (?, 'applied')", (key,))
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def _configure(conn):
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=8000")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    # WAL 下 NORMAL 仍保证事务原子性，只在操作系统崩溃时可能丢失最后提交，
    # 避免每个事务两次 fsync 把毫秒级命令拖到十毫秒级。
    conn.execute("PRAGMA synchronous=NORMAL")
    initialize(conn)
    return conn


def connect(path=None):
    path = Path(path) if path is not None else location()
    if str(path) == ":memory:":
        conn = sqlite3.connect(path)
        return _configure(conn)
    path.parent.mkdir(parents=True, exist_ok=True)
    return _configure(sqlite3.connect(path, timeout=8))


def _discard_thread_connection():
    state = getattr(_THREAD_STATE, "connection", None)
    if state is not None:
        try:
            state[1].close()
        except sqlite3.Error:
            pass
    _THREAD_STATE.connection = None


def _thread_connection(path):
    state = getattr(_THREAD_STATE, "connection", None)
    if state is not None and state[0] == str(path):
        return state[1]
    if state is not None:
        state[1].close()
    conn = connect(path)
    _THREAD_STATE.connection = (str(path), conn)
    return conn


@contextmanager
def transaction(path=None, *, write=True):
    reuse = path is None or str(path) != ":memory:"
    if reuse:
        conn = _thread_connection(Path(path) if path is not None else location())
        created_here = False
    else:
        conn = connect(path)
        created_here = True
    try:
        conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield conn
        conn.commit()
    except sqlite3.IntegrityError as error:
        conn.rollback()
        if reuse:
            _discard_thread_connection()
        else:
            conn.close()
        raise BusinessError("This record conflicts with persistent constraints", code="constraint") from error
    except BaseException:
        conn.rollback()
        if reuse:
            _discard_thread_connection()
        else:
            conn.close()
        raise
    finally:
        if created_here:
            conn.close()
