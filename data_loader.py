# data_loader.py
# Tugas file ini: membaca 4 file CSV, membersihkan, lalu menggabungkannya.
# Analogi: seperti menyiapkan bahan masakan (cuci, potong) sebelum dimasak.

from pathlib import Path
import pandas as pd

# Lokasi folder data (relatif terhadap file ini, jadi aman dijalankan dari mana saja)
DATA_DIR = Path(__file__).parent / "data"

# Kolom yang DIHARAPKAN ada, sesuai dokumentasi dataset.
# Kalau di file aslimu berbeda, program akan berhenti dan memberi tahu (tidak menebak diam-diam).
KOLOM_WAJIB = {
    "sales": ["Sale_ID", "Date", "Store_ID", "Product_ID", "Units"],
    "products": ["Product_ID", "Product_Name", "Product_Category",
                 "Product_Cost", "Product_Price"],
    "stores": ["Store_ID", "Store_Name", "Store_City", "Store_Location",
               "Store_Open_Date"],
    "inventory": ["Store_ID", "Product_ID", "Stock_On_Hand"],
}


def baca_mentah():
    """Membaca 4 CSV apa adanya (belum dibersihkan)."""
    return {nama: pd.read_csv(DATA_DIR / f"{nama}.csv") for nama in KOLOM_WAJIB}


def cek_kolom(tabel):
    """Memastikan semua kolom yang dibutuhkan ada. Kalau tidak, hentikan dengan pesan jelas."""
    masalah = []
    for nama, df in tabel.items():
        hilang = [k for k in KOLOM_WAJIB[nama] if k not in df.columns]
        if hilang:
            masalah.append(
                f"- {nama}.csv: kolom {hilang} tidak ditemukan. "
                f"Kolom yang ada: {list(df.columns)}"
            )
    if masalah:
        raise ValueError(
            "Nama kolom tidak sesuai dokumentasi:\n" + "\n".join(masalah)
            + "\nSesuaikan KOLOM_WAJIB atau kode pembersihan, lalu jalankan lagi."
        )


def bersihkan_uang(seri):
    """Mengubah teks seperti '$12.99 ' menjadi angka 12.99 (float)."""
    teks = seri.astype(str).str.replace(r"[^0-9.\-]", "", regex=True)
    return pd.to_numeric(teks, errors="coerce")


def load_data():
    """Mengembalikan: fakta (penjualan gabungan), products, stores, inventory."""
    tabel = baca_mentah()
    cek_kolom(tabel)

    sales = tabel["sales"].copy()
    products = tabel["products"].copy()
    stores = tabel["stores"].copy()
    inventory = tabel["inventory"].copy()

    # --- Bersihkan tipe data ---
    products["Product_Cost"] = bersihkan_uang(products["Product_Cost"])
    products["Product_Price"] = bersihkan_uang(products["Product_Price"])
    sales["Date"] = pd.to_datetime(sales["Date"], errors="coerce")
    stores["Store_Open_Date"] = pd.to_datetime(stores["Store_Open_Date"], errors="coerce")

    # --- Gabungkan (merge) sesuai relasi ---
    # validate="m:1" = banyak baris sales boleh merujuk 1 toko/produk.
    # Kalau ternyata ada ID ganda di products/stores, pandas akan memberi error.
    fakta = (
        sales
        .merge(products, on="Product_ID", how="left", validate="m:1")
        .merge(stores, on="Store_ID", how="left", validate="m:1")
    )

    # --- Hitung metrik dasar (definisi dari soal) ---
    fakta["Revenue"] = fakta["Units"] * fakta["Product_Price"]
    fakta["Cost"] = fakta["Units"] * fakta["Product_Cost"]
    fakta["Profit"] = fakta["Revenue"] - fakta["Cost"]

    # --- Kolom waktu untuk drill-down (Tahun -> Kuartal -> Bulan) ---
    fakta["Year"] = fakta["Date"].dt.year
    fakta["Quarter"] = fakta["Date"].dt.quarter
    fakta["Month"] = fakta["Date"].dt.to_period("M").dt.to_timestamp()

    return fakta, products, stores, inventory