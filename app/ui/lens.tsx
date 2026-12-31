"use client";
import { useEffect, useRef } from "react";
import { useLiquid } from "./liquid";

const head = ["SKU", "Product", "Price", "Category", "City"];
const rows = [
  [["A-101", "SAM S25 ULTRA 512GB", "INR 45k", "Mob Accessories", "Bombay"], ["A-101", "Samsung Galaxy S25 Ultra 512 GB", "45000", "Mobile Accessories", "Mumbai"]],
  [["A-102", "PHILPS mixr grindr 750w", "Rs. 3,499", "Kitchn Appliances", "Banglore"], ["A-102", "Philips Mixer Grinder 750 W", "3499", "Kitchen Appliances", "Bengaluru"]],
  [["A-103", "lenovo ideapd slim3 16gb", "52k", "Laptps", "pune "], ["A-103", "Lenovo IdeaPad Slim 3 16 GB", "52000", "Laptops", "Pune"]],
  [["A-104", "godrej fridg 190L", "0.19 lakh", "Home Aplliances", "Calcutta"], ["A-104", "Godrej Refrigerator 190 L", "19000", "Home Appliances", "Kolkata"]],
  [["A-105", "boat airdops 141 blk", "₹1,299/-", "Audoi", "Gurgaon"], ["A-105", "boAt Airdopes 141 Black", "1299", "Audio", "Gurugram"]],
  [["A-106", "Tata Salt 1kg", "Rs 28", "grocery", "Madras"], ["A-106", "Tata Salt 1 kg", "28", "Grocery", "Chennai"]],
];
function Sheet({ clean }: { clean: boolean }) {
  return (
    <div className={"sheet " + (clean ? "sheet-clean" : "sheet-messy")} aria-hidden={clean || undefined}>
      <div className="sheet-row sheet-head">{head.map((h) => <span key={h}>{h}</span>)}</div>
      {rows.map((r, i) => (
        <div className="sheet-row" key={i}>
          {r[clean ? 1 : 0].map((c, j) => <span key={j} className={r[0][j] !== r[1][j] ? "changed" : ""}>{c}</span>)}
        </div>
      ))}
    </div>
  );
}
export function Lens() {
  const stage = useRef<HTMLDivElement>(null);
  const { ref: glass, filter } = useLiquid<HTMLDivElement>(14, 34);
  useEffect(() => {
    const s = stage.current!, g = glass.current!;
    let x = 0.5, y = 0.45, tx = 0.5, ty = 0.45, frame = 0, held = false, seen = true, start = performance.now();
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const place = () => {
      s.style.setProperty("--x", x * (s.clientWidth - g.offsetWidth) + "px");
      s.style.setProperty("--y", y * (s.clientHeight - g.offsetHeight) + "px");
      g.setAttribute("aria-valuenow", String(Math.round(x * 100)));
    };
    const tick = (now: number) => {
      if (!held && !still) {
        const t = (now - start) / 1000;
        tx = 0.5 - 0.5 * Math.cos(t * 0.55);
        ty = 0.5 - 0.42 * Math.cos(t * 0.31);
      }
      x += (tx - x) * 0.12;
      y += (ty - y) * 0.12;
      place();
      frame = seen ? requestAnimationFrame(tick) : 0;
    };
    const clamp = (v: number) => Math.max(0, Math.min(1, v));
    const move = (e: PointerEvent) => {
      held = true;
      const b = s.getBoundingClientRect();
      tx = clamp((e.clientX - b.left - g.offsetWidth / 2) / (b.width - g.offsetWidth));
      ty = clamp((e.clientY - b.top - g.offsetHeight / 2) / (b.height - g.offsetHeight));
    };
    const key = (e: KeyboardEvent) => {
      const d = { ArrowLeft: [-0.1, 0], ArrowRight: [0.1, 0], ArrowUp: [0, -0.2], ArrowDown: [0, 0.2] }[e.key];
      if (!d) return;
      e.preventDefault();
      held = true;
      tx = clamp(tx + d[0]);
      ty = clamp(ty + d[1]);
    };
    const leave = () => {
      if (!held) return;
      held = false;
      start = performance.now() - (Math.acos(1 - 2 * clamp(x)) / 0.55) * 1000;
    };
    const watch = new IntersectionObserver(([e]) => {
      seen = e.isIntersecting;
      if (seen && !frame) frame = requestAnimationFrame(tick);
    });
    watch.observe(s);
    s.addEventListener("pointermove", move);
    s.addEventListener("pointerleave", leave);
    g.addEventListener("keydown", key);
    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
      watch.disconnect();
      s.removeEventListener("pointermove", move);
      s.removeEventListener("pointerleave", leave);
      g.removeEventListener("keydown", key);
    };
  }, [glass]);
  return (
    <figure className="lens-figure">
      <div className="stage" ref={stage}>
        <Sheet clean={false} />
        <Sheet clean />
        <div
          ref={glass}
          className="lens"
          role="slider"
          tabIndex={0}
          aria-label="Cleaning lens. Use the arrow keys to move it over the messy rows."
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={50}
        />
        {filter}
      </div>
      <figcaption>Move the lens over the sheet. This is an illustration with example data.</figcaption>
    </figure>
  );
}
