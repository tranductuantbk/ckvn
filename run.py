"""Khởi động VN Quant Desk.

    python run.py            # dữ liệu thật (cần internet)
    python run.py --demo     # dữ liệu mẫu, không cần internet
    python run.py --port 8000 --no-browser
"""
import argparse
import logging
import os
import threading
import webbrowser


def main():
    ap = argparse.ArgumentParser(description="VN Quant Desk")
    ap.add_argument("--demo", action="store_true", help="Chạy với dữ liệu mẫu (không cần internet)")
    ap.add_argument("--host", default="127.0.0.1", help="Dùng 0.0.0.0 để máy khác trong mạng LAN truy cập")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true", help="Không tự mở trình duyệt")
    args = ap.parse_args()

    if args.demo:
        os.environ["VQD_DEMO"] = "1"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")

    import uvicorn
    from app.api import app

    url = f"http://127.0.0.1:{args.port}"
    print("\n" + "=" * 60)
    print("  VN Quant Desk" + ("  [DỮ LIỆU MẪU]" if args.demo else ""))
    print(f"  Mở trình duyệt tại: {url}")
    print("  Nhấn Ctrl+C để tắt")
    print("=" * 60 + "\n")
    if not args.no_browser:
        threading.Timer(2.0, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
