# HANDOVER — Bàn giao & Ngữ cảnh dự án SnapDouyin

> File này tổng hợp toàn bộ kiến trúc, cấu hình và trạng thái hiện tại của **SnapDouyin** (`https://snapdouyin.vn/`). Khi chuyển sang máy tính mới, chỉ cần mở dự án và yêu cầu AI đọc file `HANDOVER.md` này để tiếp tục phát triển liền mạch.

---

## 1. Tổng quan dự án
- **Website chính thức**: https://snapdouyin.vn/
- **Mục tiêu**: Trang web tiếng Việt phong cách `snaptik.vn`, chuyên biệt cho **Douyin (抖音)**.
- **Công nghệ**: Python 3.12 (**FastAPI** + **httpx** + **Uvicorn**) + Frontend **HTML/CSS/JS** thuần.
- **4 tính năng lõi đã hoàn thiện**:
  1. Tải video MP4 không logo (HD 1080p / SD).
  2. Tách nhạc nền MP3.
  3. Hỗ trợ bài đăng nhiều ảnh / Slideshow (xem trước lưới ảnh, tải từng ảnh hoặc tải trọn bộ `.ZIP`).
  4. Tự động lọc link từ đoạn text chia sẻ tiếng Trung copy trên app Douyin (VD: `7.43 复制打开抖音... https://v.douyin.com/...`).

---

## 2. Hạ tầng đang chạy thực tế
- **Mã nguồn (GitHub)**: `https://github.com/tungsiunhan112-alt/snapdouyin` (nhánh chính: `main`).
- **Máy chủ (Render.com)**:
  - Web Service: `snapdouyin` (Runtime: Docker, Region: **Singapore**, Plan: Free).
  - Link gốc Render: `https://snapdouyin.onrender.com`
  - Biến môi trường (`Environment`):
    - `SITE_URL=https://snapdouyin.vn`
    - `RATE_LIMIT_PARSE_PER_MIN=15`
    - `RATE_LIMIT_DOWNLOAD_PER_MIN=40`
  - *Lưu ý*: Khi đẩy code mới lên nhánh `main` của GitHub, nếu Render không tự build thì vào Render → **Manual Deploy** → **Deploy latest commit**.
- **Tên miền (Mắt Bão — `manage.matbao.net`)**:
  - Tên miền chính: **`snapdouyin.vn`** (đã tắt gia hạn tự động; tên miền tặng kèm `snapdouyin.cloud` cũng đã tắt gia hạn tự động).
  - Bản ghi DNS đang cấu hình:
    - `@` | `A` | `216.24.57.1`
    - `www` | `CNAME` | `snapdouyin.onrender.com.`
    - `@` | `TXT` | `google-site-verification=...` (xác minh Google Search Console)
- **SEO & Google Search Console**:
  - Đã xác minh thuộc tính Miền (`snapdouyin.vn`).
  - Đã gửi và duyệt thành công `https://snapdouyin.vn/sitemap.xml` (**6 trang**):
    - `/` (Trang chủ tải video)
    - `/tai-nhac-mp3-douyin` (Trang đích SEO tải nhạc MP3)
    - `/tai-anh-douyin` (Trang đích SEO tải ảnh/slideshow)
    - `/privacy`, `/terms`, `/dmca` (3 trang pháp lý)

---

## 3. Cấu trúc mã nguồn & Lưu ý kỹ thuật quan trọng
```text
snapdouyin/
├── app/
│   ├── douyin.py               # Phân tích link Douyin (iesdouyin + fallback tikwm)
│   └── main.py                 # FastAPI routes, proxy tải file bằng token, rate limit, sitemap/robots
├── static/
│   ├── index.html              # Trang chủ + OpenGraph + Schema.org (WebApplication + FAQPage) + AD_SLOT_TOP
│   ├── tai-nhac-mp3-douyin.html
│   ├── tai-anh-douyin.html
│   ├── privacy.html / terms.html / dmca.html
│   ├── styles.css / app.js
│   ├── favicon.svg / og-image.jpg
├── Dockerfile / render.yaml / requirements.txt / run.bat
```

- **Lưu ý quan trọng về `app/douyin.py`**:
  - Trang `iesdouyin.com/share/video/{id}/` chạy A/B test với Safari UA khiến đôi lúc ẩn `videoInfoRes`.
  - Code hiện tại đã xử lý bằng cách giữ cookie `ttwid` từ bước giải link rút gọn `v.douyin.com` và thử lần lượt `WECHAT_IOS_UA` → `SPIDER_UA` → `MOBILE_UA`, sau đó mới fallback sang `tikwm.com`.
- **Bảo mật proxy tải file (`app/main.py`)**:
  - Các route `/api/download/{token}`, `/api/preview/{token}`, `/api/download-zip/{token}` sử dụng token ngẫu nhiên sống 30 phút (tránh lỗ hổng SSRF open-proxy) và có Rate Limit theo IP (hỗ trợ `CF-Connecting-IP` & `X-Forwarded-For`).

---

## 4. Cách mở và chạy lại trên máy tính ở nhà
1. Cài **Python 3.10+** (tích *Add Python to PATH*) và **Git** (nếu muốn `git push` tự động).
2. Tải mã nguồn từ `https://github.com/tungsiunhan112-alt/snapdouyin` về máy.
3. Chạy thử local bằng PowerShell:
   ```powershell
   cd <thu-muc-snapdouyin>
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   Mở trình duyệt tại `http://127.0.0.1:8000`.

---

## 5. Lộ trình phát triển tiếp theo (Gợi ý)
1. **Kéo traffic thật**: Làm video ngắn TikTok / Facebook Reels / YouTube Shorts hướng dẫn tải Douyin không logo bằng `snapdouyin.vn`; chia sẻ vào các nhóm edit CapCut, Affiliate, săn hàng Trung Quốc.
2. **Gắn quảng cáo kiếm tiền**: Đăng ký Publisher tại **Adsterra** hoặc **Monetag** (dùng Banner / Native Banner gọn đẹp), dán mã `<script>` vào đúng vị trí `<!-- AD_SLOT_TOP -->` trong `static/index.html`.
3. **Nâng cấp tốc độ khi đông người dùng**: Chuyển từ Render Free (bị ngủ sau 15 phút không có khách) lên **Render Starter** ($7/tháng) hoặc **VPS Singapore/VN** để web phản hồi tức thì 24/7 và tăng điểm SEO.
4. **Tính năng mở rộng (tùy chọn)**: Thêm chế độ tối (Dark mode), đa ngôn ngữ (Việt/Anh/Thái), lưu lịch sử tải trên trình duyệt (`localStorage`).
