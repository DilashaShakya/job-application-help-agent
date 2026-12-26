import { useEffect, useRef } from "react";

const SIM_W = 200;
const SIM_H = 120;
const DAMPING = 0.962;
const MAX_HEIGHT = 240;

function coverRect(imgW, imgH, viewW, viewH) {
  const scale = Math.max(viewW / imgW, viewH / imgH);
  const w = imgW * scale;
  const h = imgH * scale;
  return {
    x: (viewW - w) / 2,
    y: (viewH - h) / 2,
    w,
    h,
  };
}

function clampHeight(value) {
  if (!Number.isFinite(value)) return 0;
  return Math.max(-MAX_HEIGHT, Math.min(MAX_HEIGHT, value));
}

export default function WaterBackground() {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d", { alpha: false });
    const image = new Image();
    let heights = new Float32Array(SIM_W * SIM_H);
    let prior = new Float32Array(SIM_W * SIM_H);
    const source = document.createElement("canvas");
    const sourceCtx = source.getContext("2d", { willReadFrequently: true });
    const warped = document.createElement("canvas");
    const warpedCtx = warped.getContext("2d");

    let frame = 0;
    let running = true;
    let viewW = 0;
    let viewH = 0;
    let lastDrop = 0;
    let imageReady = false;
    let cover = { x: 0, y: 0, w: 0, h: 0 };

    function drawStill() {
      if (!imageReady || !viewW || !viewH) return;
      ctx.drawImage(image, cover.x, cover.y, cover.w, cover.h);
    }

    function paintSource() {
      if (!imageReady || !source.width || !source.height) return;
      const rect = coverRect(image.naturalWidth, image.naturalHeight, source.width, source.height);
      sourceCtx.drawImage(image, rect.x, rect.y, rect.w, rect.h);
    }

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      viewW = Math.max(1, window.innerWidth);
      viewH = Math.max(1, window.innerHeight);
      const bitmapW = Math.max(1, Math.round(viewW * dpr));
      const bitmapH = Math.max(1, Math.round(viewH * dpr));
      if (canvas.width !== bitmapW || canvas.height !== bitmapH) {
        canvas.width = bitmapW;
        canvas.height = bitmapH;
      }
      canvas.style.width = "100%";
      canvas.style.height = "100%";
      ctx.setTransform(bitmapW / viewW, 0, 0, bitmapH / viewH, 0, 0);

      source.width = Math.max(520, Math.floor(viewW * 0.62));
      source.height = Math.max(320, Math.floor(viewH * 0.62));
      warped.width = source.width;
      warped.height = source.height;

      if (imageReady) {
        cover = coverRect(image.naturalWidth, image.naturalHeight, viewW, viewH);
        paintSource();
        drawStill();
      }
    }

    function splash(clientX, clientY, strength = 520) {
      const x = Math.floor((clientX / Math.max(viewW, 1)) * SIM_W);
      const y = Math.floor((clientY / Math.max(viewH, 1)) * SIM_H);
      for (let dy = -4; dy <= 4; dy += 1) {
        for (let dx = -4; dx <= 4; dx += 1) {
          const nx = x + dx;
          const ny = y + dy;
          if (nx < 1 || ny < 1 || nx >= SIM_W - 1 || ny >= SIM_H - 1) continue;
          const dist = Math.sqrt(dx * dx + dy * dy);
          if (dist > 4) continue;
          const i = ny * SIM_W + nx;
          heights[i] = clampHeight(heights[i] + strength * (1 - dist / 4));
        }
      }
    }

    function settleEdges(buf) {
      for (let x = 0; x < SIM_W; x += 1) {
        buf[x] = buf[SIM_W + x];
        buf[(SIM_H - 1) * SIM_W + x] = buf[(SIM_H - 2) * SIM_W + x];
      }
      for (let y = 0; y < SIM_H; y += 1) {
        buf[y * SIM_W] = buf[y * SIM_W + 1];
        buf[y * SIM_W + SIM_W - 1] = buf[y * SIM_W + SIM_W - 2];
      }
    }

    function stepWater() {
      for (let y = 1; y < SIM_H - 1; y += 1) {
        for (let x = 1; x < SIM_W - 1; x += 1) {
          const i = y * SIM_W + x;
          const next =
            (heights[i - 1] + heights[i + 1] + heights[i - SIM_W] + heights[i + SIM_W]) / 2 -
            prior[i];
          prior[i] = clampHeight(next * DAMPING);
        }
      }
      settleEdges(prior);
      const swap = heights;
      heights = prior;
      prior = swap;
    }

    function renderWater() {
      if (!imageReady) return;

      const src = sourceCtx.getImageData(0, 0, source.width, source.height);
      const out = warpedCtx.createImageData(source.width, source.height);
      const sw = source.width;
      const sh = source.height;

      for (let y = 0; y < sh; y += 1) {
        const sy = Math.min(SIM_H - 2, Math.max(1, Math.floor((y / sh) * SIM_H)));
        for (let x = 0; x < sw; x += 1) {
          const sx = Math.min(SIM_W - 2, Math.max(1, Math.floor((x / sw) * SIM_W)));
          const i = sy * SIM_W + sx;
          const dx = (heights[i + 1] || 0) - (heights[i - 1] || 0);
          const dy = (heights[i + SIM_W] || 0) - (heights[i - SIM_W] || 0);
          const sampleX = Math.min(sw - 1, Math.max(0, Math.round(x + dx * 0.12)));
          const sampleY = Math.min(sh - 1, Math.max(0, Math.round(y + dy * 0.12)));
          const srcIndex = (sampleY * sw + sampleX) * 4;
          const dstIndex = (y * sw + x) * 4;
          const light = Math.max(-22, Math.min(34, dx * 0.1));
          out.data[dstIndex] = Math.max(0, Math.min(255, src.data[srcIndex] + light));
          out.data[dstIndex + 1] = Math.max(0, Math.min(255, src.data[srcIndex + 1] + light));
          out.data[dstIndex + 2] = Math.max(0, Math.min(255, src.data[srcIndex + 2] + light * 0.7));
          out.data[dstIndex + 3] = 255;
        }
      }

      warpedCtx.putImageData(out, 0, 0);
      ctx.drawImage(warped, 0, 0, viewW, viewH);
    }

    function tick(now) {
      if (!running) return;
      try {
        if (window.innerWidth !== viewW || window.innerHeight !== viewH) resize();
        if (now - lastDrop > 2600) {
          splash(Math.random() * viewW, Math.random() * viewH, 110);
          lastDrop = now;
        }
        stepWater();
        renderWater();
      } catch (error) {
        drawStill();
      }
      frame = requestAnimationFrame(tick);
    }

    function onPointerDown(event) {
      splash(event.clientX, event.clientY, 640);
    }

    function onImageReady() {
      imageReady = true;
      cover = coverRect(
        image.naturalWidth,
        image.naturalHeight,
        viewW || window.innerWidth,
        viewH || window.innerHeight
      );
      paintSource();
      drawStill();
    }

    image.onload = onImageReady;
    image.src = "/water.jpg";
    if (image.complete && image.naturalWidth) onImageReady();

    resize();
    window.addEventListener("resize", resize);
    window.visualViewport?.addEventListener("resize", resize);
    window.addEventListener("pointerdown", onPointerDown);
    frame = requestAnimationFrame(tick);

    return () => {
      running = false;
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
      window.visualViewport?.removeEventListener("resize", resize);
      window.removeEventListener("pointerdown", onPointerDown);
    };
  }, []);

  return <canvas ref={canvasRef} className="water-canvas" aria-hidden="true" />;
}
