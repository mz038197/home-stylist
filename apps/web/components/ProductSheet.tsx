"use client";

interface ProductSheetProps {
  open: boolean;
  title: string;
  priceText: string;
  styleTag: string;
  buyUrl: string | null;
  onClose: () => void;
}

export function ProductSheet({ open, title, priceText, styleTag, buyUrl, onClose }: ProductSheetProps) {
  if (!open) return null;

  return (
    <aside className="fixed bottom-4 right-4 z-40 w-80 rounded-lg border bg-white p-4 shadow-lg">
      <div className="mb-2 flex items-center justify-between">
        <h3 className="font-semibold">商品資訊</h3>
        <button className="text-sm text-neutral-600" onClick={onClose}>
          關閉
        </button>
      </div>
      <p className="font-medium">{title}</p>
      <p className="text-sm text-neutral-600">{priceText}</p>
      <p className="text-xs text-neutral-500">風格：{styleTag}</p>
      {buyUrl ? (
        <a className="mt-3 inline-block rounded bg-black px-3 py-2 text-sm text-white" href={buyUrl} target="_blank" rel="noreferrer">
          前往購買
        </a>
      ) : (
        <p className="mt-3 text-xs text-neutral-500">暫無對應商品</p>
      )}
    </aside>
  );
}
