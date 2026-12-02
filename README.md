# Taipei Election ABM

台北市選舉代理人模擬研究平台（Taipei Election Agent-Based Simulation Platform）。

> 研究用途：以公開、彙總的歷史選舉與人口統計資料建立合成選民代理人，研究群體層級的投票參與與選擇機制。模型輸出是情境模擬，不是個人政治立場推斷，也不應解讀為實際民意或選舉預測。

## 開發狀態

- [x] Phase 1 專案骨架與資料契約
- [x] PostgreSQL 初版 schema
- [x] 分層人口代理人產生器（輸入為經查證的彙總人口分層 CSV）
- [x] 權重與可重現性驗證
- [ ] 匯入並核對官方 2022、2024、2026 選舉結果
- [ ] 匯入台北市 12 區官方人口分層資料
- [ ] 行政區 GIS 點位配置
- [ ] Phase 2 投票行為模型
- [ ] Phase 3 點陣動畫與互動儀表板
- [ ] Phase 4 歷史回溯驗證與敏感度分析

## 技術

- Python 3.12
- pandas / NumPy：資料處理及代理人抽樣
- PostgreSQL：原始資料、模型設定及結果儲存
- Streamlit / Plotly / GeoPandas：後續儀表板與地圖

## 快速開始

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

將已查證的官方彙總人口分層資料整理為 `data/raw/population_strata.csv`。欄位必須包含：

`district_id,district_name,age_group,gender_group,population_count`

每列代表一個「行政區 × 年齡層 × 性別組別」人口層。不得以虛構數字填補缺漏；估計資料必須另行標記並在來源紀錄中說明。

產生 200,000 位合成代理人：

```bash
python -m src.population \
  --input data/raw/population_strata.csv \
  --output data/processed/agents.csv \
  --sample-size 200000 \
  --seed 42
```

檢查產生結果：

```bash
python scripts/validate_population.py data/processed/agents.csv
pytest
```

## 抽樣與權重

採分層比例抽樣。每一層的樣本數以最大餘數法分配，確保總樣本數等於設定值。代理人權重為：

`sample_weight = population_count_h / sample_count_h`

在未加權的分層比例抽樣下，代理人權重總和應等於輸入分層人口總數（浮點誤差容許範圍內）。

## 重要研究限制

1. 2022、2024、2026 選舉的選舉類型、候選人及投票制度不同，不能不經處理就視為同一個結果序列。
2. 區級總得票率不能識別個別選民的政黨認同或投票選擇；不得從區級資料推斷個人政治偏好。
3. 年齡、性別、行政區人口分層若無官方交叉統計，必須標記為估計值並做不確定性分析。
4. 本專案不建立真實個人選民檔案，不使用姓名、精確住址或個人投票紀錄。
5. 歷史資料須保留來源 URL、下載日期、版本、欄位定義及校驗摘要。

## 目錄

- `config/`：模型與專案設定
- `data/raw/`：原始公開資料（不提交大型或受限制資料）
- `data/processed/`：清理後資料及合成代理人
- `database/schema.sql`：PostgreSQL schema
- `scripts/`：資料驗證與匯入工具
- `src/`：核心程式
- `tests/`：測試

## 授權與資料

程式碼授權與各資料來源授權需分別確認。官方資料的使用仍受原資料授權及使用條款約束。
