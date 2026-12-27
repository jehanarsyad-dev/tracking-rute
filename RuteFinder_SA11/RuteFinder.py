"""Program pencarian rute: BFS, DFS, Greedy, dan A*.

Dua bagian terpisah:
1. Rute nyata: algoritma dijalankan pada jaringan jalan OSM (rute_osm.py).
2. Ilustrasi: graf A-Q dan T1-T20, hanya untuk memperlihatkan proses algoritma.

A = Kampus 4 UAD, Q = titik representatif Padukuhan Sidomulyo (bukan rumah dosen).
Opsi: python RuteFinder.py --optimasi jarak   (bawaan A*: waktu)
"""
import heapq   # TAMBAHAN: priority queue
import sys

import matplotlib
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.figure import Figure

import data_jalan
import mesin
import rute_osm
from mesin import (AWAL, TUJUAN, G, bfs, buat_jalur, dfs, edges, pos,
                   rute_utama)

OPTIMASI = "waktu"      # bobot A*: "jarak" atau "waktu"
DATA = None             # pemetaan titik CSV (diisi siapkan_data)
OSM = None              # jaringan jalan OSM (diisi siapkan_data)
HASIL_OSM = {}          # hasil rute nyata per algoritma

# ===== DATA JALAN =====
def siapkan_data():
    global DATA, OSM
    print("Memuat jaringan jalan OSM...")
    OSM = data_jalan.muat_osm()
    DATA = data_jalan.muat(pos, edges, OSM)
    HASIL_OSM.clear()


def rute_nyata(nama):
    """Jalankan algoritma pada jaringan jalan OSM dari titik A ke Q."""
    kunci = (nama, OPTIMASI)
    if kunci not in HASIL_OSM:
        awal, akhir = (DATA["simpul"][n]["osm"] for n in (AWAL, TUJUAN))
        HASIL_OSM[kunci] = mesin.cari(nama, OSM, awal, akhir, OPTIMASI,
                                      DATA["kmh_maks"])
    return HASIL_OSM[kunci]


def metode(nama):
    return mesin.metode(nama, OPTIMASI)


def biaya(a, b, kunci):
    """Biaya sisi a->b: kunci "m" (meter) atau "s" (detik)."""
    return DATA["sisi"][f"{a}>{b}"][kunci]


def heuristik(simpul, tujuan):
    """Jarak Haversine (meter) antara titik jalan kedua simpul."""
    return data_jalan.haversine(DATA["simpul"][simpul]["posisi"],
                                DATA["simpul"][tujuan]["posisi"])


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


def astar(graf, awal, tujuan, optimasi=None):
    """A*: f(n) = g(n) + h(n). g = panjang jalan (m) atau waktu tempuh (s).

    h = Haversine (dibagi kecepatan tertinggi untuk waktu), sehingga tidak
    pernah melebihi biaya sebenarnya dan konsisten.
    """
    optimasi = optimasi or OPTIMASI
    kunci, pembagi = (("m", 1) if optimasi == "jarak"
                      else ("s", DATA["kmh_maks"] / 3.6))

    def h(n):
        return heuristik(n, tujuan) / pembagi

    antrean = [(h(awal), awal)]                   # (f, simpul)
    induk = {awal: None}
    g = {awal: 0}
    urutan = []
    while antrean:
        _, simpul = heapq.heappop(antrean)
        if simpul in urutan:                      # data lama, lewati
            continue
        urutan.append(simpul)
        if simpul == tujuan:
            return urutan, buat_jalur(induk, tujuan)
        for tetangga in sorted(graf.neighbors(simpul)):
            biaya_baru = g[simpul] + biaya(simpul, tetangga, kunci)
            if tetangga not in g or biaya_baru < g[tetangga]:
                g[tetangga] = biaya_baru
                induk[tetangga] = simpul
                heapq.heappush(antrean, (biaya_baru + h(tetangga), tetangga))
    return urutan, []


# ===== JARAK DAN WAKTU =====
def jumlahkan(rute, kunci):
    if not rute:
        return None
    try:
        return sum(biaya(a, b, kunci) for a, b in zip(rute, rute[1:]))
    except KeyError as e:
        print(f"PERINGATAN: data jalan untuk sisi {e} tidak tersedia.")
        return None


def hitung_jarak(rute):
    """Total panjang jalan OSM sepanjang rute (km)."""
    meter = jumlahkan(rute, "m")
    return None if meter is None else meter / 1000


def hitung_estimasi_waktu(rute):
    """Total waktu tempuh per ruas jalan (menit), tanpa kemacetan/lampu merah."""
    detik = jumlahkan(rute, "s")
    return None if detik is None else detik / 60


def teks_angka(nilai):
    return "-" if nilai is None else f"{nilai:.2f}"


# ===== VISUALISASI =====
WARNA = {"BFS": "#1565c0", "DFS": "#fb8c00", "Greedy": "#d93025", "A*": "#00897b"}


def gambar_graf(ax, daftar_hasil, judul):
    """daftar_hasil berisi tuple (nama, urutan, jalur) dari eksekusi algoritma."""
    p = {n: (x, -y) for n, (x, y) in pos.items()}   # sumbu y sketsa ke bawah
    huruf = [n for n in G if not n.startswith("T")]
    kotak = [n for n in G if n.startswith("T")]

    nx.draw_networkx_edges(G, p, edge_color="#b0b0b0", width=2, ax=ax)
    # garis pertama tebal, berikutnya lebih tipis agar yang berimpit tetap terlihat
    tebal = [5] if len(daftar_hasil) == 1 else [10, 4]
    baris_judul = [judul]
    for (nama, urutan, jalur), lebar in zip(daftar_hasil, tebal):
        if jalur:
            nx.draw_networkx_edges(G, p, edgelist=list(zip(jalur, jalur[1:])),
                                   edge_color=WARNA[nama], width=lebar, ax=ax)
        ax.plot([], [], color=WARNA[nama], lw=lebar, label=nama)
        sisi = f"{len(jalur) - 1} sisi" if jalur else "jalur tidak ditemukan"
        r = rute_nyata(nama)
        baris_judul.append(f"{nama} (ilustrasi): {len(urutan)} dikunjungi, {sisi}")
        baris_judul.append(f"Rute jalan OSM: {r['km']:.2f} km | "
                           f"{r['menit']:.2f} menit")

    # cincin berwarna = simpul dikunjungi (algoritma kedua: cincin lebih kecil)
    for (nama, urutan, _), ukuran in zip(daftar_hasil, (900, 650)):
        nx.draw_networkx_nodes(G, p, nodelist=urutan, node_color="none",
                               edgecolors=WARNA[nama], linewidths=2,
                               node_size=ukuran, ax=ax)

    warna_simpul = ["#188038" if n == AWAL else "#8e24aa" if n == TUJUAN
                    else "#455a64" for n in huruf]
    nx.draw_networkx_nodes(G, p, nodelist=huruf, node_color=warna_simpul,
                           node_size=420, ax=ax)
    nx.draw_networkx_nodes(G, p, nodelist=kotak, node_color="white",
                           edgecolors="#444", node_shape="s", node_size=400, ax=ax)
    nx.draw_networkx_labels(G, p, {n: n for n in huruf}, font_color="white",
                            font_weight="bold", font_size=12, ax=ax)
    nx.draw_networkx_labels(G, p, {n: n for n in kotak}, font_size=9, ax=ax)
    ax.text(p[AWAL][0], p[AWAL][1] - 75, "Start", ha="center", fontsize=11)
    ax.text(p[TUJUAN][0] + 70, p[TUJUAN][1], "Finish", va="center", fontsize=11)

    ax.plot([], [], color="#b0b0b0", lw=2, label="Jalur lain")
    ax.plot([], [], "o", mfc="none", mec="#333", ls="", ms=12,
            label="Cincin: dikunjungi")
    ax.legend(loc="upper right", fontsize=11)
    ax.set_title("\n".join(baris_judul), fontsize=13)
    ax.set_aspect("equal")
    ax.axis("off")


def jendela_bergulir(fig, judul):
    """Jendela Tk dengan scrollbar, agar gambar besar tidak diciutkan ke layar."""
    import tkinter as tk
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

    root = tk.Tk()
    root.title(judul)
    lebar_gambar = int(fig.get_figwidth() * fig.dpi)
    tinggi_gambar = int(fig.get_figheight() * fig.dpi)
    lebar = min(lebar_gambar + 25, root.winfo_screenwidth() - 60)
    tinggi = min(tinggi_gambar + 25, root.winfo_screenheight() - 120)
    root.geometry(f"{lebar}x{tinggi}+20+20")

    area = tk.Canvas(root)
    geser_y = tk.Scrollbar(root, orient="vertical", command=area.yview)
    geser_x = tk.Scrollbar(root, orient="horizontal", command=area.xview)
    area.configure(yscrollcommand=geser_y.set, xscrollcommand=geser_x.set)
    geser_y.pack(side="right", fill="y")
    geser_x.pack(side="bottom", fill="x")
    area.pack(side="left", fill="both", expand=True)

    isi = tk.Frame(area)
    area.create_window((0, 0), window=isi, anchor="nw")
    kanvas = FigureCanvasTkAgg(fig, master=isi)
    widget = kanvas.get_tk_widget()
    widget.configure(width=lebar_gambar, height=tinggi_gambar)
    widget.pack()
    kanvas.draw()
    isi.bind("<Configure>",
             lambda e: area.configure(scrollregion=area.bbox("all")))

    # roda mouse: Windows/macOS (<MouseWheel>) dan Linux (Button-4/5)
    root.bind_all("<MouseWheel>", lambda e: area.yview_scroll(
        -3 if e.delta > 0 else 3, "units"))
    root.bind_all("<Button-4>", lambda e: area.yview_scroll(-3, "units"))
    root.bind_all("<Button-5>", lambda e: area.yview_scroll(3, "units"))

    root.protocol("WM_DELETE_WINDOW", root.quit)
    root.mainloop()     # menunggu sampai jendela ditutup
    root.destroy()


def visualisasi(panel, judul):
    """panel berisi (daftar_hasil, judul_panel). Satu panel, atau empat (2x2)."""
    pakai_tk = matplotlib.get_backend().lower() == "tkagg"
    baris, kolom, ukuran = (1, 1, (9, 16)) if len(panel) == 1 else (2, 2, (16, 28))
    buat = Figure if pakai_tk else plt.figure
    fig = buat(figsize=ukuran, dpi=100, layout="constrained")
    for nomor, (daftar_hasil, judul_panel) in enumerate(panel, start=1):
        gambar_graf(fig.add_subplot(baris, kolom, nomor), daftar_hasil, judul_panel)

    print("\nTutup jendela gambar untuk kembali ke menu.")
    if pakai_tk:
        jendela_bergulir(fig, judul)
    else:
        plt.show()
        plt.close(fig)


# ===== MENU =====
def visualisasi_peta(daftar, judul, terpisah=False):
    """Peta jalan nyata. terpisah=True: satu panel per algoritma (2x2)."""
    panel = [[h] for h in daftar] if terpisah else [daftar]
    pakai_tk = matplotlib.get_backend().lower() == "tkagg"
    baris, kolom, ukuran = (2, 2, (16, 22)) if terpisah else (1, 1, (9, 12))
    buat = Figure if pakai_tk else plt.figure
    fig = buat(figsize=ukuran, dpi=100, layout="constrained")
    for nomor, isi in enumerate(panel, start=1):
        ax = fig.add_subplot(baris, kolom, nomor)
        rute_osm.gambar_peta(ax, OSM, [(n, rute_nyata(n)) for n in isi],
                             DATA["simpul"], WARNA)
        ax.set_title("Rute jalan nyata: " + " dan ".join(isi), fontsize=13)
    print("Tutup jendela peta untuk kembali ke menu.")
    if pakai_tk:
        jendela_bergulir(fig, judul)
    else:
        plt.show()
        plt.close(fig)


def tampilkan_hasil(nama, urutan, jalur):
    r = rute_nyata(nama)
    print(f"\n=== {nama}: RUTE JALAN NYATA (OSM) ===")
    print(f"Metode                   : {metode(nama)}")
    print("Jalur (nama jalan utama) :")
    jalan = rute_osm.daftar_jalan(OSM, r["jalur"])
    if len(jalan) > 30:
        jalan = jalan[:15] + [f"... ({len(jalan) - 30} nama lain) ..."] + jalan[-15:]
    print("  " + " -> ".join(jalan))
    print(f"Jumlah simpul dikunjungi : {r['dikunjungi']}")
    print(f"Jumlah edge pada jalur   : {r['sisi']}")
    print(f"Total jarak              : {r['km']:.2f} km")
    print(f"Estimasi waktu           : {r['menit']:.2f} menit (tanpa lalu lintas)")

    print(f"\n--- ILUSTRASI GRAF {nama} ({AWAL} ke {TUJUAN}) ---")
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
    jarak = hitung_jarak(jalur)
    waktu = hitung_estimasi_waktu(jalur)
    print(f"Lewat titik CSV (estimasi): {teks_angka(jarak)} km, "
          f"{teks_angka(waktu)} menit")


def menu_tunggal(nama, algoritma):
    urutan, jalur = algoritma(G, AWAL, TUJUAN)
    tampilkan_hasil(nama, urutan, jalur)
    judul = f"Hasil Pencarian {nama}"
    visualisasi([([(nama, urutan, jalur)], judul)], judul)
    visualisasi_peta([nama], judul)


def menu_perbandingan(daftar, judul):             # bisa 2 atau 4 algoritma
    ringkasan = []
    hasil = []
    for nama, algoritma in daftar:
        urutan, jalur = algoritma(G, AWAL, TUJUAN)
        tampilkan_hasil(nama, urutan, jalur)
        jarak = hitung_jarak(jalur)
        ringkasan.append((nama, len(urutan), len(jalur) - 1,
                          jarak, hitung_estimasi_waktu(jalur)))
        hasil.append((nama, urutan, jalur))

    print("\nRUTE JALAN NYATA (OSM), dari A ke Q")
    garis = "+-----------+-----------------+-------------+------------+----------------+"
    print(garis)
    print("| Algoritma | Node Dikunjungi | Jumlah Edge | Jarak (km) | Waktu (menit)  |")
    print(garis)
    for nama, _ in daftar:
        r = rute_nyata(nama)
        print(f"| {nama:<9} | {r['dikunjungi']:^15} | {r['sisi']:^11} | "
              f"{r['km']:^10.2f} | {r['menit']:^14.2f} |")
    print(garis)
    for nama, _ in daftar:
        print(f"Metode {nama:<6}: {metode(nama)}")

    print("\nGRAF ILUSTRASI (lewat titik estimasi, bukan rute terbaik)")
    garis = "+-----------+-----------------+-------------+------------+----------------+"
    print("\n" + garis)
    print("| Algoritma | Node Dikunjungi | Jumlah Edge | Jarak (km) | Waktu (menit)  |")
    print(garis)
    for nama, dikunjungi, sisi, jarak, waktu in ringkasan:
        print(f"| {nama:<9} | {dikunjungi:^15} | {sisi:^11} | "
              f"{teks_angka(jarak):^10} | {teks_angka(waktu):^14} |")
    print(garis)
    print("Waktu tanpa data lalu lintas, lampu merah, dan hambatan belok.")

    if len(hasil) == 4:     # menu 7: satu panel per algoritma
        visualisasi([([h], h[0]) for h in hasil], judul)
    else:                   # menu 5 dan 6: dua jalur ditumpuk
        visualisasi([(hasil, judul)], judul)
    visualisasi_peta([n for n, _ in daftar], judul, terpisah=len(daftar) == 4)


def menu_utama():
    try:
        siapkan_data()
    except data_jalan.DataTidakTersedia as e:
        print(f"ERROR: {e}")
        return
    except OSError as e:
        print(f"ERROR: gagal membaca/menulis data: {e}")
        return
    # TAMBAHAN: kelompok algoritma
    blind = [("BFS", bfs), ("DFS", dfs)]
    informed = [("Greedy", greedy), ("A*", astar)]

    if DATA["simpul_bermasalah"] or DATA["sisi_bermasalah"]:
        print("PERINGATAN pemetaan graf ilustrasi:")
        print("  simpul:", ", ".join(DATA["simpul_bermasalah"]) or "-")
        print("  sisi  :", ", ".join(DATA["sisi_bermasalah"]) or "-")
        print("  Detail: laporan_simpul.csv dan laporan_sisi.csv. "
              "Koordinat tidak diubah.")

    while True:
        print("\n" + "=" * 40)
        print("    PROGRAM PENCARIAN RUTE GRAF")
        print("A: Kampus 4 UAD | Q: Sidomulyo (titik representatif)")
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
            menu_perbandingan(blind, "Perbandingan Blind Search")
        elif pilihan == "6":
            menu_perbandingan(informed, "Perbandingan Informed Search")
        elif pilihan == "7":
            menu_perbandingan(blind + informed,
                              "Perbandingan Seluruh Algoritma")
        elif pilihan == "8":
            print("Terima kasih telah menggunakan Program Pencarian Rute Graf.")
            break
        else:
            print("Pilihan tidak valid. Masukkan angka 1 sampai 8.")


if __name__ == "__main__":
    if "--optimasi" in sys.argv:
        pilihan = sys.argv[sys.argv.index("--optimasi") + 1:][:1]
        if pilihan not in (["jarak"], ["waktu"]):
            sys.exit("Gunakan: --optimasi jarak  atau  --optimasi waktu")
        OPTIMASI = pilihan[0]
    menu_utama()
