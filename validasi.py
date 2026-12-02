# validasi.py
# Jalankan file ini untuk MENGECEK data sebelum membangun dashboard.

import pandas as pd
from data_loader import baca_mentah, cek_kolom, load_data

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)

print("=" * 70)
print("LANGKAH 1: Lihat data MENTAH (columns dan head)")
print("=" * 70)
mentah = baca_mentah()
for nama, df in mentah.items():
    print(f"\n--- {nama}.csv ({len(df):,} baris) ---")
    print("Kolom:", list(df.columns))
    print(df.head())

print("\n" + "=" * 70)
print("LANGKAH 2: Cek kesesuaian nama kolom")
print("=" * 70)
cek_kolom(mentah)  # kalau ada yang beda, program berhenti di sini dengan pesan jelas
print("OK: semua kolom sesuai dokumentasi.")

print("\n" + "=" * 70)
print("LANGKAH 3: Bersihkan dan gabungkan")
print("=" * 70)
fakta, products, stores, inventory = load_data()
print("Tipe data harga setelah dibersihkan:")
print(products[["Product_Cost", "Product_Price"]].dtypes)
print("\nContoh produk (cek harga sudah angka):")
print(products[["Product_Name", "Product_Cost", "Product_Price"]].head())

print("\n" + "=" * 70)
print("LANGKAH 4: Cek kualitas data")
print("=" * 70)
print("Tanggal gagal dibaca (NaT):", fakta["Date"].isna().sum())
print("Harga gagal dibaca (NaN)  :", fakta["Product_Price"].isna().sum())
print("Baris tanpa toko cocok    :", fakta["Store_Name"].isna().sum())
print("Baris tanpa produk cocok  :", fakta["Product_Name"].isna().sum())
print("Sale_ID duplikat          :", fakta["Sale_ID"].duplicated().sum())

print("\n" + "=" * 70)
print("LANGKAH 5: Rentang tanggal (menentukan cara hitung target)")
print("=" * 70)
tgl_min, tgl_max = fakta["Date"].min(), fakta["Date"].max()
print(f"Tanggal awal : {tgl_min.date()}")
print(f"Tanggal akhir: {tgl_max.date()}")

# Hitung tahun yang punya 12 bulan lengkap
bulan_per_tahun = fakta.groupby("Year")["Month"].nunique()
print("\nJumlah bulan tersedia per tahun:")
print(bulan_per_tahun.to_string())
tahun_penuh = int((bulan_per_tahun == 12).sum())
print(f"\nJumlah tahun PENUH: {tahun_penuh}")
if tahun_penuh >= 2:
    print("-> Target = Revenue periode sama tahun lalu x 1,05")
else:
    print("-> Data < 2 tahun penuh, jadi target = rata-rata Revenue bulanan x 1,05")

print("\n" + "=" * 70)
print("LANGKAH 6: Ringkasan KPI total")
print("=" * 70)
rev, cost, profit = fakta["Revenue"].sum(), fakta["Cost"].sum(), fakta["Profit"].sum()
print(f"Total Revenue : {rev:>15,.2f}")
print(f"Total Cost    : {cost:>15,.2f}")
print(f"Total Profit  : {profit:>15,.2f}")
print(f"Profit Margin : {profit / rev:>15.2%}")
print(f"Units Sold    : {fakta['Units'].sum():>15,}")
print(f"Jumlah toko   : {fakta['Store_ID'].nunique()}")
print(f"Jumlah produk : {fakta['Product_ID'].nunique()}")
print(f"Kategori      : {sorted(fakta['Product_Category'].dropna().unique())}")
print(f"Kota          : {sorted(fakta['Store_City'].dropna().unique())}")