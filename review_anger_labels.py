
import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

anger = df[df["Anger"] == 1].copy()

anger["Review_Status"] = "Needs Review"

anger.to_csv(
    "data/anger_review.csv",
    index=False
)

print("ANGER REVIEW FILE CREATED!")
print("Total samples:", len(anger))
print("File: data/anger_review.csv")
