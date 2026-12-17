"""Đồng bộ dữ liệu từ các nguồn miễn phí vào DuckDB."""
import logging
import os
import time
from datetime import timedelta

import pandas as pd

from . import config
from .market_clock import vn_now
from .sources import macro as macro_src
from .sources import vndirect as vnd

log = logging.getLogger("vqd")


class Syncer:
    def __init__(self, store, state):
        self.store = store
        self.state = state  # dict dùng chung để hiển thị tiến độ / lỗi

    # ---- tiện ích -------------------------------------------------------
    def _step(self, name, fn):
        self.state["sync_step"] = name
        t0 = time.time()
        try:
            n = fn()
            self.state["errors"].pop(name, None)
            log.info("✓ %s (%s dòng, %.1fs)", name, n, time.time() - t0)
            return True
        except Exception as e:  # không để một nguồn lỗi làm hỏng cả hệ thống
            self.state["errors"][name] = str(e)[:300]
            log.warning("✗ %s: %s", name, e)
            return False

    # ---- các bước -------------------------------------------------------
    def sync_indices(self, full=False):
        def run():
            total = 0
            for sym in config.INDEX_SYMBOLS:
                last = self.store.scalar("SELECT MAX(date) FROM index_daily WHERE symbol=?", [sym])
                start = None if (full or last is None) else int(pd.Timestamp(last).timestamp()) - 10 * 86400
                df = vnd.chart(sym, "D", start=start)
                if df.empty:
                    continue
                df["date"] = pd.to_datetime(df["time"], unit="s").dt.normalize()
                df["symbol"] = sym
                total += self.store.upsert("index_daily", df,
                                           ["symbol", "date", "open", "high", "low", "close", "volume"])
            return total
        return self._step("Chỉ số (VNDirect)", run)

    def sync_prices(self):
        def run():
            target = (vn_now() - timedelta(days=365 * config.HISTORY_YEARS)).date()
            first = self.store.scalar("SELECT MIN(date) FROM prices")
            last = self.store.scalar("SELECT MAX(date) FROM prices")
            if last is None or pd.Timestamp(first).date() > target + timedelta(days=30):
                start = target.strftime("%Y-%m-%d")  # chưa có hoặc thiếu lịch sử -> tải lại từ đầu
            else:
                start = (pd.Timestamp(last) - timedelta(days=5)).strftime("%Y-%m-%d")

            def progress(page, pages):
                self.state["sync_step"] = f"Giá cổ phiếu HOSE: trang {page}/{pages}"
            df = vnd.bulk_prices(start, progress=progress)
            return self.store.upsert("prices", df, ["code", "date", "open", "high", "low", "close", "volume", "value"])
        return self._step("Giá cổ phiếu HOSE (VNDirect)", run)

    def sync_today_prices(self):
        def run():
            today = vn_now().strftime("%Y-%m-%d")
            df = vnd.bulk_prices(today, today)
            return self.store.upsert("prices", df, ["code", "date", "open", "high", "low", "close", "volume", "value"])
        return self._step("Giá trong phiên (VNDirect)", run)

    def sync_reference(self):
        def run():
            syms = vnd.listed_symbols()
            try:
                sectors = vnd.industries()
            except Exception:
                sectors = {}
            syms["sector"] = syms["code"].map(sectors).fillna("")
            n = self.store.upsert("symbols", syms, ["code", "floor", "name", "sector"])
            vn30 = vnd.index_members("VN30")
            if vn30:
                self.store.set_meta("vn30", vn30)
            try:
                self.store.set_meta("valuation_vnindex", vnd.valuation("VNINDEX"))
            except Exception:
                pass
            return n
        return self._step("Danh mục mã, ngành, VN30 (VNDirect)", run)

    def sync_macro(self):
        ok = True

        def fred():
            total = 0
            key = os.environ.get("FRED_API_KEY") or None
            for sid in config.FRED_SERIES:
                df = macro_src.fred_series(sid, api_key=key)  # lỗi ở chuỗi đầu -> dừng ngay, không chờ lâu
                df["series"] = sid
                total += self.store.upsert("macro", df, ["series", "date", "value"])
            return total

        def fred_backup():
            # FRED đôi khi chặn/treo với máy chủ đám mây -> lấy VIX, lợi suất Mỹ từ Yahoo thay thế
            total = 0
            for ysym, sid in config.FRED_YAHOO_BACKUP.items():
                df = macro_src.yahoo_series(ysym)
                df["series"] = sid
                total += self.store.upsert("macro", df, ["series", "date", "value"])
            return total

        def yahoo():
            total = 0
            for sym in config.YAHOO_SERIES:
                df = macro_src.yahoo_series(sym)
                df["series"] = sym
                total += self.store.upsert("macro", df, ["series", "date", "value"])
            return total
        fred_ok = self._step("Vĩ mô Mỹ (FRED)", fred)
        if not fred_ok:
            self._step("VIX & lợi suất Mỹ (Yahoo, dự phòng FRED)", fred_backup)
        ok &= fred_ok
        ok &= self._step("Tỷ giá & hàng hoá (Yahoo)", yahoo)
        return ok

    # ---- quy trình ------------------------------------------------------
    def full(self):
        self.state["syncing"] = True
        try:
            first_time = self.store.scalar("SELECT COUNT(*) FROM prices") == 0
            self.sync_reference()
            self.sync_indices(full=first_time)
            self.sync_prices()
            self.sync_macro()
            self.state["last_full_sync"] = vn_now().isoformat(timespec="seconds")
            self.store.set_meta("last_full_sync", self.state["last_full_sync"])
        finally:
            self.state["syncing"] = False
            self.state["sync_step"] = ""

    def live(self):
        self.state["syncing"] = True
        try:
            self.sync_indices()
            self.sync_today_prices()
            self.state["last_live_sync"] = vn_now().isoformat(timespec="seconds")
        finally:
            self.state["syncing"] = False
            self.state["sync_step"] = ""
