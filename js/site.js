/*
 * dendenpages · Quiet Editorial Interactivity
 * Zero-dependency enhancement:
 *  - Day / Night theme toggle (remembers choice, rotates Decagonal Seal by 36°)
 *  - Decagonal Golden Seal SVG renderer (10 × 36°–72°–72° golden triangles)
 *  - Hairline reading progress bar & back-to-top ink control
 *  - Auto collapsible Table of Contents & § heading self-anchors on articles
 *  - One-click code block copy & RSS URL copy with gentle toast
 */
(function () {
  "use strict";

  var STORAGE_KEY = "dendenpages-theme";
  var sealAngle = 0;

  /* ---------- 1. Render 10-Petal Decagonal Golden Seal ---------- */
  function renderDecagonalSeal(svg) {
    if (!svg || svg.dataset.rendered) return;
    svg.dataset.rendered = "1";
    var ns = "http://www.w3.org/2000/svg";
    var R = 44;
    var rInner = 4.5;
    for (var i = 0; i < 10; i++) {
      var a1 = ((i * 36 - 90) * Math.PI) / 180;
      var a2 = (((i + 1) * 36 - 90) * Math.PI) / 180;
      var aMid = (((i + 0.5) * 36 - 90) * Math.PI) / 180;
      var x0 = (Math.cos(aMid) * rInner).toFixed(2);
      var y0 = (Math.sin(aMid) * rInner).toFixed(2);
      var x1 = (Math.cos(a1) * R).toFixed(2);
      var y1 = (Math.sin(a1) * R).toFixed(2);
      var x2 = (Math.cos(a2) * R).toFixed(2);
      var y2 = (Math.sin(a2) * R).toFixed(2);

      var poly = document.createElementNS(ns, "polygon");
      poly.setAttribute("points", x0 + "," + y0 + " " + x1 + "," + y1 + " " + x2 + "," + y2);
      poly.setAttribute("fill", "var(--color-accent)");
      /* Subtle alternating luminance (1.5–3% calm rest contrast per Mei_me_dan) */
      poly.setAttribute("fill-opacity", i % 2 === 0 ? "0.92" : "0.78");
      poly.setAttribute("stroke", "var(--color-background)");
      poly.setAttribute("stroke-width", "1.1");
      poly.setAttribute("stroke-linejoin", "round");
      svg.appendChild(poly);
    }
  }

  /* ---------- 2. Toast Feedback ---------- */
  var toastTimer = null;
  function showToast(msg) {
    var toast = document.getElementById("site-toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "site-toast";
      toast.setAttribute("role", "status");
      toast.setAttribute("aria-live", "polite");
      document.body.appendChild(toast);
    }
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toast.classList.remove("show");
    }, 2000);
  }

  function copyText(text, successMsg) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        showToast(successMsg);
      }).catch(function () {
        fallbackCopy(text, successMsg);
      });
    } else {
      fallbackCopy(text, successMsg);
    }
  }

  function fallbackCopy(text, successMsg) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
      showToast(successMsg);
    } catch (_) {}
    document.body.removeChild(ta);
  }

  /* ---------- 3. Theme Toggle (Day / Night) ---------- */
  function getPreferredTheme() {
    try {
      var saved = localStorage.getItem(STORAGE_KEY);
      if (saved === "light" || saved === "dark") return saved;
    } catch (_) {}
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    var btns = document.querySelectorAll("[data-theme-toggle]");
    btns.forEach(function (btn) {
      btn.textContent = theme === "dark" ? "日间" : "夜间";
      btn.setAttribute("aria-label", theme === "dark" ? "切换到日间宣纸模式" : "切换到夜间护眼模式");
      btn.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
    });
  }

  function initTheme() {
    applyTheme(getPreferredTheme());
    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var cur = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
        var next = cur === "dark" ? "light" : "dark";
        applyTheme(next);
        try { localStorage.setItem(STORAGE_KEY, next); } catch (_) {}
        /* Rotate all golden seals by 36° (golden triangle step) */
        sealAngle += 36;
        document.querySelectorAll("[data-decagonal-seal]").forEach(function (s) {
          s.style.transform = "rotate(" + sealAngle + "deg)";
        });
      });
    });
  }

  /* ---------- 4. Article Reading Progress & Back-to-Top ---------- */
  function initScrollControls() {
    var progress = document.getElementById("reading-progress");
    var topBtn = document.getElementById("back-to-top");
    var article = document.querySelector("article.post");

    if (article && !progress) {
      progress = document.createElement("div");
      progress.id = "reading-progress";
      progress.setAttribute("aria-hidden", "true");
      document.body.appendChild(progress);
    }

    if (article && !topBtn) {
      topBtn = document.createElement("button");
      topBtn.id = "back-to-top";
      topBtn.type = "button";
      topBtn.textContent = "↑ 回顶";
      topBtn.setAttribute("aria-label", "回到页面顶部");
      topBtn.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
      document.body.appendChild(topBtn);
    }

    if (!progress && !topBtn) return;

    var ticking = false;
    function onScroll() {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        var docH = document.documentElement.scrollHeight - window.innerHeight;
        var y = window.scrollY || window.pageYOffset;
        if (progress && docH > 0) {
          var pct = Math.max(0, Math.min(100, (y / docH) * 100));
          progress.style.width = pct.toFixed(2) + "%";
        }
        if (topBtn) {
          if (y > 560) topBtn.classList.add("visible");
          else topBtn.classList.remove("visible");
        }
        ticking = false;
      });
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* ---------- 5. Auto Collapsible TOC & § Section Anchors ---------- */
  function initArticleEnhancements() {
    var article = document.querySelector("article.post");
    if (!article) return;

    var headings = Array.prototype.slice.call(article.querySelectorAll("h2[id], h3[id], h4[id]"));
    if (headings.length >= 3) {
      /* Add § self-anchor links */
      headings.forEach(function (h) {
        if (h.querySelector(".heading-anchor")) return;
        var a = document.createElement("a");
        a.className = "heading-anchor";
        a.href = "#" + h.id;
        a.textContent = "§";
        a.setAttribute("aria-label", "复制本节链接：" + h.textContent.trim());
        a.addEventListener("click", function (ev) {
          ev.preventDefault();
          var url = window.location.origin + window.location.pathname + "#" + h.id;
          history.replaceState(null, "", "#" + h.id);
          copyText(url, "已复制本节链接");
        });
        h.insertBefore(a, h.firstChild);
      });

      /* Populate collapsible TOC container if present */
      var tocSlot = document.getElementById("auto-toc");
      if (tocSlot) {
        var details = document.createElement("details");
        details.className = "article-toc";
        var summary = document.createElement("summary");
        summary.textContent = "目录 · 共 " + headings.length + " 节";
        details.appendChild(summary);

        var nav = document.createElement("nav");
        nav.setAttribute("aria-label", "文章目录");
        var ol = document.createElement("ol");
        headings.forEach(function (h) {
          var li = document.createElement("li");
          li.className = "toc-" + h.tagName.toLowerCase();
          var link = document.createElement("a");
          link.href = "#" + h.id;
          /* Strip the § anchor text we prepended */
          link.textContent = h.textContent.replace(/^§\s*/, "").trim();
          li.appendChild(link);
          ol.appendChild(li);
        });
        nav.appendChild(ol);
        details.appendChild(nav);
        tocSlot.appendChild(details);
      }
    }

    /* Code block copy buttons */
    article.querySelectorAll("pre").forEach(function (pre) {
      if (pre.parentElement && pre.parentElement.classList.contains("code-block-wrap")) return;
      var wrap = document.createElement("div");
      wrap.className = "code-block-wrap";
      pre.parentNode.insertBefore(wrap, pre);
      wrap.appendChild(pre);

      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "code-copy-btn";
      btn.textContent = "复制";
      btn.addEventListener("click", function () {
        var code = pre.querySelector("code");
        var text = code ? code.textContent : pre.textContent;
        copyText(text, "代码已复制");
        btn.textContent = "已复制";
        btn.classList.add("copied");
        setTimeout(function () {
          btn.textContent = "复制";
          btn.classList.remove("copied");
        }, 1600);
      });
      wrap.appendChild(btn);
    });
  }

  /* ---------- 6. RSS Copy Button & Interactive Hero Seal ---------- */
  function initCopyTriggers() {
    document.querySelectorAll("[data-copy-text]").forEach(function (el) {
      el.addEventListener("click", function () {
        copyText(el.getAttribute("data-copy-text"), el.getAttribute("data-copy-msg") || "已复制链接");
      });
    });

    document.querySelectorAll(".hero-seal").forEach(function (seal) {
      seal.addEventListener("click", function () {
        sealAngle += 36;
        seal.style.transform = "rotate(" + sealAngle + "deg)";
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-decagonal-seal]").forEach(renderDecagonalSeal);
    initTheme();
    initScrollControls();
    initArticleEnhancements();
    initCopyTriggers();
  });
})();
