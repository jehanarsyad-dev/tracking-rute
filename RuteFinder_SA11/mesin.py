"""Mesin bersama untuk terminal (RuteFinder.py) dan web (app.py).

Berisi data graf ilustrasi, BFS, DFS, dan pemanggilan pencarian di jaringan OSM.
Tidak bergantung pada antarmuka mana pun.
"""
from collections import deque

import networkx as nx

import rute_osm

AWAL, TUJUAN = "A", "Q"

# ===== DATA GRAF (sama persis dengan graph_rute.py) =====
# Posisi simpul (koordinat mengikuti sketsa, sumbu y ke bawah)
pos = {
    # simpul utama (Q = Finish)
    "A": (1200, 2238), "B": (1012, 2220), "C": (915, 1880), "D": (598, 1843),
    "E": (596, 1716), "F": (428, 1720), "G": (424, 1610), "H": (133, 1628),
    "I": (312, 1070), "J": (423, 1068), "K": (556, 703), "L": (402, 540),
    "M": (570, 303), "N": (459, 272), "O": (524, 187), "P": (289, 136),
    "Q": (407, 52),
    # simpul percabangan (kotak pada sketsa)
    "T1": (958, 2060), "T2": (795, 2040), "T3": (785, 1972), "T4": (680, 1850),
    "T5": (790, 1855), "T6": (330, 1718), "T7": (224, 1732), "T8": (226, 1632),
    "T9": (328, 1627), "T10": (257, 1338), "T11": (400, 1355), "T12": (674, 1070),
    "T13": (461, 940), "T14": (624, 915), "T15": (478, 611), "T16": (588, 501),
    "T17": (494, 421), "T18": (405, 165), "T19": (465, 108), "T20": (351, 96),
}

edges = [
    ("A","B"), ("B","T1"), ("T1","C"), ("T1","T2"), ("T2","T3"), ("T3","T4"),
    ("T3","T5"), ("C","T5"), ("T5","T4"), ("T4","D"), ("D","E"), ("E","F"),
    ("F","G"), ("F","T6"), ("T6","T7"), ("T7","T8"), ("H","T8"), ("T8","T9"),
    ("T9","G"), ("T9","T6"), ("H","T10"), ("T10","I"), ("T9","T11"),
    ("T11","J"), ("T10","T11"), ("I","J"), ("J","T12"), ("J","T13"),
    ("T13","K"), ("T12","T14"), ("T14","K"), ("T13","T14"), ("K","T15"),
    ("T15","L"), ("L","T17"), ("T17","T16"), ("T16","T15"), ("T17","M"),
    ("M","N"), ("N","O"), ("O","T18"), ("T18","P"), ("P","T20"),
    ("T20","Q"), ("T20","T19"), ("T19","T18"),
]

rute_utama = ["A","B","T1","C","T5","T4","D","E","F","G","T9","T8","H","T10",
              "I","J","T13","K","T15","L","T17","M","N","O","T18","P","T20","Q"]

G = nx.Graph()          # tidak berarah: semua jalan dua arah
G.add_nodes_from(pos)
G.add_edges_from(edges)


# ===== ALGORITMA =====
def buat_jalur(induk, tujuan):
    """Telusuri balik dari tujuan ke titik awal lewat catatan induk."""
    jalur = []
    simpul = tujuan
    while simpul is not None:
        jalur.append(simpul)
        simpul = induk[simpul]
    return jalur[::-1]


def bfs(graf, awal, tujuan):
    """BFS memakai Queue (FIFO). Mengembalikan (urutan_kunjungan, jalur)."""
    antrean = deque([awal])
    induk = {awal: None}            # sekaligus penanda sudah masuk antrean
    urutan = []
    while antrean:
        simpul = antrean.popleft()  # yang pertama masuk, pertama keluar
        urutan.append(simpul)
        if simpul == tujuan:
            return urutan, buat_jalur(induk, tujuan)
        for tetangga in sorted(graf.neighbors(simpul)):
            if tetangga not in induk:
                induk[tetangga] = simpul
                antrean.append(tetangga)
    return urutan, []


def dfs(graf, awal, tujuan):
    """DFS memakai Stack (LIFO). Mengembalikan (urutan_kunjungan, jalur)."""
    tumpukan = [(awal, None)]       # (simpul, induk)
    induk = {}                      # sekaligus penanda sudah dikunjungi
    urutan = []
    while tumpukan:
        simpul, asal = tumpukan.pop()  # yang terakhir masuk, pertama keluar
        if simpul in induk:
            continue
        induk[simpul] = asal
        urutan.append(simpul)
        if simpul == tujuan:
            return urutan, buat_jalur(induk, tujuan)
        # dibalik agar tetangga urutan abjad terkecil ditelusuri lebih dulu
        for tetangga in sorted(graf.neighbors(simpul), reverse=True):
            if tetangga not in induk:
                tumpukan.append((tetangga, simpul))
    return urutan, []


# ===== PENCARIAN DI JARINGAN JALAN OSM =====
def cari(nama, graf_osm, awal, akhir, optimasi, kmh_maks):
    """Jalankan satu algoritma; kembalikan ringkasan rute (jarak, waktu, jalur)."""
    if nama == "BFS":
        urutan, jalur = bfs(graf_osm, awal, akhir)
    elif nama == "DFS":
        urutan, jalur = dfs(graf_osm, awal, akhir)
    elif nama == "Greedy":
        urutan, jalur = rute_osm.greedy(graf_osm, awal, akhir)
    elif nama == "A*":
        urutan, jalur = rute_osm.astar(graf_osm, awal, akhir, optimasi, kmh_maks)
    else:
        raise ValueError(f"Algoritma tidak dikenal: {nama}")
    return rute_osm.ringkas(graf_osm, urutan, jalur)


def metode(nama, optimasi):
    return {"BFS": "jumlah ruas paling sedikit", "DFS": "pencarian mendalam",
            "Greedy": "heuristik jarak Haversine",
            "A*": f"biaya {optimasi} + heuristik Haversine"}[nama]
