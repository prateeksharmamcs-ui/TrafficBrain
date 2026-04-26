"""
Extract named features from the merged Lucknow OSM and emit as SUMO POIs
with category-based colors and a prominent `name` attribute that sumo-gui
can render as a label.

Categories handled (in priority order):
  chowk      yellow circle, large    intersections / chaurahas
  hospital   red cross, large        hospitals, clinics, blood banks
  worship    purple star             temples, mosques, churches, gurdwaras
  education  green square            schools, colleges, universities
  police     blue square             police stations
  govt       dark red square         courthouses, government offices
  station    dark blue triangle      bus / train / metro stations
  hotel      orange diamond          hotels, guest houses
  tourism    orange circle           attractions, museums, viewpoints
  shop       brown circle            markets, named shops
  bank       teal circle             banks, ATMs
  area       gray (large label)      named neighbourhoods, suburbs
"""
import os
os.environ.setdefault("SUMO_HOME", "/usr/local/lib/python3.12/dist-packages/sumo")

import sumolib
from lxml import etree

OSM = "/mnt/user-data/uploads/map__6_.osm"
NET = "/home/claude/sumo_v2/aliganj.net.xml"
OUT = "/home/claude/sumo_v2/aliganj.pois.add.xml"

print("Loading network for coordinate projection ...")
net = sumolib.net.readNet(NET)
xmin, ymin = net.getBBoxXY()[0]
xmax, ymax = net.getBBoxXY()[1]

# Categorization with style (color in 'r,g,b,a' RGBA 0-255, layer for z-order, size in meters)
CATEGORIES = {
    "chowk":     {"color": "255,200,0,255",   "type": "chowk",     "layer": 10, "width": 25, "height": 25, "imgFile": ""},
    "hospital":  {"color": "230,30,30,255",   "type": "hospital",  "layer": 9,  "width": 22, "height": 22, "imgFile": ""},
    "worship":   {"color": "150,80,200,255",  "type": "worship",   "layer": 8,  "width": 18, "height": 18, "imgFile": ""},
    "education": {"color": "60,160,60,255",   "type": "education", "layer": 8,  "width": 20, "height": 20, "imgFile": ""},
    "police":    {"color": "30,80,200,255",   "type": "police",    "layer": 8,  "width": 18, "height": 18, "imgFile": ""},
    "govt":      {"color": "120,30,30,255",   "type": "govt",      "layer": 7,  "width": 18, "height": 18, "imgFile": ""},
    "station":   {"color": "20,40,120,255",   "type": "station",   "layer": 9,  "width": 22, "height": 22, "imgFile": ""},
    "hotel":     {"color": "230,140,30,255",  "type": "hotel",     "layer": 6,  "width": 16, "height": 16, "imgFile": ""},
    "tourism":   {"color": "230,180,30,255",  "type": "tourism",   "layer": 6,  "width": 16, "height": 16, "imgFile": ""},
    "shop":      {"color": "140,90,40,255",   "type": "shop",      "layer": 5,  "width": 14, "height": 14, "imgFile": ""},
    "bank":      {"color": "40,140,140,255",  "type": "bank",      "layer": 5,  "width": 14, "height": 14, "imgFile": ""},
    "area":      {"color": "80,80,80,180",    "type": "area",      "layer": 3,  "width": 30, "height": 30, "imgFile": ""},
}

def classify(tags, name):
    """Return category id or None if we should skip."""
    a = tags.get("amenity", "")
    h = tags.get("healthcare", "")
    place = tags.get("place", "")
    shop = tags.get("shop", "")
    tourism = tags.get("tourism", "")
    railway = tags.get("railway", "")
    public_transport = tags.get("public_transport", "")
    aeroway = tags.get("aeroway", "")

    nl = name.lower()

    # Chowk detection: explicit name patterns
    if "chowk" in nl or "chauraha" in nl or "chouraha" in nl or "circle" in nl and place != "suburb":
        return "chowk"

    # Healthcare
    if a in ("hospital", "clinic", "doctors", "dentist", "pharmacy", "blood_bank") \
       or h in ("hospital", "clinic", "centre", "pharmacy", "laboratory", "dentist"):
        return "hospital"

    if a == "place_of_worship":
        return "worship"

    if a in ("school", "college", "university", "kindergarten", "library"):
        return "education"

    if a == "police":
        return "police"

    if a in ("courthouse", "townhall"):
        return "govt"

    if railway == "station" or public_transport == "station" or a == "bus_station" or aeroway:
        return "station"

    if tourism in ("hotel", "guest_house", "hostel", "motel"):
        return "hotel"

    if tourism in ("attraction", "museum", "viewpoint", "artwork", "gallery", "zoo"):
        return "tourism"

    if a in ("marketplace", "fast_food", "restaurant", "cafe", "ice_cream", "food_court") \
       or shop:
        return "shop"

    if a in ("bank", "atm", "bureau_de_change"):
        return "bank"

    # Named neighbourhood / suburb
    if place in ("suburb", "neighbourhood", "neighborhood", "locality", "hamlet", "village", "quarter"):
        return "area"

    # Otherwise skip
    return None


print("Building node-id -> coord lookup for centroid computation ...")
node_coords = {}
for _, n in etree.iterparse(OSM, events=("end",), tag="node"):
    node_coords[n.get("id")] = (float(n.get("lon")), float(n.get("lat")))
    n.clear()

print(f"  {len(node_coords):,} nodes")


def way_centroid(way):
    pts = []
    for nd in way.findall("nd"):
        ref = nd.get("ref")
        if ref in node_coords:
            pts.append(node_coords[ref])
    if not pts:
        return None
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    return (cx, cy)


print("Extracting named features ...")
poi_items = []  # (cat, name, lon, lat, raw_id)
seen_keys = set()

for _, elem in etree.iterparse(OSM, events=("end",), tag=("node", "way", "relation")):
    tags = {t.get("k"): t.get("v") for t in elem.findall("tag")}
    name = tags.get("name") or tags.get("name:en")
    if not name:
        elem.clear()
        continue

    cat = classify(tags, name)
    if not cat:
        elem.clear()
        continue

    if elem.tag == "node":
        lon = float(elem.get("lon"))
        lat = float(elem.get("lat"))
    elif elem.tag == "way":
        c = way_centroid(elem)
        if c is None:
            elem.clear(); continue
        lon, lat = c
    else:
        # relation - skip for now (centroids are complex)
        elem.clear(); continue

    # Dedup by (cat, name, rounded coord)
    key = (cat, name, round(lon, 4), round(lat, 4))
    if key in seen_keys:
        elem.clear(); continue
    seen_keys.add(key)

    poi_items.append((cat, name, lon, lat, f"{elem.tag}_{elem.get('id')}"))
    elem.clear()

print(f"  collected {len(poi_items)} POIs")
by_cat = {}
for cat, *_ in poi_items:
    by_cat[cat] = by_cat.get(cat, 0) + 1
print(f"  by category: {by_cat}")

# Project lon/lat -> network XY and filter to in-network points (with 200m buffer)
print("Projecting to network coordinates and filtering ...")
projected = []
for cat, name, lon, lat, rid in poi_items:
    x, y = net.convertLonLat2XY(lon, lat)
    if x < xmin - 200 or x > xmax + 200 or y < ymin - 200 or y > ymax + 200:
        continue
    projected.append((cat, name, x, y, rid))
print(f"  {len(projected)} POIs within network bounds")

# Write SUMO POI additional file
print(f"Writing {OUT} ...")
root = etree.Element("additional")
root.append(etree.Comment(" Lucknow named places — auto-extracted from OSM. "
                          "Each <poi> has a `name` attribute that sumo-gui will "
                          "show as a label when 'Show POI Names' is enabled. "
                          "Categories are encoded via the `type` attribute and "
                          "displayed via per-type colors. "))

# Add type definitions for legend / styling. POIs reference these via type=
# We use one POI per place, and set color/width/height inline so the
# styling is self-contained (no <poiType> needed).

for i, (cat, name, x, y, rid) in enumerate(projected):
    style = CATEGORIES[cat]
    poi = etree.SubElement(root, "poi")
    poi.set("id", f"poi_{cat}_{i}")
    poi.set("name", name)
    poi.set("type", style["type"])
    poi.set("color", style["color"])
    poi.set("layer", str(style["layer"]))
    poi.set("width", str(style["width"]))
    poi.set("height", str(style["height"]))
    poi.set("x", f"{x:.2f}")
    poi.set("y", f"{y:.2f}")

tree = etree.ElementTree(root)
tree.write(OUT, xml_declaration=True, encoding="UTF-8", pretty_print=True)
print(f"Wrote {OUT}")
