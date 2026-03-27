# 軟裝風格預覽與可購買熱區 MVP — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 交付可自助使用的 Web MVP：上傳空間照與問答 → 單一主風格分類 → 三種互異 `StyleVariant` 預覽圖與熱區 → 點擊顯示輕量商品卡與購買連結；商品來自自建庫，並以規則篩選 + 向量精排完成映射。

**Architecture:** 單一後端 API（非同步任務）負責專案生命週期、風格分類、三變體生成（適配器可替換）、商品映射；Object Storage 存圖、Vector DB 存商品圖 embedding；前端為單頁流程 + 結果頁。MVP 先以「可替換的生成適配器 + 契約測試」降低供應商鎖定。

**Tech Stack:** `Next.js`（App Router, TypeScript）、`Python 3.12` + `FastAPI`、`PostgreSQL`（專案與任務狀態）、`Redis` + `RQ` 或 `Celery`（非同步生成，可先用同步 stub 再切佇列）、`S3` 相容 API（本機 `MinIO`）、`Chroma`（向量；本機 Docker 對外 **8001**）、`google-genai`（Google Nano Banana Pro 合成）、`Pydantic` v2（契約）、`pytest` + `Playwright`（E2E 可選）。

**Spec 依據：** `docs/superpowers/specs/2025-03-27-soft-furnishing-style-preview-design.md`

**本計畫對 §10 開放決策之預設（可於 Task 1 調整）：**
- **`bbox`：** 正規化座標，原點左上，`x_min,y_min,x_max,y_max` 皆為 `0.0–1.0`（相對圖寬高）。
- **上傳圖：** 最長邊上限 `4096` px；格式 `jpeg` / `png` / `webp`。
- **變體 2、3：** 由 `config/style_variants.yaml`（或 JSON）定義「主風格 → 兩個替代 `style_id`」對照表，缺漏時回傳可測試的錯誤或降級策略（見 Task 5）。

---

## 檔案／目錄結構（綠地預設）

| 路徑 | 職責 |
|------|------|
| `apps/web/` | Next.js：上傳、問答、輪詢/訂閱任務狀態、結果頁（三 tab、熱區、商品卡） |
| `apps/api/` | FastAPI：REST、背景工作、與 Storage/Vector/DB 整合 |
| `apps/api/app/models/` | SQLAlchemy / SQLModel 實體：`Project`、`StyleVariant` 持久化欄位 |
| `apps/api/app/schemas/` | Pydantic：API 進出與 `Hotspot` JSON 契約 |
| `apps/api/app/services/style_classifier.py` | NL → 單一 canonical 標籤 |
| `apps/api/app/services/variant_resolver.py` | 主標籤 + taxonomy → 三個 `style_id` |
| `apps/api/app/services/generation/` | `GenerationAdapter` 介面與 stub/正式實作 |
| `apps/api/app/services/product_mapping.py` | 規則篩選 + 向量查詢 |
| `apps/api/app/jobs/` | 產生管線 orchestration |
| `packages/shared/` | 可選：共用 TypeScript 型別或 OpenAPI 產生物 |
| `config/taxonomy.yaml` | 風格標籤清單與同義詞（供分類與驗證） |
| `infra/docker-compose.yml` | Postgres、Redis、MinIO、Chroma（本機） |
| `docs/superpowers/specs/` | 已存在之設計 spec |

---

### Task 1: 儲存庫骨架與開發環境

**Files:**
- Create: `infra/docker-compose.yml`
- Create: `apps/api/pyproject.toml`、`apps/api/README.md`
- Create: `apps/web/package.json`、`apps/web/README.md`
- Create: `.env.example`（根目錄，統一變數名稱）

- [x] **Step 1:** 新增 `docker-compose`：Postgres、Redis、MinIO、Chroma；文件化埠號與預設 bucket。
- [x] **Step 2:** 初始化 `apps/api`（FastAPI、`uv` 或 `poetry`、ruff、pytest）。
- [x] **Step 3:** 初始化 `apps/web`（Next.js、ESLint、Prettier）。
- [x] **Step 4:** 根目錄 `.env.example`：`DATABASE_URL`、`REDIS_URL`、`S3_*`、`CHROMA_*`、`NEXT_PUBLIC_API_URL`。
- [x] **Step 5:** Commit：`chore: scaffold monorepo and local infra`

```bash
git add infra apps .env.example
git commit -m "chore: scaffold monorepo and local infra"
```

---

### Task 2: API 契約與 Pydantic schema（對齊 spec §5）

**Files:**
- Create: `apps/api/app/schemas/project.py`
- Create: `apps/api/tests/test_schemas_project.py`

- [x] **Step 1: Write the failing test**

```python
# apps/api/tests/test_schemas_project.py
import pytest
from pydantic import ValidationError
from app.schemas.project import ProjectResult, Hotspot, StyleVariant

def test_hotspot_bbox_normalized():
    Hotspot(
        bbox=(0.1, 0.2, 0.5, 0.6),
        object_type="sofa",
        display_name="沙發",
        product_id="p1",
    )

def test_hotspot_rejects_bbox_out_of_range():
    with pytest.raises(ValidationError):
        Hotspot(
            bbox=(0.0, 0.0, 1.1, 0.5),
            object_type="sofa",
            display_name="x",
            product_id=None,
        )
```

- [x] **Step 2:** Run: `cd apps/api && pytest tests/test_schemas_project.py -v` → Expected: **FAIL**（模組不存在）

- [x] **Step 3:** 實作 `Hotspot`、`StyleVariant`、`ProjectResult`（含 `status`、`variants: list[StyleVariant]`），`bbox` 用 `tuple[float,float,float,float]` 或專用型別並驗證範圍。`object_type` 使用 **Literal / Enum** 預列與 spec §5.1 一致之枚舉（如 `sofa`、`rug`、`lamp`、`art`、`cushion`、`plant`，可依 seed 擴充）。

- [x] **Step 4:** Run: `pytest tests/test_schemas_project.py -v` → Expected: **PASS**

- [x] **Step 5:** Commit：`test(api): add schema contract for ProjectResult hotspots`

---

### Task 3: 資料庫模型與 migration

**Files:**
- Create: `apps/api/app/models/project.py`
- Create: `apps/api/alembic/versions/001_initial.py`（或等同）
- Create: `apps/api/tests/test_db_project.py`

- [x] **Step 1:** 定義 `Project` 表：`id`、`status`（**`queued` → `generating` → `ready` | `failed`**，對齊 spec §5.1）、`input_image_key`、`questionnaire_json`、`primary_style_tag`（可空直到分類完成）、`error_code`、`created_at`。REST 建立後設 `queued`；Job 開始時設 `generating`；完成設 `ready`，例外設 `failed`。
- [x] **Step 2:** 定義 `StyleVariantRow` 或 JSON 欄位：三筆子列或單一 `jsonb` 存三變體（MVP 可 `jsonb` 存三變體陣列以加速迭代）；**必須**能存 `preview_image_key` 與 `hotspots`。
- [x] **Step 3:** Alembic migration；本機 `docker-compose up` 後跑 upgrade。
- [x] **Step 4:** 測試：建立一筆 `Project`、寫入三變體 mock JSON、讀回。
- [x] **Step 5:** Commit：`feat(api): persist projects and style variants`

---

### Task 4: Taxonomy 與 StyleClassifier（單一主標籤）

**Files:**
- Create: `config/taxonomy.yaml`
- Create: `apps/api/app/services/style_classifier.py`
- Create: `apps/api/tests/test_style_classifier.py`

- [x] **Step 1:** `taxonomy.yaml` 至少含 5 個 canonical 標籤（含 `地中海`），每個標籤可有 `aliases` 關鍵字列表。
- [x] **Step 2:** MVP 分類器：規則優先（關鍵字命中）；未命中時回退 **LLM 或單一預設**（二選一寫死在設定，並在測試中固定行為）。
- [x] **Step 3:** 單元測試：輸入「淡淡的藍搭配皎潔的白」→ 期望 `地中海`（若規則需調整，先改 taxonomy 再測）。
- [x] **Step 4:** Commit：`feat(api): StyleClassifier with taxonomy yaml`

---

### Task 5: VariantResolver（三個互異 `style_id`）

**Files:**
- Create: `config/style_variants.yaml`
- Create: `apps/api/app/services/variant_resolver.py`
- Create: `apps/api/tests/test_variant_resolver.py`

- [x] **Step 1:** 設定檔格式：`primary: 地中海` → `alternatives: [現代簡約, 侘寂]`（範例）；Resolver 輸出 `tuple[3]` 且 **三者互異**。
- [x] **Step 2:** 變體 1 = 主標籤；變體 2、3 從設定檔讀取；若主標籤無對應列 → **明確錯誤**（測試期望 `VariantResolutionError`）。
- [x] **Step 3:** Commit：`feat(api): resolve three distinct style variants from config`

---

### Task 6: Object Storage 與上傳 API

**Files:**
- Create: `apps/api/app/services/storage.py`
- Create: `apps/api/app/routers/uploads.py`
- Create: `apps/api/tests/test_storage.py`

- [x] **Step 1:** 封裝 boto3 相容 client：put object、presigned GET。
- [x] **Step 2:** `POST /api/v1/uploads`：multipart 接收檔案，驗證 MIME 與長邊，寫入 bucket，回傳 `storage_key`。
- [x] **Step 3:** 測試：mock S3 或使用 MinIO 本機（pytest 標記 `integration`）。
- [x] **Step 4:** Commit：`feat(api): image upload to object storage`

---

### Task 7: 商品庫與向量索引（ingest）

**Files:**
- Create: `apps/api/app/models/product.py`
- Create: `apps/api/app/services/embeddings.py`
- Create: `apps/api/app/services/vector_store.py`
- Create: `apps/api/scripts/seed_products.py`
- Create: `apps/api/tests/test_product_mapping_rules.py`

- [x] **Step 1:** `Product` 表或 seed JSON：`id`、`title`、`price`、`currency`、`category`（對應 `object_type`）、`style_tags[]`、`purchase_url`、`image_storage_key`。
- [x] **Step 2:** Embedding 適配器：可先用 **固定維度隨機向量** 的 stub（僅測試管線），介面與真實模型一致（`embed_image(bytes)`）。
- [x] **Step 3:** 將每張商品圖向量化後寫入 Chroma，metadata 含 `product_id`、`category`、`style_tags`。
- [x] **Step 4:** 測試：ingest 3 筆商品後，以 `category + style_id` filter + 向量查詢能取回預期 `product_id`。
- [x] **Step 5:** Commit：`feat(api): product seed and vector index ingest`

---

### Task 8: GenerationAdapter（stub → 契約）

**Files:**
- Create: `apps/api/app/services/generation/base.py`
- Create: `apps/api/app/services/generation/stub_adapter.py`
- Create: `apps/api/tests/test_generation_stub.py`

- [x] **Step 1:** 介面方法：`generate_variant(original_key, style_id, room_type, budget_tier) -> GeneratedVariant`  
  `GeneratedVariant` 含：`preview_image_bytes` 或 `key`、`hotspots: list[Hotspot]`（**無** `product_id`）。
- [x] **Step 2:** Stub：回傳固定小圖（repo 內 fixture png）與固定 2–3 個 bbox（合法正規化）。
- [x] **Step 3:** 測試：stub 三呼叫產出三組互異 `style_id` 時，hotspot 結構通過 Pydantic。
- [x] **Step 4:** Commit：`feat(api): GenerationAdapter stub for pipeline integration`

---

### Task 9: Product mapping（規則 + 向量）

**Files:**
- Create: `apps/api/app/services/product_mapping.py`
- Modify: `apps/api/tests/test_product_mapping_rules.py`

- [x] **Step 1:** 對每個 `Hotspot` + 所屬 `StyleVariant.style_id`：`filter` by `category==object_type` 且 `style_id in product.style_tags`。
- [x] **Step 2:** 候選為空：記錄 metric，`product_id=None`（對齊 spec §5.4）。
- [x] **Step 3:** 候選非空：對 hotspot 裁切區域若 stub 無裁切，則用 **商品圖 embedding 與隨機 tie-break** 或「第一筆候選」**僅限測試**；文件註明正式環境改為裁切區 embedding。
- [x] **Step 4:** 測試：兩個商品同風格同類別時向量精排選定 id；無候選時 `None`。
- [x] **Step 5:** Commit：`feat(api): product mapping rule filter and vector rerank`

---

### Task 10: 產生管線 Job（orchestration）

**Files:**
- Create: `apps/api/app/jobs/generate_project.py`
- Create: `apps/api/tests/test_job_generate_project.py`

- [x] **Step 1:** 流程：載入 `Project` → `StyleClassifier` → `VariantResolver` → 迴圈三 `style_id` 呼叫 `GenerationAdapter` → 上傳 `preview` 至 Storage → `product_mapping` 填 `product_id` → 寫入 DB → `status=ready`。
- [x] **Step 2:** 失敗：分類失敗、變體解析失敗、單一變體生成例外 → `failed` + `error_code`。**保留** `input_image_key` 與問答，不重刪上傳檔（對齊 spec §5.4）。
- [x] **Step 2b（部分成功）：** 若某變體生成成功但 `hotspots` 為空或部分缺漏：該變體仍入列，`hotspots` 可為空陣列；僅在 **三變體皆失敗** 或 **不可恢復錯誤** 時整筆 `failed`（界線寫入程式註解與測試）。
- [x] **Step 3:** 測試：mock storage 與 adapter，斷言最終 JSON 結構與 `ready`；另測 `generating` 狀態曾出現（或透過查詢模擬）。
- [x] **Step 4:** Commit：`feat(api): end-to-end generate_project job`

---

### Task 11: REST API（建立與查詢）

**Files:**
- Create: `apps/api/app/routers/projects.py`
- Create: `apps/api/app/main.py`
- Create: `apps/api/tests/test_api_projects.py`

- [x] **Step 1:** `POST /api/v1/projects`：body 含 `upload_key`、問答 JSON；建立 `Project` `queued`；enqueue job（或同步呼叫 stub 於 MVP）；Job 起動即轉 `generating`。
- [x] **Step 2:** `GET /api/v1/projects/{id}`：回傳狀態與完成時的 `ProjectResult`（presigned 圖 URL）。
- [x] **Step 2b:** `POST /api/v1/projects/{id}/retry`（或 `POST .../regenerate`）：僅當 `failed`（或可選 `ready` 強制重跑，MVP 建議 **僅 failed**）；重用同一 `input_image_key` 與問答，重設 `queued`/`generating` 並重新 enqueue（對齊 spec §5.4「保留輸入、支援重試」）。
- [x] **Step 3:** httpx 測試：建立 → 輪詢直到 `ready`（stub 快速）；另測 **failed → retry → ready**。
- [x] **Step 4:** Commit：`feat(api): projects create and poll endpoints`

---

### Task 12: 前端 — 上傳與問答

**Files:**
- Create: `apps/web/app/page.tsx`（或 `app/(flow)/upload/page.tsx`）
- Create: `apps/web/lib/api.ts`
- Create: `apps/web/components/QuestionnaireForm.tsx`

- [x] **Step 1:** 表單：檔案選擇、空間類型、預算區間、風格描述 textarea。
- [x] **Step 2:** 先 `POST /uploads` 取得 `key`，再 `POST /projects`。
- [x] **Step 3:** 導向 `/projects/[id]`。
- [x] **Step 3b:** 結果頁輪詢時，若 `status` 為 `queued` 或 `generating`，顯示使用者可理解的「處理中」狀態（不必暴露內部管線，對齊 spec §6）。
- [x] **Step 4:** Commit：`feat(web): upload and questionnaire flow`

---

### Task 13: 前端 — 結果頁（三 tab、熱區、商品卡）

**Files:**
- Create: `apps/web/app/projects/[id]/page.tsx`
- Create: `apps/web/components/ResultViewer.tsx`
- Create: `apps/web/components/HotspotOverlay.tsx`
- Create: `apps/web/components/ProductSheet.tsx`

- [x] **Step 1:** 輪詢 `GET /projects/:id` 直到 `ready` 或 `failed`。
- [x] **Step 2:** 三 tab 切換 `StyleVariant`；預設選中 index 0（變體 1）。
- [x] **Step 3:** 以 `bbox` 正規化座標在 `<img>` 上疊 `absolute` div；RWD 用 `ResizeObserver` 同步縮放。
- [x] **Step 3b（熱區重疊，MVP 定案）：** 若多個 hotspot 的螢幕矩形重疊，點擊該像素時開啟 **小清單**（Popover）列出重疊項目，使用者再選一項開 Sheet（對齊 spec §6「點擊後清單選擇」）；不重疊則直接開 Sheet。
- [x] **Step 4:** 點擊 hotspot → Sheet 顯示名稱、價格、風格標籤、購買按鈕（`product_id` 空則隱藏購買）。
- [x] **Step 5:** Commit：`feat(web): result viewer with hotspots and product sheet`

---

### Task 14: 契約與 E2E

**Files:**
- Create: `apps/web/tests/e2e/smoke.spec.ts`（Playwright）
- Create: `apps/api/tests/fixtures/sample_result.json`

- [x] **Step 1:** API：snapshot 或 JSON schema 測試 `ProjectResult`（可選 `jsonschema`）
- [x] **Step 2:** Playwright：對抗 stub API 或 `msw` mock 最小路徑（若全 E2E 太重，先 API 煙霧 + 前端元件測試）。
- [x] **Step 3:** Commit：`test: contract and smoke e2e`

---

### Task 15: 文件與交付檢查清單

**Files:**
- Modify: `README.md`（根目錄）
- Modify: `docs/superpowers/specs/2025-03-27-soft-furnishing-style-preview-design.md`（僅更新狀態行為「已對應計畫」— 可選）

- [x] **Step 1:** 根目錄 README：如何 `docker-compose up`、migrate、seed、跑 api、跑 web。
- [x] **Step 2:** 列出與 spec 對照表（§4.1、§5.3、方案 1）。
- [x] **Step 3:** Commit：`docs: add runbook for mvp`

---

## 交付驗收（對齊 spec §7）

- [x] 範例圖上傳 → 三風格可切換 → 至少一個 hotspot 可開啟購買連結（seed 資料保證）。
- [x] `GET /projects/:id` 回傳結構穩定且通過契約測試。
- [x] 變體 1 風格與使用者主標籤一致；變體 2、3 與主標籤不同且三者互異。

## 實作補記（落地差異）

- `Task 10` 實作時新增 Google 合成步驟：`product_mapping` 後，使用 `apps/api/app/services/image_composer.py` 呼叫 Google Nano Banana Pro 生成最終預覽圖。
- `Task 11` 的 default runner 會在有 `GOOGLE_API_KEY` 時啟用 Google 合成；未設定時退回 stub 預覽，確保開發環境可持續運作。
- 新增環境變數：`GOOGLE_API_KEY`、`GOOGLE_IMAGE_MODEL`、`GOOGLE_API_BASE`。

---

## 參考技能

- `@superpowers:subagent-driven-development` — 逐 task 實作與審查
- `@superpowers:executing-plans` — 同會話批次執行與檢查點
- `@superpowers:verification-before-completion` — 宣稱完成前須跑過驗證指令
