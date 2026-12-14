from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="NPL Analysis", page_icon="🏏", layout="wide")


@st.cache_data
def load():
    matches = pd.read_csv("data/matches.csv")
    balls = pd.read_csv("data/deliveries.csv")
    balls = balls[~balls["super_over"]].copy()
    balls["faced"] = balls["wides"] == 0
    balls["legal"] = (balls["wides"] == 0) & (balls["noballs"] == 0)
    balls["bowler_runs"] = balls["batter_runs"] + balls["wides"] + balls["noballs"]
    credited = ["bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"]
    balls["wicket"] = balls["wicket_kind"].isin(credited)
    balls["four"] = balls["batter_runs"] == 4
    balls["six"] = balls["batter_runs"] == 6
    return matches, balls


all_matches, all_balls = load()

st.markdown("""
<style>
.stApp { background: #f5f7fc; color: #14213d; }
[data-testid="stSidebar"] { background: #003893; }
[data-testid="stSidebar"] label p, [data-testid="stSidebar"] [data-testid="stSliderThumbValue"] { color: #ffffff; }
h1, h2, h3 { color: #003893; }
h1 { border-bottom: 5px solid #dc143c; padding-bottom: .4rem; }
[data-testid="stMetric"] { background: #ffffff; border-top: 4px solid #dc143c;
  border-radius: 8px; padding: .8rem 1rem; }
button[data-baseweb="tab"][aria-selected="true"] p { color: #dc143c; font-weight: 700; }
</style>
""", unsafe_allow_html=True)


def logo(name):
    path = Path("assets") / f"{name}.png"
    return str(path) if path.exists() else None


left, right = st.columns([1, 6], vertical_alignment="center")
if logo("npl"):
    left.image(logo("npl"), width=120)
right.title("Nepal Premier League: Seasons 1-3")
season = st.sidebar.selectbox("Season", ["All", 1, 2, 3])
min_balls = st.sidebar.slider("Minimum balls faced or bowled", 10, 200, 60, 10)

matches, balls = all_matches, all_balls
if season != "All":
    matches = matches[matches["season"] == season]
    balls = balls[balls["season"] == season]

# Summary numbers
decided = matches.dropna(subset=["winner"])
toss_pct = (decided["toss_winner"] == decided["winner"]).mean() * 100
cols = st.columns(5)
cols[0].metric("Matches", len(matches))
cols[1].metric("Runs", f"{balls['total_runs'].sum():,}")
cols[2].metric("Fours", f"{balls['four'].sum():,}")
cols[3].metric("Sixes", f"{balls['six'].sum():,}")
cols[4].metric("Toss winner won", f"{toss_pct:.1f}%")

# Player tables
bat = balls.groupby("batter").agg(
    runs=("batter_runs", "sum"), balls=("faced", "sum"),
    fours=("four", "sum"), sixes=("six", "sum"))
bat["strike_rate"] = (bat["runs"] / bat["balls"] * 100).round(1)

bowl = balls.groupby("bowler").agg(
    runs=("bowler_runs", "sum"), balls=("legal", "sum"), wickets=("wicket", "sum"))
bowl["economy"] = (bowl["runs"] / bowl["balls"] * 6).round(2)

teams_tab, bat_tab, bowl_tab, over_tab = st.tabs(
    ["Teams", "Batting", "Bowling", "Over by over"])

with teams_tab:
    names = sorted(set(matches["team1"]) | set(matches["team2"]))
    for start in range(0, len(names), 4):
        for col, name in zip(st.columns(4), names[start:start + 4]):
            with col.container(border=True):
                if logo(name):
                    st.image(logo(name), width=90)
                st.markdown(f"**{name}**")
    played = pd.concat([matches["team1"], matches["team2"]]).value_counts()
    table = pd.DataFrame({"played": played})
    table["won"] = matches["winner"].value_counts()
    table = table.fillna(0).astype(int)
    table["win_%"] = (table["won"] / table["played"] * 100).round(1)
    st.dataframe(table.sort_values("win_%", ascending=False), use_container_width=True)
    st.subheader("Player of the match awards")
    st.bar_chart(matches["player_of_match"].value_counts().head(10))

with bat_tab:
    data = bat[bat["balls"] >= min_balls].reset_index()
    fig = px.scatter_3d(data, x="runs", y="strike_rate", z="sixes",
                        color="strike_rate", hover_name="batter",
                        color_continuous_scale="Turbo", height=650)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(data.sort_values("runs", ascending=False),
                 use_container_width=True, hide_index=True)

with bowl_tab:
    data = bowl[bowl["balls"] >= min_balls].reset_index()
    fig = px.scatter_3d(data, x="wickets", y="economy", z="balls",
                        color="economy", hover_name="bowler",
                        color_continuous_scale="Turbo_r", height=650)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(data.sort_values("wickets", ascending=False),
                 use_container_width=True, hide_index=True)

with over_tab:
    st.caption("Run rate in each over across all seasons. Drag to rotate.")
    first_two = all_balls[all_balls["inning"] <= 2]
    grouped = first_two.groupby(["season", "over"])
    rate = (grouped["total_runs"].sum() / grouped["legal"].sum() * 6).unstack()
    fig = go.Figure(go.Surface(
        x=rate.columns, y=rate.index, z=rate.values, colorscale="Turbo"))
    fig.update_layout(height=650, scene=dict(
        xaxis_title="Over", yaxis=dict(title="Season", dtick=1),
        zaxis_title="Runs per over"))
    st.plotly_chart(fig, use_container_width=True)