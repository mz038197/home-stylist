# Home Stylist（軟裝風格預覽 MVP）

自助式網頁：上傳空間照與問答 → 三種風格預覽與可點擊熱區 → 商品卡與購買連結。

## 文件

- **設計規格：** [docs/superpowers/specs/2025-03-27-soft-furnishing-style-preview-design.md](docs/superpowers/specs/2025-03-27-soft-furnishing-style-preview-design.md)
- **實作計畫：** [docs/superpowers/plans/2025-03-27-soft-furnishing-mvp.md](docs/superpowers/plans/2025-03-27-soft-furnishing-mvp.md)
- **發版檢查：** [docs/release-checklist.md](docs/release-checklist.md)

## 專案結構

| 路徑 | 說明 |
|------|------|
| `apps/web/` | Next.js 前端（上傳、輪詢、結果頁、熱區互動） |
| `apps/api/` | FastAPI 後端（上傳 API、projects API、生成 job） |
| `infra/` | 本機 Docker Compose（Postgres、Redis、MinIO、Chroma） |
| `config/` | taxonomy / style variants 設定 |
| `scripts/` | 一鍵啟動與一鍵測試腳本 |

## Runbook

### 1) 準備環境

```bash
copy .env.example .env
```

### 2) 啟動基礎設施

```bash
docker compose -f infra/docker-compose.yml up -d
```

### 3) 啟動 API

```bash
cd apps/api
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### 4) （可選）執行 migration 檔

目前開發模式會在 API startup 時自動 `create_all`。若要使用 migration 檔，請參考：

- `apps/api/alembic/versions/001_initial.py`

### 5) seed 商品向量（Chroma）

```bash
cd apps/api
python scripts/seed_products.py
```

### 6) 啟動前端

```bash
cd apps/web
npm install
npm run dev
```

### 7) 測試

```bash
cd apps/api
pytest -v

cd ../web
npm run lint
```

### Google 影像合成設定

若要啟用「商品合成到空間照」流程，請在 `.env` 設定：

- `GOOGLE_API_KEY`
- `GOOGLE_IMAGE_MODEL`（預設 `nano-banana-pro`）
- `GOOGLE_API_BASE`（預設 Google Generative Language API）

後端已改用 **官方 Google SDK（`google-genai`）** 呼叫影像模型。  
未設定 `GOOGLE_API_KEY` 時，系統會退回 stub 生成圖，不會呼叫 Google 合成。

## 一鍵腳本（Windows PowerShell）

- 一鍵啟動（會開兩個新終端分別跑 API/Web）：

```powershell
.\scripts\dev-start.ps1
```

- 一鍵測試（API pytest + Web lint）：

```powershell
.\scripts\test-all.ps1
```

## 與 Spec 對照

| Spec 節點 | 目前實作 |
|-----------|----------|
| §4.1 三變體規則 | `StyleClassifier` + `VariantResolver` + `generate_project` |
| §5.3 映射鍵 | `ProductMappingService` 使用 `style_id + category` 篩選，再向量排序 |
| §3 方案1（圖+結構化熱點） | `StubGenerationAdapter` 同步輸出 preview bytes + hotspots |

## 已知限制（MVP）

- 生成目前為 stub（固定小圖 + 固定熱區），未串真實影像生成供應商。
- ProductSheet 仍為輕量顯示，價格以供應商頁面為準。
- Playwright smoke 檔已提供於 `apps/web/tests/e2e/smoke.spec.ts`，尚未納入 CI。

## 授權

（未定）
