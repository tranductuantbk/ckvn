"""HTTP client dùng chung: có User-Agent trình duyệt và thử lại khi lỗi."""
import logging
import time

import requests

log = logging.getLogger("vqd")

_session = requests.Session()
_session.headers.update({
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
})


def get(url, headers=None, timeout=30, retries=3, as_json=True):
    """GET một URL (chuỗi đầy đủ, không mã hoá lại tham số)."""
    last = None
    for attempt in range(retries):
        try:
            r = _session.get(url, headers=headers, timeout=timeout)
            if r.status_code == 200:
                return r.json() if as_json else r.text
            last = f"HTTP {r.status_code}"
            if r.status_code in (400, 401, 403, 404):
                break
        except Exception as e:  # mạng chập chờn, timeout...
            last = str(e)
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Không tải được {url.split('?')[0]} ({last})")
