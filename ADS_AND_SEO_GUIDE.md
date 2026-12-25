# Hướng Dẫn Gắn Quảng Cáo & Đẩy Top SEO cho SnapDouyin (`snapdouyin.vn`)

## 1. Chọn mạng quảng cáo phù hợp nhất cho `snapdouyin.vn`

| Mạng quảng cáo | Độ dễ duyệt | Định dạng khuyên dùng (sạch, không làm phiền) | Khi nào nên dùng? |
|---|---|---|---|
| **Adsterra** | Rất dễ (duyệt trong vài phút–vài giờ, không yêu cầu traffic tối thiểu) | **Banner `728x90` / `320x50`** + **Native Banner** *(tắt Popunder)* | **Dùng ngay giai đoạn đầu** khi web mới chạy để bắt đầu có doanh thu sớm. |
| **Monetag** | Dễ (duyệt nhanh) | **In-Page Push / Vignette Banner** nhẹ *(tránh Popunder nếu muốn giữ chân khách)* | Dùng song song hoặc thử A/B khi traffic đạt 300–500 lượt/ngày. |
| **Google AdSense** | Khó hơn (cần web có tuổi đời + traffic thật + nội dung hữu ích) | **Display Ads (Responsive)** | Nộp đơn sau khi web đạt đều đặn **200–500 lượt truy cập tự nhiên/ngày** (khoảng 1–2 tháng nữa). |

> **Mẹo giữ trải nghiệm người dùng:** Chỉ bật quảng cáo **Banner gọn sạch** (không bật Popunder bật tab lạ), vì người dùng mới sẽ quay lại & giới thiệu bạn bè khi thấy web tải nhanh, sạch hơn đối thủ.

---

## 2. Cách gắn mã quảng cáo chỉ trong 1 phút (không cần sửa 9 file HTML)

Toàn bộ các trang công cụ trên `snapdouyin.vn` đã được nối sẵn tới 1 file duy nhất: **[static/ads.js](static/ads.js)** với 3 vị trí chuẩn:
- `top`: Banner ngang ngay dưới khung dán link.
- `result`: Khung quảng cáo ngay bên dưới nút tải video/MP3/ZIP *(vị trí có tỷ lệ xem & doanh thu cao nhất)*.
- `bottom`: Banner gọn phía trên chân trang.

### Các bước kích hoạt khi có mã từ Adsterra / Monetag / AdSense:
1. Mở file `static/ads.js`.
2. Đổi `enabled: false` thành `enabled: true`.
3. Dán mã banner vào `slots.top`, `slots.result` (và `slots.bottom` nếu muốn).
   - Nếu dùng Google AdSense: dán thêm URL `adsbygoogle.js?client=ca-pub-...` vào mảng `globalScripts`.
4. Nếu mạng quảng cáo cung cấp file `ads.txt`, dán nội dung vào `static/ads.txt` (hoặc đặt biến môi trường `ADS_TXT_CONTENT` trực tiếp trong Render Dashboard → `Environment`).
5. Đẩy code lên GitHub (`main`) và bấm **Manual Deploy** trên Render nếu chưa tự build.

---

## 3. Checklist 4 việc đẩy `snapdouyin.vn` thoát Sandbox & lên top tìm kiếm

Web mua ngày **12/12/2026** nên mới rất trẻ — làm đều 4 việc sau sẽ rút ngắn thời gian lên top rõ rệt:

### Việc 1: Chống "ngủ" cho server Render Free (Miễn phí, làm ngay — 2 phút)
Render gói Free sẽ cho server ngủ sau 15 phút không có khách (lần mở lại mất ~30–50 giây → Googlebot đánh giá chậm & khách thoát trang).
- Vào **https://cron-job.org** hoặc **https://uptimerobot.com** (tài khoản miễn phí).
- Tạo 1 tác vụ gửi request `GET` tới **`https://snapdouyin.vn/health`** mỗi **10 phút**.
- Kết quả: Web thức 24/7, tốc độ phản hồi dưới 1 giây, điểm Core Web Vitals tăng mạnh.

### Việc 2: Nộp `sitemap.xml` lên Google & Bing / Cốc Cốc (3 phút)
- **Google Search Console** (`search.google.com/search-console`):
  - Sau khi đẩy bản code mới lên GitHub/Render, gửi lại `https://snapdouyin.vn/sitemap.xml` (sẽ nhận đủ **12 trang**).
  - Dùng ô **Kiểm tra URL** phía trên cùng → dán `https://snapdouyin.vn/` và `https://snapdouyin.vn/tai-video-tiktok-trung-quoc-khong-logo` → bấm **Yêu cầu lập chỉ mục**.
- **Bing Webmaster Tools** (`bing.com/webmasters`):
  - Đăng nhập bằng chính tài khoản Google → bấm **Import from Google Search Console** (chỉ 1 click, không cần xác minh DNS lại!).
  - Bing giúp web xuất hiện nhanh trên **Bing, Cốc Cốc, Edge** chỉ sau 24–48 giờ.

### Việc 3: Kéo traffic thật & tín hiệu thương hiệu bằng bộ Reels có sẵn
Trong thư mục `reels_and_assets/` bạn đã có sẵn 2 video ngắn (`snapdouyin_reel.mp4`, `snapdouyin_reel_mp3.mp4`):
- Đăng lên **TikTok Việt Nam, Facebook Reels, YouTube Shorts** với tiêu đề kiểu *"Cách tải video TikTok Trung Quốc không logo nét HD trong 3 giây — tìm SnapDouyin.vn"*.
- Nhắc người xem gõ **`snapdouyin.vn`** trên Google (khi có nhiều người tìm thương hiệu rồi bấm vào web của bạn, Google tăng độ uy tín cho cả các từ khóa khác rất nhanh!).

### Việc 4: Xây 5–10 backlink tự nhiên, an toàn (không spam)
- Giữ link `https://snapdouyin.vn/` trong mô tả Repo GitHub, mô tả kênh YouTube/TikTok/Fanpage Facebook và phần chữ ký/hồ sơ diễn đàn công nghệ (Tinh tế, VOZ, Reddit r/VietNam khi có người hỏi cách tải Douyin).
- Mỗi tuần bổ sung thêm 1–2 bài hướng dẫn đúng câu hỏi người dùng hay tìm (ví dụ: *Cách tải video Douyin làm CapCut không bị mờ*, *Tải video Douyin 1080p Full HD*).
