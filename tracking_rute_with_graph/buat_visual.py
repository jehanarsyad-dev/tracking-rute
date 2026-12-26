"""Buat visual_rute.html. Algoritma tetap dari RuteFinder.py. Jalankan: python buat_visual.py"""
import heapq, html, json
import RuteFinder as r

def jejak(nama):
    """Rekam tiap langkah: simpul aktif, isi antrean/tumpukan, yang sudah selesai."""
    h = lambda n: r.heuristik(n, r.TUJUAN)
    frontier = [(h(r.AWAL), r.AWAL, None)]
    induk, g, selesai, langkah = {}, {r.AWAL: 0}, [], []
    dilihat = {r.AWAL: None}
    while frontier:
        if nama == "BFS": item = frontier.pop(0)
        elif nama == "DFS": item = frontier.pop()
        else: item = heapq.heappop(frontier)
        _, n, asal = item
        if n in selesai: continue
        induk[n] = asal if nama == "DFS" else dilihat[n]
        selesai.append(n)
        if n != r.TUJUAN:
            for t in sorted(r.G.neighbors(n), reverse=nama == "DFS"):
                if nama == "DFS":
                    if t not in selesai: frontier.append((0, t, n))
                elif nama == "A*":
                    if t not in g or g[n] + 1 < g[t]:
                        g[t] = g[n] + 1; dilihat[t] = n
                        heapq.heappush(frontier, (g[t] + h(t), t, n))
                elif t not in dilihat:
                    dilihat[t] = n
                    x = (h(t) if nama == "Greedy" else 0, t, n)
                    if nama == "BFS": frontier.append(x)
                    else: heapq.heappush(frontier, x)
        isi = frontier if nama in ("BFS", "DFS") else sorted(frontier)
        langkah.append({"n": n, "antre": [x[1] for x in isi]})
        if n == r.TUJUAN: break
    jalur = r.buat_jalur(induk, r.TUJUAN)
    asli = {"BFS": r.bfs, "DFS": r.dfs, "Greedy": r.greedy, "A*": r.astar}[nama](r.G, r.AWAL, r.TUJUAN)
    assert asli == (selesai, jalur), nama + " tidak sama dengan RuteFinder"
    return {"langkah": langkah, "jalur": jalur}

data = json.load(open("data_peta.json"))
data["algo"] = {n: jejak(n) for n in ("BFS", "DFS", "Greedy", "A*")}
data["utama"] = r.rute_utama
hasil = open("templat.html", encoding="utf-8").read().replace("__DATA__", json.dumps(data, separators=(",", ":")))
open("visual_rute.html", "w", encoding="utf-8").write(hasil)
print("Selesai: visual_rute.html")
try:
    import google.colab  # noqa
    from IPython.display import HTML, display
    display(HTML(f'<iframe srcdoc="{html.escape(hasil)}" width="100%" height="1150" style="border:0"></iframe>'))
except ImportError:
    pass
