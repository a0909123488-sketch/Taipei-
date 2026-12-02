# 部署指南：手機瀏覽器使用

## A. 最快方式：Streamlit Community Cloud

1. 將 GitHub Repository 設為可供 Streamlit Cloud 讀取（公開或授權連結）。
2. 前往 https://share.streamlit.io/ 並使用 GitHub 登入。
3. 選擇本 Repository。
4. Main file path 填入 `app.py`。
5. 點選 Deploy。
6. 部署完成後會取得一個 HTTPS 網址，手機 Chrome / Safari 可直接開啟，也可加入主畫面。

Streamlit Cloud 的部署環境會依 `requirements.txt` 安裝套件。

## B. 啟用 PostgreSQL（可選）

先建立 PostgreSQL 資料庫（例如 Neon 或 Supabase），再於部署平台的 Secrets 設定：

```toml
DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require"
```

不要把連線字串、密碼或 API key 寫進 GitHub。

本機初始化資料庫：

```bash
# macOS / Linux
export DATABASE_URL="postgresql://..."

# Windows PowerShell
$env:DATABASE_URL="postgresql://..."

python scripts/init_database.py
```

有設定 `DATABASE_URL` 時，網站會將每次模擬的參數、執行紀錄及行政區彙總快照寫入 PostgreSQL。MVP 暫不將每位代理人的完整狀態逐筆寫入資料庫，以避免大量寫入拖慢互動。

## C. 本機啟動

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## D. 手機使用

部署完成後，直接使用手機瀏覽器打開 Streamlit Cloud 網址。動畫可調整速度及代理人數量；若手機記憶體較小，先選 10,000 或 50,000 代理人測試，再提高到 200,000。
