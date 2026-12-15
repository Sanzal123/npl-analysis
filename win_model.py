import glob
import json

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss

rows = []
for f in glob.glob("data/raw/*.json"):
    with open(f, encoding="utf-8") as fh:
        match = json.load(fh)
    info, innings = match["info"], match["innings"]
    winner = info["outcome"].get("winner")
    # Skip ties, no results, rain-adjusted games and shortened chases
    if not winner or "method" in info["outcome"] or len(innings) < 2:
        continue
    chase = innings[1]
    target = chase.get("target", {})
    if target.get("overs") != 20:
        continue

    runs = balls = wickets = 0
    for over in chase["overs"]:
        for d in over["deliveries"]:
            runs += d["runs"]["total"]
            extras = d.get("extras", {})
            if "wides" not in extras and "noballs" not in extras:
                balls += 1
            wickets += sum(w["kind"] != "retired hurt" for w in d.get("wickets", []))
            needed = target["runs"] - runs
            # Only keep states where the match is still undecided
            if needed > 0 and balls < 120 and wickets < 10:
                rows.append({
                    "match": f'{info["dates"][0]}: {" vs ".join(info["teams"])}',
                    "chasing_team": chase["team"],
                    "ball": balls,
                    "season": int(info["dates"][0][:4]) - 2023,
                    "runs_needed": needed,
                    "balls_left": 120 - balls,
                    "wickets_left": 10 - wickets,
                    "required_rate": needed / (120 - balls) * 6,
                    "won": int(chase["team"] == winner),
                })

df = pd.DataFrame(rows)
features = ["runs_needed", "balls_left", "wickets_left", "required_rate"]
train, test = df[df["season"] < 3], df[df["season"] == 3]

model = LogisticRegression(max_iter=5000)
model.fit(train[features], train["won"])
prob = model.predict_proba(test[features])[:, 1]

# Baseline: always give the chance seen in seasons 1 and 2
base = [train["won"].mean()] * len(test)

print("Tested on season 3 (not used for training)")
print("Accuracy:", round(accuracy_score(test["won"], prob > 0.5) * 100, 1), "%")
print("Brier score (lower is better):", round(brier_score_loss(test["won"], prob), 3))
print("Baseline Brier score:", round(brier_score_loss(test["won"], base), 3))

# Save the season 3 predictions for the dashboard
out = test[["match", "chasing_team", "ball"]].assign(win_probability=(prob * 100).round(1))
out.to_csv("data/win_probability.csv", index=False)
print("Saved data/win_probability.csv")