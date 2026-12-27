# RuteFinder: BFS, DFS, Greedy, A*

A = Kampus 4 UAD. Q = **titik representatif** Padukuhan Sidomulyo, bukan rumah dosen.

## Dua bagian terpisah
1. **Rute nyata**: keempat algoritma mencari langsung di jaringan jalan OSM. Inilah
   jarak dan waktu yang dipakai. A* bawaan meminimalkan waktu.
2. **Graf ilustrasi** (A-Q, T1-T20): memperlihatkan proses algoritma. Garisnya bukan
   bentuk jalan. Angka "lewat titik CSV" adalah rute yang dipaksa melewati titik
   estimasi, bukan rute terbaik.

## Versi terminal (VS Code)
Buka folder project (File > Open Folder), lalu di Terminal:

    python -m pip install -r requirements.txt
    python RuteFinder.py
    python RuteFinder.py --optimasi jarak
    python uji_project.py

Tiap menu membuka jendela graf ilustrasi; setelah ditutup, muncul jendela peta jalan.

## Versi web lokal (Streamlit)

    python -m pip install -r requirements.txt
    python -m streamlit run app.py
    python uji_app.py

Browser terbuka di http://localhost:8501. Hentikan dengan Ctrl+C.
Versi web tidak memakai internet untuk menghitung rute, tetapi gambar latar peta
(tile OpenStreetMap) dimuat dari internet.

## Upload ke GitHub
**Jangan unggah `jogja.graphml` (28 MB) dan folder `cache/`.** Aplikasi membaca
`jogja_osm.zip` yang isinya sama. Dengan Git (`.gitignore` sudah mengaturnya):

    git init
    git add .
    git commit -m "RuteFinder"
    git branch -M main
    git remote add origin https://github.com/NAMA-ANDA/rutefinder.git
    git push -u origin main

Lewat web GitHub: buat repository baru > "uploading an existing file" > seret isi
folder kecuali dua hal di atas (`.gitignore` tidak berlaku untuk unggahan web).

## Deploy ke Streamlit Community Cloud
1. Masuk ke https://share.streamlit.io dengan akun GitHub.
2. Pilih Create app, lalu deploy dari repository GitHub.
3. Isi repository Anda, branch `main`, main file path `app.py`.
4. Di Advanced settings pilih Python 3.12, lalu Deploy.

Tidak perlu secrets atau API key.

## Sumber data dan asumsi
- Jarak: atribut `length` OpenStreetMap, jaringan `drive`, data 22 Desember 2026.
  © kontributor OpenStreetMap (ODbL).
- Waktu per ruas: `maxspeed` bila ada, selain itu (km/jam) motorway 60, trunk 45,
  primary 40, secondary 35, tertiary 30, unclassified 25, residential 20,
  living_street 10, lainnya 20. Tanpa lalu lintas, lampu merah, dan larangan belok.

## Titik simpul (`peta_simpul.csv`)
Hanya dibaca, tidak pernah diubah program. `lokasi` = titik A/Q; `estimasi` =
perkiraan dari posisi sketsa, **belum diverifikasi**. `geser_ke_jalan_m` hanya catatan
jarak saat titik ditempelkan ke jalan, bukan jarak perjalanan. Peringatan pemetaan ada
di `laporan_simpul.csv` dan `laporan_sisi.csv`. `snap_m` = 0 berarti titik tepat di
node OSM, bukan berarti lokasinya benar.

## Struktur folder
    RuteFinder.py          menu terminal dan visualisasi Matplotlib
    app.py                 antarmuka web (tampilan saja)
    mesin.py               graf ilustrasi, BFS, DFS, pemanggil pencarian (bersama)
    rute_osm.py            Greedy dan A* di OSM, ringkasan rute (bersama)
    data_jalan.py          memuat OSM dan memetakan titik CSV (bersama)
    jogja_osm.zip          data jalan OSM (dipakai bila jogja.graphml tidak ada)
    jogja.graphml          data jalan OSM, tidak untuk GitHub
    peta_simpul.csv        koordinat simpul (hanya dibaca)
    data_rute.json         hasil pemetaan simpul
    laporan_*.csv          peringatan pemetaan
    requirements.txt       pustaka aplikasi
    requirements-unduh.txt OSMnx, hanya untuk mengunduh ulang data
    uji_project.py, uji_app.py
