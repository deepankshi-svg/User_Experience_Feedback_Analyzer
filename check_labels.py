
import pandas as pd

df = pd.read_csv("data/cleaned_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

df["Total_Emotions"] = df[emotions].sum(axis=1)

print("REJECT AND EMOTION ANALYSIS")

print("\nReject = 1:")
print(len(df[df["Reject"] == 1]))

print("\nReject and no emotion:")
print(len(df[(df["Reject"] == 1) &
             (df["Total_Emotions"] == 0)]))

print("\nReject and emotion assigned:")
print(len(df[(df["Reject"] == 1) &
             (df["Total_Emotions"] > 0)]))

print("\nNo emotion and not rejected:")
print(len(df[(df["Reject"] == 0) &
             (df["Total_Emotions"] == 0)]))
