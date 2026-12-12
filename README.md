# SnapDouyin — Web Tải Video Douyin Không Logo

Trang web tải video Douyin (抖音) không dính watermark, lấy cảm hứng từ giao diện **snaptik.vn**, xây dựng bằng **Python (FastAPI)** + **HTML/CSS/JS** thuần — đã sẵn sàng deploy lên mạng, chuẩn SEO và chống spam.

## Tính năng chính

1. **Tải video MP4 không logo (HD / SD)**: Tự động lấy luồng video gốc sạch watermark.
2. **Tách nhạc nền MP3**: Tải riêng file âm thanh MP3 từ video hoặc bài đăng Douyin.
3. **Hỗ trợ bài đăng ảnh / Slideshow (Note)**: Xem trước toàn bộ ảnh gốc, tải từng ảnh hoặc tải trọn bộ 1 click dưới dạng file `.zip`.
4. **Tự động lọc link từ nội dung chia sẻ**: Dán nguyên đoạn text tiếng Trung copy từ app Douyin (`7.43 复制打开抖音... https://v.douyin.com/...`).
5. **Chống spam (Rate Limit)**: Tự động giới hạn lượt gọi theo IP (hỗ trợ `CF-Connecting-IP` / `X-Forwarded-For` khi chạy sau Cloudflare/Render).
6. **Chuẩn SEO & Pháp lý**: Tự sinh `/robots.txt`, `/sitemap.xml`, thẻ OpenGraph + `og-image.jpg`, Schema.org `WebApplication`, kèm 3 trang `/privacy`, `/terms`, `/dmca`.

## Đưa trang web lên mạng miễn phí (GitHub + Render.com)

1. Tạo một repository mới trên **GitHub** và đẩy toàn bộ thư mục `snapdouyin` lên đó (file `.gitignore` đã tự bỏ qua `.venv`).
2. Đăng nhập **https://render.com** → chọn **New +** → **Blueprint** (hoặc **Web Service**).
3. Kết nối tới repository GitHub vừa tạo — Render sẽ tự đọc file `render.yaml` và `Dockerfile` (mặc định đặt vùng **Singapore** cho tốc độ nhanh ở Việt Nam).
4. Đợi ~2–3 phút build xong, bạn sẽ nhận ngay link HTTPS công khai (VD: `https://snapdouyin.onrender.com`).

### Gắn tên miền riêng & SEO Google
1. Trên Render → vào tab **Settings** → **Custom Domains** → thêm tên miền của bạn (VD: `taidouyin.com`) và trỏ DNS theo hướng dẫn (nên dùng Cloudflare DNS miễn phí).
2. Vào tab **Environment** trên Render, cập nhật biến `SITE_URL` thành `https://tenmiencuaban.com` để `/sitemap.xml` và `/robots.txt` dùng đúng tên miền chính thức.
3. Đăng ký tên miền trên **Google Search Console** và gửi đường dẫn `https://tenmiencuaban.com/sitemap.xml`.
4. Khi đã duyệt mạng quảng cáo (Adsterra, Monetag...), dán mã `<script>` quảng cáo vào vị trí `<!-- AD_SLOT_TOP -->` trong `static/index.html`.

## Chạy thử trên máy tính (Windows)

```powershell
cd C:\Users\Admin\.gemini\antigravity\scratch\snapdouyin
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Sau đó mở trình duyệt tại `http://127.0.0.1:8000`.
