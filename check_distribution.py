
import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

print("========== EMOTION DISTRIBUTION ==========")

for emotion in emotions:
    count = df[emotion].sum()
    percentage = count / len(df) * 100

    print(f"{emotion}: {count} ({percentage:.2f}%)")

