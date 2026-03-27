# 本機基礎設施

## 服務與埠號

| 服務 | 埠號 | 說明 |
|------|------|------|
| PostgreSQL | 5432 | 資料庫，使用者/密碼/庫名見 `docker-compose.yml` |
| Redis | 6379 | 佇列／快取（後續背景任務） |
| MinIO API | 9000 | S3 相容 API |
| MinIO Console | 9001 | 網頁管理；預設帳密見 compose |
| Chroma HTTP | 8001 | 向量庫（容器內 8000，對應本機 **8001**，避免與 API 8000 衝突） |

## 預設 Bucket

`minio-init` 會嘗試建立 bucket：`homestylist-uploads`（若已存在則略過）。

## 啟動

```bash
docker compose -f infra/docker-compose.yml up -d
```

## 停止

```bash
docker compose -f infra/docker-compose.yml down
```
