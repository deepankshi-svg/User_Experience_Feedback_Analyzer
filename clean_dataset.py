
import pandas as pd

df = pd.read_csv("data/Ground Truth.csv", sep=";")

# Check duplicate sentences
print("Before cleaning:", len(df))

# Remove exact duplicate rows only
df = df.drop_duplicates()

# Clean sentence text
df["sentence"] = df["sentence"].str.lower().str.strip()

# Remove extra spaces
df["sentence"] = df["sentence"].str.replace(r"\s+", " ", regex=True)

print("After cleaning:", len(df))

# Save cleaned dataset
df.to_csv("data/cleaned_dataset.csv", index=False)

print("\nCLEANED DATASET SAVED!")
print("Final shape:", df.shape)
