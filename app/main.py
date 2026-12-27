from __future__ import annotations

import asyncio
from collections import deque
import io
import os
import re
import secrets
import time
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.douyin import (
    MOBILE_UA,
    DouyinParseError,
    MediaOption,
    parse_douyin,
)

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="SnapDouyin — Tải Video Douyin Không Logo",
    description="Web app tải video, nhạc MP3 và ảnh slideshow từ Douyin không watermark.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.middleware("http")
async def seo_and_cache_middleware(request: Request, call_next):
    # Redirect www.snapdouyin.vn -> snapdouyin.vn (301) to avoid duplicate SEO indexing
    host = (request.headers.get("host") or "").split(":")[0].lower()
    if host.startswith("www."):
        target_host = host[4:]
        scheme = request.headers.get("x-forwarded-proto") or request.url.scheme or "https"
        query = f"?{request.url.query}" if request.url.query else ""
        return RedirectResponse(
            url=f"{scheme}://{target_host}{request.url.path}{query}",
            status_code=301,
        )

    response = await call_next(request)
    if request.url.path.startswith("/static/"):
        response.headers.setdefault("Cache-Control", "public, max-age=604800")
    return response


@dataclass
class TokenEntry:
    url: str
    filename: str
    content_type: str
    created_at: float
    extra_urls: list[tuple[str, str]] | None = None  # For ZIP downloads: [(filename, url), ...]
    fallback_urls: list[str] | None = None  # Alternate CDN URLs for image previews


TOKEN_TTL_SECONDS = 30 * 60
MAX_TOKENS = 1500
_token_store: dict[str, TokenEntry] = {}


class SlidingWindowRateLimiter:
    """Lightweight in-memory per-IP rate limiter for API abuse protection."""

    def __init__(self, max_requests: int, window_seconds: int = 60) -> None:
        self.max_requests = max(1, max_requests)
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = {}
        self._last_gc = time.monotonic()

    def check(self, client_ip: str) -> None:
        now = time.monotonic()
        if now - self._last_gc > 300:
            self._gc(now)

        bucket = self._hits.setdefault(client_ip, deque())
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
            raise HTTPException(
                status_code=429,
                detail=f"Bạn thao tác hơi nhanh, vui lòng đợi {retry_after} giây rồi thử lại.",
                headers={"Retry-After": str(retry_after)},
            )
        bucket.append(now)

    def _gc(self, now: float) -> None:
        cutoff = now - self.window_seconds
        stale_keys = [
            ip for ip, q in self._hits.items() if not q or q[-1] <= cutoff
        ]
        for key in stale_keys:
            self._hits.pop(key, None)
        self._last_gc = now


parse_limiter = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("RATE_LIMIT_PARSE_PER_MIN", "15")),
    window_seconds=60,
)
download_limiter = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("RATE_LIMIT_DOWNLOAD_PER_MIN", "40")),
    window_seconds=60,
)


def _get_client_ip(request: Request) -> str:
    cf_ip = request.headers.get("cf-connecting-ip")
    if cf_ip:
        return cf_ip.strip()
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _get_site_url(request: Request) -> str:
    configured = os.getenv("SITE_URL", "").strip().rstrip("/")
    if configured:
        return configured
    return str(request.base_url).rstrip("/")


def _cleanup_tokens() -> None:
    now = time.time()
    expired = [k for k, v in _token_store.items() if now - v.created_at > TOKEN_TTL_SECONDS]
    for key in expired:
        _token_store.pop(key, None)

    if len(_token_store) > MAX_TOKENS:
        oldest = sorted(_token_store.items(), key=lambda kv: kv[1].created_at)
        for key, _ in oldest[: len(_token_store) - MAX_TOKENS]:
            _token_store.pop(key, None)


def _register_token(
    url: str,
    filename: str,
    content_type: str,
    extra_urls: list[tuple[str, str]] | None = None,
    fallback_urls: list[str] | None = None,
) -> str:
    _cleanup_tokens()
    token = secrets.token_urlsafe(18)
    _token_store[token] = TokenEntry(
        url=url,
        filename=filename,
        content_type=content_type,
        created_at=time.time(),
        extra_urls=extra_urls,
        fallback_urls=fallback_urls,
    )
    return token


def _safe_filename(prefix: str, aweme_id: str, ext: str) -> str:
    clean_id = re.sub(r"[^a-zA-Z0-9_-]", "", aweme_id) or "douyin"
    clean_ext = re.sub(r"[^a-zA-Z0-9]", "", ext) or "mp4"
    return f"{prefix}_{clean_id}.{clean_ext}"


def _content_type_for_ext(ext: str) -> str:
    return {
        "mp4": "video/mp4",
        "mp3": "audio/mpeg",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
        "webp": "image/webp",
        "zip": "application/zip",
    }.get(ext.lower(), "application/octet-stream")


class ParseRequest(BaseModel):
    input: str


@app.api_route("/health", methods=["GET", "HEAD"])
@app.api_route("/api/health", methods=["GET", "HEAD"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/parse")
async def api_parse(body: ParseRequest, request: Request) -> dict[str, Any]:
    parse_limiter.check(_get_client_ip(request))
    try:
        result = await parse_douyin(body.input)
    except DouyinParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Đã xảy ra lỗi không mong muốn khi xử lý liên kết: {exc}",
        ) from exc

    def serialize_option(opt: MediaOption, prefix: str) -> dict[str, Any]:
        filename = _safe_filename(prefix, result.aweme_id, opt.ext)
        token = _register_token(
            url=opt.url,
            filename=filename,
            content_type=_content_type_for_ext(opt.ext),
        )
        return {
            "label": opt.label,
            "quality": opt.quality,
            "ext": opt.ext,
            "kind": opt.kind,
            "download_url": f"/api/download/{token}",
            "preview_url": f"/api/preview/{token}" if opt.kind == "image" else None,
        }

    cover_proxy_url = ""
    if result.cover_url:
        cover_token = _register_token(
            url=result.cover_url,
            filename=_safe_filename("cover", result.aweme_id, "jpg"),
            content_type="image/jpeg",
            fallback_urls=result.cover_fallback_urls or None,
        )
        cover_proxy_url = f"/api/preview/{cover_token}"

    avatar_proxy_url = ""
    if result.author_avatar:
        avatar_token = _register_token(
            url=result.author_avatar,
            filename=_safe_filename("avatar", result.aweme_id, "jpg"),
            content_type="image/jpeg",
        )
        avatar_proxy_url = f"/api/preview/{avatar_token}"

    video_options = [
        serialize_option(opt, f"snapdouyin_{opt.quality.lower()}")
        for opt in result.video_options
    ]

    audio_option = (
        serialize_option(result.audio_option, "snapdouyin_audio")
        if result.audio_option
        else None
    )

    images = [
        serialize_option(opt, f"snapdouyin_img{idx}")
        for idx, opt in enumerate(result.images, start=1)
    ]

    zip_download_url = None
    if len(result.images) >= 2:
        zip_entries = [
            (f"anh_{idx:02d}_{result.aweme_id}.jpg", img.url)
            for idx, img in enumerate(result.images, start=1)
        ]
        zip_token = _register_token(
            url="",
            filename=_safe_filename("snapdouyin_album", result.aweme_id, "zip"),
            content_type="application/zip",
            extra_urls=zip_entries,
        )
        zip_download_url = f"/api/download-zip/{zip_token}"

    return {
        "aweme_id": result.aweme_id,
        "media_type": result.media_type,
        "title": result.title,
        "author": {
            "name": result.author_name,
            "id": result.author_id,
            "avatar": avatar_proxy_url,
        },
        "cover_url": cover_proxy_url,
        "duration_sec": result.duration_sec,
        "stats": result.stats,
        "video_options": video_options,
        "audio_option": audio_option,
        "images": images,
        "zip_download_url": zip_download_url,
        "source": result.source,
    }


@app.get("/api/preview/{token}")
async def api_preview(token: str) -> Response:
    entry = _token_store.get(token)
    if not entry or not entry.url:
        raise HTTPException(status_code=404, detail="Liên kết xem trước đã hết hạn.")

    candidates = [entry.url] + list(entry.fallback_urls or [])
    header_variants = [
        {
            "User-Agent": MOBILE_UA,
            "Referer": "https://www.douyin.com/",
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        },
        {
            "User-Agent": MOBILE_UA,
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        },
    ]

    last_error: Exception | None = None
    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
        for candidate_url in candidates:
            for hdrs in header_variants:
                try:
                    upstream = await client.get(
                        candidate_url,
                        headers=hdrs,
                        follow_redirects=True,
                    )
                    if upstream.status_code == 200 and upstream.content:
                        media_type = upstream.headers.get("content-type", entry.content_type)
                        return Response(
                            content=upstream.content,
                            media_type=media_type,
                            headers={"Cache-Control": "public, max-age=1800"},
                        )
                except httpx.HTTPError as exc:
                    last_error = exc
                    break  # Network/TLS failure on this host -> try next CDN host

    raise HTTPException(status_code=502, detail=f"Không thể tải ảnh xem trước: {last_error or 'upstream rejected'}")


@app.get("/api/download/{token}")
async def api_download(token: str, request: Request) -> StreamingResponse:
    download_limiter.check(_get_client_ip(request))
    entry = _token_store.get(token)
    if not entry or not entry.url:
        raise HTTPException(
            status_code=404,
            detail="Liên kết tải xuống đã hết hạn. Vui lòng dán lại link Douyin.",
        )

    client = httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=15.0))
    try:
        req = client.build_request(
            "GET",
            entry.url,
            headers={
                "User-Agent": MOBILE_UA,
                "Accept": "*/*",
            },
        )
        upstream = await client.send(req, stream=True, follow_redirects=True)
        if upstream.status_code >= 400:
            await upstream.aclose()
            await client.aclose()
            raise HTTPException(
                status_code=502,
                detail=f"Máy chủ Douyin từ chối tải xuống (HTTP {upstream.status_code}).",
            )
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        await client.aclose()
        raise HTTPException(status_code=502, detail=f"Lỗi kết nối khi tải file: {exc}") from exc

    headers = {
        "Content-Disposition": f'attachment; filename="{entry.filename}"',
        "Cache-Control": "no-store",
    }
    content_length = upstream.headers.get("content-length")
    if content_length:
        headers["Content-Length"] = content_length

    content_type = upstream.headers.get("content-type") or entry.content_type

    async def stream_body():
        try:
            async for chunk in upstream.aiter_bytes(chunk_size=65536):
                yield chunk
        finally:
            await upstream.aclose()
            await client.aclose()

    return StreamingResponse(
        stream_body(),
        media_type=content_type,
        headers=headers,
    )


@app.get("/api/download-zip/{token}")
async def api_download_zip(token: str, request: Request) -> Response:
    download_limiter.check(_get_client_ip(request))
    entry = _token_store.get(token)
    if not entry or not entry.extra_urls:
        raise HTTPException(
            status_code=404,
            detail="Liên kết tải album ZIP đã hết hạn. Vui lòng dán lại link Douyin.",
        )

    async def fetch_image(client: httpx.AsyncClient, name: str, url: str) -> tuple[str, bytes | None]:
        try:
            resp = await client.get(url, headers={"User-Agent": MOBILE_UA}, follow_redirects=True)
            resp.raise_for_status()
            return name, resp.content
        except httpx.HTTPError:
            return name, None

    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
        fetched = await asyncio.gather(
            *(fetch_image(client, name, url) for name, url in entry.extra_urls)
        )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content in fetched:
            if content:
                zf.writestr(name, content)

    buf.seek(0)
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{entry.filename}"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/ads.txt", response_class=PlainTextResponse)
async def ads_txt() -> str:
    env_content = os.getenv("ADS_TXT_CONTENT", "").strip()
    if env_content:
        return env_content + "\n"
    ads_file = STATIC_DIR / "ads.txt"
    if ads_file.exists():
        return ads_file.read_text(encoding="utf-8")
    return ""


@app.get("/robots.txt", response_class=PlainTextResponse)
async def robots_txt(request: Request) -> str:
    site_url = _get_site_url(request)
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n\n"
        f"Sitemap: {site_url}/sitemap.xml\n"
    )


@app.get("/sitemap.xml")
async def sitemap_xml(request: Request) -> Response:
    site_url = _get_site_url(request)
    today = date.today().isoformat()
    pages = [
        ("/", "daily", "1.0"),
        ("/tai-video-tiktok-trung-quoc-khong-logo", "weekly", "0.95"),
        ("/tai-nhac-mp3-douyin", "weekly", "0.9"),
        ("/tai-anh-douyin", "weekly", "0.9"),
        ("/tai-video-douyin-tren-iphone", "weekly", "0.85"),
        ("/tai-video-douyin-tren-android", "weekly", "0.85"),
        ("/tai-video-douyin-tren-may-tinh", "weekly", "0.85"),
        ("/cach-lay-link-douyin", "weekly", "0.85"),
        ("/sua-loi-khong-tai-duoc-video-douyin", "weekly", "0.85"),
        ("/privacy", "monthly", "0.4"),
        ("/terms", "monthly", "0.4"),
        ("/dmca", "monthly", "0.4"),
    ]
    urls_xml = "\n".join(
        f"  <url>\n"
        f"    <loc>{site_url}{path}</loc>\n"
        f"    <lastmod>{today}</lastmod>\n"
        f"    <changefreq>{freq}</changefreq>\n"
        f"    <priority>{prio}</priority>\n"
        f"  </url>"
        for path, freq, prio in pages
    )
    xml_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls_xml}\n"
        "</urlset>\n"
    )
    return Response(content=xml_content, media_type="application/xml")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.api_route("/", methods=["GET", "HEAD"])
async def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/favicon.ico")
async def serve_favicon() -> FileResponse:
    return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")


@app.api_route("/tai-video-tiktok-trung-quoc-khong-logo", methods=["GET", "HEAD"])
async def serve_tiktok_cn_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "tai-video-tiktok-trung-quoc-khong-logo.html")


@app.api_route("/tai-nhac-mp3-douyin", methods=["GET", "HEAD"])
async def serve_mp3_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "tai-nhac-mp3-douyin.html")


@app.api_route("/tai-anh-douyin", methods=["GET", "HEAD"])
async def serve_photo_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "tai-anh-douyin.html")


@app.api_route("/tai-video-douyin-tren-iphone", methods=["GET", "HEAD"])
async def serve_iphone_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "tai-video-douyin-tren-iphone.html")


@app.api_route("/tai-video-douyin-tren-android", methods=["GET", "HEAD"])
async def serve_android_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "tai-video-douyin-tren-android.html")


@app.api_route("/tai-video-douyin-tren-may-tinh", methods=["GET", "HEAD"])
async def serve_pc_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "tai-video-douyin-tren-may-tinh.html")


@app.api_route("/cach-lay-link-douyin", methods=["GET", "HEAD"])
async def serve_copy_link_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "cach-lay-link-douyin.html")


@app.api_route("/sua-loi-khong-tai-duoc-video-douyin", methods=["GET", "HEAD"])
async def serve_troubleshoot_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "sua-loi-khong-tai-duoc-video-douyin.html")


@app.get("/privacy")
async def serve_privacy() -> FileResponse:
    return FileResponse(STATIC_DIR / "privacy.html")


@app.get("/terms")
async def serve_terms() -> FileResponse:
    return FileResponse(STATIC_DIR / "terms.html")


@app.get("/dmca")
async def serve_dmca() -> FileResponse:
    return FileResponse(STATIC_DIR / "dmca.html")
