import json, glob
from pathlib import Path
import pandas as pd

rows = []
for f in glob.glob("data/raw/*.json"):
    with open(f, encoding="utf-8") as fh:
        match = json.load(fh)
    info = match["info"]

    for inning_no, inning in enumerate(match["innings"], start=1):
        for over in inning["overs"]:
            for ball_no, d in enumerate(over["deliveries"], start=1):
                wickets = d.get("wickets", [])
                extras = d.get("extras", {})
                rows.append({
                    "match_id": Path(f).stem,
                    "date": info["dates"][0],
                    "season": int(info["dates"][0][:4]) - 2023,
                    "inning": inning_no,
                    "super_over": inning.get("super_over", False),
                    "batting_team": inning["team"],
                    "over": over["over"] + 1,
                    "ball": ball_no,
                    "batter": d["batter"],
                    "bowler": d["bowler"],
                    "batter_runs": d["runs"]["batter"],
                    "total_runs": d["runs"]["total"],
                    "wides": extras.get("wides", 0),
                    "noballs": extras.get("noballs", 0),
                    "wicket_kind": wickets[0]["kind"] if wickets else None,
                    "player_out": wickets[0]["player_out"] if wickets else None,
                })

df = pd.DataFrame(rows)
df["batting_team"] = df["batting_team"].replace("Kathmandu Gurkhas", "Kathmandu Gorkhas")
df.to_csv("data/deliveries.csv", index=False)
print(df.groupby("season")["match_id"].nunique())