
import pandas as pd

df = pd.read_csv("data/cleaned_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral", "Reject"
]

duplicates = df[df.duplicated(
    subset=["sentence"], keep=False
)]

print("DUPLICATE SENTENCES AND THEIR LABELS:")
print(duplicates[["sentence"] + emotions].to_string(index=False))

print("\nTOTAL DUPLICATE ROWS:")
print(len(duplicates))
