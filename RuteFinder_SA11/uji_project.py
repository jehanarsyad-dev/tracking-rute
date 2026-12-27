"""Pengujian otomatis (tanpa membuka jendela): python uji_project.py"""
import builtins
import contextlib
import io
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

import data_jalan
import RuteFinder as R

R.siapkan_data()
OSM = data_jalan.muat_osm()
S = R.DATA["simpul"]
ALGO = {"BFS": R.bfs, "DFS": R.dfs, "Greedy": R.greedy, "A*": R.astar}

import hashlib
csv_awal = hashlib.md5(data_jalan.FILE_PETA.read_bytes()).hexdigest()

# rute pada jaringan OSM
awal, akhir = S["A"]["osm"], S["Q"]["osm"]
for mode in ("waktu", "jarak"):
    R.OPTIMASI = mode
    for nama in ALGO:
        r = R.rute_nyata(nama)
        j = r["jalur"]
        assert j[0] == awal and j[-1] == akhir and len(set(j)) == len(j)
        assert all(OSM.has_edge(a, b) for a, b in zip(j, j[1:]))   # arah benar
        assert math.isclose(r["km"], nx.path_weight(OSM, j, "m") / 1000)
        assert math.isclose(r["menit"], nx.path_weight(OSM, j, "s") / 60)
        print(f"OSM {mode:<5} {nama:<7} dikunjungi={r['dikunjungi']} edge={r['sisi']} "
              f"jarak={r['km']:.2f} km waktu={r['menit']:.2f} menit")
    k = "s" if mode == "waktu" else "m"
    assert math.isclose(nx.path_weight(OSM, R.rute_nyata("A*")["jalur"], k),
                        nx.dijkstra_path_length(OSM, awal, akhir, k))
    assert R.rute_nyata("BFS")["sisi"] == nx.shortest_path_length(OSM, awal, akhir)
R.OPTIMASI = "waktu"
print("Graf ilustrasi:")

# struktur dan konektivitas
assert len(R.pos) == 37 and len(R.edges) == 46 and nx.is_connected(R.G)
assert len({v["osm"] for v in S.values()}) == 37
assert len(R.DATA["sisi"]) == 92

# setiap sisi sama dengan penjumlahan ruas OSM (jarak dan waktu)
for kunci, nilai in R.DATA["sisi"].items():
    u, v = kunci.split(">")
    p = nx.shortest_path(OSM, S[u]["osm"], S[v]["osm"], "m")
    assert math.isclose(nilai["m"], nx.path_weight(OSM, p, "m"))
    assert math.isclose(nilai["s"], nx.path_weight(OSM, p, "s"))
print("Konektivitas dan 92 nilai sisi: OK")

# validitas jalur dan perhitungan
for nama, f in ALGO.items():
    urutan, jalur = f(R.G, "A", "Q")
    assert jalur[0] == "A" and jalur[-1] == "Q" and len(set(jalur)) == len(jalur)
    assert all(R.G.has_edge(a, b) for a, b in zip(jalur, jalur[1:]))
    km = sum(R.DATA["sisi"][f"{a}>{b}"]["m"] for a, b in zip(jalur, jalur[1:])) / 1000
    assert math.isclose(R.hitung_jarak(jalur), km)
    print(f"{nama:<7} dikunjungi={len(urutan)} sisi={len(jalur) - 1} "
          f"jarak={km:.2f} km waktu={R.hitung_estimasi_waktu(jalur):.2f} menit")

# BFS: sisi paling sedikit; DFS: urutan preorder
assert len(R.bfs(R.G, "A", "Q")[1]) - 1 == nx.shortest_path_length(R.G, "A", "Q")
urut = R.dfs(R.G, "A", "Q")[0]
acuan = list(nx.dfs_preorder_nodes(R.G, "A", sort_neighbors=sorted))
assert urut == acuan[:len(urut)]
# Greedy: tiap langkah mengambil h terkecil di antrean
antre, lihat = {"A"}, {"A"}
for n in R.greedy(R.G, "A", "Q")[0]:
    assert R.heuristik(n, "Q") == min(R.heuristik(x, "Q") for x in antre)
    antre.remove(n)
    antre |= set(R.G[n]) - lihat
    lihat |= set(R.G[n])
# A*: optimal (dibanding Dijkstra) dan heuristik konsisten, kedua mode
D = R.G.to_directed()
for a, b in D.edges:
    D[a][b].update(R.DATA["sisi"][f"{a}>{b}"])
for mode, k, bagi in (("jarak", "m", 1), ("waktu", "s", R.DATA["kmh_maks"] / 3.6)):
    jalur = R.astar(R.G, "A", "Q", mode)[1]
    assert math.isclose(nx.path_weight(D, jalur, k), nx.dijkstra_path_length(D, "A", "Q", k))
    for a, b in D.edges:
        assert (R.heuristik(a, "Q") - R.heuristik(b, "Q")) / bagi <= D[a][b][k] + 1e-6
    print(f"A* mode {mode}: optimal pada graf sketsa, "
          f"{R.hitung_jarak(jalur):.2f} km, {R.hitung_estimasi_waktu(jalur):.2f} menit")

# tujuh menu
gambar = []


def tampil():
    fig = plt.gcf()
    fig.canvas.draw()
    gambar.append([a.get_title() for a in fig.axes])
    plt.close(fig)


plt.show = tampil
masukan = iter("1 2 3 4 5 6 7 8".split())
asli = builtins.input
builtins.input = lambda p="": next(masukan)
with contextlib.redirect_stdout(io.StringIO()) as keluaran:
    R.menu_utama()
builtins.input = asli
# tiap menu: graf ilustrasi lalu peta jalan
assert [len(g) for g in gambar] == [1] * 12 + [4, 4]
assert all("km" in t for g in gambar[::2] for t in g)
teks = keluaran.getvalue()
assert teks.count("Total jarak") == 12 and teks.count("| Algoritma |") == 6
assert hashlib.md5(data_jalan.FILE_PETA.read_bytes()).hexdigest() == csv_awal
print("Tujuh menu dan Figure (tanpa layar): OK")

# data hilang -> pesan error, bukan angka palsu
simpan = data_jalan.FILE_OSM, data_jalan.FILE_DATA
data_jalan.FILE_OSM = Path("tidak_ada.graphml")
simpan_zip, data_jalan.FILE_ZIP = data_jalan.FILE_ZIP, Path("tidak_ada.zip")
data_jalan.FILE_DATA = Path("tidak_ada.json")
with contextlib.redirect_stdout(io.StringIO()) as keluaran:
    R.menu_utama()
assert "ERROR" in keluaran.getvalue() and "PROGRAM" not in keluaran.getvalue()
data_jalan.FILE_OSM, data_jalan.FILE_DATA = simpan
data_jalan.FILE_ZIP = simpan_zip
print("Data OSM tidak ada: pesan error OK\nSEMUA PENGUJIAN LULUS")
