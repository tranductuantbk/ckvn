# VN Quant Desk

Trạm phân tích định lượng cá nhân cho thị trường chứng khoán Việt Nam: **vĩ mô toàn cầu + chế độ thị trường + bộ lọc cổ phiếu**, chạy trên máy của bạn và chỉ dùng **nguồn dữ liệu miễn phí**.

![giao diện](docs/screenshot.jpg)

## Tính năng

| Trang | Nội dung |
|---|---|
| **Tổng quan** | Tư thế thị trường (quy tắc định lượng) + trần tỷ trọng cổ phiếu gợi ý, biểu đồ VN-Index & VN30 (ngày, 1/5/15 phút), thẻ vĩ mô, thẻ chế độ thị trường, danh sách quá mua / quá bán (S-score) |
| **Vĩ mô** | Thanh khoản ròng Fed (Tài sản − TGA − ON RRP), VIX, HY spread, lợi suất Mỹ 2Y/10Y, USD/VND, DXY, vàng, dầu Brent, S&P 500 |
| **Chế độ thị trường** | Chỉ số căng thẳng SSI + mô hình Markov ẩn (HMM) 2 trạng thái · Fear & Greed 7 thành phần · Độ rộng thị trường (MA50/MA200, A/D, đỉnh–đáy 52 tuần) · Rủi ro đuôi EVT (VaR/ES 99%, phân phối Pareto) |
| **PCA & RMT** | Phổ giá trị riêng VN30 vs ngưỡng Marchenko-Pastur, absorption ratio, tải trọng PC1/PC2, ma trận tương quan |
| **Bộ lọc cổ phiếu** | ~150–250 mã HOSE đủ thanh khoản: động lượng, RSI, MA200, beta, biến động, S-score, điểm tổng hợp; lọc theo ngành / VN30 |
| **Chi tiết mã** | Nến + khối lượng + MA20/50/200, khung ngày / 1h / 15m / 5m, các chỉ số định lượng |
| **Dữ liệu & hệ thống** | Trạng thái đồng bộ, dung lượng DuckDB, lỗi nguồn dữ liệu |

Trong giờ giao dịch (9:00–15:00, Thứ 2–6) giá tự cập nhật khoảng **1 phút/lần**, mô hình tính lại **5 phút/lần**; sau 15:00 tự chốt dữ liệu cuối ngày.

---

## 1. Cài đặt & chạy trên Windows (cách dễ nhất)

1. Cài **Python 3.10 trở lên**: <https://www.python.org/downloads/>
   → khi cài **nhớ tick "Add python.exe to PATH"**.
2. Mở thư mục `ckvn`, **nhấp đúp `start.bat`**.
   - Lần đầu sẽ tự tạo môi trường `.venv` và cài thư viện (khoảng 1–3 phút).
   - Sau đó trình duyệt tự mở <http://127.0.0.1:8000>.
   - Lần đầu tải dữ liệu 5 năm toàn sàn HOSE mất khoảng 1–2 phút; những lần sau chỉ tải phần mới.
3. Muốn tắt: đóng cửa sổ đen (hoặc nhấn `Ctrl + C`).

Xem thử giao diện **không cần internet**: nhấp đúp `start-demo.bat` (dữ liệu ngẫu nhiên, có dòng cảnh báo màu vàng).

### Chạy bằng dòng lệnh (Windows / macOS / Linux)

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py                   # dữ liệu thật
python run.py --demo            # dữ liệu mẫu
python run.py --port 8080       # đổi cổng
python run.py --host 0.0.0.0    # cho điện thoại/máy khác cùng mạng Wi-Fi truy cập
```

---

## 2. Đưa code lên GitHub

> Repo GitHub chỉ lưu **code**. Dữ liệu (`data/*.duckdb`) và môi trường `.venv` đã được loại trừ trong `.gitignore`, máy nào chạy cũng tự tải lại.

### Cách A — GitHub Desktop (không cần gõ lệnh, khuyên dùng)

1. Tạo tài khoản tại <https://github.com> (nếu chưa có).
2. Tải và cài **GitHub Desktop**: <https://desktop.github.com> → đăng nhập tài khoản GitHub.
3. Menu **File → Add local repository…** → chọn thư mục `C:\Users\US\Desktop\ckvn`.
   - Nếu hiện thông báo *"This directory does not appear to be a Git repository"* → bấm **create a repository** → giữ tên `ckvn` → **Create repository**.
4. Ô **Summary** (góc dưới trái) gõ: `Phiên bản đầu tiên` → bấm **Commit to main**.
5. Bấm **Publish repository** (thanh trên) → **giữ dấu tick "Keep this code private"** nếu muốn repo riêng tư → **Publish repository**.
6. Xong. Mở <https://github.com/TEN-CUA-BAN/ckvn> để xem.

**Lần sau khi sửa code:** mở GitHub Desktop → gõ Summary → **Commit to main** → **Push origin**.

### Cách B — dòng lệnh Git

Cài Git: <https://git-scm.com/download/win>. Trên GitHub tạo repo trống tên `ckvn` (không tick thêm README), rồi mở **Command Prompt** trong thư mục `ckvn`:

```bash
git init
git add .
git commit -m "Phiên bản đầu tiên"
git branch -M main
git remote add origin https://github.com/TEN-CUA-BAN/ckvn.git
git push -u origin main
```

Lần đầu `git push` sẽ bật cửa sổ đăng nhập GitHub trên trình duyệt. Cập nhật sau này: `git add . && git commit -m "mô tả" && git push`.

---

## 2b. Chạy online (truy cập từ điện thoại / máy khác)

GitHub chỉ **lưu** code, không **chạy** được trang này (GitHub Pages chỉ phục vụ file tĩnh, còn trang cần máy chủ Python). Có 2 cách:

### Cách 1 — Render.com (miễn phí, lấy code thẳng từ GitHub)

1. Đăng ký <https://render.com> bằng tài khoản GitHub.
2. **New → Blueprint** → chọn repo `ckvn` → Render tự đọc file `render.yaml` → **Apply**.
3. Đợi 3–5 phút build. Link có dạng `https://ckvn-xxxx.onrender.com`.

Lưu ý gói Free: không ai truy cập 15 phút thì máy chủ ngủ, lần mở sau phải đợi ~1 phút + tải lại dữ liệu (khoảng 1–2 phút) vì ổ đĩa không lưu lại. Nếu nguồn VNDirect chặn máy chủ nước ngoài, dùng Cách 2.

### Cách 3 — Streamlit Community Cloud (miễn phí, giao diện Streamlit)

File `streamlit_app.py` là bản giao diện Streamlit, dùng chung dữ liệu & mô hình trong `app/`.

1. Vào <https://share.streamlit.io> → đăng nhập bằng GitHub.
2. **Create app** → **Deploy a public app from GitHub** → Repository: `tranductuantbk/ckvn`, Branch: `main`, Main file path: `streamlit_app.py`.
3. **Advanced settings** → Python version **3.12** → **Deploy**. Đợi vài phút cài thư viện, lần mở đầu tải dữ liệu thêm 1–3 phút.

App ngủ khi 12 giờ không có ai truy cập; người xem bấm nút để đánh thức. Chạy thử bản Streamlit trên máy: nhấp đúp `start-streamlit.bat` (cần chạy `start.bat` một lần trước để có `.venv`).
Không chạy cùng lúc `start.bat` và `start-streamlit.bat` trên một máy vì cả hai dùng chung file dữ liệu `data/market.duckdb`.

### Dữ liệu dựng sẵn — mở app nhanh sau khi reboot

Máy chủ miễn phí (Streamlit, Render) xoá file mỗi lần khởi động lại, nên app phải tải lại toàn bộ lịch sử. Để tránh chờ:

- File `.github/workflows/snapshot.yml` cho GitHub tự chạy `tools/make_snapshot.py` lúc **16:15 mỗi ngày giao dịch**, đóng gói dữ liệu thành `snapshot.zip` và đưa lên **Releases** (thẻ `data-latest`).
- Khi app khởi động mà chưa có dữ liệu, nó tải `snapshot.zip` (vài giây) rồi hiển thị ngay; phần dữ liệu mới hơn được cập nhật ở chế độ nền.
- Lần đầu: vào tab **Actions** của repo → chọn **Cập nhật dữ liệu dựng sẵn** → **Run workflow**. Đợi 2–5 phút, thấy dấu ✓ xanh là xong.
- Đổi địa chỉ snapshot (nếu đổi tên repo): đặt biến `VQD_SNAPSHOT_URL`.
- GitHub tự tắt lịch chạy nếu repo không có hoạt động 60 ngày — khi đó vào Actions bật lại.

### Cách 2 — Chạy trên máy bạn + Cloudflare Tunnel (miễn phí)

1. Mở Command Prompt, cài cloudflared: `winget install --id Cloudflare.cloudflared`
2. Nhấp đúp **`start-online.bat`** → cửa sổ thứ 2 hiện link `https://....trycloudflare.com` → mở link đó trên điện thoại.

Máy tính phải bật thì link mới chạy; link đổi mỗi lần khởi động lại. Muốn link cố định (tên miền riêng) thì tạo Cloudflare Tunnel có tài khoản.

---

## 3. Nguồn dữ liệu (miễn phí, không cần API key)

| Nguồn | Dữ liệu |
|---|---|
| VNDirect `dchart-api` | Nến VN-Index, VN30, HNX, UPCOM và từng cổ phiếu (ngày, phút) |
| VNDirect `api-finfo` | Giá điều chỉnh toàn sàn HOSE theo ngày, danh sách mã, ngành ICB, rổ VN30, P/E–P/B VN-Index |
| FRED (Fed St. Louis) | WALCL, WTREGEN (TGA), RRPONTSYD, VIXCLS, BAMLH0A0HYM2, DGS10, DGS2 |
| Yahoo Finance | VND=X, DX-Y.NYB, GC=F, BZ=F, ^GSPC |

Đây là các API công khai **không chính thức**: có thể đổi định dạng hoặc giới hạn truy cập bất cứ lúc nào. Một nguồn lỗi thì các phần khác vẫn chạy, lỗi hiện ở trang **Dữ liệu & hệ thống**. Chỉ dùng cho mục đích cá nhân, đừng chỉnh chu kỳ cập nhật quá dày.

## 4. Giải thích nhanh các mô hình

- **SSI (Systemic Stress Index)**: trung bình phân vị của 4 trụ — biến động 20 phiên, mức sụt giảm từ đỉnh 1 năm, tỷ lệ mã dưới MA200, tương quan trung bình VN30. **HMM 2 trạng thái** (Baum-Welch) khớp trên SSI; xác suất *P(Stress)* dùng bộ lọc tiến nên không nhìn trước tương lai.
- **Fear & Greed**: trung bình phân vị 7 thành phần (động lượng MA125, đỉnh–đáy mới, % mã trên MA50, biến động đảo chiều, tỷ trọng GTGD mã tăng, VIX, HY spread).
- **Độ rộng**: 40% (% trên MA50) + 40% (% trên MA200) + 20% phân vị (đỉnh mới − đáy mới).
- **EVT**: Peaks-Over-Threshold, khớp phân phối Pareto tổng quát cho các phiên lỗ vượt ngưỡng 95% → VaR/ES 99%, chỉ số đuôi ξ.
- **PCA/RMT**: ma trận tương quan 120 phiên của VN30; giá trị riêng vượt λ₊ = (1+√(N/T))² là tín hiệu; absorption ratio = tỷ trọng 3 PC đầu.
- **S-score** (Avellaneda–Lee): hồi quy lợi suất mã theo VN-Index 60 phiên, phần dư tích luỹ khớp quá trình Ornstein-Uhlenbeck → độ lệch chuẩn hoá và chu kỳ bán rã t½.
- **Tư thế thị trường**: 40% (1 − P(Stress)) + 30% độ rộng + 30% Fear & Greed → trần tỷ trọng 10% / 30% / 50% / 70% / 90%.

## 5. Cấu trúc thư mục

```
ckvn/
├── start.bat / start-demo.bat   # nhấp đúp để chạy trên Windows
├── start-online.bat             # chạy + mở link online tạm (Cloudflare)
├── start-streamlit.bat          # chạy bản Streamlit trên máy
├── streamlit_app.py             # bản giao diện Streamlit (Streamlit Cloud)
├── tools/make_snapshot.py       # tạo dữ liệu dựng sẵn snapshot.zip
├── .github/workflows/snapshot.yml  # GitHub tự tạo snapshot mỗi ngày giao dịch
├── .streamlit/config.toml       # giao diện tối cho Streamlit
├── render.yaml                  # cấu hình đưa lên Render.com
├── run.py                       # khởi động máy chủ
├── requirements.txt
├── app/
│   ├── config.py                # cấu hình (chu kỳ cập nhật, ngưỡng thanh khoản, danh sách chuỗi vĩ mô)
│   ├── api.py                   # API FastAPI (/api/...)
│   ├── engine.py                # chạy nền: đồng bộ theo lịch phiên + tính mô hình
│   ├── sync.py                  # tải dữ liệu vào DuckDB
│   ├── store.py                 # DuckDB
│   ├── analytics.py             # tổng hợp các mô hình
│   ├── market_clock.py          # lịch phiên HOSE
│   ├── demo.py                  # sinh dữ liệu mẫu
│   ├── sources/                 # vndirect.py, macro.py (FRED, Yahoo), http.py
│   └── models/                  # market.py, regime.py, tail.py, pca.py, stocks.py
├── web/                         # giao diện (HTML/CSS/JS thuần)
│   ├── index.html, css/, js/
│   └── vendor/                  # TradingView Lightweight Charts, Apache ECharts (đã kèm sẵn)
└── data/                        # market.duckdb (tự tạo, không đưa lên GitHub)
```

Tuỳ chỉnh qua biến môi trường: `VQD_HISTORY_YEARS` (mặc định 5), `VQD_LIVE_REFRESH` (60 giây), `VQD_MODEL_REFRESH` (300 giây).

## 6. Hướng phát triển tiếp

- Thêm dữ liệu NHNN (OMO, tín phiếu, VNIBOR), cán cân thanh toán, M2.
- Định giá ngân hàng / VN100, phân tích nhân tố theo ngành ICB.
- Đưa lên mạng: chạy trên VPS hoặc máy luôn bật + Cloudflare Tunnel; thêm đăng nhập.
- Cảnh báo qua Telegram / email khi chế độ thị trường đổi.

---

*Thư viện kèm theo: [TradingView Lightweight Charts™](https://www.tradingview.com/lightweight-charts/) (Apache 2.0), [Apache ECharts](https://echarts.apache.org) (Apache 2.0).*
*Mọi chỉ báo chỉ phục vụ nghiên cứu cá nhân, **không phải khuyến nghị đầu tư**.*
