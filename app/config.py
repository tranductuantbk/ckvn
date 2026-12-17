"""Cấu hình chung của VN Quant Desk."""
import os
from datetime import timedelta, timezone
from pathlib import Path

APP_NAME = "VN Quant Desk"
APP_VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WEB_DIR = BASE_DIR / "web"

# Chế độ dữ liệu mẫu (không cần internet) - bật bằng: python run.py --demo
DEMO = os.environ.get("VQD_DEMO") == "1"
DB_PATH = DATA_DIR / ("demo.duckdb" if DEMO else "market.duckdb")

# Giờ Việt Nam (UTC+7, không có giờ mùa hè)
VN_TZ = timezone(timedelta(hours=7))

# Số năm lịch sử tải về lần đầu (cổ phiếu HOSE)
HISTORY_YEARS = int(os.environ.get("VQD_HISTORY_YEARS", "5"))

# Dữ liệu dựng sẵn do GitHub Actions tạo mỗi ngày (xem .github/workflows/snapshot.yml).
# Khi app khởi động mà chưa có dữ liệu sẽ tải file này về thay vì tải lại toàn bộ lịch sử.
SNAPSHOT_URL = os.environ.get(
    "VQD_SNAPSHOT_URL", "https://github.com/tranductuantbk/ckvn/releases/download/data-latest/snapshot.zip")

# Chu kỳ làm mới (giây)
LIVE_REFRESH_SEC = int(os.environ.get("VQD_LIVE_REFRESH", "60"))     # giá trong phiên
MODEL_REFRESH_SEC = int(os.environ.get("VQD_MODEL_REFRESH", "300"))  # tính lại mô hình

# Ngưỡng thanh khoản (VND) để lọc cổ phiếu
LIQ_BREADTH = 1e9      # độ rộng thị trường: GTGD TB 20 phiên >= 1 tỷ
LIQ_SCREENER = 3e9     # bộ lọc cổ phiếu: >= 3 tỷ
LIQ_SSCORE = 5e9       # S-score: >= 5 tỷ

# Chuỗi dữ liệu vĩ mô miễn phí
FRED_SERIES = {
    "WALCL": "Tổng tài sản Fed (triệu USD)",
    "WTREGEN": "Tài khoản Kho bạc TGA (tỷ USD)",
    "RRPONTSYD": "Reverse Repo ON RRP (tỷ USD)",
    "VIXCLS": "Chỉ số VIX",
    "BAMLH0A0HYM2": "Chênh lệch lợi suất trái phiếu High Yield (%)",
    "DGS10": "Lợi suất TPCP Mỹ 10 năm (%)",
    "DGS2": "Lợi suất TPCP Mỹ 2 năm (%)",
}
YAHOO_SERIES = {
    "VND=X": "Tỷ giá USD/VND",
    "DX-Y.NYB": "Chỉ số USD (DXY)",
    "GC=F": "Vàng (USD/oz)",
    "BZ=F": "Dầu Brent (USD/thùng)",
    "^GSPC": "S&P 500",
}
# Khi FRED không truy cập được: lấy từ Yahoo thay thế (mã Yahoo -> mã FRED)
FRED_YAHOO_BACKUP = {"^VIX": "VIXCLS", "^TNX": "DGS10", "2YY=F": "DGS2"}
INDEX_SYMBOLS = ["VNINDEX", "VN30", "HNX", "UPCOM"]
