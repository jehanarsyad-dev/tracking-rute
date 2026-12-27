"""Program pencarian rute graf dengan BFS dan DFS (A -> Q)."""
from collections import deque

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx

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


# ===== VISUALISASI =====
def visualisasi(daftar_jalur, judul, nama_file):
    """daftar_jalur berisi tuple (jalur, warna, tebal_garis, label)."""
    p = {n: (x, -y) for n, (x, y) in pos.items()}   # sumbu Y dibalik
    huruf = [n for n in G if not n.startswith("T")]
    kotak = [n for n in G if n.startswith("T")]

    fig, ax = plt.subplots(figsize=(8, 13))
    nx.draw_networkx_edges(G, p, edge_color="#b0b0b0", width=2, ax=ax)
    for jalur, warna, tebal, label in daftar_jalur:
        nx.draw_networkx_edges(G, p, edgelist=list(zip(jalur, jalur[1:])),
                               edge_color=warna, width=tebal, ax=ax)
        ax.plot([], [], color=warna, lw=4, label=label)

    warna_simpul = ["#188038" if n == AWAL else "#8e24aa" if n == TUJUAN
                    else "#455a64" for n in huruf]
    nx.draw_networkx_nodes(G, p, nodelist=huruf, node_color=warna_simpul,
                           node_size=360, ax=ax)
    nx.draw_networkx_nodes(G, p, nodelist=kotak, node_color="white",
                           edgecolors="#444", node_shape="s", node_size=300, ax=ax)
    nx.draw_networkx_labels(G, p, {n: n for n in huruf}, font_color="white",
                            font_weight="bold", font_size=10, ax=ax)
    nx.draw_networkx_labels(G, p, {n: n for n in kotak}, font_size=7, ax=ax)
    ax.text(p[AWAL][0], p[AWAL][1] - 75, "Start", ha="center")
    ax.text(p[TUJUAN][0] + 70, p[TUJUAN][1], "Finish", va="center")

    ax.plot([], [], color="#b0b0b0", lw=2, label="Jalur lain")
    ax.legend(loc="upper right")
    ax.set_title(judul)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(nama_file, dpi=150, bbox_inches="tight")
    print(f"Gambar disimpan sebagai {nama_file}")
    if matplotlib.get_backend().lower() != "agg":
        print("Tutup jendela gambar untuk kembali ke menu.")
        plt.show()
    plt.close(fig)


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


def menu_tunggal(nama, algoritma, warna, nama_file):
    urutan, jalur = algoritma(G, AWAL, TUJUAN)
    tampilkan_hasil(nama, urutan, jalur)
    visualisasi([(jalur, warna, 4, f"Jalur {nama}")],
                f"Hasil Pencarian {nama}", nama_file)


def menu_perbandingan():
    urutan_b, jalur_b = bfs(G, AWAL, TUJUAN)
    urutan_d, jalur_d = dfs(G, AWAL, TUJUAN)
    tampilkan_hasil("BFS", urutan_b, jalur_b)
    tampilkan_hasil("DFS", urutan_d, jalur_d)

    print("\n+--------------------------+-------+-------+")
    print("| Ukuran                   |  BFS  |  DFS  |")
    print("+--------------------------+-------+-------+")
    for label, b, d in [
        ("Simpul dikunjungi", len(urutan_b), len(urutan_d)),
        ("Simpul pada jalur", len(jalur_b), len(jalur_d)),
        ("Sisi pada jalur", len(jalur_b) - 1, len(jalur_d) - 1),
    ]:
        print(f"| {label:<24} | {b:^5} | {d:^5} |")
    print("+--------------------------+-------+-------+")

    # BFS digambar lebih tebal agar tetap terlihat saat berimpit dengan DFS
    visualisasi([(jalur_b, "#1565c0", 8, "BFS"), (jalur_d, "#fb8c00", 3, "DFS")],
                "Perbandingan BFS dan DFS", "perbandingan_bfs_dfs.png")


def menu_utama():
    while True:
        print("\n" + "=" * 40)
        print("    PROGRAM PENCARIAN RUTE GRAF")
        print("       ALGORITMA BFS DAN DFS")
        print("=" * 40)
        print("1. Pencarian Rute Menggunakan BFS")
        print("2. Pencarian Rute Menggunakan DFS")
        print("3. Perbandingan BFS dan DFS")
        print("4. Tampilkan Graf Keseluruhan")
        print("5. Keluar")
        try:
            pilihan = input("\nPilih menu (1-5): ").strip()
        except (EOFError, KeyboardInterrupt):
            pilihan = "5"

        if pilihan == "1":
            menu_tunggal("BFS", bfs, "#1565c0", "hasil_bfs.png")
        elif pilihan == "2":
            menu_tunggal("DFS", dfs, "#fb8c00", "hasil_dfs.png")
        elif pilihan == "3":
            menu_perbandingan()
        elif pilihan == "4":
            visualisasi([(rute_utama, "#d93025", 4, "Rute utama (A-Q)")],
                        "Graf Keseluruhan", "graf_keseluruhan.png")
        elif pilihan == "5":
            print("Terima kasih telah menggunakan Program Pencarian Rute Graf.")
            break
        else:
            print("Pilihan tidak valid. Masukkan angka 1 sampai 5.")


if __name__ == "__main__":
    menu_utama()
