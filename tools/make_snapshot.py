"""Tạo file snapshot.zip chứa dữ liệu dựng sẵn (dùng trong GitHub Actions hoặc chạy tay).

    python tools/make_snapshot.py
"""
import logging
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("VQD_HISTORY_YEARS", "3")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

from app import config, snapshot  # noqa: E402
from app.store import Store  # noqa: E402
from app.sync import Syncer  # noqa: E402


def main():
    db = config.DATA_DIR / "snapshot_build.duckdb"
    for f in (db, Path(str(db) + ".wal")):
        if f.exists():
            f.unlink()
    store = Store(db)
    state = {"syncing": False, "sync_step": "", "errors": {}}
    Syncer(store, state).full()
    n = store.scalar("SELECT COUNT(*) FROM prices") or 0
    print("Số dòng:", store.stats()["tables"])
    if state["errors"]:
        print("Cảnh báo nguồn lỗi:", state["errors"])
    if n == 0:
        sys.exit("Không tải được dữ liệu giá - không tạo snapshot")
    size = snapshot.export(store, ROOT / "snapshot.zip")
    print(f"Đã tạo snapshot.zip ({size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
