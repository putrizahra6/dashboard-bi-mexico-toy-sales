# Dashboard BI: Mexico Toy Sales

Dashboard Business Intelligence interaktif untuk memantau kinerja penjualan
rantai toko mainan fiktif Maven Toys di Meksiko. Dibuat untuk tugas mata kuliah
Business Intelligence.

**Dibuat oleh:** Putri Yuni Aqsyah dan Putri Zahra Panggih Setiawati  |  **Mata kuliah:** Business Intelligence

## Fitur
- 4 KPI (Revenue, Profit, Margin, Units) dengan sparkline
- Line chart Revenue vs Target dengan drill-down Tahun → Kuartal → Bulan
- Bar chart kategori/produk dengan cross-filter dan drill-down
- Tabel kinerja toko dengan status RAG
- Halaman "Profil Toko" (drill-through)
- Slicer global: Tahun, Kota, Kategori
- Action title, anotasi anomali, dan rekomendasi tindakan dari data

## Dataset
"Mexico Toy Sales", Maven Analytics (data fiktif, Public Domain).
Periode: Januari 2022 sampai September 2023.

## Struktur folder
```
dashboard_toys/
├── data/              # sales.csv, products.csv, stores.csv, inventory.csv
├── app.py             # dashboard (layout dan callback)
├── data_loader.py     # membaca dan membersihkan data
├── metrik.py          # rumus metrik dan target
├── validasi.py        # cek kualitas data
├── cek_metrik.py      # cek angka metrik
└── requirements.txt
```

## Cara menjalankan (Windows)
```
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```
Buka http://127.0.0.1:8050 di browser.

## Asumsi
- Target = Revenue bulan yang sama tahun lalu × 1,05. Data hanya memuat 1 tahun
  penuh, sehingga target tersedia untuk Jan–Sep 2023 saja.
- Data bersifat fiktif, sehingga temuan tidak mencerminkan kondisi nyata.