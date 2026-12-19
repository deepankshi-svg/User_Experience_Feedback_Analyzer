
import pandas as pd

df = pd.read_csv("data/Ground Truth.csv", sep=";")

print("\nFIRST 5 ROWS:")
print(df.head().to_string())

print("\nDATASET SHAPE:")
print(df.shape)

print("\nCOLUMN NAMES:")
print(df.columns.tolist())

print("\nDATASET INFORMATION:")
df.info()

print("\nMISSING VALUES:")
print(df.isnull().sum())

# Emotion categories
emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

print("\nEMOTION CATEGORIES:")
for emotion in emotions:
    print(emotion, ":", df[emotion].value_counts().to_dict())

# Check emotion combinations
df["Total_Emotions"] = df[emotions].sum(axis=1)

print("\nEMOTION COMBINATIONS:")
print("One emotion:", (df["Total_Emotions"] == 1).sum())
print("Multiple emotions:", (df["Total_Emotions"] > 1).sum())
print("No emotion:", (df["Total_Emotions"] == 0).sum())

print("\nREJECT LABEL COUNT:")
print(df["Reject"].sum())

