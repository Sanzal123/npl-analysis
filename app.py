import pandas as pd
import streamlit as st

matches = pd.read_csv("data/matches.csv")
balls = pd.read_csv("data/deliveries.csv")
balls = balls[~balls["super_over"]]

st.title("Nepal Premier League: Seasons 1-3")
season = st.selectbox("Season", ["All", 1, 2, 3])
if season != "All":
    matches = matches[matches["season"] == season]
    balls = balls[balls["season"] == season]

decided = matches.dropna(subset=["winner"])
toss_pct = (decided["toss_winner"] == decided["winner"]).mean() * 100

col1, col2 = st.columns(2)
col1.metric("Matches", len(matches))
col2.metric("Toss winner won", f"{toss_pct:.1f}%")

st.subheader("Top 10 run scorers")
st.bar_chart(balls.groupby("batter")["batter_runs"].sum().nlargest(10))

st.subheader("Top 10 wicket takers")
credited = ["bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"]
wickets = balls[balls["wicket_kind"].isin(credited)]
st.bar_chart(wickets.groupby("bowler").size().nlargest(10).rename("wickets"))