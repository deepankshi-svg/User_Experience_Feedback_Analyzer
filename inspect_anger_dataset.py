
import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

anger = df[df["Anger"] == 1]

print("\nTOTAL ANGER SAMPLES:", len(anger))

for i, sentence in enumerate(anger["sentence"], 1):
    print(f"\n{i}. {sentence}")

print("\nOTHER EMOTION LABELS IN ANGER SAMPLES:\n")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anticipation", "Neutral"
]

print(anger[emotions].sum())
