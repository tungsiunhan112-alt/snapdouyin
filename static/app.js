(() => {
  const form = document.getElementById("download-form");
  const input = document.getElementById("douyin-input");
  const pasteBtn = document.getElementById("paste-btn");
  const clearBtn = document.getElementById("clear-btn");
  const submitBtn = document.getElementById("submit-btn");
  const submitLabel = submitBtn.querySelector(".btn-label");
  const spinner = submitBtn.querySelector(".spinner");

  const errorBox = document.getElementById("error-box");
  const errorMsg = document.getElementById("error-message");

  const resultSection = document.getElementById("result-section");
  const resultCover = document.getElementById("result-cover");
  const resultBadge = document.getElementById("result-badge");
  const authorAvatar = document.getElementById("author-avatar");
  const authorName = document.getElementById("author-name");
  const authorId = document.getElementById("author-id");
  const resultTitle = document.getElementById("result-title");
  const resultStats = document.getElementById("result-stats");
  const downloadActions = document.getElementById("download-actions");
  const resetBtn = document.getElementById("reset-btn");

  const gallerySection = document.getElementById("gallery-section");
  const galleryCount = document.getElementById("gallery-count");
  const zipDownloadBtn = document.getElementById("zip-download-btn");
  const galleryGrid = document.getElementById("gallery-grid");

  const toastEl = document.getElementById("toast");
  let toastTimer = null;

  function showToast(message) {
    toastEl.textContent = message;
    toastEl.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toastEl.classList.add("hidden");
    }, 3000);
  }

  function showError(message) {
    errorMsg.textContent = message;
    errorBox.classList.remove("hidden");
  }

  function hideError() {
    errorBox.classList.add("hidden");
    errorMsg.textContent = "";
  }

  function setLoading(isLoading) {
    submitBtn.disabled = isLoading;
    submitLabel.textContent = isLoading ? "Đang xử lý..." : "Tải xuống";
    spinner.classList.toggle("hidden", !isLoading);
  }

  function syncInputButtons() {
    const hasText = input.value.trim().length > 0;
    clearBtn.classList.toggle("hidden", !hasText);
    pasteBtn.classList.toggle("hidden", hasText);
  }

  function formatNumber(num) {
    if (!num) return "0";
    if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(1)}M`;
    if (num >= 1_000) return `${(num / 1_000).toFixed(1)}K`;
    return String(num);
  }

  function formatDuration(seconds) {
    if (!seconds || seconds <= 0) return "";
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${String(secs).padStart(2, "0")}`;
  }

  function createDownloadLink(opt, variantClass) {
    const a = document.createElement("a");
    a.href = opt.download_url;
    a.className = `dl-btn ${variantClass}`;
    a.setAttribute("download", "");
    a.innerHTML = `
      <span>${escapeHtml(opt.label)}</span>
      <span class="dl-tag">${escapeHtml(opt.quality || opt.ext.toUpperCase())}</span>
    `;
    a.addEventListener("click", () => {
      if (typeof window.gtag === "function") {
        window.gtag("event", "douyin_download", {
          media_kind: opt.kind || opt.ext || "file",
          quality: opt.quality || opt.ext || "unknown",
        });
      }
      showToast("Đang bắt đầu tải tệp xuống máy của bạn...");
    });
    return a;
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderResult(data) {
    // Cover & badge
    const thumbWrap = resultCover.parentElement;
    if (thumbWrap) thumbWrap.classList.remove("thumb-fallback");
    resultCover.onerror = () => {
      if (thumbWrap) thumbWrap.classList.add("thumb-fallback");
    };
    resultCover.src = data.cover_url || "";
    resultCover.alt = data.title || "Ảnh bìa Douyin";

    if (data.media_type === "images") {
      resultBadge.textContent = `Album · ${data.images.length} ảnh`;
    } else {
      const dur = formatDuration(data.duration_sec);
      resultBadge.textContent = dur ? `Video · ${dur}` : "Video MP4";
    }

    // Author
    const author = data.author || {};
    authorName.textContent = author.name || "Tác giả Douyin";
    authorId.textContent = author.id ? `@${author.id}` : `ID: ${data.aweme_id}`;

    if (author.avatar) {
      authorAvatar.src = author.avatar;
      authorAvatar.classList.remove("hidden");
    } else {
      authorAvatar.classList.add("hidden");
    }

    // Title
    resultTitle.textContent = data.title || `Video Douyin #${data.aweme_id}`;

    // Stats
    resultStats.innerHTML = "";
    const stats = data.stats || {};
    const statItems = [
      { icon: "♥", label: "Thích", value: stats.likes },
      { icon: "💬", label: "Bình luận", value: stats.comments },
      { icon: "↗", label: "Chia sẻ", value: stats.shares },
    ];
    for (const st of statItems) {
      if (st.value > 0) {
        const pill = document.createElement("span");
        pill.className = "stat-pill";
        pill.textContent = `${st.icon} ${formatNumber(st.value)}`;
        pill.title = st.label;
        resultStats.appendChild(pill);
      }
    }

    // Download action buttons
    downloadActions.innerHTML = "";
    if (Array.isArray(data.video_options)) {
      data.video_options.forEach((opt, idx) => {
        const variant = idx === 0 ? "dl-btn-primary" : "dl-btn-secondary";
        downloadActions.appendChild(createDownloadLink(opt, variant));
      });
    }

    if (data.media_type === "images" && data.zip_download_url) {
      const zipBtn = document.createElement("a");
      zipBtn.href = data.zip_download_url;
      zipBtn.className = "dl-btn dl-btn-primary";
      zipBtn.setAttribute("download", "");
      zipBtn.innerHTML = `
        <span>Tải trọn bộ ${data.images.length} ảnh (File ZIP)</span>
        <span class="dl-tag">ZIP</span>
      `;
      zipBtn.addEventListener("click", () => {
        showToast("Đang đóng gói và tải album ảnh (.ZIP)...");
      });
      downloadActions.appendChild(zipBtn);
    }

    if (data.audio_option) {
      downloadActions.appendChild(createDownloadLink(data.audio_option, "dl-btn-audio"));
    }

    // Photo gallery for slideshow posts
    if (data.media_type === "images" && Array.isArray(data.images) && data.images.length > 0) {
      galleryCount.textContent = String(data.images.length);
      if (data.zip_download_url) {
        zipDownloadBtn.href = data.zip_download_url;
        zipDownloadBtn.classList.remove("hidden");
      } else {
        zipDownloadBtn.classList.add("hidden");
      }

      galleryGrid.innerHTML = "";
      data.images.forEach((img, index) => {
        const card = document.createElement("div");
        card.className = "gallery-item";
        card.innerHTML = `
          <img src="${escapeHtml(img.preview_url || img.download_url)}" alt="Ảnh ${index + 1}" loading="lazy" />
          <a href="${escapeHtml(img.download_url)}" download>Tải ảnh #${index + 1}</a>
        `;
        galleryGrid.appendChild(card);
      });

      gallerySection.classList.remove("hidden");
    } else {
      gallerySection.classList.add("hidden");
      galleryGrid.innerHTML = "";
    }

    resultSection.classList.remove("hidden");
    resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // Paste button
  pasteBtn.addEventListener("click", async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        input.value = text.trim();
        syncInputButtons();
        hideError();
        showToast("Đã dán nội dung từ bộ nhớ tạm!");
      } else {
        showToast("Bộ nhớ tạm đang trống.");
      }
    } catch {
      input.focus();
      showToast("Hãy nhấn Ctrl+V để dán link Douyin.");
    }
  });

  // Clear button
  clearBtn.addEventListener("click", () => {
    input.value = "";
    syncInputButtons();
    hideError();
    input.focus();
  });

  input.addEventListener("input", () => {
    syncInputButtons();
    hideError();
  });

  resetBtn.addEventListener("click", () => {
    resultSection.classList.add("hidden");
    input.value = "";
    syncInputButtons();
    hideError();
    window.scrollTo({ top: 0, behavior: "smooth" });
    input.focus();
  });

  // Form submit
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const rawValue = input.value.trim();
    if (!rawValue) {
      showError("Vui lòng dán link hoặc nội dung chia sẻ từ Douyin.");
      input.focus();
      return;
    }

    hideError();
    setLoading(true);

    try {
      const response = await fetch("/api/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ input: rawValue }),
      });

      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload.detail || "Không thể xử lý liên kết Douyin này.");
      }

      renderResult(payload);
    } catch (err) {
      resultSection.classList.add("hidden");
      showError(err.message || "Có lỗi kết nối tới máy chủ. Vui lòng thử lại.");
    } finally {
      setLoading(false);
    }
  });

  syncInputButtons();
})();
