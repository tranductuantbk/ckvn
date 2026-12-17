"""Lưu trữ dữ liệu bằng DuckDB (một file .duckdb trong thư mục data/)."""
import json
import threading

import duckdb
import pandas as pd

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS prices (
        code VARCHAR, date DATE, open DOUBLE, high DOUBLE, low DOUBLE, close DOUBLE,
        volume DOUBLE, value DOUBLE, PRIMARY KEY (code, date))""",
    """CREATE TABLE IF NOT EXISTS index_daily (
        symbol VARCHAR, date DATE, open DOUBLE, high DOUBLE, low DOUBLE, close DOUBLE,
        volume DOUBLE, PRIMARY KEY (symbol, date))""",
    """CREATE TABLE IF NOT EXISTS macro (
        series VARCHAR, date DATE, value DOUBLE, PRIMARY KEY (series, date))""",
    """CREATE TABLE IF NOT EXISTS symbols (
        code VARCHAR PRIMARY KEY, floor VARCHAR, name VARCHAR, sector VARCHAR)""",
    """CREATE TABLE IF NOT EXISTS meta (key VARCHAR PRIMARY KEY, value VARCHAR)""",
]


class Store:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.con = duckdb.connect(str(path))
        self.lock = threading.RLock()
        with self.lock:
            for sql in SCHEMA:
                self._run(sql)

    def _run(self, sql, params=None, fetch=None, register=None):
        """Mỗi thao tác dùng một cursor riêng rồi đóng lại (an toàn với DuckDB mới)."""
        with self.lock:
            cur = self.con.cursor()
            try:
                if register is not None:
                    cur.register("_incoming", register)
                cur.execute(sql, params or [])
                if fetch == "df":
                    return cur.df()
                if fetch == "all":
                    return cur.fetchall()
                return None
            finally:
                cur.close()

    def upsert(self, table, df, cols):
        if df is None or len(df) == 0:
            return 0
        col_sql = ", ".join(cols)
        self._run(f"INSERT OR REPLACE INTO {table} ({col_sql}) SELECT {col_sql} FROM _incoming",
                  register=df[cols])
        return len(df)

    def query(self, sql, params=None):
        return self._run(sql, params, fetch="df")

    def scalar(self, sql, params=None):
        rows = self._run(sql, params, fetch="all")
        return rows[0][0] if rows else None

    def execute(self, sql, params=None):
        self._run(sql, params)

    def set_meta(self, key, value):
        self._run("INSERT OR REPLACE INTO meta VALUES (?, ?)", [key, json.dumps(value, default=str)])

    def get_meta(self, key, default=None):
        v = self.scalar("SELECT value FROM meta WHERE key = ?", [key])
        return json.loads(v) if v is not None else default

    def stats(self):
        tables = self.query("SELECT table_name FROM information_schema.tables WHERE table_schema='main'")
        out = {}
        for t in tables["table_name"]:
            out[t] = int(self.scalar(f"SELECT COUNT(*) FROM {t}"))
        try:
            size_mb = self.path.stat().st_size / 1e6
        except OSError:
            size_mb = 0
        return {"tables": out, "size_mb": round(size_mb, 2)}


def to_date_df(df, col="date"):
    df = df.copy()
    df[col] = pd.to_datetime(df[col]).dt.normalize()
    return df
