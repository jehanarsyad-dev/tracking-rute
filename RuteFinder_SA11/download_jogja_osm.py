# Hanya perlu dijalankan jika jogja.graphml hilang atau ingin data terbaru.
# pip install -r requirements-unduh.txt
import sys
import zipfile
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
bbox = (110.325, -7.845, 110.395, -7.662)  # barat, selatan, timur, utara

try:
    import osmnx as ox
    G = ox.graph_from_bbox(bbox, network_type="drive", truncate_by_edge=True)
    ox.save_graphml(G, FOLDER / "jogja.graphml")
except ImportError:
    sys.exit('OSMnx belum terpasang: pip install "osmnx>=2"')
except Exception as e:  # tanpa internet, server Overpass sibuk, dll.
    sys.exit(f"Gagal mengunduh data OSM: {e}")

with zipfile.ZipFile(FOLDER / "jogja_osm.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.write(FOLDER / "jogja.graphml", "jogja.graphml")
(FOLDER / "data_rute.json").unlink(missing_ok=True)  # agar dihitung ulang
print(G.number_of_nodes(), "node,", G.number_of_edges(), "edge")
