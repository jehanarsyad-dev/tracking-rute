"""Program pencarian rute graf: BFS, DFS, Greedy, dan A* (A -> Q)."""  # DIUBAH
import heapq   # TAMBAHAN: priority queue
import math    # TAMBAHAN: jarak Euclidean
from collections import deque

import networkx as nx   # DIUBAH: matplotlib dihapus, networkx hanya menyimpan graf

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


# TAMBAHAN: panjang sisi terpanjang di graf (satuan koordinat)
SISI_TERPANJANG = max(math.dist(pos[a], pos[b]) for a, b in edges)


# TAMBAHAN
def heuristik(simpul, tujuan):
    """Perkiraan jumlah sisi dari simpul ke tujuan.

    Jarak lurus (Euclidean) dibagi panjang sisi terpanjang, supaya satuannya
    sama dengan biaya (1 per sisi) dan perkiraannya tidak pernah berlebihan.
    """
    return math.dist(pos[simpul], pos[tujuan]) / SISI_TERPANJANG


# TAMBAHAN
def greedy(graf, awal, tujuan):
    """Greedy: selalu memilih simpul dengan h(n) terkecil."""
    antrean = [(heuristik(awal, tujuan), awal)]   # (h, simpul)
    induk = {awal: None}
    urutan = []
    while antrean:
        _, simpul = heapq.heappop(antrean)
        urutan.append(simpul)
        if simpul == tujuan:
            return urutan, buat_jalur(induk, tujuan)
        for tetangga in sorted(graf.neighbors(simpul)):
            if tetangga not in induk:
                induk[tetangga] = simpul
                heapq.heappush(antrean, (heuristik(tetangga, tujuan), tetangga))
    return urutan, []


# TAMBAHAN
def astar(graf, awal, tujuan):
    """A*: selalu memilih simpul dengan f(n) = g(n) + h(n) terkecil."""
    antrean = [(heuristik(awal, tujuan), awal)]   # (f, simpul)
    induk = {awal: None}
    g = {awal: 0}                                 # biaya dari titik awal
    urutan = []
    while antrean:
        _, simpul = heapq.heappop(antrean)
        if simpul in urutan:                      # data lama, lewati
            continue
        urutan.append(simpul)
        if simpul == tujuan:
            return urutan, buat_jalur(induk, tujuan)
        for tetangga in sorted(graf.neighbors(simpul)):
            biaya_baru = g[simpul] + 1            # setiap sisi berbiaya 1
            # perbarui jika tetangga belum punya biaya atau ada jalan lebih murah
            if tetangga not in g or biaya_baru < g[tetangga]:
                g[tetangga] = biaya_baru
                induk[tetangga] = simpul
                f = biaya_baru + heuristik(tetangga, tujuan)
                heapq.heappush(antrean, (f, tetangga))
    return urutan, []


# ===== MENU =====
def tampilkan_hasil(nama, urutan, jalur):
    print(f"\n--- HASIL {nama} ({AWAL} ke {TUJUAN}) ---")
    print("Urutan kunjungan:")
    print("  " + ", ".join(urutan))
    if not jalur:
        print("Jalur tidak ditemukan.")
        return
    print("Jalur ditemukan:")
    print("  " + " -> ".join(jalur))
    print(f"Jumlah simpul dikunjungi : {len(urutan)}")
    print(f"Jumlah simpul pada jalur : {len(jalur)}")
    print(f"Jumlah sisi pada jalur   : {len(jalur) - 1}")


def menu_tunggal(nama, algoritma):                # DIUBAH: tanpa gambar
    urutan, jalur = algoritma(G, AWAL, TUJUAN)
    tampilkan_hasil(nama, urutan, jalur)


def menu_perbandingan(daftar):                    # DIUBAH: bisa 2 atau 4 algoritma
    ringkasan = []
    for nama, algoritma in daftar:
        urutan, jalur = algoritma(G, AWAL, TUJUAN)
        tampilkan_hasil(nama, urutan, jalur)
        ringkasan.append((nama, len(urutan), len(jalur) - 1))

    print("\n+-----------+-------------------+-----------------+")
    print("| Algoritma | Simpul dikunjungi | Sisi pada jalur |")
    print("+-----------+-------------------+-----------------+")
    for nama, dikunjungi, sisi in ringkasan:
        print(f"| {nama:<9} | {dikunjungi:^17} | {sisi:^15} |")
    print("+-----------+-------------------+-----------------+")


def menu_utama():
    # TAMBAHAN: kelompok algoritma
    blind = [("BFS", bfs), ("DFS", dfs)]
    informed = [("Greedy", greedy), ("A*", astar)]

    while True:
        print("\n" + "=" * 40)
        print("    PROGRAM PENCARIAN RUTE GRAF")
        print("=" * 40)
        # DIUBAH: daftar menu
        print("1. BFS")
        print("2. DFS")
        print("3. Greedy Best-First Search")
        print("4. A* Search")
        print("5. Perbandingan Blind Search (BFS dan DFS)")
        print("6. Perbandingan Informed Search (Greedy dan A*)")
        print("7. Perbandingan Seluruh Algoritma")
        print("8. Keluar")
        try:
            pilihan = input("\nPilih menu (1-8): ").strip()
        except (EOFError, KeyboardInterrupt):
            pilihan = "8"

        # DIUBAH
        if pilihan == "1":
            menu_tunggal("BFS", bfs)
        elif pilihan == "2":
            menu_tunggal("DFS", dfs)
        elif pilihan == "3":
            menu_tunggal("Greedy", greedy)
        elif pilihan == "4":
            menu_tunggal("A*", astar)
        elif pilihan == "5":
            menu_perbandingan(blind)
        elif pilihan == "6":
            menu_perbandingan(informed)
        elif pilihan == "7":
            menu_perbandingan(blind + informed)
        elif pilihan == "8":
            print("Terima kasih telah menggunakan Program Pencarian Rute Graf.")
            break
        else:
            print("Pilihan tidak valid. Masukkan angka 1 sampai 8.")


if __name__ == "__main__":
    menu_utama()
