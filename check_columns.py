
import pandas as pd

df1 = pd.read_csv("data/final_dataset.csv")
df2 = pd.read_excel("data/anger_review.xlsx")

print("MAIN DATASET COLUMNS:")
print(df1.columns.tolist())

print("\nANGER REVIEW COLUMNS:")
print(df2.columns.tolist())
