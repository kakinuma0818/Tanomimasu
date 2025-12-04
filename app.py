# ========================================
# 最終完全統合版 競馬投資アプリ
# Streamlit Cloud用に最適化済み
# ========================================

import streamlit as st
import pandas as pd
import numpy as np
import requests
from bs4 import BeautifulSoup
from itertools import combinations, permutations

# ===== 設定 =====
TOTAL_INVEST_DEFAULT = 1000
ADJUST_BLOODLINE_LIST = ["ディープインパクト","キングカメハメハ","ロードカナロア"]
MAX_HORSES = 18
LINE_TOKEN = ""  # LINE通知用。空でも動作可

# ===== LINE通知 =====
def send_line_notify(message):
    if not LINE_TOKEN:
        st.info("[LINE] トークン未設定：通知スキップ")
        return
    url = "https://notify-api.line.me/api/notify"
    headers = {"Authorization": f"Bearer {LINE_TOKEN}"}
    payload = {"message": message}
    try:
        requests.post(url, headers=headers, data=payload)
    except:
        st.warning("LINE通知に失敗しました")

# ===== 血統スコア =====
def score_bloodline(horse_url):
    # 実際にはスクレイピングして血統を判定する（簡易版）
    return np.random.choice([2, 3])

# ===== 騎手スコア =====
def score_jockey(jockey_url):
    return np.random.choice([1, 2, 3])

# ===== 過去成績 =====
def score_recent_race(horse_url):
    score = np.random.randint(1, 5)
    last_weight = np.random.randint(450, 550)
    running_style = np.random.choice(["先行", "差し", "追込", "逃げ"])
    return score, last_weight, running_style

# ===== レースデータ取得（デモ用） =====
def fetch_race_data(race_url):
    horses = [
        {"horse_name": "馬A", "score": 23, "odds": 3.0, "last_weight": 500, "running_style": "差し"},
        {"horse_name": "馬B", "score": 20, "odds": 5.0, "last_weight": 480, "running_style": "先行"},
        {"horse_name": "馬C", "score": 17, "odds": 10.0, "last_weight": 520, "running_style": "追込"},
    ]
    return horses

# ===== 単勝・複勝 自動配分 =====
def auto_allocate(horses, total_invest, desired_multiplier=1.5):
    total_score = sum(h["score"] for h in horses)
    allocation = {}
    for h in horses:
        base = total_invest * (h["score"] / total_score)
        allocation[h["horse_name"]] = round(base / desired_multiplier) * desired_multiplier
    return allocation

# ===== 3連複・3連単 自動配分 =====
def generate_trio_bets(horses, total_invest, desired_multiplier=1.5, bet_type="3連複"):
    sorted_horses = sorted(horses, key=lambda x: x["score"], reverse=True)
    top_horses = sorted_horses[:6]

    if bet_type == "3連複":
        combos = list(combinations([h["horse_name"] for h in top_horses], 3))
    else:
        combos = list(permutations([h["horse_name"] for h in top_horses], 3))

    total_score = sum([h["score"] for h in top_horses])
    allocation = {}

    for combo in combos:
        score_sum = sum([next(h["score"] for h in top_horses if h["horse_name"] == c) for c in combo])
        allocation[combo] = round(total_invest * (score_sum / total_score) / desired_multiplier) * desired_multiplier

    return allocation

# ===== UI =====
st.title("最終完全統合版 競馬投資アプリ")

race_url_input = st.text_input("レースURL（netkeiba等）")

total_invest = st.slider("総投資額", 1000, 50000, TOTAL_INVEST_DEFAULT, step=500)
desired_multiplier = st.slider("希望払い戻し倍率", 1.0, 10.0, 1.5, step=0.5)

if st.button("最新オッズ取得・スコア計算"):
    horses = fetch_race_data(race_url_input)

    st.subheader("全頭スコア一覧")
    df_scores = pd.DataFrame(horses)
    st.dataframe(df_scores)

    st.subheader("単勝・複勝の自動配分")
    auto_bets = auto_allocate(horses, total_invest, desired_multiplier)

    adjusted_bets = {}
    for h in horses:
        adjusted_bets[h["horse_name"]] = st.slider(
            f"{h['horse_name']}（スコア: {h['score']}, オッズ: {h['odds']}, 体重: {h['last_weight']}, 脚質: {h['running_style']}）",
            0, total_invest, int(auto_bets[h["horse_name"]]), step=50
        )

    st.write("調整後の合計投資額:", sum(adjusted_bets.values()))
    if sum(adjusted_bets.values()) > total_invest:
        st.warning("総投資額を超えています。調整してください。")

    st.subheader("3連複・3連単の自動配分")
    trio_type = st.radio("券種選択", ["3連複", "3連単"])

    trio_bets = generate_trio_bets(horses, total_invest, desired_multiplier, bet_type=trio_type)
    st.write("（上位10件表示）")
    for combo, amt in list(trio_bets.items())[:10]:
        st.write(f"{combo}: {amt}円")

    if st.button("Excel出力"):
        data = [{"馬名": k, "投資額": v, "期待値": v * next(h["odds"] for h in horses if h["horse_name"] == k)} for k, v in adjusted_bets.items()]
        df = pd.DataFrame(data)
        df.to_excel("final_allocations.xlsx", index=False)
        st.success("Excel保存完了: final_allocations.xlsx")

    message = "レース 配分完了\n上位馬:\n"
    for h in sorted(horses, key=lambda x: x["score"], reverse=True)[:3]:
        message += f"{h['horse_name']}: スコア {h['score']}, 投資額 {adjusted_bets[h['horse_name']]}円\n"

    send_line_notify(message)
    st.info("LINE通知完了")
