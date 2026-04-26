"""
Render the Lucknow network with all POI labels overlaid so the user can
preview what sumo-gui will display.
"""
import os
os.environ.setdefault("SUMO_HOME", "/usr/local/lib/python3.12/dist-packages/sumo")

import sumolib
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.lines import Line2D
from lxml import etree

NET = "/home/claude/sumo_v2/aliganj.net.xml"
POLY = "/home/claude/sumo_v2/aliganj.poly.xml"
POIS = "/home/claude/sumo_v2/aliganj.pois.add.xml"
OUT = "/home/claude/sumo_v2/aliganj_labeled_preview.png"

print("Loading network ...")
net = sumolib.net.readNet(NET)

# Same edge styling as before
EDGE_STYLE = {
    "highway.motorway":      ("#e892a2", 2.6), "highway.motorway_link": ("#e892a2", 1.6),
    "highway.trunk":         ("#f9b29c", 2.4), "highway.trunk_link":    ("#f9b29c", 1.4),
    "highway.primary":       ("#fcd6a4", 2.0), "highway.primary_link":  ("#fcd6a4", 1.2),
    "highway.secondary":     ("#f7fabf", 1.6), "highway.secondary_link":("#f7fabf", 1.0),
    "highway.tertiary":      ("#ffffff", 1.3), "highway.tertiary_link": ("#ffffff", 0.9),
    "highway.residential":   ("#ffffff", 0.8), "highway.unclassified":  ("#ffffff", 0.7),
    "highway.living_street": ("#ededed", 0.7), "highway.service":       ("#ffffff", 0.4),
}
DEFAULT = ("#cccccc", 0.5)
buckets = {}
for e in net.getEdges():
    if e.isSpecial(): continue
    buckets.setdefault(EDGE_STYLE.get(e.getType(), DEFAULT), []).append(e.getShape())

# Polygons
buildings, water_polys, green_polys = [], [], []
for p in etree.parse(POLY).iter("poly"):
    pt = p.get("type", "")
    pts = [tuple(map(float, s.split(","))) for s in p.get("shape", "").split() if s]
    if len(pts) < 3: continue
    xs = [x for x, _ in pts]; ys = [y for _, y in pts]
    if (max(xs) - min(xs) > 3000) or (max(ys) - min(ys) > 3000): continue
    head = pt.split(".", 1)[0]
    if head == "building": buildings.append(pts)
    elif head in ("water", "waterway") or pt in ("natural.water", "natural.bay", "natural.wetland"):
        water_polys.append(pts)
    elif head in ("leisure", "tourism", "sport") or pt in ("natural.wood",
            "landuse.forest", "landuse.park", "landuse.grass", "landuse.meadow",
            "landuse.recreation_ground", "landuse.village_green", "landuse.cemetery",
            "amenity.graveyard"):
        green_polys.append(pts)

# POIs
print("Loading POIs ...")
CAT_STYLE = {
    "chowk":     {"color": "#ffc800", "marker": "o", "size": 240, "edge": "black", "lw": 1.4, "z": 30, "label_color": "#7a4400", "weight": "bold"},
    "hospital":  {"color": "#e61e1e", "marker": "P", "size": 200, "edge": "white", "lw": 1.0, "z": 28, "label_color": "#a00000", "weight": "bold"},
    "worship":   {"color": "#9650c8", "marker": "^", "size": 140, "edge": "white", "lw": 0.8, "z": 25, "label_color": "#5a2a80", "weight": "normal"},
    "education": {"color": "#3ca03c", "marker": "s", "size": 160, "edge": "white", "lw": 0.8, "z": 25, "label_color": "#1f5d1f", "weight": "normal"},
    "police":    {"color": "#1e50c8", "marker": "s", "size": 160, "edge": "white", "lw": 0.8, "z": 25, "label_color": "#0c3070", "weight": "bold"},
    "govt":      {"color": "#781e1e", "marker": "s", "size": 160, "edge": "white", "lw": 0.8, "z": 25, "label_color": "#400000", "weight": "bold"},
    "station":   {"color": "#142878", "marker": "v", "size": 200, "edge": "white", "lw": 1.0, "z": 28, "label_color": "#0a1a50", "weight": "bold"},
    "hotel":     {"color": "#e68c1e", "marker": "D", "size": 110, "edge": "white", "lw": 0.6, "z": 22, "label_color": "#7a4400", "weight": "normal"},
    "tourism":   {"color": "#e6b41e", "marker": "*", "size": 180, "edge": "black", "lw": 0.6, "z": 22, "label_color": "#705c0a", "weight": "normal"},
    "shop":      {"color": "#8c5a28", "marker": "o", "size":  60, "edge": "white", "lw": 0.5, "z": 18, "label_color": "#4a2e10", "weight": "normal"},
    "bank":      {"color": "#288c8c", "marker": "o", "size":  70, "edge": "white", "lw": 0.5, "z": 18, "label_color": "#0c4040", "weight": "normal"},
    "area":      {"color": "#505050", "marker": "X", "size": 120, "edge": "white", "lw": 0.6, "z": 15, "label_color": "#202020", "weight": "bold"},
}
pois_by_cat = {k: [] for k in CAT_STYLE}
for poi in etree.parse(POIS).iter("poi"):
    cat = poi.get("type")
    if cat not in CAT_STYLE: continue
    pois_by_cat[cat].append({
        "name": poi.get("name"),
        "x": float(poi.get("x")),
        "y": float(poi.get("y")),
    })

print(f"  POIs by category: {{k: len(v) for k,v in pois_by_cat.items()}}")

xmin, ymin = net.getBBoxXY()[0]
xmax, ymax = net.getBBoxXY()[1]
w = xmax - xmin; h = ymax - ymin
fig_w = 28
fig_h = fig_w * (h / w)
fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=140)
ax.set_facecolor("#f2efe9")

# Background polygons
if green_polys:
    ax.add_collection(PolyCollection(green_polys, facecolors="#cdebb0", edgecolors="none", zorder=1))
if water_polys:
    ax.add_collection(PolyCollection(water_polys, facecolors="#aad3df", edgecolors="#88b4c5", linewidths=0.3, zorder=2))
if buildings:
    ax.add_collection(PolyCollection(buildings, facecolors="#d9d0c9", edgecolors="#b8a99a", linewidths=0.15, zorder=3))

# Roads
casing, casing_lws = [], []
for (color, lw), shapes in buckets.items():
    if lw >= 1.3:
        casing.extend(shapes); casing_lws.extend([lw + 0.7] * len(shapes))
if casing:
    ax.add_collection(LineCollection(casing, colors="#888888", linewidths=casing_lws, zorder=4, capstyle="round", joinstyle="round"))
for (color, lw), shapes in sorted(buckets.items(), key=lambda kv: kv[0][1]):
    ax.add_collection(LineCollection(shapes, colors=color, linewidths=lw, zorder=5, capstyle="round", joinstyle="round"))

# POI markers and labels — drawn in priority order so important ones overlay
draw_order = ["shop", "bank", "hotel", "tourism", "worship", "education",
              "police", "govt", "station", "hospital", "area", "chowk"]

# Hide labels for some bulky categories (shops produce too much clutter at this zoom)
LABEL_CATEGORIES = {"chowk", "hospital", "station", "education", "worship",
                    "police", "govt", "hotel", "area", "tourism"}

label_count = 0
for cat in draw_order:
    items = pois_by_cat.get(cat, [])
    if not items: continue
    style = CAT_STYLE[cat]
    xs = [p["x"] for p in items]
    ys = [p["y"] for p in items]
    ax.scatter(xs, ys, s=style["size"], c=style["color"], marker=style["marker"],
               edgecolors=style["edge"], linewidths=style["lw"],
               zorder=style["z"], alpha=0.95)

    if cat in LABEL_CATEGORIES:
        for p in items:
            label = p["name"]
            # Slight upward offset and white halo for readability
            txt = ax.text(p["x"], p["y"] + 25, label,
                          fontsize=8 if cat in ("chowk", "hospital", "area", "station") else 7,
                          fontweight=style["weight"],
                          color=style["label_color"],
                          ha="center", va="bottom",
                          zorder=style["z"] + 1)
            txt.set_path_effects([
                # White halo for legibility on the busy background
                __import__("matplotlib.patheffects", fromlist=["withStroke"]).withStroke(
                    linewidth=2.5, foreground="white", alpha=0.85)
            ])
            label_count += 1

print(f"  drew {label_count} labels")

ax.set_xlim(xmin, xmax); ax.set_ylim(ymin, ymax)
ax.set_aspect("equal")
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_edgecolor("#333"); s.set_linewidth(1.2)

ax.set_title("Aliganj (Lucknow) SUMO — Network with Labeled Places (preview of sumo-gui POI layer)",
             fontsize=22, fontweight="bold", pad=12)

# Legend
legend_handles = []
counts = {k: len(v) for k, v in pois_by_cat.items()}
for cat in draw_order:
    if counts.get(cat, 0) == 0: continue
    style = CAT_STYLE[cat]
    legend_handles.append(Line2D([0], [0], marker=style["marker"], color="w",
        markerfacecolor=style["color"], markeredgecolor=style["edge"],
        markersize=10,
        label=f"{cat} ({counts[cat]})"))
ax.legend(handles=legend_handles, loc="lower right", framealpha=0.95,
          fontsize=11, title="POI categories", title_fontsize=12, ncol=2)

fig.text(0.5, 0.005,
         f"{sum(counts.values())} POIs auto-extracted from OSM tags · names will appear "
         f"in sumo-gui via lucknow.gui.xml (poiName_show=1) · "
         f"toggle live with View → Edit Visualisation → POIs → Show Name  |  © OpenStreetMap contributors",
         ha="center", fontsize=10, color="#555")

plt.tight_layout()
plt.savefig(OUT, dpi=160, bbox_inches="tight", facecolor="#f2efe9")
print(f"Saved {OUT}")
