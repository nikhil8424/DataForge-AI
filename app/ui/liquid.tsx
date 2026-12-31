"use client";
import { useEffect, useId, useRef, useState } from "react";

/* Real refraction: an SVG displacement map bends whatever is behind the edge of the glass.
   Only Chromium supports url() in backdrop-filter. Other browsers keep the frosted fallback from CSS. */
export function useLiquid<T extends HTMLElement>(bezel = 16, scale = 70) {
  const ref = useRef<T>(null);
  const id = "liquid" + useId().replace(/[^a-zA-Z0-9]/g, "");
  const [box, setBox] = useState<{ w: number; h: number; r: number } | null>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || !/Chrome\//.test(navigator.userAgent)) return;
    if (matchMedia("(prefers-reduced-transparency: reduce)").matches) return;
    const measure = () => {
      const w = Math.round(el.offsetWidth), h = Math.round(el.offsetHeight);
      const r = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, h / 2, w / 2);
      if (w && h) setBox((b) => (b && b.w === w && b.h === h ? b : { w, h, r }));
    };
    const watch = new ResizeObserver(measure);
    watch.observe(el);
    measure();
    return () => watch.disconnect();
  }, []);
  useEffect(() => {
    if (box && ref.current) ref.current.style.setProperty("--refract", `url(#${id})`);
  }, [box, id]);
  let filter = null;
  if (box) {
    const { w, h, r } = box;
    const map = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}"><defs><linearGradient id="x" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="red"/></linearGradient><linearGradient id="y" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="blue"/></linearGradient></defs><rect width="${w}" height="${h}" fill="#000"/><rect width="${w}" height="${h}" rx="${r}" fill="url(#x)"/><rect width="${w}" height="${h}" rx="${r}" fill="url(#y)" style="mix-blend-mode:difference"/><rect x="${bezel}" y="${bezel}" width="${Math.max(0, w - bezel * 2)}" height="${Math.max(0, h - bezel * 2)}" rx="${r}" fill="hsl(0 0% 50% / .94)" style="filter:blur(${bezel * 0.6}px)"/></svg>`;
    filter = (
      <svg className="filter-host" aria-hidden="true">
        <filter id={id} colorInterpolationFilters="sRGB" x="0" y="0" width="100%" height="100%">
          <feImage href={"data:image/svg+xml," + encodeURIComponent(map)} x="0" y="0" width={w} height={h} preserveAspectRatio="none" result="map" />
          <feDisplacementMap in="SourceGraphic" in2="map" scale={-scale} xChannelSelector="R" yChannelSelector="B" />
        </filter>
      </svg>
    );
  }
  return { ref, filter };
}
