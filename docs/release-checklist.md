# Release Checklist (MVP)

## 啟動與環境

- [ ] `docker compose -f infra/docker-compose.yml up -d` 成功
- [ ] `CHROMA_URL`、`S3_ENDPOINT_URL`、`NEXT_PUBLIC_API_URL` 已檢查
- [ ] `python scripts/seed_products.py` 已執行（若需要 demo 資料）

## 功能 Smoke Test

- [ ] 前端可上傳 `png/jpg/webp`，不支援格式會報錯
- [ ] 提交問答後會導向 `/projects/{id}`
- [ ] `queued/generating` 會顯示「處理中」
- [ ] `ready` 可切換三個風格 tab
- [ ] 點擊 hotspot 能開商品卡
- [ ] hotspot 重疊時有選擇 Popover
- [ ] `failed` 狀態可按「重新嘗試」

## API 驗證

- [ ] `GET /health` 回傳 `{ "status": "ok" }`
- [ ] `POST /api/v1/uploads` 可回傳 `storage_key`
- [ ] `POST /api/v1/projects` 可回傳 `project_id`
- [ ] `GET /api/v1/projects/{id}` 在 `ready` 時回傳 `variants`
- [ ] `POST /api/v1/projects/{id}/retry` 僅允許 `failed`

## 測試與品質

- [ ] `cd apps/api && pytest -v` 全綠
- [ ] `cd apps/web && npm run lint` 通過
- [ ] 無未提交變更：`git status --short`

## 上線前提醒

- [ ] 目前生成為 stub（固定圖 + 固定熱區），若要上真實場景需替換 GenerationAdapter
- [ ] 價格顯示目前為輕量提示，最終以購買頁為準
- [ ] 如要 CI 執行 E2E，需補 Playwright 執行流程與 baseURL
