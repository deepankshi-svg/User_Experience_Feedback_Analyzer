
import pandas as pd

df = pd.read_csv("data/cleaned_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

# Remove rejected records
df = df[df["Reject"] == 0].copy()

# Combine duplicate sentences and their emotion labels
final_df = df.groupby("sentence", as_index=False)[emotions].max()

# Check final dataset
print("FINAL DATASET SHAPE:", final_df.shape)

print("\nEMOTION COUNTS:")
print(final_df[emotions].sum())

print("\nDUPLICATE SENTENCES:")
print(final_df["sentence"].duplicated().sum())

# Save final dataset
final_df.to_csv("data/final_dataset.csv", index=False)

print("\nFINAL DATASET SAVED!")
