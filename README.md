# Taipei Election ABM

台北市選舉代理人模擬研究平台（Taipei Election Agent-Based Simulation Platform）。

> 本專案為公開彙總資料上的合成代理人情境模擬，不是真實民調或選舉預測；不建立真實選民檔案，也不從個人屬性推斷政治立場。

## 目前版本

- [x] 20 萬合成代理人產生器（可調整樣本數）
- [x] 2026 中選會全市年齡 × 性別選舉人統計
- [x] 2026 中選會 12 行政區男女選舉人統計
- [x] 區級年齡 × 性別估計與個體抽樣權重
- [x] 可調整投票率、候選人選擇機率、隨機種子
- [x] 即時累積點陣動畫（畫面最多顯示 9,000 點，模型計算完整樣本）
- [x] 候選人累積得票線圖、行政區投票率長條圖
- [x] CSV 模擬結果匯出
- [x] PostgreSQL schema、初始化程式及彙總快照儲存
- [x] GitHub Actions 測試工作流程
- [ ] 2022 / 2024 / 2026 歷史選舉資料完整標準化匯入
- [ ] 正式行政區 GeoJSON / GIS 點位
- [x] 單次工作階段多情境結果比較
- [ ] 歷史回溯校準與敏感度分析

## 技術

- Python 3.12
- NumPy / pandas：代理人與統計運算
- Streamlit / Plotly：手機可用互動網站及即時圖表
- PostgreSQL / psycopg：模擬執行紀錄及彙總快照

## 本機啟動

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

預設使用 200,000 位代理人。初次測試手機效能時，可先選 10,000 或 50,000。官方人口檔案可用 `python scripts/validate_official_population.py` 檢查總數。

## 人口資料與權重

已納入：
- `data/raw/official_2026_taipei_age_gender.csv`
- `data/raw/official_2026_taipei_district_electorate.csv`

官方 2026 台北市長選舉人數為 2,031,431。行政區總數及各區男女邊際採官方資料；因缺少行政區 × 年齡 × 性別完整交叉表，區級年齡分布以各區官方男女數乘上全市同一性別的年齡比例估計。模型會為各估計分層分配代理人及擴張權重，使加權總人口對應官方總選舉人數。

來源與方法詳見 `data/README.md`、`data/README_OFFICIAL_SOURCES.md` 及 `docs/MODEL_METHOD.md`。

## PostgreSQL（可選）

設定環境變數 `DATABASE_URL` 後初始化：

```bash
python scripts/init_database.py
```

網站會儲存模擬參數及行政區彙總快照。MVP 不逐筆寫入 20 萬個代理人的狀態，以免拖慢互動。

## 部署至手機

依照 [部署指南](docs/DEPLOYMENT.md) 將 Repository 連接 Streamlit Community Cloud，主程式指定 `app.py`。部署後即可用手機瀏覽器開啟 HTTPS 網址。

## 歷史資料匯入

請使用 `data/templates/historical_results_template.csv`，並以中選會選舉資料庫核對選舉類型、行政區、候選人與票數。不同年份及不同選舉類型不可直接視為同一組候選人支持度。完成 PostgreSQL 初始化後，先驗證再匯入：

```bash
python scripts/validate_historical_results.py path/to/cec_results.csv
python scripts/import_historical_results.py path/to/cec_results.csv
```

## 研究限制

1. 代理人是統計合成樣本，不是真實居民或實際投票者。
2. 候選人選擇機率是使用者設定的情境假設，不由年齡、性別或行政區推斷。
3. 點陣座標目前為 12 區示意格，尚非正式 GIS 底圖。
4. 歷史選舉結果應作彙總層級的回溯比較，不得反推個體投票選擇。
5. 官方觀測值、估計值、模擬值必須分開標示。
