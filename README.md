# SnapDouyin — Công Cụ Tải Video Douyin Không Logo Full HD Miễn Phí

🌐 **Website chính thức:** [https://snapdouyin.vn/](https://snapdouyin.vn/)

**SnapDouyin** (`snapdouyin.vn`) là ứng dụng web miễn phí giúp tải video Douyin (抖音) không dính logo/watermark chất lượng Full HD, tách nhạc nền MP3 gốc và tải trọn bộ album ảnh Slideshow (`.ZIP`) — chạy mượt trên iPhone (Safari), Android (Chrome) và máy tính mà không cần cài đặt ứng dụng.

## Các công cụ & hướng dẫn trên SnapDouyin.vn

- 🎬 **[Tải Video Douyin Không Logo Full HD](https://snapdouyin.vn/)** — Lấy luồng video MP4 gốc sạch ID Douyin, sẵn sàng dựng CapCut / Premiere.
- 🇨🇳 **[Tải Video TikTok Trung Quốc Không Logo](https://snapdouyin.vn/tai-video-tiktok-trung-quoc-khong-logo)** — Lưu video TikTok Trung Quốc (Douyin) nét HD sạch watermark không cần đăng nhập.
- 🎵 **[Tải Nhạc MP3 Douyin](https://snapdouyin.vn/tai-nhac-mp3-douyin)** — Tách âm thanh / nhạc trend gốc từ video & bài đăng Douyin.
- 🖼️ **[Tải Ảnh Slideshow Douyin (.ZIP)](https://snapdouyin.vn/tai-anh-douyin)** — Tải từng ảnh độ phân giải gốc hoặc gom toàn bộ album thành 1 file `.zip`.
- 📱 **[Tải Video Douyin trên iPhone (iOS)](https://snapdouyin.vn/tai-video-douyin-tren-iphone)** — Hướng dẫn lưu trực tiếp bằng Safari không cần Phím tắt hay app ngoài.
- 🤖 **[Tải Video Douyin trên Android](https://snapdouyin.vn/tai-video-douyin-tren-android)** — Lưu thẳng về Thư viện Ảnh trên Samsung, Xiaomi, Oppo.
- 💻 **[Tải Video Douyin trên Máy tính (PC/Mac)](https://snapdouyin.vn/tai-video-douyin-tren-may-tinh)** — Tải nhanh qua Chrome, Cốc Cốc, Edge, Safari.
- 🔗 **[Cách Lấy Link Video Douyin Tiếng Trung (复制链接)](https://snapdouyin.vn/cach-lay-link-douyin)** — Tự động lọc link từ đoạn văn bản chia sẻ tiếng Trung.
- 🛠️ **[Sửa Lỗi Không Tải Được Video Douyin](https://snapdouyin.vn/sua-loi-khong-tai-duoc-video-douyin)** — Khắc phục nhanh các lỗi thường gặp.

## Công nghệ sử dụng

- **Backend**: Python 3.12 + FastAPI + Uvicorn (`app/main.py`, `app/douyin.py`)
- **Frontend**: HTML/CSS/JS thuần, tối ưu tốc độ tải và SEO On-page (`WebSite`, `Organization`, `WebApplication`, `FAQPage` Schema)
- **Bảo mật & Hiệu năng**: Proxy tải file theo token có thời hạn 30 phút, Rate Limit chống spam theo IP (`CF-Connecting-IP` / `X-Forwarded-For`), chạy sau Cloudflare DNS & SSL Full.

## Chạy cục bộ (Local Development)

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Sau đó mở trình duyệt tại `http://127.0.0.1:8000`.
