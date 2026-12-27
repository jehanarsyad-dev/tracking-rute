"""Mesin rute pada jaringan jalan OSM (terpisah dari graf ilustrasi)."""
import heapq
import re

from matplotlib.collections import LineCollection

from data_jalan import haversine


def jalur_balik(induk, tujuan):
    jalur, n = [], tujuan
    while n is not None:
        jalur.append(n)
        n = induk[n]
    return jalur[::-1]


def greedy(G, awal, tujuan):
    def h(n):
        return haversine(G.nodes[n]["pos"], G.nodes[tujuan]["pos"])

    antrean, induk, urutan = [(h(awal), awal)], {awal: None}, []
    while antrean:
        _, n = heapq.heappop(antrean)
        urutan.append(n)
        if n == tujuan:
            return urutan, jalur_balik(induk, n)
        for t in sorted(G.neighbors(n)):
            if t not in induk:
                induk[t] = n
                heapq.heappush(antrean, (h(t), t))
    return urutan, []


def astar(G, awal, tujuan, optimasi, kmh_maks):
    """g = meter atau detik; h = Haversine (/ kecepatan tertinggi untuk waktu)."""
    kunci, pembagi = ("m", 1) if optimasi == "jarak" else ("s", kmh_maks / 3.6)

    def h(n):
        return haversine(G.nodes[n]["pos"], G.nodes[tujuan]["pos"]) / pembagi

    antrean, induk, g = [(h(awal), awal)], {awal: None}, {awal: 0}
    urutan, selesai = [], set()
    while antrean:
        _, n = heapq.heappop(antrean)
        if n in selesai:
            continue
        selesai.add(n)
        urutan.append(n)
        if n == tujuan:
            return urutan, jalur_balik(induk, n)
        for t in sorted(G.neighbors(n)):
            baru = g[n] + G[n][t][kunci]
            if t not in g or baru < g[t]:
                g[t], induk[t] = baru, n
                heapq.heappush(antrean, (baru + h(t), t))
    return urutan, []


def ringkas(G, urutan, jalur):
    ruas = [G[a][b] for a, b in zip(jalur, jalur[1:])]
    return {"dikunjungi": len(urutan), "jalur": jalur, "sisi": len(ruas),
            "km": sum(r["m"] for r in ruas) / 1000,
            "menit": sum(r["s"] for r in ruas) / 60}


def daftar_jalan(G, jalur, minimal_m=200):
    """Nama jalan berurutan; ruas pendek/tanpa nama digabung sebagai lainnya."""
    kelompok = []
    for a, b in zip(jalur, jalur[1:]):
        nama = G[a][b]["nama"].strip("[]").split(",")[0].strip(" '\"")
        if kelompok and kelompok[-1][0] == nama:
            kelompok[-1][1] += G[a][b]["m"]
        else:
            kelompok.append([nama, G[a][b]["m"]])
    hasil = []
    for nama, m in kelompok:
        if nama and m >= minimal_m and (not hasil or hasil[-1] != nama):
            hasil.append(nama)
    return hasil


def garis_ruas(G, a, b):
    """Titik (lon, lat) sebuah ruas, mengikuti lengkung jalan bila ada."""
    angka = [float(x) for x in re.findall(r"-?\d+\.?\d*", G[a][b]["geom"])]
    if angka:
        return list(zip(angka[::2], angka[1::2]))
    return [G.nodes[n]["pos"][::-1] for n in (a, b)]


def latar_peta(G):
    """Segmen seluruh jalan, dihitung sekali."""
    if "latar" not in G.graph:
        G.graph["latar"] = [garis_ruas(G, a, b) for a, b in G.edges]
    return G.graph["latar"]


def gambar_peta(ax, G, daftar, titik, warna):
    """daftar = [(nama, hasil)], titik = DATA["simpul"]."""
    ax.add_collection(LineCollection(latar_peta(G), colors="#d0d0d0",
                                     linewidths=0.4))
    semua = []
    for (nama, r), lebar in zip(daftar, (6, 2.5) if len(daftar) > 1 else (3,)):
        jalur = r["jalur"]
        seg = [garis_ruas(G, a, b) for a, b in zip(jalur, jalur[1:])]
        ax.add_collection(LineCollection(
            seg, colors=warna[nama], linewidths=lebar,
            label=f"{nama}: {r['km']:.2f} km, {r['menit']:.0f} menit"))
        semua += [p for s in seg for p in s]
    for nama, t in titik.items():
        lat, lon = t["posisi"]
        semua.append((lon, lat))
        utama = nama in ("A", "Q")
        ax.plot(lon, lat, "o", ms=10 if utama else 4,
                color="#188038" if nama == "A" else "#8e24aa",
                mfc=None if utama else "none", zorder=4)
        if utama:
            ax.annotate(nama, (lon, lat), fontsize=14, fontweight="bold",
                        xytext=(8, 0), textcoords="offset points")
    ax.plot([], [], "o", color="#8e24aa", mfc="none", ls="",
            label="Titik simpul CSV (estimasi)")
    xs, ys = zip(*semua)
    ax.set_xlim(min(xs) - 0.01, max(xs) + 0.01)
    ax.set_ylim(min(ys) - 0.01, max(ys) + 0.01)
    ax.set_aspect(1.009)
    ax.legend(loc="upper right", fontsize=10)
    ax.set_xlabel("© kontributor OpenStreetMap")
    ax.set_xticks([])
    ax.set_yticks([])
