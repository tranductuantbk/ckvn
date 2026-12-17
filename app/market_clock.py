"""Lịch phiên giao dịch HOSE (giờ Việt Nam). Chưa tính ngày nghỉ lễ."""
from datetime import datetime, time as dtime, timedelta

from .config import VN_TZ

# (bắt đầu, kết thúc, mã, nhãn, đang giao dịch?, tông màu)
SESSIONS = [
    (dtime(0, 0), dtime(9, 0), "PRE_OPEN", "Trước giờ mở cửa", False, "muted"),
    (dtime(9, 0), dtime(9, 15), "ATO", "Phiên ATO (9:00 – 9:15)", True, "live"),
    (dtime(9, 15), dtime(11, 30), "MORNING", "Phiên sáng (9:15 – 11:30)", True, "live"),
    (dtime(11, 30), dtime(13, 0), "LUNCH_BREAK", "Nghỉ trưa (11:30 – 13:00)", False, "warning"),
    (dtime(13, 0), dtime(14, 30), "AFTERNOON", "Phiên chiều (13:00 – 14:30)", True, "live"),
    (dtime(14, 30), dtime(14, 45), "ATC", "Phiên ATC (14:30 – 14:45)", True, "live"),
    (dtime(14, 45), dtime(15, 0), "PUT_THROUGH", "Thoả thuận (14:45 – 15:00)", False, "warning"),
    (dtime(15, 0), dtime(23, 59, 59), "CLOSED", "Đã đóng cửa", False, "muted"),
]
WEEKDAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]


def vn_now():
    return datetime.now(VN_TZ)


def _next_open(now):
    d = now
    while True:
        cand = d.replace(hour=9, minute=0, second=0, microsecond=0)
        if cand > now and cand.weekday() < 5:
            return cand
        d = (d + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def status(now=None):
    now = now or vn_now()
    t = now.time()
    weekend = now.weekday() >= 5
    if weekend:
        code, label, trading, tone = "WEEKEND", "Nghỉ cuối tuần", False, "muted"
        end = None
    else:
        code, label, trading, tone, end = "CLOSED", "Đã đóng cửa", False, "muted", None
        for start, stop, c, lb, tr, tn in SESSIONS:
            if start <= t < stop:
                code, label, trading, tone, end = c, lb, tr, tn, stop
                break
    if code in ("PRE_OPEN", "CLOSED", "WEEKEND"):
        nxt, nxt_label = _next_open(now), "Mở cửa"
    elif code == "LUNCH_BREAK":
        nxt, nxt_label = now.replace(hour=13, minute=0, second=0, microsecond=0), "Mở phiên chiều"
    else:
        nxt = now.replace(hour=end.hour, minute=end.minute, second=0, microsecond=0)
        nxt_label = "Kết thúc phiên"
    secs = max(0, int((nxt - now).total_seconds()))
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    return {
        "phase": code, "label": label, "is_trading": trading, "tone": tone,
        "time_vn": now.strftime("%H:%M:%S"), "date_vn": now.strftime("%Y-%m-%d"),
        "weekday": WEEKDAYS[now.weekday()],
        "next_event_label": nxt_label, "next_event_time": nxt.strftime("%Y-%m-%d %H:%M"),
        "seconds_to_next": secs, "countdown": f"{h:02d}:{m:02d}:{s:02d}",
        "server_epoch_ms": int(now.timestamp() * 1000),
    }


def in_session_window(now=None):
    """Khoảng thời gian nên cập nhật giá liên tục (9:00 – 15:05, Thứ 2 – Thứ 6)."""
    now = now or vn_now()
    return now.weekday() < 5 and dtime(8, 58) <= now.time() <= dtime(15, 5)
