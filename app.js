(() => {
  const stage = document.getElementById("h5Stage");
  const track = document.getElementById("pagesTrack");
  const pages = Array.from(document.querySelectorAll(".page"));
  const dots = Array.from(document.querySelectorAll(".page-dots .dot"));
  const swipeHint = document.getElementById("swipeHint");
  const pageCounter = document.getElementById("pageCounter");
  const musicBtn = document.getElementById("musicBtn");
  const bgmAudio = document.getElementById("bgmAudio");

  const TOTAL = pages.length;
  let currentIndex = 0;
  let isAnimating = false;
  let wheelLockTimer = null;

  /* ==================== 1. 四页上下自由翻页 ==================== */
  function goToPage(targetIndex, instant = false) {
    const next = Math.max(0, Math.min(TOTAL - 1, targetIndex));
    if (instant) {
      track.classList.add("is-dragging");
    } else {
      track.classList.remove("is-dragging");
    }

    currentIndex = next;
    track.style.transform = `translate3d(0, -${currentIndex * 100}%, 0)`;

    pages.forEach((p, idx) => {
      p.classList.toggle("is-active", idx === currentIndex);
    });
    dots.forEach((d, idx) => {
      d.classList.toggle("is-active", idx === currentIndex);
    });

    pageCounter.textContent = `${currentIndex + 1}/${TOTAL}`;
    swipeHint.classList.toggle("is-hidden", currentIndex === TOTAL - 1);

    if (!instant) {
      isAnimating = true;
      window.setTimeout(() => {
        isAnimating = false;
      }, 620);
    }
  }

  dots.forEach((dot) => {
    dot.addEventListener("click", () => {
      const idx = Number(dot.dataset.page);
      if (!Number.isNaN(idx)) goToPage(idx);
    });
  });

  swipeHint.addEventListener("click", () => {
    if (currentIndex < TOTAL - 1) goToPage(currentIndex + 1);
  });

  // 触屏 + 鼠标拖拽上下自由滑动
  let dragStartY = 0;
  let dragDeltaY = 0;
  let dragStartTime = 0;
  let isDragging = false;

  function onPointerDown(clientY) {
    if (isAnimating) return;
    isDragging = true;
    dragStartY = clientY;
    dragDeltaY = 0;
    dragStartTime = performance.now();
    track.classList.add("is-dragging");
  }

  function onPointerMove(clientY) {
    if (!isDragging) return;
    const stageH = stage.clientHeight || window.innerHeight;
    let delta = clientY - dragStartY;

    // 边界阻尼
    if ((currentIndex === 0 && delta > 0) || (currentIndex === TOTAL - 1 && delta < 0)) {
      delta *= 0.28;
    }

    dragDeltaY = delta;
    const basePct = -currentIndex * 100;
    const offsetPct = (delta / stageH) * 100;
    track.style.transform = `translate3d(0, ${basePct + offsetPct}%, 0)`;
  }

  function onPointerUp() {
    if (!isDragging) return;
    isDragging = false;
    track.classList.remove("is-dragging");

    const stageH = stage.clientHeight || window.innerHeight;
    const elapsed = Math.max(1, performance.now() - dragStartTime);
    const velocity = Math.abs(dragDeltaY) / elapsed;
    const threshold = stageH * 0.12;

    if (dragDeltaY < -threshold || (dragDeltaY < -28 && velocity > 0.35)) {
      goToPage(currentIndex + 1);
    } else if (dragDeltaY > threshold || (dragDeltaY > 28 && velocity > 0.35)) {
      goToPage(currentIndex - 1);
    } else {
      goToPage(currentIndex);
    }
  }

  stage.addEventListener("touchstart", (e) => {
    if (e.target.closest("button")) return;
    unlockAudioOnce();
    onPointerDown(e.touches[0].clientY);
  }, { passive: true });

  stage.addEventListener("touchmove", (e) => {
    if (!isDragging) return;
    e.preventDefault();
    onPointerMove(e.touches[0].clientY);
  }, { passive: false });

  stage.addEventListener("touchend", () => {
    onPointerUp();
  }, { passive: true });

  stage.addEventListener("mousedown", (e) => {
    if (e.button !== 0 || e.target.closest("button")) return;
    unlockAudioOnce();
    onPointerDown(e.clientY);
  });

  window.addEventListener("mousemove", (e) => {
    if (!isDragging) return;
    onPointerMove(e.clientY);
  });

  window.addEventListener("mouseup", () => {
    if (!isDragging) return;
    onPointerUp();
  });

  // 鼠标滚轮翻页
  window.addEventListener("wheel", (e) => {
    unlockAudioOnce();
    if (isAnimating || wheelLockTimer) return;
    if (Math.abs(e.deltaY) < 18) return;

    if (e.deltaY > 0 && currentIndex < TOTAL - 1) {
      goToPage(currentIndex + 1);
    } else if (e.deltaY < 0 && currentIndex > 0) {
      goToPage(currentIndex - 1);
    }

    wheelLockTimer = window.setTimeout(() => {
      wheelLockTimer = null;
    }, 680);
  }, { passive: true });

  // 键盘上下键翻页
  window.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "PageDown" || e.key === " ") {
      e.preventDefault();
      unlockAudioOnce();
      goToPage(currentIndex + 1);
    } else if (e.key === "ArrowUp" || e.key === "PageUp") {
      e.preventDefault();
      unlockAudioOnce();
      goToPage(currentIndex - 1);
    }
  });

  /* ==================== 2. 背景音乐控制（默认常开循环，仅手动可关闭） ==================== */
  let userManuallyClosed = false;

  function syncMusicUI() {
    const active = !userManuallyClosed;
    musicBtn.classList.toggle("is-playing", active);
    musicBtn.setAttribute("aria-pressed", String(active));
  }

  function ensurePlaying() {
    if (userManuallyClosed || !bgmAudio) return;
    bgmAudio.loop = true;
    bgmAudio.muted = false;
    bgmAudio.volume = 0.9;
    syncMusicUI();

    if (!bgmAudio.paused) return;
    const playPromise = bgmAudio.play();
    if (playPromise && typeof playPromise.catch === "function") {
      playPromise.catch(() => {
        // 保持默认开启状态，等待浏览器首次交互放行后自动无缝续播
      });
    }
  }

  // 仅点击右上角音乐按钮才允许手动关闭/重新开启
  musicBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    if (!userManuallyClosed) {
      userManuallyClosed = true;
      bgmAudio.pause();
      syncMusicUI();
    } else {
      userManuallyClosed = false;
      syncMusicUI();
      ensurePlaying();
    }
  });

  // 循环兜底：防止部分移动端 WebView 的 loop 属性偶发停播
  bgmAudio.addEventListener("ended", () => {
    if (!userManuallyClosed) {
      bgmAudio.currentTime = 0;
      ensurePlaying();
    }
  });

  bgmAudio.addEventListener("canplay", ensurePlaying);
  bgmAudio.addEventListener("loadeddata", ensurePlaying);

  // 前后台切换恢复自动续播（除非用户手动关闭过）
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && !userManuallyClosed) {
      ensurePlaying();
    }
  });
  window.addEventListener("pageshow", ensurePlaying);
  window.addEventListener("focus", ensurePlaying);

  // 全场景手势自动唤醒（排除音乐按钮自身，避免冲突）
  ["touchstart", "touchend", "touchmove", "pointerdown", "mousedown", "click", "keydown", "wheel"].forEach((evt) => {
    document.addEventListener(evt, (e) => {
      if (userManuallyClosed) return;
      if (e.target && typeof e.target.closest === "function" && e.target.closest(".music-control")) {
        return;
      }
      if (bgmAudio.paused) {
        ensurePlaying();
      }
    }, { passive: true, capture: true });
  });

  // 微信 / 企业微信内置浏览器零点击自动起播
  function triggerWeixinAutoPlay() {
    if (userManuallyClosed) return;
    if (window.WeixinJSBridge && typeof window.WeixinJSBridge.invoke === "function") {
      window.WeixinJSBridge.invoke("getNetworkType", {}, () => {
        ensurePlaying();
      });
    } else {
      ensurePlaying();
    }
  }

  document.addEventListener("WeixinJSBridgeReady", triggerWeixinAutoPlay, false);
  document.addEventListener("YixinJSBridgeReady", triggerWeixinAutoPlay, false);
  window.addEventListener("DOMContentLoaded", triggerWeixinAutoPlay);
  window.addEventListener("load", triggerWeixinAutoPlay);
  syncMusicUI();
  triggerWeixinAutoPlay();

  /* ==================== 3. 全局双层雪花动效 Canvas ==================== */
  const canvas = document.getElementById("snowCanvas");
  const ctx = canvas.getContext("2d");

  let cw = 0;
  let ch = 0;
  let dpr = 1;
  let flakes = [];
  let bokehs = [];

  function resizeCanvas() {
    const rect = stage.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    cw = Math.max(1, Math.floor(rect.width));
    ch = Math.max(1, Math.floor(rect.height));
    canvas.width = Math.floor(cw * dpr);
    canvas.height = Math.floor(ch * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function createFlake(randomY = true) {
    return {
      x: Math.random() * cw,
      y: randomY ? Math.random() * ch : -12 - Math.random() * 40,
      rx: 1.1 + Math.random() * 2.1,
      ry: 0.7 + Math.random() * 1.1,
      vy: 0.35 + Math.random() * 0.75,
      vx: -0.25 + Math.random() * 0.55,
      angle: Math.random() * Math.PI * 2,
      spin: (Math.random() - 0.5) * 0.025,
      phase: Math.random() * Math.PI * 2,
      alpha: 0.55 + Math.random() * 0.42
    };
  }

  function createBokeh(randomY = true) {
    // 集中在下半部暖橘霞光与雪山区域，少量分布在中上部
    const yStart = randomY
      ? ch * (0.35 + Math.random() * 0.65)
      : ch * (0.28 + Math.random() * 0.25);
    return {
      x: Math.random() * cw,
      y: yStart,
      r: 2.0 + Math.random() * 4.4,
      vy: 0.16 + Math.random() * 0.38,
      vx: (Math.random() - 0.5) * 0.28,
      phase: Math.random() * Math.PI * 2,
      baseAlpha: 0.28 + Math.random() * 0.42
    };
  }

  function initParticles() {
    resizeCanvas();
    const flakeCount = Math.max(42, Math.min(72, Math.round((cw * ch) / 5600)));
    const bokehCount = Math.max(24, Math.min(44, Math.round((cw * ch) / 9200)));
    flakes = Array.from({ length: flakeCount }, () => createFlake(true));
    bokehs = Array.from({ length: bokehCount }, () => createBokeh(true));
  }

  let tick = 0;
  function renderSnow() {
    tick += 0.014;
    ctx.clearRect(0, 0, cw, ch);

    // 层 1：夜空与前景飘落细雪瓣
    for (let i = 0; i < flakes.length; i++) {
      const f = flakes[i];
      f.y += f.vy;
      f.x += f.vx + Math.sin(tick + f.phase) * 0.32;
      f.angle += f.spin;

      if (f.y > ch + 14) {
        flakes[i] = createFlake(false);
        continue;
      }
      if (f.x < -12) f.x = cw + 10;
      if (f.x > cw + 12) f.x = -10;

      ctx.save();
      ctx.translate(f.x, f.y);
      ctx.rotate(f.angle);
      ctx.fillStyle = `rgba(255, 253, 248, ${f.alpha.toFixed(2)})`;
      ctx.beginPath();
      ctx.ellipse(0, 0, f.rx, f.ry, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // 层 2：中下部暖光柔焦雪点
    for (let i = 0; i < bokehs.length; i++) {
      const b = bokehs[i];
      b.y += b.vy;
      b.x += b.vx + Math.cos(tick * 0.8 + b.phase) * 0.2;

      if (b.y > ch + 16) {
        bokehs[i] = createBokeh(false);
        continue;
      }
      if (b.x < -16) b.x = cw + 14;
      if (b.x > cw + 16) b.x = -14;

      const shimmer = 0.72 + 0.28 * Math.sin(tick * 1.6 + b.phase);
      const a = b.baseAlpha * shimmer;

      const grad = ctx.createRadialGradient(b.x, b.y, 0, b.x, b.y, b.r * 1.6);
      grad.addColorStop(0, `rgba(255, 252, 244, ${Math.min(1, a * 1.15).toFixed(2)})`);
      grad.addColorStop(0.55, `rgba(255, 248, 232, ${(a * 0.45).toFixed(2)})`);
      grad.addColorStop(1, "rgba(255, 248, 232, 0)");

      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(b.x, b.y, b.r * 1.6, 0, Math.PI * 2);
      ctx.fill();
    }

    window.requestAnimationFrame(renderSnow);
  }

  initParticles();
  renderSnow();

  let resizeTimer = null;
  window.addEventListener("resize", () => {
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(resizeCanvas, 120);
  });

  goToPage(0, true);
})();
