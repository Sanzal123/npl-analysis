import pandas as pd

df = pd.read_csv("data/deliveries.csv")
df = df[~df["super_over"]].copy()

# Batting: wides don't count as balls faced
df["faced"] = df["wides"] == 0
bat = df.groupby("batter").agg(
    runs=("batter_runs", "sum"),
    balls=("faced", "sum"),
)
bat["strike_rate"] = (bat["runs"] / bat["balls"] * 100).round(1)

# Bowling: byes and leg byes aren't charged to the bowler
df["bowler_runs"] = df["batter_runs"] + df["wides"] + df["noballs"]
df["legal"] = (df["wides"] == 0) & (df["noballs"] == 0)
credited = ["bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"]
df["wicket"] = df["wicket_kind"].isin(credited)

bowl = df.groupby("bowler").agg(
    runs=("bowler_runs", "sum"),
    balls=("legal", "sum"),
    wickets=("wicket", "sum"),
)
bowl["economy"] = (bowl["runs"] / bowl["balls"] * 6).round(2)

print("Top run scorers\n", bat.nlargest(10, "runs"))
print("\nBest strike rates (min 100 balls)\n",
      bat[bat["balls"] >= 100].nlargest(10, "strike_rate"))
print("\nTop wicket takers\n", bowl.nlargest(10, "wickets"))
print("\nBest economy (min 20 overs)\n",
      bowl[bowl["balls"] >= 120].nsmallest(10, "economy"))

import matplotlib.pyplot as plt

top = bat[bat["balls"] >= 150]
plt.figure(figsize=(10, 6))
plt.scatter(top["runs"], top["strike_rate"])

names = set(top.nlargest(8, "runs").index) | set(top.nlargest(5, "strike_rate").index)
for name in names:
    plt.annotate(name, (top.loc[name, "runs"], top.loc[name, "strike_rate"]), fontsize=8)

plt.title("NPL seasons 1-3: runs vs strike rate (min 150 balls)")
plt.xlabel("Runs")
plt.ylabel("Strike rate")
plt.tight_layout()
plt.savefig("batting_scatter.png", dpi=150)
plt.show()