
import pandas as pd

df = pd.read_csv("data/cleaned_dataset.csv")

# Input
X = df["sentence"]

# Output labels
emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

y = df[emotions]

print("INPUT DATA:")
print(X.head())

print("\nOUTPUT LABELS:")
print(y.head())

print("\nINPUT SHAPE:", X.shape)
print("OUTPUT SHAPE:", y.shape)

print("\nLABEL COUNTS:")
print(y.sum())
