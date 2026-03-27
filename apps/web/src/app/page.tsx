import { QuestionnaireForm } from "../../components/QuestionnaireForm";

export default function HomePage() {
  return (
    <main className="mx-auto max-w-2xl space-y-6 p-6">
      <h1 className="text-2xl font-bold">Home Stylist MVP</h1>
      <p className="text-sm text-neutral-600">上傳照片、填寫偏好後，系統會生成三種可切換風格。</p>
      <QuestionnaireForm />
    </main>
  );
}
