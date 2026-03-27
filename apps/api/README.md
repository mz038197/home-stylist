# homestylist-api

FastAPI 後端（MVP）。詳見專案根目錄 `docs/superpowers/plans/2025-03-27-soft-furnishing-mvp.md`。

## 需求

- Python 3.12+

## 安裝

```bash
cd apps/api
python -m venv .venv
.\.venv\Scripts\activate   # Windows
pip install -e ".[dev]"
```

## 啟動（開發）

```bash
# 自 apps/api 目錄
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API 文件：<http://localhost:8000/docs>

## 測試

```bash
pytest -v
```
