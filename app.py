import base64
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
.team-card { height: 210px; margin-bottom: 1rem; background: #ffffff; border-radius: 14px;
  border-bottom: 5px solid #dc143c; box-shadow: 0 4px 14px rgba(0,56,147,.12);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: .9rem;
  transition: transform .2s; }
.team-card:hover { transform: translateY(-4px); }
.team-card img { width: 130px; height: 130px; object-fit: contain; }
.team-card b { color: #003893; }
.block-container h1 { background: linear-gradient(90deg, #003893, #dc143c); color: #ffffff;
  border: 0; border-radius: 14px; padding: 1rem 1.4rem; }
[data-testid="stMetric"] { box-shadow: 0 4px 14px rgba(0,56,147,.10); }
@media (max-width: 640px) {
  .block-container h1 { font-size: 1.4rem; padding: .7rem 1rem; }
  .team-card { height: 180px; }
  .team-card img { width: 100px; height: 100px; }
}
</style>
""", unsafe_allow_html=True)


def logo(name):
    path = Path("assets") / f"{name}.png"
    return str(path) if path.exists() else None


def logo_uri(name):
    path = logo(name)
    if path:
        return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def show_players(data, who):
    # Put each player's team logo beside the name
    data = data.copy()
    data.insert(0, "logo", data["team"].map(logo_uri))
    order = ["logo", who, "team"] + [c for c in data.columns if c not in ("logo", who, "team")]
    st.dataframe(data[order], use_container_width=True, hide_index=True, row_height=44,
                 column_config={"logo": st.column_config.ImageColumn("", width="small")})


def latest_team(rows, player, team):
    # A player's most recent team within the chosen season
    return rows.sort_values("date").groupby(player)[team].last()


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

# Work out each bowler's team: the side that was not batting
balls = balls.merge(matches[["match_id", "team1", "team2"]], on="match_id")
balls["bowling_team"] = balls["team2"].where(balls["batting_team"] == balls["team1"], balls["team1"])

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

bat["team"] = latest_team(balls, "batter", "batting_team")
bowl["team"] = latest_team(balls, "bowler", "bowling_team")

overview_tab, teams_tab, bat_tab, bowl_tab, compare_tab, insight_tab, over_tab, race_tab = st.tabs(
    ["Overview", "Teams", "Batting", "Bowling", "Compare", "Insights", "Over by over", "3D animation"])

with overview_tab:
    st.subheader("Key findings")
    wins = matches["winner"].value_counts()
    top_bat = bat["runs"].idxmax()
    top_bowl = bowl["wickets"].idxmax()
    fielded = (decided["toss_decision"] == "field").mean() * 100
    st.markdown(f"""
- **Most wins:** {", ".join(wins[wins == wins.max()].index)} ({wins.max()})
- **Top run scorer:** {top_bat}, {bat.loc[top_bat, "runs"]} runs
- **Top wicket taker:** {top_bowl}, {bowl.loc[top_bowl, "wickets"]} wickets
- **Toss:** captains chose to field first {fielded:.0f}% of the time, and the toss winner won {toss_pct:.1f}% of decided matches
""")
    st.caption("Figures follow the season selected in the sidebar.")

with teams_tab:
    names = sorted(set(matches["team1"]) | set(matches["team2"]))
    for start in range(0, len(names), 4):
        for col, name in zip(st.columns(4), names[start:start + 4]):
            image = f'<img src="{logo_uri(name)}">' if logo(name) else ""
            col.markdown(f'<div class="team-card">{image}<b>{name}</b></div>',
                         unsafe_allow_html=True)
    played = pd.concat([matches["team1"], matches["team2"]]).value_counts()
    table = pd.DataFrame({"played": played})
    table["won"] = matches["winner"].value_counts()
    table = table.fillna(0).astype(int)
    table["win_%"] = (table["won"] / table["played"] * 100).round(1)
    st.dataframe(table.sort_values("win_%", ascending=False), use_container_width=True)
    st.subheader("Player of the match awards")
    awards = matches["player_of_match"].value_counts().head(10)
    teams = pd.concat([bowl["team"], bat["team"]])
    teams = teams[~teams.index.duplicated(keep="last")]
    top = pd.DataFrame({"player": awards.index, "awards": awards.values,
                        "team": awards.index.map(teams)})
    show_players(top, "player")

with bat_tab:
    data = bat[bat["balls"] >= min_balls].reset_index()
    fig = px.scatter_3d(data, x="runs", y="strike_rate", z="sixes",
                        color="strike_rate", hover_name="batter", hover_data=["team"],
                        color_continuous_scale="Turbo", height=650)
    st.plotly_chart(fig, use_container_width=True)
    show_players(data.sort_values("runs", ascending=False), "batter")

with bowl_tab:
    data = bowl[bowl["balls"] >= min_balls].reset_index()
    fig = px.scatter_3d(data, x="wickets", y="economy", z="balls",
                        color="economy", hover_name="bowler", hover_data=["team"],
                        color_continuous_scale="Turbo_r", height=650)
    st.plotly_chart(fig, use_container_width=True)
    show_players(data.sort_values("wickets", ascending=False), "bowler")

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

with race_tab:
    st.caption("Press Play to watch the 10 leading run scorers build their totals match day by match day.")
    leaders = bat.nlargest(10, "runs").index
    daily = balls[balls["batter"].isin(leaders)].groupby(["date", "batter"])[
        ["batter_runs", "faced", "six"]].sum()
    full = pd.MultiIndex.from_product([sorted(balls["date"].unique()), leaders],
                                      names=["date", "batter"])
    race = daily.reindex(full, fill_value=0).astype(int).groupby(level="batter").cumsum().reset_index()
    race["strike_rate"] = (race["batter_runs"] / race["faced"].clip(lower=1) * 100).round(1)
    fig = px.scatter_3d(
        race, x="batter_runs", y="strike_rate", z="six", color="batter", text="batter",
        animation_frame="date", animation_group="batter", height=700,
        range_x=[0, race["batter_runs"].max() * 1.1], range_y=[0, 220],
        range_z=[0, race["six"].max() + 2],
        labels={"batter_runs": "Runs", "strike_rate": "Strike rate", "six": "Sixes"})
    st.plotly_chart(fig, use_container_width=True)

with insight_tab:
    st.subheader("Run rate by phase")
    phase = pd.cut(balls["over"], [0, 6, 15, 20],
                   labels=["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"])
    grouped = balls.groupby([phase, "batting_team"], observed=True)
    rr = (grouped["total_runs"].sum() / grouped["legal"].sum() * 6).round(2)
    rr = rr.rename("run_rate").reset_index()
    st.plotly_chart(px.bar(rr, x="batting_team", y="run_rate", color="over", barmode="group"),
                    use_container_width=True)

    chasers = balls[balls["inning"] == 2].groupby("match_id")["batting_team"].first()
    result = matches.set_index("match_id")["winner"].dropna()
    common = chasers.index.intersection(result.index)
    st.metric("Matches won by the chasing side",
              f"{(chasers[common] == result[common]).mean() * 100:.1f}%")

    st.subheader("Head to head: wins of the row team against the column team")
    games = matches.dropna(subset=["winner"])
    loser = games["team2"].where(games["winner"] == games["team1"], games["team1"])
    grid = pd.crosstab(games["winner"], loser)
    st.plotly_chart(px.imshow(grid, text_auto=True, color_continuous_scale="Reds",
                              labels=dict(x="Beaten team", y="Winner", color="Wins")),
                    use_container_width=True)

with compare_tab:
    names = bat.sort_values("runs", ascending=False).index.tolist()
    chosen = st.multiselect("Batters to compare", names, default=names[:3])
    if chosen:
        show_players(bat.loc[chosen].reset_index(), "batter")
        picked = balls[balls["batter"].isin(chosen)]
        per_over = picked.groupby(["batter", "over"])[["batter_runs", "faced"]].sum()
        per_over = per_over["batter_runs"].groupby(level=0).cumsum().rename("runs").reset_index()
        st.plotly_chart(px.line_3d(per_over, x="over", y="batter", z="runs",
                                   color="batter", height=600), use_container_width=True)
        st.caption("Total runs each batter has scored up to each over of an innings.")
    else:
        st.info("Choose at least one batter.")

st.divider()
st.subheader("Win probability: season 3 chases")
if Path("data/win_probability.csv").exists():
    wp = pd.read_csv("data/win_probability.csv")
    pick = st.selectbox("Match", sorted(wp["match"].unique()))
    one = wp[wp["match"] == pick].copy()
    one["overs"] = one["ball"] / 6
    fig = px.line(one, x="overs", y="win_probability", range_y=[0, 100],
                  labels={"overs": "Overs bowled", "win_probability": "Win chance (%)"},
                  title=f'{one["chasing_team"].iloc[0]} chasing')
    fig.add_hline(y=50, line_dash="dash")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Logistic regression trained on seasons 1 and 2. On season 3: "
               "74.0% accuracy, Brier score 0.156 (baseline 0.251).")

st.divider()
st.caption("Data: Cricsheet (Open Data Commons Attribution License). "
           "Super overs are excluded from player statistics.")