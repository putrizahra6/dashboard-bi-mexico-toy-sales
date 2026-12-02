# app.py  --  TAHAP 5: data storytelling + tab yang lebih jelas

from dash import Dash, dcc, html, dash_table, ctx, no_update, Input, Output, State
from dash.dash_table import FormatTemplate
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import numpy as np
import pandas as pd

from data_loader import load_data
from metrik import (semua_bulan, tabel_bulanan, pilih_tahun, ringkas,
                    tabel_toko, filter_scope)

# ------------------------------------------------------------------
# 1. DATA
# ------------------------------------------------------------------
fakta, products, stores, inventory = load_data()
BULAN_ALL = semua_bulan(fakta)
TAHUN_DEFAULT = 2023
STATE_BAR_AWAL = {"level": "kategori", "kategori": None}

# ------------------------------------------------------------------
# 2. TEMA (satu aksen biru navy; merah/hijau HANYA untuk status dan anomali)
# ------------------------------------------------------------------
FONT = "'Inter', 'Segoe UI', Arial, sans-serif"
C_NAVY = "#14304F"
C_NAVY_TEKS = "#AFC0D6"
C_BG = "#F1F4F8"
C_BORDER = "#DDE3EA"
C_TEKS = "#1B2733"
C_MUTED = "#64748B"
C_BIRU = "#1D4E89"
C_BIRU_MUDA = "#7FA0CC"
C_REDUP = "#D8E2EF"
C_TARGET = "#94A3B8"
C_GRID = "#EDF1F5"
C_HIJAU = "#2E7D32"
C_MERAH = "#C62828"
RAG_HIJAU, RAG_KUNING, RAG_MERAH = "#DDEFDD", "#FFF1C2", "#F8D9D9"

KARTU = {"backgroundColor": "white", "border": f"1px solid {C_BORDER}",
         "borderRadius": "8px", "padding": "12px 16px"}
HEADER_GELAP = {"backgroundColor": C_NAVY, "borderRadius": "8px", "padding": "12px 16px",
                "display": "flex", "justifyContent": "space-between",
                "alignItems": "center", "gap": "16px"}
LABEL_KECIL = {"fontSize": "11px", "color": C_MUTED}
LABEL_KPI = {"fontSize": "10.5px", "color": C_MUTED, "fontWeight": 600,
             "letterSpacing": "0.4px", "textTransform": "uppercase"}
GAYA_JUDUL = {"fontSize": "13px", "fontWeight": 600}
GAYA_H1 = {"fontSize": "17px", "fontWeight": 600, "margin": 0, "color": "white",
           "lineHeight": "1.3"}
GAYA_SUB = {"fontSize": "12px", "color": C_NAVY_TEKS, "marginTop": "3px"}
GAYA_TOMBOL = {"fontSize": "11px", "padding": "2px 9px", "cursor": "pointer",
               "border": f"1px solid {C_BORDER}", "backgroundColor": "white",
               "color": C_MUTED, "borderRadius": "4px", "whiteSpace": "nowrap"}
GAYA_TOMBOL_GELAP = {"fontSize": "11px", "padding": "4px 10px", "cursor": "pointer",
                     "border": "1px solid rgba(255,255,255,0.4)",
                     "backgroundColor": "transparent", "color": "white",
                     "borderRadius": "4px", "whiteSpace": "nowrap"}
CHIP = {"marginLeft": "8px", "padding": "1px 9px", "borderRadius": "10px",
        "backgroundColor": "#2B5C9E", "color": "white", "fontSize": "11px",
        "fontWeight": 500}
# Tab: yang aktif = navy pekat + teks putih; yang tidak aktif = putih + garis + teks biru
GAYA_TAB = {"padding": "9px 14px", "fontSize": "13px", "fontWeight": 500, "cursor": "pointer",
            "backgroundColor": "white", "color": C_BIRU, "border": "1px solid #C5D2E3",
            "borderRadius": "8px 8px 0 0", "marginRight": "4px"}
GAYA_TAB_AKTIF = {**GAYA_TAB, "backgroundColor": C_NAVY, "color": "white",
                  "fontWeight": 600, "border": f"1px solid {C_NAVY}"}


def gaya_tombol(tampil):
    return GAYA_TOMBOL if tampil else {"display": "none"}


# ------------------------------------------------------------------
# 3. FORMAT ANGKA ala Indonesia
# ------------------------------------------------------------------
BULAN_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
            "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def label_bulan(ts):
    return f"{BULAN_ID[ts.month - 1]} {ts.year}"


def desimal(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def persen(x, d=1, tanda=False):
    if pd.isna(x):
        return "n/a"
    teks = f"{x * 100:+.{d}f}" if tanda else f"{x * 100:.{d}f}"
    return teks.replace(".", ",") + "%"


def uang_ringkas(x):
    if pd.isna(x):
        return "n/a"
    if abs(x) >= 1e6:
        return "$" + desimal(x / 1e6, 2) + " jt"
    if abs(x) >= 1e3:
        return "$" + desimal(x / 1e3, 0) + " rb"
    return "$" + desimal(x, 0)


def angka_id(x):
    return f"{x:,.0f}".replace(",", ".")


def ringkas_pilihan(pilihan, semua, satuan):
    if not pilihan:
        return semua
    if len(pilihan) <= 2:
        return ", ".join(pilihan)
    return f"{len(pilihan)} {satuan}"


def nama_pendek(nama):
    """'Maven Toys Guadalajara 3' -> 'Guadalajara 3'"""
    return str(nama).replace("Maven Toys ", "")


# ------------------------------------------------------------------
# 4. LOGIKA DRILL-DOWN LINE CHART
# ------------------------------------------------------------------
def state_awal_line(tahun):
    if tahun == "Semua":
        return {"level": "tahun", "tahun": None, "kuartal": None}
    return {"level": "kuartal", "tahun": int(tahun), "kuartal": None}


def normalisasi_line(state, tahun):
    awal = state_awal_line(tahun)
    if not state:
        return awal
    if tahun != "Semua":
        if state.get("level") == "tahun" or state.get("tahun") != int(tahun):
            return awal
    return state


def agregasi_line(bln, level, tahun_pilih=None, kuartal_pilih=None):
    """Mengelompokkan tabel bulanan menurut level: tahun / kuartal / bulan / bulan_semua."""
    d = bln.copy()
    d["Tahun"] = d["Month"].dt.year
    d["Kuartal"] = d["Month"].dt.quarter
    d["Rev_Banding"] = d["Revenue"].where(d["Target"].notna(), 0.0)

    if level == "tahun":
        kunci = ["Tahun"]
    elif level == "kuartal":
        d = d[d["Tahun"] == tahun_pilih]
        kunci = ["Tahun", "Kuartal"]
    elif level == "bulan":
        d = d[(d["Tahun"] == tahun_pilih) & (d["Kuartal"] == kuartal_pilih)]
        kunci = ["Tahun", "Kuartal", "Month"]
    else:
        kunci = ["Tahun", "Kuartal", "Month"]

    g = (d.groupby(kunci, as_index=False)
           .agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                Target=("Target", lambda s: s.sum(min_count=1)),
                Rev_Banding=("Rev_Banding", "sum")))

    if level == "tahun":
        n_bln = d.groupby("Tahun")["Month"].nunique()    # tahun yang belum penuh diberi tanda
        g["Label"] = [str(t) if n_bln.get(t, 12) >= 12 else f"{t} ({n_bln[t]} bln)"
                      for t in g["Tahun"]]
        g["K1"], g["K2"] = g["Tahun"], 0
    elif level == "kuartal":
        g["Label"] = "Q" + g["Kuartal"].astype(str) + " " + g["Tahun"].astype(str)
        g["K1"], g["K2"] = g["Tahun"], g["Kuartal"]
    else:
        g["Label"] = g["Month"].apply(label_bulan)
        g["K1"], g["K2"] = g["Tahun"], g["Kuartal"]
    return g


# ------------------------------------------------------------------
# 5. DATA STORYTELLING: hitung narasi dari data (tidak ada angka karangan)
# ------------------------------------------------------------------
def kategori_penggerak(df, bulan_banding, naik=True):
    """Kategori dengan kenaikan (atau penurunan) Revenue nominal terbesar
    dibanding bulan yang sama tahun lalu. Mengembalikan kalimat pendek atau None."""
    if df.empty or len(bulan_banding) == 0:
        return None
    bulan_now = pd.DatetimeIndex(bulan_banding)
    bulan_lalu = bulan_now - pd.DateOffset(years=1)
    now = df[df["Month"].isin(bulan_now)].groupby("Product_Category")["Revenue"].sum()
    lalu = df[df["Month"].isin(bulan_lalu)].groupby("Product_Category")["Revenue"].sum()
    selisih = now.sub(lalu, fill_value=0)
    if len(selisih) < 2:
        return None
    if naik and selisih.max() > 0:
        return f"didorong kategori {selisih.idxmax()}"
    if not naik and selisih.min() < 0:
        return f"tertahan kategori {selisih.idxmin()}"
    return None


def margin_vs_lalu(bln):
    """(margin sekarang, margin tahun lalu) pada bulan-bulan yang punya pembanding."""
    ada = bln["Target"].notna()
    if not ada.any():
        return None
    rev, prof = bln.loc[ada, "Revenue"].sum(), bln.loc[ada, "Profit"].sum()
    rev_ly, prof_ly = bln.loc[ada, "Revenue_LY"].sum(), bln.loc[ada, "Profit_LY"].sum()
    if rev <= 0 or rev_ly <= 0:
        return None
    return prof / rev, prof_ly / rev_ly


def judul_kategori(g):
    """Action title bar chart kategori: pemimpin profit vs pemimpin margin."""
    atas = g.index[0]
    margin_atas = g["Margin"].idxmax()
    if margin_atas == atas:
        return (f"{atas} memimpin profit ({persen(g['Kontribusi'].iloc[0], 0)}) "
                f"sekaligus margin ({persen(g['Margin'].max())})")
    return (f"{atas} menyumbang {persen(g['Kontribusi'].iloc[0], 0)} profit, tetapi margin "
            f"tertinggi ada di {margin_atas} ({persen(g['Margin'].max())})")


def buat_rekomendasi(toko, bln, df_periode):
    """2-3 poin tindakan. Semua angka berasal dari perhitungan."""
    poin = []

    # 1) Toko yang perlu ditinjau (berdasarkan Achievement)
    ada = toko["Achievement"].notna()
    if ada.any():
        merah = toko[ada & (toko["Achievement"] < 0.95)].sort_values("Achievement")
        kuning = toko[ada & (toko["Achievement"] >= 0.95) & (toko["Achievement"] < 1)]
        if len(merah):
            t = merah.iloc[0]
            poin.append(f"Tinjau {len(merah)} toko di bawah 95% target; terendah "
                        f"{nama_pendek(t['Store_Name'])} ({persen(t['Achievement'])}).")
        elif len(kuning):
            poin.append(f"Pantau {len(kuning)} toko berstatus kuning (95% sampai <100% target).")
        else:
            poin.append("Semua toko sudah mencapai target; pertahankan strategi saat ini.")
    else:
        poin.append("Target belum tersedia pada periode ini; pilih Tahun 2023 untuk menilai toko.")

    # 2) Margin turun dibanding periode yang sama tahun lalu
    mm = margin_vs_lalu(bln)
    if mm and (mm[1] - mm[0]) > 0.005:
        poin.append(f"Margin turun dari {persen(mm[1])} menjadi {persen(mm[0])} "
                    f"({desimal((mm[0] - mm[1]) * 100)} poin) pada periode yang sama; "
                    f"tinjau harga dan biaya produk.")

    # 3) Kategori margin tertinggi (promosi) dan terendah (evaluasi)
    kat = df_periode.groupby("Product_Category")[["Revenue", "Profit"]].sum()
    kat = kat[kat["Revenue"] > 0]
    if len(kat) >= 2:
        kat["Margin"] = kat["Profit"] / kat["Revenue"]
        atas, bawah = kat["Margin"].idxmax(), kat["Margin"].idxmin()
        porsi = kat.loc[atas, "Revenue"] / kat["Revenue"].sum()
        poin.append(f"Dorong promosi {atas}: margin tertinggi ({persen(kat.loc[atas, 'Margin'])}) "
                    f"namun baru {persen(porsi, 0)} dari Revenue.")
        if len(poin) < 3:
            poin.append(f"Evaluasi harga/biaya {bawah}: margin terendah "
                        f"({persen(kat.loc[bawah, 'Margin'])}).")
    return poin[:3]


def titik_anomali(agg):
    """Memilih titik yang diberi anotasi.
    Ada target -> titik terjauh dari target. Tidak ada target -> tertinggi dan terendah.
    Mengembalikan daftar (posisi, teks, warna, arah) ; arah -1 = teks di atas titik."""
    hasil = []
    if agg.empty:
        return hasil
    ada = agg["Target"].notna() & (agg["Target"] > 0)
    if ada.any():
        var = ((agg["Rev_Banding"] - agg["Target"]) / agg["Target"]).where(ada)
        i = var.abs().idxmax()
        pos = list(agg.index).index(i)
        v = var.loc[i]
        hasil.append((pos, f"{agg['Label'].iloc[pos]}: {persen(v, tanda=True)} vs target",
                      C_HIJAU if v >= 0 else C_MERAH, -1 if v >= 0 else 1))
    elif len(agg) >= 3:
        nilai = agg["Revenue"].values
        p_max, p_min = int(np.argmax(nilai)), int(np.argmin(nilai))
        hasil.append((p_max, f"Tertinggi: {agg['Label'].iloc[p_max]}", C_HIJAU, -1))
        if p_min != p_max:
            hasil.append((p_min, f"Terendah: {agg['Label'].iloc[p_min]}", C_MERAH, 1))
    return hasil


# ------------------------------------------------------------------
# 6. GRAFIK
# ------------------------------------------------------------------
def gaya_dasar(fig, tinggi):
    fig.update_layout(
        height=tinggi, paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family=FONT, size=11, color=C_MUTED),
        margin=dict(l=10, r=10, t=8, b=8), showlegend=False,
        hoverlabel=dict(bgcolor="white", bordercolor=C_BORDER,
                        font=dict(family=FONT, size=12, color=C_TEKS)),
    )
    return fig


def fig_kosong(tinggi=230, teks="Tidak ada data untuk filter ini"):
    fig = go.Figure()
    fig.add_annotation(text=teks, showarrow=False, xref="paper", yref="paper",
                       x=0.5, y=0.5, font=dict(color=C_MUTED, size=12))
    gaya_dasar(fig, tinggi)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def fig_spark(x, y, fmt):
    """Sparkline mini: hanya garis + titik terakhir, tanpa sumbu dan gridline."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=y, mode="lines", line=dict(color=C_BIRU, width=1.8),
        customdata=[fmt(v) for v in y],
        hovertemplate="%{x}<br><b>%{customdata}</b><extra></extra>"))
    if len(x):
        fig.add_trace(go.Scatter(x=[x[-1]], y=[y[-1]], mode="markers",
                                 marker=dict(size=6, color=C_BIRU), hoverinfo="skip"))
    fig.update_layout(
        height=38, margin=dict(l=2, r=4, t=4, b=4), showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white", bordercolor=C_BORDER,
                        font=dict(family=FONT, size=11, color=C_TEKS)))
    fig.update_xaxes(visible=False, type="category")
    fig.update_yaxes(visible=False)
    return fig


def fig_line(agg, bisa_drill=True, tinggi=230):
    """Line chart Revenue vs Target + custom tooltip + anotasi anomali otomatis."""
    if agg.empty:
        return fig_kosong(tinggi)
    x = list(agg["Label"])
    total = agg["Revenue"].sum()

    custom = []
    for _, b in agg.iterrows():
        ada = pd.notna(b["Target"]) and b["Target"] > 0
        var = (b["Rev_Banding"] - b["Target"]) / b["Target"] if ada else np.nan
        kontribusi = b["Revenue"] / total if total > 0 else np.nan
        custom.append([int(b["K1"]), int(b["K2"]),
                       uang_ringkas(b["Target"]) if ada else "n/a",
                       persen(var, tanda=True), persen(kontribusi)])

    tip = ("<b>%{x}</b><br>Revenue: $%{y:,.0f}<br>Target: %{customdata[2]}"
           "<br>vs target: %{customdata[3]}<br>Kontribusi: %{customdata[4]} dari total")
    if bisa_drill:
        tip += "<br><i>Klik untuk drill-down</i>"

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=agg["Revenue"], mode="lines+markers",
        line=dict(color=C_BIRU, width=2.5), marker=dict(size=6),
        customdata=custom, hovertemplate=tip + "<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=x, y=agg["Target"], mode="lines+markers",
        line=dict(color=C_TARGET, width=2, dash="dash"),
        marker=dict(size=4, color=C_TARGET), hoverinfo="skip"))

    # Label langsung di ujung garis (menggantikan legend)
    for nama, seri, warna in [("Revenue", agg["Revenue"], C_BIRU),
                              ("Target", agg["Target"], C_TARGET)]:
        valid = seri.reset_index(drop=True).dropna()
        if len(valid):
            fig.add_annotation(x=x[valid.index[-1]], y=valid.iloc[-1], text=nama,
                               showarrow=False, xanchor="left", xshift=8,
                               font=dict(color=warna, size=11))

    # Anotasi anomali: lingkaran kosong di titik + teks berwarna status
    for pos, teks, warna, arah in titik_anomali(agg):
        y_pos = agg["Revenue"].iloc[pos]
        fig.add_trace(go.Scatter(
            x=[x[pos]], y=[y_pos], mode="markers", hoverinfo="skip",
            marker=dict(size=12, color="rgba(0,0,0,0)", line=dict(color=warna, width=2))))
        fig.add_annotation(x=x[pos], y=y_pos, text=teks, showarrow=True, arrowhead=0,
                           arrowwidth=1, arrowcolor=warna, ax=0, ay=34 * arah,
                           font=dict(color=warna, size=11), bgcolor="white", borderpad=2)

    # Ruang kosong di atas/bawah supaya anotasi tidak terpotong
    nilai = pd.concat([agg["Revenue"], agg["Target"]]).dropna()
    lo, hi = float(nilai.min()), float(nilai.max())
    pad = (hi - lo) * 0.3 if hi > lo else max(hi * 0.2, 1.0)

    gaya_dasar(fig, tinggi)
    fig.update_layout(margin=dict(l=45, r=60, t=24, b=28))
    fig.update_xaxes(showgrid=False, linecolor="#D1D5DB", ticks="", type="category")
    fig.update_yaxes(gridcolor=C_GRID, gridwidth=1, zeroline=False,
                     tickprefix="$", tickformat=".2s",
                     range=[max(0.0, lo - pad * 0.5), hi + pad])
    return fig


def fig_bar(df, dimensi, terpilih=None, top_n=5, bisa_klik=True, tinggi=230):
    """Bar horizontal Top N berdasarkan Profit. Mengembalikan (figure, tabel ringkasan)."""
    if df.empty:
        return fig_kosong(tinggi), pd.DataFrame()
    g = df.groupby(dimensi)[["Revenue", "Profit"]].sum()
    total_profit = g["Profit"].sum()
    g["Margin"] = g["Profit"] / g["Revenue"]
    g["Kontribusi"] = g["Profit"] / total_profit if total_profit > 0 else np.nan
    g = g.sort_values("Profit", ascending=False).head(top_n)

    if terpilih:
        warna = [C_BIRU if k == terpilih else C_REDUP for k in g.index]
        warna_teks = [C_TEKS if k == terpilih else "#94A3B8" for k in g.index]
    else:
        warna = [C_BIRU_MUDA] * len(g)
        warna_teks = [C_TEKS] * len(g)

    tip = ("<b>%{y}</b><br>Profit: $%{x:,.0f}<br>Margin: %{customdata[0]}"
           "<br>Kontribusi: %{customdata[1]} dari total profit")
    if bisa_klik:
        tip += "<br><i>Klik untuk fokus</i>"

    fig = go.Figure(go.Bar(
        x=g["Profit"], y=g.index, orientation="h", marker_color=warna,
        text=[uang_ringkas(v) for v in g["Profit"]], textposition="outside",
        cliponaxis=False, textfont=dict(color=warna_teks, size=11),
        customdata=[[persen(m), persen(k)] for m, k in zip(g["Margin"], g["Kontribusi"])],
        hovertemplate=tip + "<extra></extra>"))
    gaya_dasar(fig, tinggi)
    fig.update_layout(margin=dict(l=10, r=40, t=8, b=8), bargap=0.35)
    fig.update_yaxes(autorange="reversed", automargin=True, showgrid=False, ticks="",
                     linecolor="#D1D5DB")
    fig.update_xaxes(visible=False, range=[0, g["Profit"].max() * 1.25])
    return fig, g


# ------------------------------------------------------------------
# 7. KOMPONEN
# ------------------------------------------------------------------
def spark(x, y, fmt):
    return dcc.Graph(figure=fig_spark(x, y, fmt), config={"displayModeBar": False},
                     style={"width": "46%", "height": "38px"}, responsive=True)


def kartu_kpi(label, nilai, sub, status=None, mini=None):
    ikon, warna = {"baik": ("▲ ", C_HIJAU), "buruk": ("▼ ", C_MERAH)}.get(status, ("", C_MUTED))
    return html.Div(style=KARTU, children=[
        html.Div(label, style=LABEL_KPI),
        html.Div(style={"display": "flex", "justifyContent": "space-between",
                        "alignItems": "center", "gap": "8px"}, children=[
            html.Div(nilai, style={"fontSize": "28px", "fontWeight": 600,
                                   "lineHeight": "1.2", "letterSpacing": "-0.5px"}),
            mini if mini is not None else html.Div(),
        ]),
        html.Div(f"{ikon}{sub}", style={"fontSize": "12px", "color": warna}),
    ])


def status_dari(nilai):
    if pd.isna(nilai):
        return None
    return "baik" if nilai >= 0 else "buruk"


def baris_kpi(r, tahun, bln):
    x = [label_bulan(m) for m in bln["Month"]]
    margin = (bln["Profit"] / bln["Revenue"].where(bln["Revenue"] > 0)).tolist()
    ket = (f" ({r['Bulan_Bertarget']} bln bertarget)"
           if tahun == "Semua" and r["Bulan_Bertarget"] else "")
    return dbc.Row(className="g-2 mt-0", children=[
        dbc.Col(kartu_kpi("Total Revenue", uang_ringkas(r["Revenue"]),
                          f"{persen(r['Variansi'], tanda=True)} vs target{ket}",
                          status_dari(r["Variansi"]),
                          spark(x, bln["Revenue"].tolist(), uang_ringkas)), md=3),
        dbc.Col(kartu_kpi("Total Profit", uang_ringkas(r["Profit"]),
                          f"{persen(r['Profit_vs_LY'], tanda=True)} vs periode sama tahun lalu",
                          status_dari(r["Profit_vs_LY"]),
                          spark(x, bln["Profit"].tolist(), uang_ringkas)), md=3),
        dbc.Col(kartu_kpi("Profit Margin", persen(r["Margin"]), "Profit ÷ Revenue",
                          mini=spark(x, margin, persen)), md=3),
        dbc.Col(kartu_kpi("Units Sold", angka_id(r["Units"]), "unit terjual",
                          mini=spark(x, bln["Units"].tolist(), angka_id)), md=3),
    ])


def kartu_grafik(id_judul, id_grafik, tombol=()):
    return html.Div(style=KARTU, children=[
        html.Div(style={"display": "flex", "justifyContent": "space-between",
                        "alignItems": "flex-start", "gap": "8px"}, children=[
            html.Div(id=id_judul, style=GAYA_JUDUL),
            html.Div(list(tombol), style={"display": "flex", "gap": "4px"}),
        ]),
        dcc.Graph(id=id_grafik, figure=go.Figure(), config={"displayModeBar": False},
                  style={"height": "230px"}, responsive=True),
    ])


def kotak_rekomendasi(poin):
    return html.Ul([html.Li(p, style={"marginBottom": "4px"}) for p in poin],
                   style={"fontSize": "12px", "paddingLeft": "16px", "margin": 0,
                          "color": C_TEKS})


def buat_tabel():
    kolom = [
        {"name": "Toko", "id": "Store_Name"},
        {"name": "Revenue", "id": "Revenue", "type": "numeric", "format": FormatTemplate.money(0)},
        {"name": "Profit", "id": "Profit", "type": "numeric", "format": FormatTemplate.money(0)},
        {"name": "Margin %", "id": "Margin", "type": "numeric",
         "format": FormatTemplate.percentage(1).nully("n/a")},
        {"name": "Achievement %", "id": "Achievement", "type": "numeric",
         "format": FormatTemplate.percentage(1).nully("n/a")},
    ]
    rag = [
        {"if": {"filter_query": "{Achievement} >= 1", "column_id": "Achievement"},
         "backgroundColor": RAG_HIJAU, "color": "#1B5E20"},
        {"if": {"filter_query": "{Achievement} >= 0.95 && {Achievement} < 1",
                "column_id": "Achievement"},
         "backgroundColor": RAG_KUNING, "color": "#7A5B00"},
        {"if": {"filter_query": "{Achievement} is num && {Achievement} < 0.95",
                "column_id": "Achievement"},
         "backgroundColor": RAG_MERAH, "color": "#8E1B1B"},
    ]
    return dash_table.DataTable(
        id="tabel-toko", data=[], columns=kolom,
        sort_action="native",
        sort_by=[{"column_id": "Revenue", "direction": "desc"}],
        fixed_rows={"headers": True},
        style_table={"height": "190px", "overflowY": "auto"},
        style_as_list_view=True,
        style_header={"backgroundColor": "white", "color": C_MUTED, "fontWeight": 600,
                      "fontSize": "11px", "border": "none",
                      "borderBottom": f"1px solid {C_BORDER}"},
        style_cell={"fontFamily": FONT, "fontSize": "12px", "padding": "4px 10px",
                    "textAlign": "right", "border": "none",
                    "borderBottom": f"1px solid {C_GRID}", "color": C_TEKS},
        style_data={"cursor": "pointer"},
        style_cell_conditional=[{"if": {"column_id": "Store_Name"}, "textAlign": "left"}],
        style_data_conditional=rag,
    )


# ------------------------------------------------------------------
# 8. APLIKASI, CSS HOVER, DAN LAYOUT
# ------------------------------------------------------------------
app = Dash(__name__,
           external_stylesheets=[
               dbc.themes.BOOTSTRAP,
               "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap"],
           title="Dashboard BI - Mexico Toy Sales")

app.index_string = """<!DOCTYPE html>
<html>
<head>
{%metas%}
<title>{%title%}</title>
{%favicon%}
{%css%}
<style>
html, body { margin: 0; background: #F1F4F8; font-family: 'Inter','Segoe UI',Arial,sans-serif;
             font-variant-numeric: tabular-nums; }
.tombol-bi, .tombol-gelap, .tab-nav { transition: background-color .15s, border-color .15s, color .15s; }
.tombol-bi:hover { background-color: #E8EFF8 !important; border-color: #9DB4D3 !important;
                   color: #14304F !important; }
.tombol-gelap:hover { background-color: rgba(255,255,255,.14) !important; }
.tab-nav:not(.tab-nav--aktif):hover { background-color: #E8EFF8 !important;
                                      color: #14304F !important; }
.tombol-bi:focus-visible, .tombol-gelap:focus-visible { outline: 2px solid #1D4E89;
                                                         outline-offset: 1px; }
#tabel-toko tr:hover td:not([data-dash-column="Achievement"]) { background-color: #EEF3FA !important; }
</style>
</head>
<body>
{%app_entry%}
<footer>
{%config%}
{%scripts%}
{%renderer%}
</footer>
</body>
</html>"""


def slicer(label, komponen, lebar):
    return html.Div([html.Div(label, style={"fontSize": "11px", "color": C_NAVY_TEKS}),
                     komponen], style={"width": lebar})


GAYA_DD = {"fontSize": "12px"}

header = html.Div(
    style=HEADER_GELAP,
    children=[
        html.Div(style={"minWidth": 0, "flex": "1"}, children=[
            html.H1(id="judul-utama", style=GAYA_H1),
            html.Div(id="subjudul", style=GAYA_SUB),
        ]),
        html.Div(style={"display": "flex", "gap": "10px", "flex": "0 0 auto"}, children=[
            slicer("Tahun", dcc.Dropdown(
                id="slicer-tahun", clearable=False, value=TAHUN_DEFAULT, style=GAYA_DD,
                options=[{"label": "Semua", "value": "Semua"}] +
                        [{"label": str(t), "value": int(t)} for t in sorted(fakta["Year"].unique())]),
                "110px"),
            slicer("Kota", dcc.Dropdown(
                id="slicer-kota", multi=True, placeholder="Semua kota", style=GAYA_DD,
                options=sorted(fakta["Store_City"].unique())), "210px"),
            slicer("Kategori Produk", dcc.Dropdown(
                id="slicer-kategori", multi=True, placeholder="Semua kategori", style=GAYA_DD,
                options=sorted(fakta["Product_Category"].unique())), "210px"),
        ]),
    ],
)

baris_tengah = dbc.Row(className="g-2 mt-0", children=[
    dbc.Col(kartu_grafik("judul-line", "grafik-line", tombol=[
        html.Button("◂ Kembali", id="btn-line-back", n_clicks=0,
                    className="tombol-bi", style=GAYA_TOMBOL)]), md=7),
    dbc.Col(kartu_grafik("judul-bar", "grafik-bar", tombol=[
        html.Button("Rincian produk ▸", id="btn-bar-drill", n_clicks=0,
                    className="tombol-bi", style=GAYA_TOMBOL),
        html.Button("◂ Kembali", id="btn-bar-back", n_clicks=0,
                    className="tombol-bi", style=GAYA_TOMBOL),
        html.Button("Reset filter", id="btn-reset", n_clicks=0,
                    className="tombol-bi", style=GAYA_TOMBOL)]), md=5),
])

baris_bawah = html.Div(style=KARTU, children=[
    html.Div(style={"display": "flex", "justifyContent": "space-between"}, children=[
        html.Div(id="judul-tabel", style={**GAYA_JUDUL, "marginBottom": "4px"}),
        html.Div("Klik baris toko untuk membuka tab 'Profil Toko' ▸",
                 style={**LABEL_KECIL, "color": C_BIRU, "fontWeight": 500}),
    ]),
    buat_tabel(),
])

catatan = [
    "Sumber data: Maven Analytics, Mexico Toy Sales (data fiktif). Nilai dalam $ sesuai data.",
    f"Rentang data: {label_bulan(fakta['Date'].min())} - {label_bulan(fakta['Date'].max())}. "
    "Tahun 2023 hanya mencakup Jan-Sep.",
    "Asumsi target: Revenue bulan yang sama tahun lalu x 1,05. Data tidak mencakup 2 tahun "
    "penuh, sehingga target hanya tersedia untuk Jan-Sep 2023 (2022 = n/a).",
    "Margin = Profit / Revenue. RAG: >= 100% hijau, 95% - <100% kuning, < 95% merah.",
    "Penggerak = kategori dengan kenaikan Revenue nominal terbesar vs periode sama tahun lalu "
    "(indikasi, bukan bukti sebab-akibat).",
    "Anotasi: titik terjauh dari target; jika target tidak ada, titik tertinggi dan terendah.",
]
footer = dbc.Row(className="g-2 mt-0", children=[
    dbc.Col(html.Div([html.Div(c, style={"fontSize": "11px", "color": C_MUTED}) for c in catatan],
                     style={**KARTU, "height": "100%"}), md=7),
    dbc.Col(html.Div(style={**KARTU, "height": "100%"}, children=[
        html.Div("Rekomendasi Tindakan", style={**GAYA_JUDUL, "marginBottom": "4px"}),
        html.Div(id="rekomendasi"),
    ]), md=5),
])

halaman_utama = html.Div(id="halaman-utama", children=[
    header,
    html.Div(id="kpi-row", style={"marginTop": "8px"}),
    html.Div(baris_tengah, style={"marginTop": "8px"}),
    html.Div(baris_bawah, style={"marginTop": "8px"}),
    html.Div(footer, style={"marginTop": "8px"}),
])

halaman_profil = html.Div(id="halaman-profil", style={"display": "none"}, children=[
    html.Div(style=HEADER_GELAP, children=[
        html.Div([
            html.H1(id="profil-judul", style=GAYA_H1),
            html.Div(id="profil-sub", style=GAYA_SUB),
        ]),
        html.Button("◂ Kembali ke dashboard", id="btn-kembali-utama", n_clicks=0,
                    className="tombol-gelap", style=GAYA_TOMBOL_GELAP),
    ]),
    html.Div(id="profil-konten", style={"marginTop": "8px"}),
])

tabs = dcc.Tabs(
    id="tabs", value="tab-utama",
    style={"height": "40px", "width": "480px"}, parent_style={"flex": "0 0 auto"},
    children=[
        dcc.Tab(id="tab-utama", label="Dashboard Utama", value="tab-utama",
                style=GAYA_TAB, selected_style=GAYA_TAB_AKTIF,
                className="tab-nav", selected_className="tab-nav--aktif"),
        dcc.Tab(id="tab-profil", label="Profil Toko", value="tab-profil",
                style=GAYA_TAB, selected_style=GAYA_TAB_AKTIF,
                className="tab-nav", selected_className="tab-nav--aktif"),
    ])

bar_tab = html.Div(
    style={"display": "flex", "alignItems": "flex-end", "gap": "14px", "marginBottom": "6px"},
    children=[tabs,
              html.Div("2 halaman: Dashboard Utama dan Profil Toko. "
                       "Klik baris toko di tabel untuk membuka profilnya.",
                       style={**LABEL_KECIL, "paddingBottom": "8px"})])

app.layout = html.Div(
    style={"backgroundColor": C_BG, "minHeight": "100vh", "fontFamily": FONT,
           "color": C_TEKS, "padding": "8px 0 12px 0"},
    children=[
        dcc.Store(id="store-line", data=state_awal_line(TAHUN_DEFAULT)),
        dcc.Store(id="store-bar", data=dict(STATE_BAR_AWAL)),
        dcc.Store(id="store-toko", data=None),
        dbc.Container(fluid=True, style={"maxWidth": "1280px"},
                      children=[bar_tab, halaman_utama, halaman_profil]),
    ],
)


# ------------------------------------------------------------------
# 9. CALLBACK: JURU CATAT
# ------------------------------------------------------------------
@app.callback(
    Output("store-line", "data"), Output("grafik-line", "clickData"),
    Input("grafik-line", "clickData"), Input("btn-line-back", "n_clicks"),
    Input("slicer-tahun", "value"), State("store-line", "data"),
    prevent_initial_call=True,
)
def kelola_line(klik, n_back, tahun, state):
    pemicu = ctx.triggered_id
    if pemicu == "slicer-tahun":
        return state_awal_line(tahun), no_update
    state = normalisasi_line(dict(state or {}), tahun)

    if pemicu == "grafik-line":
        if not klik:
            return no_update, no_update
        kunci = klik["points"][0].get("customdata") or []
        if state["level"] == "tahun" and len(kunci) >= 1:
            state = {"level": "kuartal", "tahun": int(kunci[0]), "kuartal": None}
        elif state["level"] == "kuartal" and len(kunci) >= 2:
            state = {"level": "bulan", "tahun": int(kunci[0]), "kuartal": int(kunci[1])}
        else:
            return no_update, None
        return state, None

    if pemicu == "btn-line-back":
        if state["level"] == "bulan":
            state = {"level": "kuartal", "tahun": state["tahun"], "kuartal": None}
        elif state["level"] == "kuartal" and tahun == "Semua":
            state = state_awal_line("Semua")
        return state, no_update
    return no_update, no_update


@app.callback(
    Output("store-bar", "data"), Output("grafik-bar", "clickData"),
    Input("grafik-bar", "clickData"), Input("btn-bar-drill", "n_clicks"),
    Input("btn-bar-back", "n_clicks"), Input("btn-reset", "n_clicks"),
    Input("slicer-tahun", "value"), Input("slicer-kota", "value"),
    Input("slicer-kategori", "value"), State("store-bar", "data"),
    prevent_initial_call=True,
)
def kelola_bar(klik, n_drill, n_back, n_reset, tahun, kota, kategori, state):
    pemicu = ctx.triggered_id
    state = dict(state or STATE_BAR_AWAL)

    if pemicu == "grafik-bar":
        if not klik:
            return no_update, no_update
        if state["level"] == "kategori":
            dipilih = klik["points"][0]["y"]
            state["kategori"] = None if state["kategori"] == dipilih else dipilih
            return state, None
        return no_update, None
    if pemicu == "btn-bar-drill":
        if state["kategori"]:
            state["level"] = "produk"
        return state, no_update
    if pemicu == "btn-bar-back":
        state["level"] = "kategori"
        return state, no_update
    return dict(STATE_BAR_AWAL), no_update


@app.callback(
    Output("store-toko", "data"), Output("tabs", "value"), Output("tabel-toko", "active_cell"),
    Input("tabel-toko", "active_cell"), Input("btn-kembali-utama", "n_clicks"),
    prevent_initial_call=True,
)
def drill_through(sel, n_kembali):
    if ctx.triggered_id == "btn-kembali-utama":
        return no_update, "tab-utama", no_update
    if sel and sel.get("row_id") is not None:
        return sel["row_id"], "tab-profil", None
    return no_update, no_update, no_update


@app.callback(Output("halaman-utama", "style"), Output("halaman-profil", "style"),
              Input("tabs", "value"))
def tampilkan_halaman(tab):
    if tab == "tab-profil":
        return {"display": "none"}, {}
    return {}, {"display": "none"}


# ------------------------------------------------------------------
# 10. CALLBACK: KOKI (halaman utama)
# ------------------------------------------------------------------
@app.callback(
    Output("judul-utama", "children"), Output("subjudul", "children"),
    Output("kpi-row", "children"),
    Output("judul-line", "children"), Output("grafik-line", "figure"),
    Output("btn-line-back", "style"),
    Output("judul-bar", "children"), Output("grafik-bar", "figure"),
    Output("btn-bar-drill", "style"), Output("btn-bar-back", "style"),
    Output("btn-reset", "style"),
    Output("judul-tabel", "children"), Output("tabel-toko", "data"),
    Output("rekomendasi", "children"),
    Input("slicer-tahun", "value"), Input("slicer-kota", "value"),
    Input("slicer-kategori", "value"), Input("store-bar", "data"),
    Input("store-line", "data"),
)
def render_utama(tahun, kota, kategori, bar_state, line_state):
    bar_state = bar_state or STATE_BAR_AWAL
    line_state = normalisasi_line(line_state, tahun)
    sel_kat = bar_state["kategori"]
    level_bar = bar_state["level"] if sel_kat else "kategori"

    # df_slicer = hanya slicer; df_cf = slicer + cross-filter kategori
    df_slicer = filter_scope(fakta, kota=kota, kategori=kategori)
    df_cf = filter_scope(fakta, kota=kota, kategori=[sel_kat]) if sel_kat else df_slicer
    bln_all = tabel_bulanan(df_cf, BULAN_ALL)
    bln = pilih_tahun(bln_all, tahun)       # tahun disaring PALING AKHIR
    r = ringkas(bln)
    periode = f"{label_bulan(bln['Month'].min())} - {label_bulan(bln['Month'].max())}"

    # --- Header: action title ---
    if pd.isna(r["Variansi"]):
        judul_utama = f"Revenue {uang_ringkas(r['Revenue'])} pada {periode}; target belum tersedia"
    else:
        arah = "di atas" if r["Variansi"] >= 0 else "di bawah"
        judul_utama = f"Revenue {persen(abs(r['Variansi']))} {arah} target pada {periode}"
        if not sel_kat:
            pg = kategori_penggerak(df_slicer, bln.loc[bln["Target"].notna(), "Month"],
                                    naik=r["Variansi"] >= 0)
            if pg:
                judul_utama += f", {pg}"
        if tahun == "Semua":
            judul_utama += f" ({r['Bulan_Bertarget']} bulan bertarget)"
    sub = [html.Span(f"{periode} · {ringkas_pilihan(kota, 'Semua kota', 'kota')} · "
                     f"{ringkas_pilihan(kategori, 'Semua kategori', 'kategori')}")]
    if sel_kat:
        sub.append(html.Span(f"Fokus: {sel_kat}", style=CHIP))

    # --- Line chart (drill-down + anotasi) ---
    lv = line_state["level"]
    agg = agregasi_line(bln, lv, line_state["tahun"], line_state["kuartal"])
    fig_l = fig_line(agg)
    konteks = {"tahun": "Per tahun",
               "kuartal": f"Per kuartal {line_state['tahun']}",
               "bulan": f"Per bulan Q{line_state['kuartal']} {line_state['tahun']}"}[lv]
    unit = {"tahun": "tahun", "kuartal": "kuartal", "bulan": "bulan"}[lv]
    ada_t = agg["Target"].notna() if len(agg) else pd.Series(dtype=bool)
    if ada_t.any():
        n_atas = int((ada_t & (agg["Revenue"] >= agg["Target"])).sum())
        judul_line = f"{konteks}: Revenue di atas target pada {n_atas} dari {int(ada_t.sum())} {unit}"
    else:
        judul_line = f"{konteks}: Revenue tanpa target (data tahun lalu tidak tersedia)"
    if len(agg) > 1:
        judul_line += f"; tertinggi di {agg.loc[agg['Revenue'].idxmax(), 'Label']}"
    if sel_kat:
        judul_line += f" · {sel_kat}"
    line_bisa_kembali = lv == "bulan" or (lv == "kuartal" and tahun == "Semua")

    # --- Bar chart (cross-filter + drill-down) ---
    df_bar = df_slicer if tahun == "Semua" else df_slicer[df_slicer["Year"] == int(tahun)]
    if level_bar == "produk":
        fig_b, g = fig_bar(df_bar[df_bar["Product_Category"] == sel_kat], "Product_Name",
                           bisa_klik=False)
        judul_bar = (f"Top 5 produk {sel_kat}: {g.index[0]} menyumbang "
                     f"{persen(g['Kontribusi'].iloc[0], 0)} profit kategori"
                     if len(g) else "Tidak ada data produk")
    else:
        fig_b, g = fig_bar(df_bar, "Product_Category", terpilih=sel_kat)
        judul_bar = judul_kategori(g) if len(g) else "Tidak ada data untuk filter ini"

    # --- Tabel toko ---
    toko = tabel_toko(df_cf, stores, BULAN_ALL, tahun=tahun)
    ada_a = toko["Achievement"].notna()
    if ada_a.any():
        n_merah = int((toko.loc[ada_a, "Achievement"] < 0.95).sum())
        n_hijau = int((toko.loc[ada_a, "Achievement"] >= 1).sum())
        judul_tabel = (f"{n_merah} toko di bawah 95% target; "
                       f"{n_hijau} dari {int(ada_a.sum())} toko sudah mencapai target")
    else:
        judul_tabel = "Target belum tersedia untuk periode ini"
    tabel = toko[["Store_ID", "Store_Name", "Revenue", "Profit", "Margin", "Achievement"]].copy()
    tabel["id"] = tabel["Store_ID"]
    tabel = tabel.astype(object).where(tabel.notna(), None)

    # --- Rekomendasi: konteks slicer saja (tidak ikut fokus kategori) ---
    if sel_kat:
        bln_rek = pilih_tahun(tabel_bulanan(df_slicer, BULAN_ALL), tahun)
        toko_rek = tabel_toko(df_slicer, stores, BULAN_ALL, tahun=tahun)
    else:
        bln_rek, toko_rek = bln, toko
    rekomendasi = kotak_rekomendasi(buat_rekomendasi(toko_rek, bln_rek, df_bar))

    return (judul_utama, sub, baris_kpi(r, tahun, bln),
            judul_line, fig_l, gaya_tombol(line_bisa_kembali),
            judul_bar, fig_b,
            gaya_tombol(bool(sel_kat) and level_bar == "kategori"),
            gaya_tombol(level_bar == "produk"), gaya_tombol(bool(sel_kat)),
            judul_tabel, tabel.to_dict("records"), rekomendasi)


# ------------------------------------------------------------------
# 11. CALLBACK: HALAMAN PROFIL TOKO
# ------------------------------------------------------------------
@app.callback(
    Output("profil-judul", "children"), Output("profil-sub", "children"),
    Output("profil-konten", "children"), Output("tab-profil", "label"),
    Input("store-toko", "data"), Input("slicer-tahun", "value"),
    Input("slicer-kategori", "value"),
)
def render_profil(store_id, tahun, kategori):
    if store_id is None:                                  # keadaan kosong yang menjelaskan cara memakai
        kosong = html.Div(style={**KARTU, "textAlign": "center", "padding": "44px 16px"}, children=[
            html.Div("Belum ada toko yang dipilih", style={"fontSize": "15px", "fontWeight": 600}),
            html.Div("Buka tab 'Dashboard Utama', lalu klik salah satu baris pada tabel kinerja toko.",
                     style={"fontSize": "12px", "color": C_MUTED, "marginTop": "4px"})])
        return "Profil Toko", "Belum ada toko yang dipilih.", kosong, "Profil Toko"

    info = stores.loc[stores["Store_ID"] == store_id].iloc[0]
    df_toko = filter_scope(fakta, kategori=kategori, store_id=store_id)
    bln_all = tabel_bulanan(df_toko, BULAN_ALL)
    bln = pilih_tahun(bln_all, tahun)
    r = ringkas(bln)
    periode = f"{label_bulan(bln['Month'].min())} - {label_bulan(bln['Month'].max())}"
    buka = f" · Buka sejak {info['Store_Open_Date'].year}" if pd.notna(info["Store_Open_Date"]) else ""
    sub = (f"{info['Store_City']} · {info['Store_Location']}{buka} · {periode} · "
           f"{ringkas_pilihan(kategori, 'Semua kategori', 'kategori')}")

    agg = agregasi_line(bln, "bulan_semua")
    if pd.isna(r["Variansi"]):
        judul_trend = "Revenue bulanan toko (target belum tersedia untuk periode ini)"
    else:
        arah = "di atas" if r["Variansi"] >= 0 else "di bawah"
        judul_trend = f"Revenue toko {persen(abs(r['Variansi']))} {arah} target pada {periode}"

    df_year = df_toko if tahun == "Semua" else df_toko[df_toko["Year"] == int(tahun)]
    fig_p, g = fig_bar(df_year, "Product_Name", bisa_klik=False)
    judul_produk = (f"{g.index[0]} adalah produk paling menguntungkan di toko ini"
                    if len(g) else "Tidak ada data produk")

    def kartu_chart(judul, fig):
        return html.Div(style=KARTU, children=[
            html.Div(judul, style=GAYA_JUDUL),
            dcc.Graph(figure=fig, config={"displayModeBar": False},
                      style={"height": "230px"}, responsive=True)])

    konten = html.Div([
        baris_kpi(r, tahun, bln),
        dbc.Row(className="g-2 mt-0", style={"marginTop": "8px"}, children=[
            dbc.Col(kartu_chart(judul_trend, fig_line(agg, bisa_drill=False)), md=7),
            dbc.Col(kartu_chart(judul_produk, fig_p), md=5),
        ]),
    ])
    return (f"Profil Toko: {info['Store_Name']}", sub, konten,
            f"Profil Toko · {nama_pendek(info['Store_Name'])}")


if __name__ == "__main__":
    app.run(debug=True)   # buka http://127.0.0.1:8050