
import pandas as pd

df = pd.read_excel("data/anger_review.xlsx")

print("REVIEW STATUS:")
print(df["Review_Status"].value_counts(dropna=False))

print("\nANGER LABEL COUNTS:")
print(df["Anger"].value_counts(dropna=False))

print("\nTOTAL ROWS:", len(df))
