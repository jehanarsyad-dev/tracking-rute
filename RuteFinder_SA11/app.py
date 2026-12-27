"""Antarmuka web RuteFinder.  Jalankan: streamlit run app.py

Hanya berisi tampilan. Algoritma, data OSM, serta perhitungan jarak dan waktu
memakai modul yang sama dengan versi terminal (mesin, rute_osm, data_jalan).
"""
import folium
import streamlit as st
from streamlit_folium import st_folium

import data_jalan
import mesin
import rute_osm

# label menu -> (daftar algoritma, optimasi A*; None = dipilih pengguna)
MENU = {
    "BFS": (["BFS"], "waktu"),
    "DFS": (["DFS"], "waktu"),
    "Greedy Best-First Search": (["Greedy"], "waktu"),
    "A* – Optimasi Waktu": (["A*"], "waktu"),
    "A* – Optimasi Jarak": (["A*"], "jarak"),
    "Perbandingan BFS dan DFS": (["BFS", "DFS"], "waktu"),
    "Perbandingan Greedy dan A*": (["Greedy", "A*"], None),
    "Perbandingan Semua Algoritma": (["BFS", "DFS", "Greedy", "A*"], None),
}
WARNA = {"BFS": "#1565c0", "DFS": "#fb8c00", "Greedy": "#d93025", "A*": "#00897b"}
LAMBANG = {"BFS": "🔵", "DFS": "🟠", "Greedy": "🔴", "A*": "🟢"}


@st.cache_resource(show_spinner="Memuat jaringan jalan OpenStreetMap...")
def muat_data():
    """Sekali per server; dipakai bersama semua pengguna (hanya dibaca)."""
    G = data_jalan.muat_osm()
    return G, data_jalan.muat(mesin.pos, mesin.edges, G)


@st.cache_data(show_spinner=False, max_entries=10)
def cari_rute(nama, optimasi):
    G, data = muat_data()
    awal, akhir = (data["simpul"][n]["osm"] for n in (mesin.AWAL, mesin.TUJUAN))
    return mesin.cari(nama, G, awal, akhir, optimasi, data["kmh_maks"])


def titik_jalur(G, jalur):
    """Daftar (lat, lon) mengikuti lengkung tiap ruas jalan pada jalur."""
    titik = []
    for a, b in zip(jalur, jalur[1:]):
        titik += [(lat, lon) for lon, lat in rute_osm.garis_ruas(G, a, b)]
    return titik


def buat_peta(G, data, hasil):
    awal = data["simpul"][mesin.AWAL]["posisi"]
    akhir = data["simpul"][mesin.TUJUAN]["posisi"]
    peta = folium.Map(location=list(awal), zoom_start=12, tiles="OpenStreetMap")
    semua = [tuple(awal), tuple(akhir)]
    # garis pertama paling tebal agar jalur yang berimpit tetap terlihat
    for (nama, r), tebal in zip(hasil, (10, 7, 4.5, 2.5) if len(hasil) > 1 else (6,)):
        titik = titik_jalur(G, r["jalur"])
        semua += titik
        lapisan = folium.FeatureGroup(name=f"{LAMBANG[nama]} {nama}")
        folium.PolyLine(titik, color=WARNA[nama], weight=tebal, opacity=0.9,
                        tooltip=f"{nama}: {r['km']:.2f} km, "
                                f"{r['menit']:.2f} menit").add_to(lapisan)
        lapisan.add_to(peta)
    folium.Marker(list(awal), tooltip="A: Kampus 4 UAD",
                  icon=folium.Icon(color="green", icon="play")).add_to(peta)
    folium.Marker(list(akhir), tooltip="Q: Sidomulyo (titik representatif)",
                  icon=folium.Icon(color="purple", icon="flag")).add_to(peta)
    folium.LayerControl(collapsed=False).add_to(peta)
    lat, lon = zip(*semua)
    peta.fit_bounds([[min(lat), min(lon)], [max(lat), max(lon)]])
    return peta


st.set_page_config(page_title="RuteFinder", page_icon="🗺️", layout="wide")
st.title("RuteFinder – Pencarian Rute dengan Algoritma")
st.write("Rute dari **Kampus 4 Universitas Ahmad Dahlan** ke **Padukuhan Sidomulyo, "
         "Trimulyo, Sleman** pada jaringan jalan OpenStreetMap.")
st.caption("Titik tujuan adalah titik representatif padukuhan, bukan rumah dosen.")

pilihan = st.selectbox("Menu algoritma", list(MENU))
algoritma, optimasi = MENU[pilihan]
if optimasi is None:
    optimasi = st.radio("Optimasi A*", ["waktu", "jarak"], horizontal=True)

if st.button("Jalankan Pencarian", type="primary"):
    st.session_state["permintaan"] = (pilihan, optimasi)

if "permintaan" not in st.session_state:
    st.info("Pilih menu, lalu tekan **Jalankan Pencarian**.")
    st.stop()

pilihan, optimasi = st.session_state["permintaan"]
algoritma = MENU[pilihan][0]
try:
    G, data = muat_data()
    with st.spinner("Mencari rute..."):
        hasil = [(nama, cari_rute(nama, optimasi)) for nama in algoritma]
except (data_jalan.DataTidakTersedia, OSError) as e:
    st.error(f"Data jalan OpenStreetMap tidak bisa dimuat: {e}")
    st.stop()

tidak_ada = [nama for nama, r in hasil if not r["jalur"]]
if tidak_ada:
    st.error("Jalur tidak ditemukan: " + ", ".join(tidak_ada))
    st.stop()

st.subheader(pilihan)
st.markdown(" &nbsp; ".join(f"{LAMBANG[n]} **{n}**" for n, _ in hasil))
st_folium(buat_peta(G, data, hasil), height=600, use_container_width=True,
          returned_objects=[], key=f"peta-{pilihan}-{optimasi}")
st.caption("Peta dan data jalan © kontributor OpenStreetMap (ODbL). "
           "Garis rute dapat disembunyikan lewat kotak di pojok kanan peta.")

st.table([{
    "Algoritma": nama,
    "Jarak (km)": f"{r['km']:.2f}",
    "Estimasi waktu (menit)": f"{r['menit']:.2f}",
    "Simpul dikunjungi": r["dikunjungi"],
    "Edge pada jalur": r["sisi"],
    "Metode": mesin.metode(nama, optimasi),
} for nama, r in hasil])
st.caption("Waktu dihitung dari panjang dan kecepatan tiap ruas jalan, tanpa data "
           "lalu lintas, lampu merah, atau larangan belok.")

for nama, r in hasil:
    with st.expander(f"Nama jalan utama yang dilalui: {nama}"):
        st.write(" → ".join(rute_osm.daftar_jalan(G, r["jalur"])))
