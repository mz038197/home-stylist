"use client";

import { useMemo, useRef, useState } from "react";

import type { HotspotDto } from "../lib/api";

interface HotspotOverlayProps {
  hotspots: HotspotDto[];
  onChoose: (hotspot: HotspotDto) => void;
}

function intersects(a: HotspotDto, b: HotspotDto): boolean {
  const [ax1, ay1, ax2, ay2] = a.bbox;
  const [bx1, by1, bx2, by2] = b.bbox;
  return !(ax2 < bx1 || bx2 < ax1 || ay2 < by1 || by2 < ay1);
}

export function HotspotOverlay({ hotspots, onChoose }: HotspotOverlayProps) {
  const [overlapChoices, setOverlapChoices] = useState<HotspotDto[]>([]);
  const [popoverPos, setPopoverPos] = useState<{ x: number; y: number } | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  const indexed = useMemo(() => hotspots.map((h, idx) => ({ ...h, __idx: idx })), [hotspots]);

  return (
    <div ref={containerRef} className="absolute inset-0">
      {indexed.map((hotspot, idx) => {
        const [x1, y1, x2, y2] = hotspot.bbox;
        return (
          <button
            key={`${idx}-${hotspot.display_name}`}
            type="button"
            onClick={(e) => {
              const overlaps = hotspots.filter((candidate) => intersects(hotspot, candidate));
              if (overlaps.length > 1) {
                const rect = containerRef.current?.getBoundingClientRect();
                setPopoverPos({
                  x: e.clientX - (rect?.left ?? 0),
                  y: e.clientY - (rect?.top ?? 0),
                });
                setOverlapChoices(overlaps);
              } else {
                setOverlapChoices([]);
                setPopoverPos(null);
                onChoose(hotspot);
              }
            }}
            className="absolute rounded border-2 border-cyan-500/80 bg-cyan-500/20"
            style={{
              left: `${x1 * 100}%`,
              top: `${y1 * 100}%`,
              width: `${(x2 - x1) * 100}%`,
              height: `${(y2 - y1) * 100}%`,
            }}
          />
        );
      })}

      {popoverPos && overlapChoices.length > 0 ? (
        <div
          className="absolute z-30 min-w-44 rounded border bg-white p-2 shadow"
          style={{ left: popoverPos.x, top: popoverPos.y }}
        >
          <p className="mb-1 text-xs text-neutral-500">選擇要查看的項目</p>
          {overlapChoices.map((item, idx) => (
            <button
              key={`${idx}-${item.display_name}`}
              type="button"
              className="block w-full rounded px-2 py-1 text-left text-sm hover:bg-neutral-100"
              onClick={() => {
                onChoose(item);
                setOverlapChoices([]);
                setPopoverPos(null);
              }}
            >
              {item.display_name}
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}
