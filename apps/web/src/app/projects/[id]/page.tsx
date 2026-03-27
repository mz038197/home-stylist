"use client";

import { useEffect, useState } from "react";

import { getProject, retryProject, type ProjectDto } from "../../../../lib/api";
import { ResultViewer } from "../../../../components/ResultViewer";

interface ProjectPageProps {
  params: Promise<{ id: string }>;
}

export default function ProjectPage({ params }: ProjectPageProps) {
  const [projectId, setProjectId] = useState<string>("");
  const [project, setProject] = useState<ProjectDto | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    params.then((p) => setProjectId(p.id));
  }, [params]);

  useEffect(() => {
    if (!projectId) return;

    let timer: NodeJS.Timeout | null = null;
    let mounted = true;

    const poll = async () => {
      try {
        const data = await getProject(projectId);
        if (!mounted) return;
        setProject(data);

        if (data.status === "queued" || data.status === "generating") {
          timer = setTimeout(poll, 1200);
        }
      } catch {
        if (!mounted) return;
        setError("讀取專案失敗");
      }
    };

    poll();

    return () => {
      mounted = false;
      if (timer) clearTimeout(timer);
    };
  }, [projectId]);

  if (error) return <main className="p-6 text-red-600">{error}</main>;

  if (!project || project.status === "queued" || project.status === "generating") {
    return <main className="p-6 text-sm text-neutral-600">系統正在處理中，請稍候...</main>;
  }

  if (project.status === "failed") {
    return (
      <main className="mx-auto max-w-xl space-y-3 p-6">
        <h1 className="text-xl font-semibold">生成失敗</h1>
        <p className="text-sm text-neutral-600">錯誤代碼：{project.error_code || "UNKNOWN"}</p>
        <button
          className="rounded bg-black px-4 py-2 text-white"
          onClick={async () => {
            if (!projectId) return;
            await retryProject(projectId);
            const data = await getProject(projectId);
            setProject(data);
          }}
        >
          重新嘗試
        </button>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-4xl space-y-4 p-6">
      <h1 className="text-xl font-semibold">風格結果</h1>
      <ResultViewer variants={project.variants} primaryStyleTag={project.primary_style_tag} />
    </main>
  );
}