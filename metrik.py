# metrik.py
# Berisi semua rumus metrik. Dipakai ulang oleh dashboard di tahap berikutnya.

import numpy as np
import pandas as pd

FAKTOR_TARGET = 1.05   # Target = Revenue bulan yang sama tahun lalu x 1,05
LAG_BULAN = 12         # "tahun lalu" = 12 bulan sebelumnya


def semua_bulan(fakta):
    """Daftar lengkap bulan dari awal sampai akhir data (tanpa bulan yang bolong)."""
    return pd.date_range(fakta["Month"].min(), fakta["Month"].max(), freq="MS")


def filter_scope(fakta, kota=None, kategori=None, store_id=None):
    """Menyaring berdasarkan kota, kategori, dan toko. None/kosong = tidak disaring.
    Catatan: TAHUN sengaja tidak disaring di sini (lihat pilih_tahun)."""
    df = fakta
    if kota:
        df = df[df["Store_City"].isin(kota)]
    if kategori:
        df = df[df["Product_Category"].isin(kategori)]
    if store_id is not None:
        df = df[df["Store_ID"] == store_id]
    return df


def tabel_bulanan(df, bulan_all):
    """Satu baris per bulan: Revenue, Cost, Profit, Units, plus pembanding tahun lalu dan Target."""
    bln = (
        df.groupby("Month")[["Revenue", "Cost", "Profit", "Units"]]
        .sum()
        .reindex(bulan_all, fill_value=0)   # bulan tanpa penjualan tetap tampil sebagai 0
    )
    bln.index.name = "Month"
    bln["Revenue_LY"] = bln["Revenue"].shift(LAG_BULAN)   # Revenue bulan sama, tahun lalu
    bln["Profit_LY"] = bln["Profit"].shift(LAG_BULAN)
    # Target hanya ada kalau tahun lalu ada Revenue (> 0). Selain itu NaN = "n/a".
    bln["Target"] = bln["Revenue_LY"].where(bln["Revenue_LY"] > 0) * FAKTOR_TARGET
    return bln.reset_index()


def pilih_tahun(bln, tahun=None):
    """Menyaring tabel bulanan ke satu tahun. None atau 'Semua' = semua periode."""
    if tahun in (None, "Semua"):
        return bln
    return bln[bln["Month"].dt.year == int(tahun)]


def ringkas(bln):
    """Menghitung angka KPI dari tabel bulanan (yang sudah dipilih tahunnya)."""
    rev = bln["Revenue"].sum()
    profit = bln["Profit"].sum()
    hasil = {
        "Revenue": rev,
        "Profit": profit,
        "Margin": profit / rev if rev > 0 else np.nan,
        "Units": bln["Units"].sum(),
        "Target": np.nan,
        "Achievement": np.nan,
        "Variansi": np.nan,
        "Profit_vs_LY": np.nan,
        "Bulan_Bertarget": 0,
    }

    # Perbandingan HANYA pada bulan yang punya target (supaya apel dengan apel)
    ada = bln["Target"].notna()
    hasil["Bulan_Bertarget"] = int(ada.sum())
    if ada.any():
        target = bln.loc[ada, "Target"].sum()
        rev_banding = bln.loc[ada, "Revenue"].sum()
        if target > 0:
            hasil["Target"] = target
            hasil["Achievement"] = rev_banding / target
            hasil["Variansi"] = (rev_banding - target) / target
        profit_ly = bln.loc[ada, "Profit_LY"].sum()
        if profit_ly > 0:
            hasil["Profit_vs_LY"] = (bln.loc[ada, "Profit"].sum() - profit_ly) / profit_ly
    return hasil


def tabel_toko(df, stores, bulan_all, tahun=None):
    """Matriks kinerja per toko: Revenue, Profit, Margin, Achievement."""
    def pivot(kolom):
        return (
            df.pivot_table(index="Month", columns="Store_ID", values=kolom, aggfunc="sum")
            .reindex(bulan_all)
            .fillna(0)
        )

    rev, prof = pivot("Revenue"), pivot("Profit")
    rev_ly = rev.shift(LAG_BULAN)
    target = rev_ly.where(rev_ly > 0) * FAKTOR_TARGET

    if tahun not in (None, "Semua"):
        mask = bulan_all.year == int(tahun)
        rev, prof, target = rev.loc[mask], prof.loc[mask], target.loc[mask]

    ada = target.notna()
    hasil = pd.DataFrame({
        "Revenue": rev.sum(),
        "Profit": prof.sum(),
        "Target": target.sum(min_count=1),     # NaN jika toko tidak punya bulan bertarget
        "Rev_Banding": rev.where(ada).sum(),   # Revenue hanya di bulan bertarget
    })
    hasil["Margin"] = hasil["Profit"] / hasil["Revenue"]
    hasil["Achievement"] = hasil["Rev_Banding"] / hasil["Target"]
    hasil = hasil.replace([np.inf, -np.inf], np.nan)
    hasil.index.name = "Store_ID"
    hasil = hasil.reset_index().merge(
        stores[["Store_ID", "Store_Name"]], on="Store_ID", how="left"
    )
    return hasil


def status_rag(ach):
    """>= 100% Hijau, 95% sampai <100% Kuning, < 95% Merah, tidak ada target = n/a."""
    if pd.isna(ach):
        return "n/a"
    if ach >= 1.0:
        return "Hijau"
    if ach >= 0.95:
        return "Kuning"
    return "Merah"


def fmt_angka(x):
    return "n/a" if pd.isna(x) else f"{x:,.0f}"


def fmt_persen(x, desimal=1):
    return "n/a" if pd.isna(x) else f"{x:.{desimal}%}"