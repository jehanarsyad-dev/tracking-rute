"""Visualisasi rute, full Python. Jalankan: python visual_rute_tk.py
Satu folder dengan RuteFinder.py dan data_peta.json."""
import heapq, json, os
import tkinter as tk
import RuteFinder as r

os.chdir(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open("data_peta.json"))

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

def proyeksi(c):
    return (c[0] - 110.32) * 12000, (-7.655 - c[1]) * 12100

def sisi(a, b):
    s = D["sisi"].get(f"{a}|{b}")
    if s: return s["g"], s["m"]
    s = D["sisi"][f"{b}|{a}"]
    return s["g"][::-1], s["m"]

class Aplikasi:
    def __init__(self, root):
        self.root, self.timer, self.skala = root, None, 1
        self.status = {}
        self.jalur = []
        root.title("Visualisasi pencarian rute"); root.geometry("1100x750"); root.configure(bg="#0b1220")
        atas = tk.Frame(root, bg="#0b1220"); atas.pack(fill="x", padx=10, pady=8)
        for nama, warna in [("BFS", "#13c99a"), ("DFS", "#f5b82e"), ("Greedy", "#c79bff"), ("A*", "#59c7f5")]:
            tk.Button(atas, text="Jalankan " + nama, bg=warna, font=("Segoe UI", 10, "bold"), padx=14, pady=6,
                      command=lambda n=nama: self.mulai(n)).pack(side="left", padx=4)
        tk.Button(atas, text="Tampilkan semua", pady=6, command=self.pas).pack(side="left", padx=4)
        tk.Label(atas, text="● Antre", fg="#13c99a", bg="#0b1220").pack(side="left", padx=(16, 4))
        for teks, warna in [("● Aktif", "#f5b82e"), ("● Selesai", "#c9a77a"), ("● Jalur hasil", "#59a0ff")]:
            tk.Label(atas, text=teks, fg=warna, bg="#0b1220").pack(side="left", padx=4)
        self.info = tk.Text(root, width=36, wrap="word", bg="#111d30", fg="#e8eef8", relief="flat",
                            padx=10, pady=10, font=("Segoe UI", 10))
        self.info.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))
        self.c = tk.Canvas(root, bg="#eef0ea", highlightthickness=0, cursor="fleur")
        self.c.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.c.bind("<ButtonPress-1>", lambda e: self.c.scan_mark(e.x, e.y))
        self.c.bind("<B1-Motion>", lambda e: self.c.scan_dragto(e.x, e.y, gain=1))
        self.c.bind("<MouseWheel>", lambda e: self.zoom(e, 1.2 if e.delta > 0 else 1/1.2))
        self.c.bind("<Button-4>", lambda e: self.zoom(e, 1.2))
        self.c.bind("<Button-5>", lambda e: self.zoom(e, 1/1.2))
        self.tulis("Pilih algoritma untuk memulai.\n\nSeret untuk menggeser peta, gulir untuk zoom.")
        root.update(); self.pas()

    def tulis(self, teks):
        self.info.delete("1.0", "end"); self.info.insert("end", teks)

    def titik(self, c):
        x, y = proyeksi(c)
        return x * self.skala + self.ox, y * self.skala + self.oy

    def garis(self, g, warna, tebal, **kw):
        self.c.create_line(*[v for c in g for v in self.titik(c)], fill=warna, width=tebal,
                           capstyle="round", joinstyle="round", **kw)

    def pas(self):
        xy = [proyeksi(c) for c in D["simpul"].values()]
        x, y = zip(*xy)
        w, h = self.c.winfo_width(), self.c.winfo_height()
        self.skala = min((w - 260) / (max(x) - min(x)), (h - 60) / (max(y) - min(y)))
        self.ox = w/2 - (min(x) + max(x))/2 * self.skala
        self.oy = h/2 - (min(y) + max(y))/2 * self.skala
        self.c.xview_moveto(0); self.c.yview_moveto(0); self.c.scan_mark(0, 0)
        self.gambar()

    def zoom(self, e, f):
        x, y = self.c.canvasx(e.x), self.c.canvasy(e.y)
        self.skala *= f; self.ox = x - (x - self.ox) * f; self.oy = y - (y - self.oy) * f
        self.gambar()

    def gambar(self):
        self.c.delete("all")
        for g in D["jalan"]: self.garis(g, "#c9ccc4", 4)
        for g in D["jalan"]: self.garis(g, "white", 2)
        for k in D["sisi"]: self.garis(D["sisi"][k]["g"], "#7b8794", 2, dash=(4, 4))
        for warna, tebal in [("#1b2a8a", 8), ("#6f8ff7", 5)]:
            for a, b in zip(r.rute_utama, r.rute_utama[1:]): self.garis(sisi(a, b)[0], warna, tebal)
        for a, b in zip(self.jalur, self.jalur[1:]): self.garis(sisi(a, b)[0], "#1a56db", 7)
        x, y = self.titik(D["singgah"])
        self.c.create_oval(x-6, y-6, x+6, y+6, fill="#d93025", outline="white", width=2)
        self.c.create_text(x-10, y, anchor="e", text="Alfamart Trihanggo", fill="#a50e0e")
        for n, p in D["simpul"].items():
            x, y = self.titik(p)
            awal = {"A": "#0a7d4f", "Q": "#d93025"}.get(n, "white")
            bentuk = self.c.create_rectangle if n[0] == "T" else self.c.create_oval
            j = 9 if n[0] == "T" else 11
            bentuk(x-j, y-j, x+j, y+j, fill=self.status.get(n, awal), outline="#1b2a4a", width=2)
            self.c.create_text(x, y, text=n, font=("Segoe UI", 8, "bold"))
            if n in ("A", "Q"):
                self.c.create_text(x-16, y, anchor="e", font=("Segoe UI", 10, "bold"),
                                   text="UAD Kampus 4" if n == "A" else "Sidomulyo")

    def mulai(self, nama):
        if self.timer: self.root.after_cancel(self.timer)
        self.status, self.jalur = {}, []
        self.langkahkan(nama, jejak(nama), 0)

    def langkahkan(self, nama, h, i):
        s = h["langkah"][i]
        urut = [x["n"] for x in h["langkah"][:i+1]]
        self.status = {n: "#13c99a" for n in s["antre"]}
        self.status.update({n: "#c9a77a" for n in urut})
        self.status[s["n"]] = "#f5b82e"
        jenis = {"BFS": "Queue", "DFS": "Stack"}.get(nama, "Priority queue")
        teks = (f"{nama}: memeriksa {s['n']} ({i+1}/{len(h['langkah'])})\n\n"
                f"{jenis}: {', '.join(s['antre']) or 'kosong'}\n\nUrutan: {' → '.join(urut)}")
        if i + 1 < len(h["langkah"]):
            self.timer = self.root.after(350, self.langkahkan, nama, h, i + 1)
        else:
            self.timer, self.jalur = None, h["jalur"]
            m = sum(sisi(a, b)[1] for a, b in zip(self.jalur, self.jalur[1:]))
            teks = (f"Tujuan ditemukan.\n\nJalur: {' → '.join(self.jalur)}\n\n{len(self.jalur)-1} sisi, "
                    f"{len(urut)} simpul dikunjungi\nJarak {m/1000:.1f} km, sekitar {round(m/630)} menit (perkiraan kasar)"
                    "\n\n" + teks)
        self.tulis(teks); self.gambar()

if __name__ == "__main__":
    root = tk.Tk(); app = Aplikasi(root); root.mainloop()
