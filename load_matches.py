import json, glob
from pathlib import Path
import pandas as pd

rows = []
for f in glob.glob("data/raw/*.json"):
    with open(f, encoding="utf-8") as fh:
        info = json.load(fh)["info"]
    outcome = info["outcome"]
    by = outcome.get("by", {})

    rows.append({
        "match_id": Path(f).stem,
        "date": info["dates"][0],
        "season": int(info["dates"][0][:4]) - 2023,
        "team1": info["teams"][0],
        "team2": info["teams"][1],
        "toss_winner": info["toss"]["winner"],
        "toss_decision": info["toss"]["decision"],
        "winner": outcome.get("winner", outcome.get("eliminator")),
        "result": outcome.get("result", "win"),
        "win_by_runs": by.get("runs"),
        "win_by_wickets": by.get("wickets"),
        "player_of_match": info.get("player_of_match", [None])[0],
    })

df = pd.DataFrame(rows).sort_values("date")
df = df.replace("Kathmandu Gurkhas", "Kathmandu Gorkhas")
df.to_csv("data/matches.csv", index=False)

decided = df.dropna(subset=["winner"])
print(len(df), "matches")
print("Toss winner won:", round((decided["toss_winner"] == decided["winner"]).mean() * 100, 1), "%")

decided = decided.assign(toss_won_match=decided["toss_winner"] == decided["winner"])
print(decided.groupby(["season", "toss_decision"])["toss_won_match"].agg(["count", "mean"]))