"""Pemetaan titik graf ilustrasi (A-Q, T1-T20) ke jaringan jalan OpenStreetMap.

Alur: peta_simpul.csv (hanya dibaca) + jogja.graphml -> data_rute.json
dan laporan_simpul.csv / laporan_sisi.csv. Koordinat berstatus "estimasi"
BUKAN lokasi terverifikasi.
"""
import csv
import hashlib
import json
import math
import zipfile
from pathlib import Path

import networkx as nx

FOLDER = Path(__file__).resolve().parent
FILE_OSM = FOLDER / "jogja.graphml"
FILE_ZIP = FOLDER / "jogja_osm.zip"    # isi sama, cukup kecil untuk GitHub
FILE_PETA = FOLDER / "peta_simpul.csv"
FILE_DATA = FOLDER / "data_rute.json"

# Asumsi kecepatan (km/jam) jika ruas tidak punya atribut maxspeed
KECEPATAN = {
    "motorway": 60, "trunk": 45, "primary": 40, "secondary": 35,
    "tertiary": 30, "unclassified": 25, "residential": 20, "living_street": 10,
}
KECEPATAN_LAIN = 20
# ambang peringatan (tidak mengubah koordinat apa pun)
MAKS_SNAP_M = 50        # titik CSV ke node jalan terhubung
MAKS_GESER_M = 200      # kolom geser_ke_jalan_m pada CSV
MAKS_RASIO = 2.0        # panjang jalan / jarak lurus
MAKS_BEDA_ARAH = 1.5    # panjang arah pergi dibanding arah pulang


class DataTidakTersedia(Exception):
    pass


def haversine(p, q):
    """Jarak garis lurus di permukaan bumi (meter) antara (lat, lon)."""
    a1, o1, a2, o2 = map(math.radians, (*p, *q))
    h = (math.sin((a2 - a1) / 2) ** 2
         + math.cos(a1) * math.cos(a2) * math.sin((o2 - o1) / 2) ** 2)
    return 2 * 6371009 * math.asin(math.sqrt(h))


def kelas_jalan(nilai):
    """'primary_link' atau "['primary', ...]" -> 'primary'."""
    teks = str(nilai).strip("[]").split(",")[0].strip(" '\"")
    return teks.replace("_link", "")


def kecepatan_ruas(d):
    """(km/jam, True jika berasal dari maxspeed OSM)."""
    teks = str(d.get("maxspeed", "")).strip("[]").split(",")[0].strip(" '\"")
    if teks.isdigit() and int(teks) > 0:
        return float(teks), True
    return float(KECEPATAN.get(kelas_jalan(d.get("highway")), KECEPATAN_LAIN)), False


def ukuran_osm():
    """Ukuran graphml (dari file asli atau dari dalam ZIP), None jika tidak ada."""
    if FILE_OSM.exists():
        return FILE_OSM.stat().st_size
    try:
        with zipfile.ZipFile(FILE_ZIP) as z:
            return z.getinfo("jogja.graphml").file_size
    except (OSError, KeyError, zipfile.BadZipFile):
        return None


def baca_graphml():
    if FILE_OSM.exists():
        return nx.read_graphml(FILE_OSM)
    with zipfile.ZipFile(FILE_ZIP) as z, z.open("jogja.graphml") as f:
        return nx.read_graphml(f)


def muat_osm():
    if ukuran_osm() is None:
        raise DataTidakTersedia(
            f"Data jalan tidak ada ({FILE_OSM.name} atau {FILE_ZIP.name}). "
            "Jalankan: python download_jogja_osm.py (perlu internet).")
    try:
        mentah = baca_graphml()
        G = nx.DiGraph()
        for n, d in mentah.nodes(data=True):
            G.add_node(n, pos=(float(d["y"]), float(d["x"])))
        for u, v, d in mentah.edges(data=True):
            m = float(d["length"])
            kmh, dari_osm = kecepatan_ruas(d)
            if not G.has_edge(u, v) or m < G[u][v]["m"]:
                G.add_edge(u, v, m=m, s=m / (kmh / 3.6), kmh=kmh, osm=dari_osm,
                           nama=str(d.get("name", "")),
                           geom=str(d.get("geometry", "")),
                           kelas=kelas_jalan(d.get("highway")),
                           satu_arah=str(d.get("oneway")) == "True")
    except Exception as e:
        raise DataTidakTersedia(f"{FILE_OSM.name} rusak/tidak terbaca: {e}")
    # hanya bagian yang bisa dicapai bolak-balik, agar semua sisi punya rute
    return G.subgraph(max(nx.strongly_connected_components(G), key=len)).copy()


def baca_csv():
    """{simpul: dict(lat, lon, status, geser)} dari peta_simpul.csv."""
    try:
        teks = FILE_PETA.read_text(encoding="utf-8-sig")
        pemisah = ";" if ";" in teks.split("\n", 1)[0] else ","

        def angka(t):
            return float(t.strip().replace(",", "."))

        return {r["simpul"].strip(): {
                    "lat": angka(r["lat"]), "lon": angka(r["lon"]),
                    "status": r["status"].strip(),
                    "geser": angka(r.get("geser_ke_jalan_m") or "0")}
                for r in csv.DictReader(teks.splitlines(), delimiter=pemisah)}
    except (OSError, ValueError, KeyError, AttributeError) as e:
        raise DataTidakTersedia(f"{FILE_PETA.name} tidak bisa dibaca: {e}")


def sidik(pos, edges):
    """Penanda masukan: data_rute.json dibuat ulang jika ini berubah."""
    osm = ukuran_osm()
    isi = json.dumps([2, sorted(pos), edges, sorted(baca_csv().items()),
                      KECEPATAN, osm])
    return hashlib.sha256(isi.encode()).hexdigest()


def tulis_csv(path, baris):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(baris[0]))
        w.writeheader()
        w.writerows(baris)


def bangun(pos, edges, G):
    print("Memetakan titik peta_simpul.csv ke jalan OSM...")
    titik = baca_csv()
    kurang = sorted(set(pos) - set(titik))
    if kurang:
        raise DataTidakTersedia(f"Simpul tidak ada di CSV: {', '.join(kurang)}")

    simpul, lap_simpul, dipakai = {}, [], {}
    for nama in sorted(pos, key=lambda n: (len(n), n)):
        t = titik[nama]
        target = (t["lat"], t["lon"])
        node = min(G.nodes, key=lambda n: haversine(G.nodes[n]["pos"], target))
        snap = haversine(G.nodes[node]["pos"], target)
        if snap > 1000:
            raise DataTidakTersedia(
                f"Simpul {nama} berjarak {snap:.0f} m dari jalan terhubung "
                "(di luar cakupan data OSM).")
        ruas = list(G.out_edges(node, data=True))
        catatan = []
        if snap > MAKS_SNAP_M:
            catatan.append("jauh dari jalan terhubung")
        if t["geser"] > MAKS_GESER_M:
            catatan.append("geser CSV besar")
        if node in dipakai:
            catatan.append(f"node sama dengan {dipakai[node]}")
        dipakai[node] = nama
        simpul[nama] = {"osm": node, "posisi": G.nodes[node]["pos"],
                        "status": t["status"]}
        lap_simpul.append({
            "simpul": nama, "status": t["status"], "node_osm": node,
            "snap_m": round(snap), "geser_csv_m": round(t["geser"]),
            "jalan": " / ".join(sorted({d["nama"] or "(tanpa nama)"
                                        for *_, d in ruas})),
            "kelas": " / ".join(sorted({d["kelas"] for *_, d in ruas})),
            "peringatan": "; ".join(catatan)})

    sisi, lap_sisi = {}, []
    for a, b in edges:
        for u, v in ((a, b), (b, a)):       # jalan satu arah: dihitung dua arah
            jalur = nx.shortest_path(G, simpul[u]["osm"], simpul[v]["osm"], "m")
            ruas = [G[i][j] for i, j in zip(jalur, jalur[1:])]
            sisi[f"{u}>{v}"] = {"m": sum(r["m"] for r in ruas),
                                "s": sum(r["s"] for r in ruas)}
    for kunci, nilai in sisi.items():
        u, v = kunci.split(">")
        lurus = haversine(simpul[u]["posisi"], simpul[v]["posisi"])
        rasio = nilai["m"] / max(lurus, 1)
        catatan = []
        if rasio > MAKS_RASIO:
            catatan.append("memutar jauh")
        if nilai["m"] > MAKS_BEDA_ARAH * sisi[f"{v}>{u}"]["m"]:
            catatan.append("jauh lebih panjang dari arah sebaliknya")
        lap_sisi.append({"dari": u, "ke": v, "jalan_m": round(nilai["m"]),
                         "lurus_m": round(lurus), "rasio": round(rasio, 2),
                         "waktu_detik": round(nilai["s"]),
                         "peringatan": "; ".join(catatan)})

    total = sum(d["m"] for *_, d in G.edges(data=True))
    data = {
        "sidik": sidik(pos, edges),
        "simpul": simpul, "sisi": sisi,
        "simpul_bermasalah": [r["simpul"] for r in lap_simpul if r["peringatan"]],
        "sisi_bermasalah": [f"{r['dari']}>{r['ke']}" for r in lap_sisi
                            if r["peringatan"]],
        "kmh_maks": max(d["kmh"] for *_, d in G.edges(data=True)),
        "persen_maxspeed": 100 * sum(d["m"] for *_, d in G.edges(data=True)
                                     if d["osm"]) / total,
    }
    tulis_csv(FOLDER / "laporan_simpul.csv", lap_simpul)
    tulis_csv(FOLDER / "laporan_sisi.csv", lap_sisi)
    FILE_DATA.write_text(json.dumps(data), encoding="utf-8")
    return data


def muat(pos, edges, G):
    """Data pemetaan; dibangun ulang bila belum ada atau masukan berubah."""
    try:
        data = json.loads(FILE_DATA.read_text(encoding="utf-8"))
        if data["sidik"] == sidik(pos, edges):
            return data
    except (OSError, ValueError, KeyError):
        pass
    return bangun(pos, edges, G)
