/**
 * SnapDouyin Centralized Ad Manager
 * ---------------------------------
 * Chỉ cần dán mã quảng cáo (Adsterra / Monetag / Google AdSense) vào 1 file duy nhất này
 * là tự động áp dụng đồng bộ cho toàn bộ các trang trên snapdouyin.vn.
 *
 * Cách bật quảng cáo:
 * 1. Đổi `enabled: false` thành `enabled: true`.
 * 2. Dán đoạn mã banner (HTML / <script>) vào vị trí muốn hiển thị:
 *    - `top`    : Banner ngang gọn ngay dưới khung dán link (hiển thị trên mọi trang)
 *    - `result` : Khung quảng cáo ngay dưới nút tải kết quả (tỷ lệ xem/click cao nhất)
 *    - `bottom` : Banner gọn phía trên chân trang
 * 3. (Nếu dùng AdSense hoặc mạng cần script chung trong <head>) thêm URL script vào `globalScripts`.
 */
(() => {
  const AD_CONFIG = {
    enabled: true,
    showLabel: true,
    labelText: "Quảng cáo",
    globalScripts: [
      // Ví dụ Google AdSense:
      // { src: "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-XXXXXXXXXXXXXXXX", async: true, crossOrigin: "anonymous" }
    ],
    slots: {
      // Adsterra NativeBanner_1 (4:1 responsive, Adult ads OFF, no Popunder)
      top: '<script async fetchpriority="high" data-cfasync="false" src="https://bicea.org/21/82457cf5a64641496fff189729bf02a2"></script><div id="container-82457cf5a64641496fff189729bf02a2"></div>',
      result: "",
      bottom: "",
    },
  };

  // Expose config for debugging in console if needed
  window.SNAPDOUYIN_ADS = AD_CONFIG;

  if (!AD_CONFIG.enabled) {
    return;
  }

  function injectGlobalScripts() {
    if (!Array.isArray(AD_CONFIG.globalScripts)) return;
    AD_CONFIG.globalScripts.forEach((cfg) => {
      if (!cfg || !cfg.src) return;
      if (document.querySelector(`script[src="${cfg.src}"]`)) return;
      const s = document.createElement("script");
      s.src = cfg.src;
      if (cfg.async !== false) s.async = true;
      if (cfg.crossOrigin) s.crossOrigin = cfg.crossOrigin;
      if (cfg.attributes && typeof cfg.attributes === "object") {
        Object.entries(cfg.attributes).forEach(([k, v]) => s.setAttribute(k, String(v)));
      }
      document.head.appendChild(s);
    });
  }

  /**
   * Injects HTML including executable <script> tags (works with Adsterra atOptions,
   * Monetag banners, and Google AdSense <ins> + push snippets).
   */
  function mountSnippet(container, html) {
    const temp = document.createElement("div");
    temp.innerHTML = html.trim();

    const scripts = [];
    Array.from(temp.childNodes).forEach((node) => {
      if (node.nodeName === "SCRIPT") {
        scripts.push(node);
      } else {
        container.appendChild(node);
      }
    });

    scripts.forEach((oldScript) => {
      const newScript = document.createElement("script");
      Array.from(oldScript.attributes).forEach((attr) => {
        newScript.setAttribute(attr.name, attr.value);
      });
      if (oldScript.textContent) {
        newScript.textContent = oldScript.textContent;
      }
      container.appendChild(newScript);
    });
  }

  function initSlots() {
    injectGlobalScripts();
    const elements = document.querySelectorAll("[data-ad-slot]");
    elements.forEach((el) => {
      const slotName = el.getAttribute("data-ad-slot");
      const snippet = slotName && AD_CONFIG.slots[slotName];
      if (!snippet || !snippet.trim()) {
        return;
      }

      el.innerHTML = "";
      if (AD_CONFIG.showLabel) {
        const label = document.createElement("div");
        label.className = "ad-label";
        label.textContent = AD_CONFIG.labelText;
        el.appendChild(label);
      }

      const body = document.createElement("div");
      body.className = "ad-inner";
      el.appendChild(body);
      mountSnippet(body, snippet);
      el.classList.add("ad-slot-active");
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initSlots, { once: true });
  } else {
    initSlots();
  }
})();
