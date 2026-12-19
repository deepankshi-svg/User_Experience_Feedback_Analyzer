
import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

print("NEGATIVE FEEDBACK LABELLED AS JOY:\n")

negative = df[
    (df["Joy"] == 1) &
    (
        (df["Sadness"] == 1) |
        (df["Anger"] == 1) |
        (df["Disgust"] == 1)
    )
]

print(
    negative[
        ["sentence", "Joy", "Sadness", "Anger", "Disgust"]
    ].head(20).to_string(index=False)
)

print("\nTOTAL MIXED LABELS:", len(negative))
