
import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

joy_only = df[
    (df["Joy"] == 1) &
    (df["Trust"] == 0) &
    (df["Anticipation"] == 0)
]

print("JOY-LABELLED SAMPLES:\n")

print(
    joy_only[["sentence", "Joy", "Trust", "Anticipation"]]
    .head(30)
    .to_string(index=False)
)

print("\nTOTAL SAMPLES:", len(joy_only))
