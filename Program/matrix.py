import pandas as pd

# Membaca Sheet Matriks
matriks = pd.read_excel(
    "dataset.xlsx",
    sheet_name="Matriks Waktu Tempuh",
    index_col=0
)

print(matriks)

print()

print("Waktu Gudang ke A1")

print(matriks.loc["G","A1"])

print()

print("Waktu A1 ke A2")

print(matriks.loc["A1","A2"])