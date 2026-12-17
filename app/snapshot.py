"""Dữ liệu dựng sẵn (snapshot): đóng gói DuckDB thành file .zip (Parquet) và khôi phục lại.

- GitHub Actions chạy tools/make_snapshot.py mỗi ngày -> đưa snapshot.zip lên Releases của repo.
- Khi app khởi động mà chưa có dữ liệu -> tải snapshot.zip về (vài giây) thay vì tải lại 3 năm dữ liệu.
"""
import io
import logging
import tempfile
import zipfile
from pathlib import Path

import requests

log = logging.getLogger("vqd")
TABLES = ["prices", "index_daily", "macro", "symbols", "meta"]


def _sql_path(p):
    return str(Path(p).resolve()).replace("\\", "/").replace("'", "''")


def export(store, out_zip):
    """Xuất các bảng ra Parquet rồi nén thành một file zip."""
    out_zip = Path(out_zip)
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_STORED) as zf:
            for t in TABLES:
                f = Path(tmp) / f"{t}.parquet"
                store.execute(f"COPY {t} TO '{_sql_path(f)}' (FORMAT PARQUET, COMPRESSION ZSTD)")
                zf.write(f, f.name)
    return out_zip.stat().st_size


def restore(store, source, timeout=60):
    """Nạp snapshot từ URL hoặc đường dẫn file. Trả về số dòng giá đã nạp (0 nếu không có)."""
    if not source:
        return 0
    try:
        if str(source).startswith(("http://", "https://")):
            r = requests.get(source, timeout=timeout, headers={"User-Agent": "vn-quant-desk"})
            if r.status_code != 200:
                log.info("Chưa có dữ liệu dựng sẵn tại %s (HTTP %s)", source, r.status_code)
                return 0
            data = io.BytesIO(r.content)
        else:
            if not Path(source).exists():
                return 0
            data = open(source, "rb")
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(data) as zf:
            zf.extractall(tmp)
            for t in TABLES:
                f = Path(tmp) / f"{t}.parquet"
                if f.exists():
                    store.execute(f"INSERT OR REPLACE INTO {t} SELECT * FROM read_parquet('{_sql_path(f)}')")
        n = store.scalar("SELECT COUNT(*) FROM prices") or 0
        log.info("Đã nạp dữ liệu dựng sẵn: %s dòng giá", n)
        return n
    except Exception as e:
        log.warning("Không nạp được dữ liệu dựng sẵn: %s", e)
        return 0
