"""Ambil bentuk jalan asli dari jogja.graphml -> data_peta.json (cukup dijalankan sekali)."""
import json, math, re, networkx as nx
import RuteFinder as r

M = nx.read_graphml("jogja.graphml")
xy = {n: (float(d["x"]), float(d["y"])) for n, d in M.nodes(data=True)}
W = {"motorway": 1, "trunk": 1, "primary": 1, "secondary": 1.1, "tertiary": 1.3}
G = nx.Graph()
utama = []
for u, v, d in M.edges(data=True):
    garis = [tuple(map(float, p.split())) for p in re.findall(r"[\d.\-]+ [\d.\-]+", d.get("geometry", ""))] or [xy[u], xy[v]]
    kelas = d.get("highway", "")
    faktor = next((f for k, f in W.items() if kelas.startswith(k)), 2.2)
    panjang = float(d["length"])
    G.add_edge(u, v, w=panjang * faktor, m=panjang, g=garis, awal=u)
    if faktor < 2:
        utama.append([[round(x, 5), round(y, 5)] for x, y in garis])

def geo(px, py):  # piksel pada tangkapan layar Google Maps -> (lon, lat)
    return 110.3489 + (px - 208) / 4700, -7.7437 - (py - 790) / 4740

def dekat(p):
    return min(G.nodes, key=lambda n: math.dist(xy[n], p))

def jalan(a, b):
    n = nx.shortest_path(G, a, b, weight="w")
    garis, meter = [], 0
    for u, v in zip(n, n[1:]):
        d = G[u][v]
        g = d["g"] if d["awal"] == u else d["g"][::-1]
        garis += g if not garis else g[1:]
        meter += d["m"]
    return garis or [xy[a]], meter

# titik kunci: simpul graf yang berada di belokan rute Google Maps
kunci = {"A": (110.383141, -7.833377), "C": geo(343,1130), "D": geo(235,1103), "E": geo(210,1085),
         "F": geo(180,1077), "H": geo(125,1040), "J": geo(165,835), "K": geo(262,672),
         "L": geo(232,625), "M": geo(232,550), "N": geo(228,520), "P": geo(180,492),
         "Q": (110.344857, -7.672492)}
singgah = (110.348938, -7.743687)
simpul = {k: dekat(p) for k, p in kunci.items()}

# simpul di antara dua titik kunci dibagi rata sepanjang jalan
ru = r.rute_utama
idx = [i for i, n in enumerate(ru) if n in kunci]
for i, j in zip(idx, idx[1:]):
    lewat = [simpul[ru[i]]]
    if ru[i] == "J":
        lewat.append(dekat(singgah))
    lewat.append(simpul[ru[j]])
    g = []
    for a, b in zip(lewat, lewat[1:]):
        g += jalan(a, b)[0]
    s = [0]
    for a, b in zip(g, g[1:]):
        s.append(s[-1] + math.dist(a, b))
    for k in range(1, j - i):
        t = s[-1] * k / (j - i)
        simpul[ru[i + k]] = dekat(g[next(q for q, v in enumerate(s) if v >= t)])

# simpul cabang (di luar rute utama): digeser ke samping (derajat lon, lat)
geser = {"T3": (("T1","T4"), -.006, .003), "T2": (("T1","T3"), -.004, -.004),
         "T6": (("F","T9"), -.002, -.006), "T7": (("T8","T6"), -.007, -.006),
         "T11": (("T9","J"), .010, 0), "T12": (("J","K"), .012, -.003),
         "T14": (("J","K"), .010, .006), "T16": (("T15","T17"), .007, 0),
         "T19": (("T18","T20"), .006, .004)}
for n, ((a, b), dx, dy) in geser.items():
    pa, pb = xy[simpul[a]], xy[simpul[b]]
    simpul[n] = dekat(((pa[0]+pb[0])/2 + dx, (pa[1]+pb[1])/2 + dy))

sisi = {}
for a, b in r.edges:
    g, m = jalan(simpul[a], simpul[b])
    sisi[f"{a}|{b}"] = {"g": g, "m": round(m)}
json.dump({"simpul": {n: xy[v] for n, v in simpul.items()}, "sisi": sisi,
           "jalan": utama, "singgah": singgah}, open("data_peta.json", "w"), separators=(",", ":"))
km = sum((sisi.get(f"{a}|{b}") or sisi[f"{b}|{a}"])["m"] for a, b in zip(ru, ru[1:])) / 1000
print("rute utama km:", round(km, 1), "| titik unik:", len(set(simpul.values())), "/", len(simpul))
