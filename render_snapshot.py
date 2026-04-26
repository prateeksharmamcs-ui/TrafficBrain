"""
Render a snapshot of the Lucknow SUMO simulation at t=600s.

Plots the underlying network + every vehicle position colored by type,
plus traffic light locations and ambulance highlights.
"""
import os
os.environ.setdefault("SUMO_HOME", "/usr/local/lib/python3.12/dist-packages/sumo")

import sumolib
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Wedge
from lxml import etree

NET = "/home/claude/sumo_v2/aliganj.net.xml"
POLY = "/home/claude/sumo_v2/aliganj.poly.xml"
FCD = "/home/claude/sumo_v2/snapshot.fcd.xml"
OUT = "/home/claude/sumo_v2/aliganj_traffic_snapshot.png"
TARGET_T = 600.0  # snapshot time

# ---------- Load network ----------
print("Loading network ...")
net = sumolib.net.readNet(NET)

EDGE_STYLE = {
    "highway.motorway":      ("#e892a2", 2.6),
    "highway.motorway_link": ("#e892a2", 1.6),
    "highway.trunk":         ("#f9b29c", 2.4),
    "highway.trunk_link":    ("#f9b29c", 1.4),
    "highway.primary":       ("#fcd6a4", 2.0),
    "highway.primary_link":  ("#fcd6a4", 1.2),
    "highway.secondary":     ("#f7fabf", 1.6),
    "highway.secondary_link":("#f7fabf", 1.0),
    "highway.tertiary":      ("#ffffff", 1.3),
    "highway.tertiary_link": ("#ffffff", 0.9),
    "highway.residential":   ("#ffffff", 0.8),
    "highway.unclassified":  ("#ffffff", 0.7),
    "highway.living_street": ("#ededed", 0.7),
    "highway.service":       ("#ffffff", 0.4),
}
DEFAULT = ("#cccccc", 0.5)
buckets = {}
for e in net.getEdges():
    if e.isSpecial():
        continue
    buckets.setdefault(EDGE_STYLE.get(e.getType(), DEFAULT), []).append(e.getShape())

# ---------- Load polygons ----------
print("Loading polygons ...")
buildings, water_polys, green_polys = [], [], []
for p in etree.parse(POLY).iter("poly"):
    pt = p.get("type", "")
    pts = [tuple(map(float, s.split(","))) for s in p.get("shape", "").split() if s]
    if len(pts) < 3:
        continue
    xs = [x for x, _ in pts]; ys = [y for _, y in pts]
    if (max(xs) - min(xs) > 3000) or (max(ys) - min(ys) > 3000):
        continue
    head = pt.split(".", 1)[0]
    if head == "building":
        buildings.append(pts)
    elif head in ("water", "waterway") or pt in ("natural.water", "natural.bay", "natural.wetland"):
        water_polys.append(pts)
    elif head in ("leisure", "tourism", "sport") or pt in ("natural.wood",
            "landuse.forest", "landuse.park", "landuse.grass", "landuse.meadow",
            "landuse.recreation_ground", "landuse.village_green", "landuse.cemetery",
            "amenity.graveyard"):
        green_polys.append(pts)

# ---------- Parse the target FCD timestep ----------
print(f"Loading FCD snapshot at t={TARGET_T} ...")
vehicles = []  # (x, y, angle, type, speed, id)
best_dt = float("inf")
best_step = None
for _, ts in etree.iterparse(FCD, events=("end",), tag="timestep"):
    t = float(ts.get("time"))
    dt = abs(t - TARGET_T)
    if dt < best_dt:
        best_dt = dt
        best_step = etree.tostring(ts)
    ts.clear()

step = etree.fromstring(best_step)
print(f"  using t={step.get('time')} ({len(step)} vehicles)")
for v in step:
    raw_type = v.get("type")
    base_type = raw_type.split("@", 1)[0]  # strip private-variant suffix
    vehicles.append({
        "id": v.get("id"),
        "x": float(v.get("x")),
        "y": float(v.get("y")),
        "angle": float(v.get("angle")),
        "type": base_type,
        "speed": float(v.get("speed")),
    })

# ---------- Traffic light locations ----------
print("Locating traffic lights ...")
tls_pts = []
for tls in net.getTrafficLights():
    seen = set()
    for conn in tls.getConnections():
        node = conn[0].getEdge().getToNode()
        if node.getID() in seen:
            continue
        seen.add(node.getID())
        tls_pts.append(node.getCoord())

# ---------- Plot ----------
print("Rendering ...")
xmin, ymin = net.getBBoxXY()[0]
xmax, ymax = net.getBBoxXY()[1]
w = xmax - xmin
h = ymax - ymin
fig_w = 22
fig_h = fig_w * (h / w)
fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=150)
ax.set_facecolor("#f2efe9")

if green_polys:
    ax.add_collection(PolyCollection(green_polys, facecolors="#cdebb0", edgecolors="none", zorder=1))
if water_polys:
    ax.add_collection(PolyCollection(water_polys, facecolors="#aad3df", edgecolors="#88b4c5", linewidths=0.3, zorder=2))
if buildings:
    ax.add_collection(PolyCollection(buildings, facecolors="#d9d0c9", edgecolors="#b8a99a", linewidths=0.15, zorder=3))

# Road casing then fill
casing, casing_lws = [], []
for (color, lw), shapes in buckets.items():
    if lw >= 1.3:
        casing.extend(shapes); casing_lws.extend([lw + 0.7] * len(shapes))
if casing:
    ax.add_collection(LineCollection(casing, colors="#888888", linewidths=casing_lws, zorder=4, capstyle="round", joinstyle="round"))
for (color, lw), shapes in sorted(buckets.items(), key=lambda kv: kv[0][1]):
    ax.add_collection(LineCollection(shapes, colors=color, linewidths=lw, zorder=5, capstyle="round", joinstyle="round"))

# Traffic lights
if tls_pts:
    xs, ys = zip(*tls_pts)
    ax.scatter(xs, ys, s=18, c="#cc0000", marker="s", edgecolors="white", linewidths=0.4, zorder=8, alpha=0.9)

# Vehicles by type
TYPE_STYLE = {
    "motorcycle": {"color": "#e8511e", "size": 8,  "marker": "o", "z": 11},
    "car":        {"color": "#1f77b4", "size": 14, "marker": "o", "z": 12},
    "auto":       {"color": "#e8c520", "size": 11, "marker": "o", "z": 11},
    "bus":        {"color": "#7e3b8a", "size": 30, "marker": "s", "z": 13},
    "truck":      {"color": "#5d4e3c", "size": 22, "marker": "s", "z": 13},
    "ambulance":  {"color": "#ff0000", "size": 90, "marker": "*", "z": 20},
}

counts = {k: 0 for k in TYPE_STYLE}
for v in vehicles:
    counts[v["type"]] = counts.get(v["type"], 0) + 1

for vtype, style in TYPE_STYLE.items():
    pts = [(v["x"], v["y"]) for v in vehicles if v["type"] == vtype]
    if not pts:
        continue
    xs, ys = zip(*pts)
    ax.scatter(xs, ys,
               s=style["size"], c=style["color"], marker=style["marker"],
               edgecolors="white" if vtype != "motorcycle" else "none",
               linewidths=0.3,
               zorder=style["z"], alpha=0.95,
               label=f"{vtype} ({counts[vtype]})")

# Highlight ambulances with a halo
amb_pts = [(v["x"], v["y"]) for v in vehicles if v["type"] == "ambulance"]
for x, y in amb_pts:
    ax.add_patch(plt.Circle((x, y), 60, color="#ff0000", alpha=0.18, zorder=19))
    ax.add_patch(plt.Circle((x, y), 30, color="#ff0000", alpha=0.30, zorder=19))

ax.set_xlim(xmin, xmax)
ax.set_ylim(ymin, ymax)
ax.set_aspect("equal")
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_edgecolor("#333"); s.set_linewidth(1.2)

ax.set_title(f"Aliganj (Lucknow) SUMO Simulation — Snapshot at t = {int(float(step.get('time')))}s",
             fontsize=22, fontweight="bold", pad=14)

# Custom legend
legend_handles = [
    Line2D([0], [0], marker="s", color="w", markerfacecolor="#cc0000",
           markersize=8, label=f"Traffic light ({len(tls_pts)})"),
]
for vtype, style in TYPE_STYLE.items():
    n = counts[vtype]
    if n == 0: continue
    legend_handles.append(Line2D([0], [0], marker=style["marker"], color="w",
        markerfacecolor=style["color"],
        markersize=max(7, (style["size"] / 6)),
        label=f"{vtype} ({n})"))
ax.legend(handles=legend_handles, loc="lower right", framealpha=0.95, fontsize=11, title="Active vehicles", title_fontsize=12)

total = sum(counts.values())
fig.text(0.5, 0.005,
         f"66 traffic lights · {total:,} vehicles on the network · sublane lateral resolution 0.4m · "
         f"left-hand traffic · Krauss + SL2015 lane-change · per-class signal jumping enabled  |  "
         f"© OpenStreetMap contributors / Eclipse SUMO 1.26",
         ha="center", fontsize=9, color="#555")

plt.tight_layout()
plt.savefig(OUT, dpi=160, bbox_inches="tight", facecolor="#f2efe9")
print(f"Saved {OUT}")
print(f"Vehicle counts: {counts}")
