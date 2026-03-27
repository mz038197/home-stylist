export type ProjectStatus = "queued" | "generating" | "ready" | "failed";

export interface HotspotDto {
  bbox: [number, number, number, number];
  object_type: string;
  display_name: string;
  product_id: string | null;
}

export interface VariantDto {
  style_id: string;
  preview_image_url: string;
  hotspots: HotspotDto[];
}

export interface ProjectDto {
  project_id: string;
  status: ProjectStatus;
  primary_style_tag?: string | null;
  variants: VariantDto[];
  error_code?: string | null;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function uploadImage(file: File): Promise<{ storage_key: string; preview_url: string }> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/api/v1/uploads`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error("上傳失敗");
  }
  return response.json();
}

export async function createProject(payload: {
  upload_key: string;
  questionnaire: Record<string, unknown>;
}): Promise<{ project_id: string; status: string }> {
  const response = await fetch(`${API_BASE}/api/v1/projects`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error("建立專案失敗");
  }
  return response.json();
}

export async function getProject(projectId: string): Promise<ProjectDto> {
  const response = await fetch(`${API_BASE}/api/v1/projects/${projectId}`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error("讀取專案失敗");
  }
  return response.json();
}

export async function retryProject(projectId: string): Promise<{ project_id: string; status: string }> {
  const response = await fetch(`${API_BASE}/api/v1/projects/${projectId}/retry`, {
    method: "POST",
  });

  if (!response.ok) {
    throw new Error("重試失敗");
  }
  return response.json();
}
