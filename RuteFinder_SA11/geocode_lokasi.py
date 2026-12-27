"""Opsional: cek koordinat lewat geocoding Nominatim (OpenStreetMap).

python geocode_lokasi.py            hanya menampilkan hasil
python geocode_lokasi.py --simpan   menulis hasil ke lokasi.json
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

FILE = Path(__file__).resolve().parent / "lokasi.json"
KUERI = {"A": "Universitas Ahmad Dahlan Kampus 4, Yogyakarta",
         "Q": "Sidomulyo, Trimulyo, Sleman, Yogyakarta"}


def cari(kueri):
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": kueri, "format": "json", "limit": 1})
    permintaan = urllib.request.Request(
        url, headers={"User-Agent": "RuteFinder-tugas-kuliah"})
    with urllib.request.urlopen(permintaan, timeout=20) as r:
        hasil = json.load(r)
    return hasil[0] if hasil else None


data = json.loads(FILE.read_text(encoding="utf-8"))
for nama, kueri in KUERI.items():
    try:
        h = cari(kueri)
    except (OSError, ValueError) as e:
        sys.exit(f"Geocoding gagal (cek internet): {e}. lokasi.json tidak diubah.")
    if h is None:
        print(f"{nama}: tidak ditemukan, koordinat lama dipertahankan.")
        continue
    print(f"{nama}: {h['lat']}, {h['lon']}  ({h['display_name']})")
    data[nama].update(lat=float(h["lat"]), lon=float(h["lon"]),
                      sumber="Nominatim: " + h["display_name"])
    time.sleep(1.1)     # aturan Nominatim: maksimal 1 permintaan per detik

if "--simpan" in sys.argv:
    FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("lokasi.json diperbarui. Periksa hasilnya sebelum dipakai.")
