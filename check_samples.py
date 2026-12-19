import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

print("DATASET LOADED SUCCESSFULLY")
print("Total rows:", len(df))

print("\nSAMPLE SENTENCES:\n")

print(df[[
    "sentence", "Joy", "Sadness",
    "Anger", "Disgust", "Fear"
]].head(20).to_string(index=False))