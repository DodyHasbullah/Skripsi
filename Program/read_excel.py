import pandas as pd

# Membaca file Excel
file = pd.ExcelFile("dataset.xlsx")

# Menampilkan semua nama sheet
print(file.sheet_names)

# Membaca Sheet
data = pd.read_excel(
    "dataset.xlsx",
    sheet_name="Tabel 2 Jarak Waktu"
)

print(data.head())

print(data.columns)

print(data.shape)