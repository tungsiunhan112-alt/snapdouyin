from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx

MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 "
    "Mobile/15E148 Safari/604.1"
)

WECHAT_IOS_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.40"
)

SPIDER_UA = (
    "Mozilla/5.0 (Linux;u;Android 4.2.2;zh-cn;) AppleWebKit/534.46 "
    "(KHTML,like Gecko) Version/5.1 Mobile Safari/10600.6.3 "
    "(compatible; Baiduspider/2.0; +http://www.baidu.com/search/spider.html)"
)

DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

DOUYIN_URL_RE = re.compile(
    r"https?://(?:[a-zA-Z0-9-]+\.)?(?:douyin\.com|iesdouyin\.com)/[^\s\"'<>，。！？、）】》]+"
)
RAW_ID_RE = re.compile(r"^\d{15,22}$")
PATH_ID_RE = re.compile(r"/(?:video|note|slides|share/video|share/note)/(\d{15,22})")
ROUTER_DATA_RE = re.compile(
    r"window\._ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>", re.DOTALL
)


class DouyinParseError(Exception):
    """Raised when a Douyin URL cannot be parsed or fetched."""


@dataclass
class MediaOption:
    label: str
    quality: str
    url: str
    ext: str
    kind: str  # "video" | "audio" | "image"


@dataclass
class DouyinMediaResult:
    aweme_id: str
    media_type: str  # "video" | "images"
    title: str
    author_name: str
    author_id: str
    author_avatar: str
    cover_url: str
    cover_fallback_urls: list[str] = field(default_factory=list)
    duration_sec: int = 0
    stats: dict[str, int] = field(default_factory=dict)
    video_options: list[MediaOption] = field(default_factory=list)
    audio_option: MediaOption | None = None
    images: list[MediaOption] = field(default_factory=list)
    source: str = "douyin"


def extract_douyin_url(raw_input: str) -> str:
    """
    Extract a Douyin URL from raw user input.
    Handles full Douyin share text such as:
    '7.43 复制打开抖音，看看【作者的作品】... https://v.douyin.com/iRNBho6u/ 09/12'
    or direct URLs / numeric video IDs.
    """
    text = (raw_input or "").strip()
    if not text:
        raise DouyinParseError("Vui lòng dán liên kết hoặc nội dung chia sẻ từ Douyin.")

    if RAW_ID_RE.match(text):
        return f"https://www.douyin.com/video/{text}"

    match = DOUYIN_URL_RE.search(text)
    if not match:
        raise DouyinParseError(
            "Không tìm thấy liên kết Douyin hợp lệ. Hãy dán link dạng v.douyin.com hoặc douyin.com."
        )

    url = match.group(0).rstrip(".,;:!?)]}>")
    return url


def extract_aweme_id_from_url(url: str) -> str | None:
    """Extract numeric aweme_id from a resolved Douyin URL."""
    path_match = PATH_ID_RE.search(url)
    if path_match:
        return path_match.group(1)

    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    for key in ("modal_id", "aweme_id", "item_ids", "vid"):
        vals = qs.get(key)
        if vals and RAW_ID_RE.match(vals[0]):
            return vals[0]

    return None


def _clean_watermark_url(url: str) -> str:
    """Convert Douyin watermarked playwm URL to no-watermark play URL."""
    if not url:
        return ""
    cleaned = url.replace("/playwm/", "/play/").replace("playwm", "play")
    if cleaned.startswith("http://"):
        cleaned = "https://" + cleaned[len("http://") :]
    return cleaned


def _pick_best_image_url(url_list: list[str]) -> str:
    """Prefer jpeg/png over webp when available for broader compatibility."""
    if not url_list:
        return ""
    for candidate in url_list:
        lower = candidate.lower()
        if ".jpeg" in lower or ".jpg" in lower or ".png" in lower:
            return candidate
    return url_list[0]


async def _resolve_short_url(client: httpx.AsyncClient, url: str) -> tuple[str, str | None]:
    """Follow redirects on short Douyin links to obtain final URL and aweme_id."""
    aweme_id = extract_aweme_id_from_url(url)
    if aweme_id:
        return url, aweme_id

    try:
        resp = await client.get(
            url,
            headers={"User-Agent": MOBILE_UA},
            follow_redirects=True,
        )
        final_url = str(resp.url)
        aweme_id = extract_aweme_id_from_url(final_url)
        return final_url, aweme_id
    except httpx.HTTPError as exc:
        raise DouyinParseError(f"Không thể kết nối tới liên kết Douyin: {exc}") from exc


def _find_item_in_router_data(data: dict[str, Any]) -> dict[str, Any] | None:
    """Locate the Douyin item_list[0] object inside window._ROUTER_DATA."""
    loader_data = data.get("loaderData")
    if not isinstance(loader_data, dict):
        return None

    for key, value in loader_data.items():
        if not isinstance(value, dict):
            continue
        if "videoInfoRes" in value:
            info_res = value.get("videoInfoRes") or {}
            item_list = info_res.get("item_list") or []
            if item_list and isinstance(item_list[0], dict):
                return item_list[0]
        if "noteInfoRes" in value:
            info_res = value.get("noteInfoRes") or {}
            item_list = info_res.get("item_list") or []
            if item_list and isinstance(item_list[0], dict):
                return item_list[0]
    return None


def _build_result_from_iesdouyin_item(item: dict[str, Any], aweme_id: str) -> DouyinMediaResult:
    desc = (item.get("desc") or "").strip() or f"Video Douyin #{aweme_id}"
    author = item.get("author") or {}
    author_name = author.get("nickname") or "Tác giả Douyin"
    author_id = author.get("unique_id") or author.get("short_id") or ""
    avatar_list = (author.get("avatar_thumb") or {}).get("url_list") or []
    author_avatar = avatar_list[0] if avatar_list else ""

    statistics = item.get("statistics") or {}
    stats = {
        "likes": int(statistics.get("digg_count") or 0),
        "comments": int(statistics.get("comment_count") or 0),
        "shares": int(statistics.get("share_count") or 0),
        "collects": int(statistics.get("collect_count") or 0),
    }

    # Audio / Music
    music = item.get("music") or {}
    music_urls = (music.get("play_url") or {}).get("url_list") or []
    audio_option = None
    if music_urls:
        music_title = music.get("title") or "Nhạc nền gốc"
        audio_option = MediaOption(
            label=f"Tải nhạc MP3 ({music_title[:36]})",
            quality="MP3",
            url=music_urls[0],
            ext="mp3",
            kind="audio",
        )

    # Check photo/slideshow post
    raw_images = item.get("images") or []
    if raw_images:
        images: list[MediaOption] = []
        for idx, img in enumerate(raw_images, start=1):
            url_list = img.get("url_list") or []
            best_url = _pick_best_image_url(url_list)
            if best_url:
                images.append(
                    MediaOption(
                        label=f"Ảnh {idx}",
                        quality="HD",
                        url=best_url,
                        ext="jpg",
                        kind="image",
                    )
                )
        cover_url = images[0].url if images else ""
        return DouyinMediaResult(
            aweme_id=aweme_id,
            media_type="images",
            title=desc,
            author_name=author_name,
            author_id=author_id,
            author_avatar=author_avatar,
            cover_url=cover_url,
            stats=stats,
            audio_option=audio_option,
            images=images,
            source="iesdouyin",
        )

    # Video post
    video = item.get("video") or {}
    duration_ms = int(video.get("duration") or 0)
    duration_sec = duration_ms // 1000 if duration_ms > 1000 else duration_ms

    raw_cover_candidates = (
        list((video.get("cover") or {}).get("url_list") or [])
        + list((video.get("origin_cover") or {}).get("url_list") or [])
        + list((video.get("dynamic_cover") or {}).get("url_list") or [])
    )
    deduped_covers: list[str] = []
    for u in raw_cover_candidates:
        if u and u not in deduped_covers:
            deduped_covers.append(u)
    # Prefer jpg/jpeg/webp over heic/tplv formats less widely supported in browsers
    deduped_covers.sort(
        key=lambda u: (
            0 if any(ext in u.lower() for ext in (".jpeg", ".jpg", ".png")) else
            1 if ".webp" in u.lower() else 2
        )
    )
    cover_url = deduped_covers[0] if deduped_covers else ""
    cover_fallback_urls = deduped_covers[1:6]

    video_options: list[MediaOption] = []
    play_urls = (video.get("play_addr") or {}).get("url_list") or []
    if play_urls:
        base_no_wm = _clean_watermark_url(play_urls[0])
        if base_no_wm:
            hd_url = re.sub(r"ratio=[^&]+", "ratio=1080p", base_no_wm)
            if hd_url != base_no_wm:
                video_options.append(
                    MediaOption(
                        label="Tải Video Không Logo (HD 1080p)",
                        quality="HD",
                        url=hd_url,
                        ext="mp4",
                        kind="video",
                    )
                )
            video_options.append(
                MediaOption(
                    label="Tải Video Không Logo (MP4)",
                    quality="SD" if video_options else "HD",
                    url=base_no_wm,
                    ext="mp4",
                    kind="video",
                )
            )

    if not video_options:
        raise DouyinParseError("Không tìm thấy luồng video từ trang chia sẻ Douyin.")

    return DouyinMediaResult(
        aweme_id=aweme_id,
        media_type="video",
        title=desc,
        author_name=author_name,
        author_id=author_id,
        author_avatar=author_avatar,
        cover_url=cover_url,
        cover_fallback_urls=cover_fallback_urls,
        duration_sec=duration_sec,
        stats=stats,
        video_options=video_options,
        audio_option=audio_option,
        source="iesdouyin",
    )


async def _parse_via_iesdouyin(
    client: httpx.AsyncClient, aweme_id: str, is_note: bool = False
) -> DouyinMediaResult:
    """Strategy 1: Parse directly from Douyin mobile share page (_ROUTER_DATA)."""
    kind_path = "note" if is_note else "video"
    share_url = f"https://www.iesdouyin.com/share/{kind_path}/{aweme_id}/"
    last_error = "Douyin không trả về thông tin video/ảnh cho liên kết này."

    for ua in (WECHAT_IOS_UA, SPIDER_UA, MOBILE_UA):
        resp = await client.get(
            share_url,
            headers={
                "User-Agent": ua,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,vi;q=0.8,en;q=0.7",
            },
            follow_redirects=True,
        )
        resp.raise_for_status()

        match = ROUTER_DATA_RE.search(resp.text)
        if not match:
            last_error = "Không tìm thấy dữ liệu _ROUTER_DATA từ Douyin."
            continue

        router_data = json.loads(match.group(1))
        item = _find_item_in_router_data(router_data)
        if item:
            return _build_result_from_iesdouyin_item(item, aweme_id)

    raise DouyinParseError(last_error)


async def _parse_via_tikwm(
    client: httpx.AsyncClient, url: str
) -> DouyinMediaResult:
    """Strategy 2: Fallback parser using TikWM API (supports Douyin video, HD, MP3, slideshows)."""
    resp = await client.post(
        "https://www.tikwm.com/api/",
        data={"url": url, "hd": "1"},
        headers={
            "User-Agent": DESKTOP_UA,
            "Accept": "application/json",
        },
    )
    resp.raise_for_status()
    payload = resp.json()
    if payload.get("code") != 0 or not isinstance(payload.get("data"), dict):
        raise DouyinParseError(payload.get("msg") or "Không thể phân tích link qua máy chủ dự phòng.")

    data = payload["data"]
    aweme_id = str(data.get("id") or "douyin")
    title = (data.get("title") or "").strip() or f"Video Douyin #{aweme_id}"
    author = data.get("author") or {}
    author_name = author.get("nickname") or "Tác giả Douyin"
    author_id = author.get("unique_id") or ""
    author_avatar = author.get("avatar") or ""
    cover_url = data.get("cover") or data.get("origin_cover") or ""
    cover_fallback_urls = [
        u for u in (data.get("origin_cover"), data.get("cover"), data.get("ai_dynamic_cover"))
        if isinstance(u, str) and u.startswith("http") and u != cover_url
    ]
    duration_sec = int(data.get("duration") or 0)

    stats = {
        "likes": int(data.get("digg_count") or 0),
        "comments": int(data.get("comment_count") or 0),
        "shares": int(data.get("share_count") or 0),
        "collects": int(data.get("collect_count") or 0),
    }

    audio_option = None
    music_url = data.get("music")
    if music_url:
        music_info = data.get("music_info") or {}
        music_title = music_info.get("title") or "Nhạc nền gốc"
        audio_option = MediaOption(
            label=f"Tải nhạc MP3 ({music_title[:36]})",
            quality="MP3",
            url=music_url,
            ext="mp3",
            kind="audio",
        )

    raw_images = data.get("images") or []
    if raw_images:
        images = [
            MediaOption(
                label=f"Ảnh {idx}",
                quality="HD",
                url=img_url,
                ext="jpg",
                kind="image",
            )
            for idx, img_url in enumerate(raw_images, start=1)
            if isinstance(img_url, str) and img_url.startswith("http")
        ]
        return DouyinMediaResult(
            aweme_id=aweme_id,
            media_type="images",
            title=title,
            author_name=author_name,
            author_id=author_id,
            author_avatar=author_avatar,
            cover_url=cover_url or (images[0].url if images else ""),
            duration_sec=duration_sec,
            stats=stats,
            audio_option=audio_option,
            images=images,
            source="fallback",
        )

    video_options: list[MediaOption] = []
    hdplay = data.get("hdplay")
    play = data.get("play")
    if hdplay:
        video_options.append(
            MediaOption(
                label="Tải Video Không Logo (HD)",
                quality="HD",
                url=hdplay,
                ext="mp4",
                kind="video",
            )
        )
    if play and play != hdplay:
        video_options.append(
            MediaOption(
                label="Tải Video Không Logo (SD / Nhanh)",
                quality="SD",
                url=play,
                ext="mp4",
                kind="video",
            )
        )

    if not video_options:
        raise DouyinParseError("Không tìm thấy đường dẫn tải video không logo.")

    return DouyinMediaResult(
        aweme_id=aweme_id,
        media_type="video",
        title=title,
        author_name=author_name,
        author_id=author_id,
        author_avatar=author_avatar,
        cover_url=cover_url,
        cover_fallback_urls=cover_fallback_urls,
        duration_sec=duration_sec,
        stats=stats,
        video_options=video_options,
        audio_option=audio_option,
        source="fallback",
    )


async def parse_douyin(raw_input: str) -> DouyinMediaResult:
    """
    Parse any Douyin share text or URL and return downloadable no-watermark media info.
    Tries direct iesdouyin mobile share parsing first, then falls back to TikWM API.
    """
    extracted_url = extract_douyin_url(raw_input)
    errors: list[str] = []

    async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=10.0)) as client:
        resolved_url, aweme_id = await _resolve_short_url(client, extracted_url)
        is_note = "/note/" in resolved_url or "/slides/" in resolved_url

        if aweme_id:
            try:
                return await _parse_via_iesdouyin(client, aweme_id, is_note=is_note)
            except Exception as exc:
                errors.append(f"iesdouyin: {exc}")

        try:
            return await _parse_via_tikwm(client, extracted_url)
        except Exception as exc:
            errors.append(f"fallback: {exc}")

    raise DouyinParseError(
        "Không thể lấy thông tin video/ảnh từ liên kết Douyin này. "
        "Video có thể đang ở chế độ riêng tư, đã bị xóa hoặc Douyin tạm thời giới hạn truy cập."
    )
