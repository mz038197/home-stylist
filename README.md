# Home Stylist（軟裝風格預覽 MVP）

自助式網頁：上傳空間照與問答 → 三種風格預覽與可點擊熱區 → 商品卡與購買連結。

## 文件

- **設計規格：** [docs/superpowers/specs/2025-03-27-soft-furnishing-style-preview-design.md](docs/superpowers/specs/2025-03-27-soft-furnishing-style-preview-design.md)
- **實作計畫：** [docs/superpowers/plans/2025-03-27-soft-furnishing-mvp.md](docs/superpowers/plans/2025-03-27-soft-furnishing-mvp.md)

## 專案結構（綠地）

| 路徑 | 說明 |
|------|------|
| `apps/web/` | Next.js 前端 |
| `apps/api/` | FastAPI 後端 |
| `infra/` | 本機 Docker Compose（Postgres、Redis、MinIO、Qdrant） |

## 快速開始

### 1. 環境變數

```bash
copy .env.example .env
```

依需要修改 `.env`。

### 2. 本機基礎設施

```bash
docker compose -f infra/docker-compose.yml up -d
```

埠號與帳密見 [infra/README.md](infra/README.md)。

### 3. 後端

```bash
cd apps/api
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### 4. 前端

```bash
cd apps/web
npm install
npm run dev
```

## 授權

（未定）
