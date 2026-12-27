"""Uji app.py dengan Streamlit sungguhan (tanpa browser): python uji_app.py"""
from streamlit.testing.v1 import AppTest

MENU = ["BFS", "DFS", "Greedy Best-First Search", "A* – Optimasi Waktu",
        "A* – Optimasi Jarak", "Perbandingan BFS dan DFS",
        "Perbandingan Greedy dan A*", "Perbandingan Semua Algoritma"]

for menu in MENU:
    at = AppTest.from_file("app.py", default_timeout=180).run()
    at.selectbox[0].select(menu).run()
    at.button[0].click().run()
    assert not at.exception, at.exception
    assert not at.error, [e.value for e in at.error]
    assert len(at.table) == 1
    print(f"OK  {menu}")
    print(at.table[0].value.to_string(index=False))
print("SEMUA MENU LULUS. Tampilan peta tetap perlu dicek di browser.")
