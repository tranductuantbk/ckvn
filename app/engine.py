"""Bộ điều phối chạy nền: đồng bộ dữ liệu theo lịch phiên và tính lại mô hình."""
import logging
import threading
import time

from . import analytics, config, demo, snapshot
from .market_clock import in_session_window, vn_now
from .store import Store
from .sync import Syncer

log = logging.getLogger("vqd")


class Engine:
    def __init__(self):
        self.store = Store(config.DB_PATH)
        self.state = {"syncing": False, "sync_step": "", "errors": {}, "last_full_sync": None,
                      "last_live_sync": None, "last_compute": None, "computing": False, "ready": False}
        self.syncer = Syncer(self.store, self.state)
        self.analytics = None
        self._stop = threading.Event()
        self._refresh = threading.Event()
        self._lock = threading.Lock()
        self.state["last_full_sync"] = self.store.get_meta("last_full_sync")

    # ------------------------------------------------------------------
    def compute(self):
        with self._lock:
            self.state["computing"] = True
            try:
                res = analytics.compute(self.store)
                if res:
                    self.analytics = res
                    self.state["ready"] = True
                    self.state["last_compute"] = vn_now().isoformat(timespec="seconds")
                    self.state["errors"].pop("Tính mô hình", None)
            except Exception as e:
                log.exception("Lỗi tính mô hình")
                self.state["errors"]["Tính mô hình"] = str(e)[:300]
            finally:
                self.state["computing"] = False

    def request_refresh(self):
        self._refresh.set()

    def start(self):
        threading.Thread(target=self._run, daemon=True, name="vqd-engine").start()

    def stop(self):
        self._stop.set()

    # ------------------------------------------------------------------
    def _run(self):
        if config.DEMO:
            if self.store.scalar("SELECT COUNT(*) FROM prices") == 0:
                self.state["sync_step"] = "Đang tạo dữ liệu mẫu..."
                demo.populate(self.store)
                self.state["sync_step"] = ""
            self.state["last_full_sync"] = vn_now().isoformat(timespec="seconds")
            self.compute()
            while not self._stop.wait(5):
                if self._refresh.is_set():
                    self._refresh.clear()
                    self.compute()
            return

        # Chưa có dữ liệu -> nạp dữ liệu dựng sẵn (vài giây) thay vì tải lại toàn bộ lịch sử
        if not self.store.scalar("SELECT COUNT(*) FROM prices"):
            self.state["sync_step"] = "Đang nạp dữ liệu dựng sẵn..."
            if snapshot.restore(self.store, config.SNAPSHOT_URL):
                self.state["last_full_sync"] = self.store.get_meta("last_full_sync")
        # Có dữ liệu thì tính ngay để giao diện hiển thị sớm, rồi mới cập nhật phần mới ở chế độ nền
        if self.store.scalar("SELECT COUNT(*) FROM prices"):
            self.compute()
        self.syncer.full()
        self.compute()
        last_live = last_model = time.time()
        eod_done_for = None
        while not self._stop.wait(5):
            now = vn_now()
            try:
                if self._refresh.is_set():
                    self._refresh.clear()
                    self.syncer.full()
                    self.compute()
                    last_live = last_model = time.time()
                    continue
                if in_session_window(now):
                    if time.time() - last_live >= config.LIVE_REFRESH_SEC:
                        self.syncer.live()
                        last_live = time.time()
                    if time.time() - last_model >= config.MODEL_REFRESH_SEC:
                        self.compute()
                        last_model = time.time()
                elif now.weekday() < 5 and now.hour >= 15 and eod_done_for != now.date():
                    # Chốt dữ liệu cuối ngày (một lần sau 15:05)
                    self.syncer.full()
                    self.compute()
                    eod_done_for = now.date()
            except Exception as e:
                log.exception("Lỗi vòng lặp")
                self.state["errors"]["Vòng lặp"] = str(e)[:300]
