"use client";

import { useMemo, useState } from "react";

import type { HotspotDto, VariantDto } from "../lib/api";
import { HotspotOverlay } from "./HotspotOverlay";
import { ProductSheet } from "./ProductSheet";

interface ResultViewerProps {
  variants: VariantDto[];
  primaryStyleTag?: string | null;
}

export function ResultViewer({ variants, primaryStyleTag }: ResultViewerProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const [selected, setSelected] = useState<HotspotDto | null>(null);

  const active = variants[activeIndex];

  const productView = useMemo(() => {
    if (!selected) return null;
    const pid = selected.product_id;
    return {
      title: selected.display_name,
      priceText: pid ? "NT$ 依供應商頁面為準" : "尚無價格",
      styleTag: primaryStyleTag || "未知",
      buyUrl: pid ? `https://example.com/products/${pid}` : null,
    };
  }, [selected, primaryStyleTag]);

  if (!active) {
    return <p className="text-sm text-neutral-500">目前尚無可顯示結果。</p>;
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {variants.map((variant, idx) => (
          <button
            key={`${variant.style_id}-${idx}`}
            type="button"
            className={`rounded border px-3 py-1 text-sm ${idx === activeIndex ? "bg-black text-white" : "bg-white"}`}
            onClick={() => {
              setActiveIndex(idx);
              setSelected(null);
            }}
          >
            {variant.style_id}
          </button>
        ))}
      </div>

      <div className="relative aspect-[4/3] w-full overflow-hidden rounded border bg-neutral-100">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={active.preview_image_url} alt={`variant-${active.style_id}`} className="h-full w-full object-cover" />
        <HotspotOverlay hotspots={active.hotspots} onChoose={setSelected} />
      </div>

      <ProductSheet
        open={Boolean(productView)}
        title={productView?.title ?? ""}
        priceText={productView?.priceText ?? ""}
        styleTag={productView?.styleTag ?? ""}
        buyUrl={productView?.buyUrl ?? null}
        onClose={() => setSelected(null)}
      />
    </div>
  );
}
