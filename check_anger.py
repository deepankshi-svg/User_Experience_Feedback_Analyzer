
import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

anger = df[df["Anger"] == 1]

print("========== ALL ANGER SAMPLES ==========\n")

for sentence in anger["sentence"]:
    print("-", sentence)

print("\nTOTAL ANGER SAMPLES:", len(anger))

print("\nANGER WITH OTHER EMOTIONS:\n")

print(
    anger[[
        "sentence", "Joy", "Sadness",
        "Disgust", "Trust", "Anger"
    ]].to_string(index=False)
)
