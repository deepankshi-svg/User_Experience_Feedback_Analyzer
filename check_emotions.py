import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

print("EMOTION DISTRIBUTION")

for emotion in emotions:
    print(emotion, ":", df[emotion].sum())

print("\nTOTAL DATASET:", len(df))