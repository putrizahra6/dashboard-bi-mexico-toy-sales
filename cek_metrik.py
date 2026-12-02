# cek_metrik.py
# Mencetak tabel-tabel kecil supaya kamu bisa memverifikasi angka sebelum dibuat dashboard.

import pandas as pd
from data_loader import load_data
from metrik import (semua_bulan, tabel_bulanan, pilih_tahun, ringkas, tabel_toko,
                    status_rag, fmt_angka, fmt_persen)

pd.set_option("display.width", 200)

fakta, products, stores, inventory = load_data()
bulan_all = semua_bulan(fakta)
bln = tabel_bulanan(fakta, bulan_all)

# --- Cek 0: jumlah semua bulan harus sama dengan total di Tahap 1 ---
selisih = abs(bln["Revenue"].sum() - fakta["Revenue"].sum())
assert selisih < 0.01, f"Total Revenue per bulan tidak cocok! Selisih {selisih}"
print("OK: total Revenue per bulan = total Revenue keseluruhan "
      f"({bln['Revenue'].sum():,.2f})")

# --- Tabel 1: Revenue dan Target per bulan ---
print("\n" + "=" * 70)
print("TABEL 1: Revenue vs Target per bulan (seluruh toko dan kategori)")
print("=" * 70)
t1 = bln.copy()
t1["Bulan"] = t1["Month"].dt.strftime("%b %Y")
t1["Ach"] = t1["Revenue"] / t1["Target"]
print(t1[["Bulan", "Revenue", "Target", "Ach", "Profit"]].to_string(
    index=False,
    formatters={"Revenue": fmt_angka, "Target": fmt_angka,
                "Ach": fmt_persen, "Profit": fmt_angka}))

# --- Tabel 2: Ringkasan KPI untuk 3 pilihan slicer Tahun ---
print("\n" + "=" * 70)
print("TABEL 2: Ringkasan KPI per pilihan Tahun")
print("=" * 70)
baris = []
for pilihan in ["Semua", 2022, 2023]:
    r = ringkas(pilih_tahun(bln, pilihan))
    baris.append({
        "Tahun": pilihan,
        "Revenue": fmt_angka(r["Revenue"]),
        "Target": fmt_angka(r["Target"]),
        "Achievement": fmt_persen(r["Achievement"]),
        "Variansi": fmt_persen(r["Variansi"]),
        "Profit": fmt_angka(r["Profit"]),
        "Profit vs LY": fmt_persen(r["Profit_vs_LY"]),
        "Margin": fmt_persen(r["Margin"]),
        "Units": fmt_angka(r["Units"]),
        "Bln bertarget": r["Bulan_Bertarget"],
    })
print(pd.DataFrame(baris).to_string(index=False))

# --- Tabel 3: Kinerja toko (Tahun 2023) ---
print("\n" + "=" * 70)
print("TABEL 3: Kinerja toko, Tahun 2023 (5 teratas berdasarkan Revenue)")
print("=" * 70)
toko = tabel_toko(fakta, stores, bulan_all, tahun=2023)
toko["Status"] = toko["Achievement"].apply(status_rag)
print(toko.sort_values("Revenue", ascending=False).head(5)[
    ["Store_Name", "Revenue", "Profit", "Margin", "Achievement", "Status"]
].to_string(index=False, formatters={
    "Revenue": fmt_angka, "Profit": fmt_angka,
    "Margin": fmt_persen, "Achievement": fmt_persen}))
print("\nJumlah toko per status RAG (2023):")
print(toko["Status"].value_counts().to_string())

# --- Tabel 4: Profit per kategori ---
print("\n" + "=" * 70)
print("TABEL 4: Profit per kategori (semua periode)")
print("=" * 70)
kat = (fakta.groupby("Product_Category")[["Revenue", "Profit"]].sum()
       .sort_values("Profit", ascending=False))
kat["Margin"] = kat["Profit"] / kat["Revenue"]
print(kat.reset_index().to_string(index=False, formatters={
    "Revenue": fmt_angka, "Profit": fmt_angka, "Margin": fmt_persen}))