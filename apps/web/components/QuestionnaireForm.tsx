"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { createProject, uploadImage } from "../lib/api";

export function QuestionnaireForm() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [roomType, setRoomType] = useState("living_room");
  const [budgetTier, setBudgetTier] = useState("mid");
  const [styleDescription, setStyleDescription] = useState("淡淡的藍搭配皎潔的白");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setError("請先選擇一張空間圖片");
      return;
    }

    setIsSubmitting(true);
    setError(null);
    try {
      const uploaded = await uploadImage(file);
      const created = await createProject({
        upload_key: uploaded.storage_key,
        questionnaire: {
          room_type: roomType,
          budget_tier: budgetTier,
          style_description: styleDescription,
        },
      });

      router.push(`/projects/${created.project_id}`);
    } catch {
      setError("送出失敗，請稍後再試");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="space-y-4 rounded-lg border p-4" onSubmit={onSubmit}>
      <div className="space-y-1">
        <label className="text-sm font-medium">空間照片</label>
        <input
          type="file"
          accept="image/png,image/jpeg,image/webp"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
      </div>

      <div className="space-y-1">
        <label className="text-sm font-medium">空間類型</label>
        <select value={roomType} onChange={(e) => setRoomType(e.target.value)} className="w-full rounded border p-2">
          <option value="living_room">客廳</option>
          <option value="bedroom">臥室</option>
          <option value="studio">套房</option>
        </select>
      </div>

      <div className="space-y-1">
        <label className="text-sm font-medium">預算區間</label>
        <select value={budgetTier} onChange={(e) => setBudgetTier(e.target.value)} className="w-full rounded border p-2">
          <option value="low">精省</option>
          <option value="mid">中階</option>
          <option value="high">高階</option>
        </select>
      </div>

      <div className="space-y-1">
        <label className="text-sm font-medium">風格描述</label>
        <textarea
          className="w-full rounded border p-2"
          rows={4}
          value={styleDescription}
          onChange={(e) => setStyleDescription(e.target.value)}
        />
      </div>

      {error ? <p className="text-sm text-red-600">{error}</p> : null}
      <button
        type="submit"
        disabled={isSubmitting}
        className="rounded bg-black px-4 py-2 text-white disabled:opacity-50"
      >
        {isSubmitting ? "送出中..." : "開始生成"}
      </button>
    </form>
  );
}
