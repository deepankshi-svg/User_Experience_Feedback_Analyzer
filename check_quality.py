
import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise", "Sadness",
    "Disgust", "Anger", "Anticipation", "Neutral"
]

print("DATASET SHAPE:", df.shape)

print("\nMISSING VALUES:")
print(df.isnull().sum())

print("\nDUPLICATE SENTENCES:")
print(df["sentence"].duplicated().sum())

print("\nMISSING EMOTION LABELS:")
print(df[emotions].isnull().sum())

print("\nSENTENCES WITH MULTIPLE EMOTIONS:")
print((df[emotions].sum(axis=1) > 1).sum())

print("\nSENTENCES WITHOUT EMOTION LABELS:")
print((df[emotions].sum(axis=1) == 0).sum())

print("\nDATASET QUALITY CHECK COMPLETED!")
