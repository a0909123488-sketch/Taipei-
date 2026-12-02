from __future__ import annotations

import os
import time

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.database import load_historical_results, save_simulation
from src.simulation import DISTRICTS, OFFICIAL_ELECTORS, generate_population, simulate, summarize

st.set_page_config(
    page_title="台北市選舉 ABM 模擬平台",
    page_icon="🗳️",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    if "DATABASE_URL" in st.secrets and not os.getenv("DATABASE_URL"):
        os.environ["DATABASE_URL"] = str(st.secrets["DATABASE_URL"])
except Exception:
    pass

st.markdown("""
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1500px;}
div[data-testid="stMetric"] {background: rgba(128,128,128,.08); padding: 12px; border-radius: 12px;}
.small-note {font-size: .82rem; color: #777;}
</style>
""", unsafe_allow_html=True)

if "run_history" not in st.session_state:
    st.session_state.run_history = []

st.title("🗳️ 台北市選舉代理人模擬平台")
st.caption("Taipei Election Agent-Based Simulation · 研究情境工具")

st.warning(
    "研究限制：代理人是合成個體，不是真實選民。模型不從個人年齡、性別或居住區推斷政治立場；"
    "候選人選擇由使用者設定的整體情境機率獨立抽樣。行政區點陣目前為示意配置，並非真實 GIS 底圖。"
)

with st.sidebar:
    st.header("模擬設定")
    n_agents = st.select_slider(
        "代理人數量", options=[10_000, 25_000, 50_000, 100_000, 150_000, 200_000],
        value=200_000, format_func=lambda x: f"{x:,} 人"
    )
    seed = st.number_input("隨機種子", min_value=0, max_value=2_147_483_647, value=42)
    turnout = st.slider("假設投票率", 0, 100, 72, 1) / 100
    st.divider()
    st.subheader("候選人情境")
    candidate_a = st.text_input("候選人 A", "候選人 A")
    candidate_b = st.text_input("候選人 B", "候選人 B")
    candidate_c = st.text_input("候選人 C（可設 0%）", "其他候選人")
    share_a = st.slider("A 支持機率", 0, 100, 50)
    share_b = st.slider("B 支持機率", 0, 100, 50)
    remaining = max(0, 100 - share_a - share_b)
    st.caption(f"C 可分配比例：{remaining}%")
    if share_a + share_b > 100:
        st.error("A 與 B 的支持機率合計不可超過 100%。")
        share_c = 0
    else:
        share_c = remaining
    st.divider()
    speed = st.select_slider("動畫速度", options=["慢", "一般", "快"], value="一般")
    steps = st.slider("動畫更新次數", 10, 80, 40, 5)
    run_button = st.button("▶ 執行模擬", type="primary", use_container_width=True)

st.markdown("### 全市人口基準")
m1, m2, m3 = st.columns(3)
m1.metric("2026 市長選舉人數", f"{OFFICIAL_ELECTORS:,}")
m2.metric("代理人樣本", f"{n_agents:,}")
m3.metric("平均代理人權重", f"{OFFICIAL_ELECTORS / n_agents:,.2f} 人")
st.caption("選舉人總數、12 區男女選舉人數及全市年齡 × 性別分布採中選會官方統計；行政區 × 年齡 × 性別交叉格因無官方完整交叉表，按各區官方男女總數及全市同性交叉年齡比例估計。")

if "population_cache" not in st.session_state or st.session_state.get("population_n") != n_agents or st.session_state.get("population_seed") != int(seed):
    with st.spinner("正在建立合成代理人…"):
        st.session_state.population_cache = generate_population(n_agents, int(seed))
        st.session_state.population_n = n_agents
        st.session_state.population_seed = int(seed)

population = st.session_state.population_cache

def dot_figure(pop, voted_mask, choice, title="代理人即時狀態"):
    # Render a deterministic subset for mobile performance; all agents remain in the model.
    sample_n = min(9000, len(pop.agent_id))
    indices = np.linspace(0, len(pop.agent_id) - 1, sample_n, dtype=int)
    states = np.where(~voted_mask[indices], 0, choice[indices] + 1)
    palette = ["#a8adb5", "#2563eb", "#e05252", "#16a36a"]
    names = ["尚未投票", candidate_a, candidate_b, candidate_c]
    fig = go.Figure()
    for state, name, color in zip(range(4), names, palette):
        mask = states == state
        if mask.any():
            fig.add_trace(go.Scattergl(
                x=pop.x[indices][mask], y=pop.y[indices][mask],
                mode="markers", name=name,
                marker={"size": 4, "color": color, "opacity": 0.78},
                hoverinfo="skip",
            ))
    for i, district_name in enumerate(DISTRICTS):
        col, row = i % 4, i // 4
        fig.add_annotation(x=col + .5, y=row + .5, text=district_name,
                           showarrow=False, font={"size": 10, "color": "#ffffff"},
                           bgcolor="rgba(25,35,50,.55)", borderpad=2)
    fig.update_layout(
        title=title, height=440, margin={"l": 5, "r": 5, "t": 45, "b": 5},
        xaxis={"visible": False, "range": [0, 4]},
        yaxis={"visible": False, "range": [3, 0], "scaleanchor": "x"},
        legend={"orientation": "h", "y": -0.08},
        plot_bgcolor="#eef1f5", paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig

empty_voted = np.zeros(n_agents, dtype=bool)
empty_choice = np.full(n_agents, -1, dtype=np.int16)

left, right = st.columns([1.55, 1])
with left:
    map_slot = st.empty()
    map_slot.plotly_chart(dot_figure(population, empty_voted, empty_choice, "代理人分布（模擬開始前）"), use_container_width=True)
with right:
    st.subheader("模擬參數摘要")
    st.metric("假設投票率", f"{turnout:.0%}")
    st.metric("A / B / C 支持機率", f"{share_a}% / {share_b}% / {share_c}%")
    st.info("每個點代表一位合成代理人。灰色＝尚未投票；彩色＝已投票並抽中相應候選人。為維持手機流暢，畫面抽樣顯示最多 9,000 點，底層仍運算全部代理人。")

st.divider()
st.subheader("即時統計圖表")
chart_left, chart_right = st.columns(2)
vote_chart_slot = chart_left.empty()
district_chart_slot = chart_right.empty()
status_slot = st.empty()
progress_slot = st.empty()

def render_charts(history, district_rates):
    steps_x = [x["step"] for x in history]
    fig_votes = go.Figure()
    labels = [candidate_a, candidate_b, candidate_c]
    colors = ["#2563eb", "#e05252", "#16a36a"]
    for j, label in enumerate(labels):
        fig_votes.add_trace(go.Scatter(
            x=steps_x, y=[x["weighted_votes"][j] for x in history],
            mode="lines", name=label, line={"width": 3, "color": colors[j]}
        ))
    fig_votes.update_layout(title="候選人累積加權得票", xaxis_title="模擬步數",
                            yaxis_title="代表選民人數", height=330,
                            margin={"l": 10, "r": 10, "t": 45, "b": 35})
    vote_chart_slot.plotly_chart(fig_votes, use_container_width=True)

    fig_district = go.Figure(go.Bar(
        x=DISTRICTS, y=np.asarray(district_rates) * 100,
        marker_color="#4b8fca", text=[f"{v:.1f}%" for v in np.asarray(district_rates)*100],
        textposition="outside"
    ))
    fig_district.update_layout(title="各行政區累積投票率", yaxis_title="投票率 (%)",
                               yaxis_range=[0, 100], height=330,
                               margin={"l": 10, "r": 10, "t": 45, "b": 75})
    district_chart_slot.plotly_chart(fig_district, use_container_width=True)

if run_button:
    if not candidate_a.strip() or not candidate_b.strip() or not candidate_c.strip():
        st.error("請填寫候選人標籤。")
        st.stop()
    if len({candidate_a.strip(), candidate_b.strip(), candidate_c.strip()}) != 3:
        st.error("三個候選人標籤必須不同。")
        st.stop()
    if share_a + share_b > 100:
        st.error("候選人機率設定錯誤。")
        st.stop()

    labels = [candidate_a.strip(), candidate_b.strip(), candidate_c.strip()]
    shares = [share_a / 100, share_b / 100, share_c / 100]
    result = simulate(population, turnout, labels, shares, int(seed), steps)
    history = []
    delay = {"慢": 0.30, "一般": 0.12, "快": 0.035}[speed]
    st.info("動畫執行中。模型已一次完成獨立代理人抽樣，現在依時間步展示投票狀態的累積更新。")
    for frame in result.frames:
        history.append(frame)
        # Use the frame's cumulative voted count to reveal the corresponding shuffled voters.
        reveal_n = frame["voted_count"]
        visible = np.zeros(n_agents, dtype=bool)
        visible[result.event_order[:reveal_n]] = True
        map_slot.plotly_chart(dot_figure(population, visible, result.choice, f"代理人即時投票狀態｜第 {frame['step']} / {steps} 步"), use_container_width=True)
        render_charts(history, frame["district_turnout"])
        progress_slot.progress(frame["step"] / steps, text=f"模擬進度 {frame['step']} / {steps}")
        status_slot.write(f"已顯示投票代理人：{reveal_n:,} / {n_agents:,}")
        time.sleep(delay)

    summary = summarize(result)
    try:
        persisted_id = save_simulation(
            result, int(seed),
            {"turnout_rate": turnout, "candidate_labels": labels,
             "candidate_shares": shares, "n_steps": steps}
        )
        if persisted_id:
            st.caption(f"本次模擬已儲存至 PostgreSQL：{persisted_id}")
    except Exception as exc:
        st.warning(f"模擬已完成，但資料庫儲存失敗：{exc}")
    st.success("模擬完成")
    st.session_state.run_history.append({
        "模擬次數": len(st.session_state.run_history) + 1,
        "隨機種子": int(seed),
        "代理人數": summary["agents"],
        "假設投票率": turnout,
        "實際模擬投票率": summary["turnout"],
        "候選人 A": labels[0],
        "A 加權得票": summary["candidate_votes"][labels[0]],
        "候選人 B": labels[1],
        "B 加權得票": summary["candidate_votes"][labels[1]],
        "候選人 C": labels[2],
        "C 加權得票": summary["candidate_votes"][labels[2]],
    })
    c1, c2, c3 = st.columns(3)
    c1.metric("加權投票率", f"{summary['turnout']:.2%}")
    c2.metric("代表投票人數", f"{summary['voted_electors']:,.0f}")
    c3.metric("合成代理人", f"{summary['agents']:,}")
    st.subheader("候選人模擬結果")
    result_table = pd.DataFrame([
        {"候選人": name, "加權得票": round(votes), "得票率": votes / max(summary["voted_electors"], 1)}
        for name, votes in summary["candidate_votes"].items()
    ])
    result_table["得票率"] = result_table["得票率"].map(lambda x: f"{x:.2%}")
    st.dataframe(result_table, use_container_width=True, hide_index=True)
    export = pd.DataFrame([{
        "agents": summary["agents"],
        "represented_electors": round(summary["represented_electors"]),
        "turnout_rate": summary["turnout"],
        "seed": int(seed),
        "candidate_a": labels[0],
        "candidate_a_votes": summary["candidate_votes"][labels[0]],
        "candidate_b": labels[1],
        "candidate_b_votes": summary["candidate_votes"][labels[1]],
        "candidate_c": labels[2],
        "candidate_c_votes": summary["candidate_votes"][labels[2]],
        "district_allocation": "official district/sex margins; district-age-sex cells estimated",
    }])
    st.download_button("下載本次模擬 CSV", export.to_csv(index=False).encode("utf-8-sig"),
                       "taipei_abm_simulation.csv", "text/csv")
else:
    render_charts([], np.zeros(len(DISTRICTS)))
    st.caption("調整左側參數後，按「執行模擬」開始動畫。模擬結果是使用者設定的假設情境，不是民調或選舉預測。")

with st.expander("資料來源與模型假設"):
    st.markdown("""
    **官方資料**
    - 中央選舉委員會：2026 年台北市長選舉人數 2,031,431 人。
    - 中央選舉委員會：2026 年台北市各年齡層及性別選舉人數統計。
    - 台北市政府資料大平台：各行政區人口數按年齡分（居民人口資料，不等同選舉人數）。

    **目前模型假設**
    1. 20 萬代理人依 12 區官方男女選舉人數及全市同性交叉年齡比例估計分層。
    2. 由於目前未取得「行政區 × 年齡 × 性別」官方交叉表；行政區與性別邊際採官方數字，區內年齡分布按全市同性交叉年齡比例估計。
    3. 候選人選擇由使用者設定的全體機率獨立抽樣，不把歷史行政區得票率轉成個人政治傾向。
    4. 點陣位置為 12 區示意格，不代表實際地理座標；正式 GIS 圖層待匯入官方行政區界線。
    5. 代理人權重使樣本加權總和對應 2,031,431 名選舉人。
    """)

if st.session_state.run_history:
    st.divider()
    st.subheader("歷次情境比較")
    history_df = pd.DataFrame(st.session_state.run_history)
    st.dataframe(history_df, use_container_width=True, hide_index=True)
    if st.button("清除本次瀏覽器工作階段的比較紀錄"):
        st.session_state.run_history = []
        st.rerun()


with st.expander("歷史選舉資料庫與結果比較"):
    try:
        historical = load_historical_results()
        if historical.empty:
            st.info(
                "目前尚未匯入歷史選舉結果，或尚未設定 DATABASE_URL。"
                "請先依 README 的歷史資料匯入流程匯入中選會彙總資料。"
            )
        else:
            election_options = (
                historical[["election_year", "election_type"]]
                .drop_duplicates()
                .sort_values(["election_year", "election_type"])
            )
            selected = st.selectbox(
                "選擇歷史選舉",
                election_options.to_records(index=False),
                format_func=lambda x: f"{x[0]}｜{x[1]}",
            )
            selected_history = historical[
                (historical["election_year"] == selected[0])
                & (historical["election_type"] == selected[1])
            ]
            st.dataframe(selected_history, use_container_width=True, hide_index=True)
            by_candidate = (
                selected_history.groupby("candidate_name", as_index=False)["votes"]
                .sum()
                .sort_values("votes", ascending=False)
            )
            historical_fig = go.Figure(go.Bar(
                x=by_candidate["candidate_name"],
                y=by_candidate["votes"],
                marker_color="#64748b",
            ))
            historical_fig.update_layout(
                title="歷史選舉候選人得票（匯入資料）",
                yaxis_title="票數",
                height=340,
                margin={"l": 10, "r": 10, "t": 45, "b": 70},
            )
            st.plotly_chart(historical_fig, use_container_width=True)
    except Exception as exc:
        st.warning(f"讀取歷史選舉資料失敗：{exc}")
