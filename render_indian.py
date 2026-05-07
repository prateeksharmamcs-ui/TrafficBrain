"""Indian traffic SUMO snapshot — emergency vehicles emphasized,
malfunctioning traffic lights highlighted."""
import os
os.environ.setdefault("SUMO_HOME", "/usr/local/lib/python3.12/dist-packages/sumo")

import sumolib
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe
from lxml import etree
import json

NET = "/home/claude/sumo_indian/bangalore.net.xml"
POLY = "/home/claude/sumo_indian/bangalore.poly.xml"
INCIDENTS_ADD = "/home/claude/sumo_indian/bangalore.incidents.add.xml"
MALFUNCTIONS_ADD = "/home/claude/sumo_indian/bangalore.malfunctions.add.xml"
FCD = "/home/claude/sumo_indian/snapshot.fcd.xml"
OUT = "/home/claude/sumo_indian/indian_traffic_snapshot.png"
TARGET_T = 950.0

with open("/home/claude/sumo_indian/incident_edges.json") as f:
    incident_edges = json.load(f)

print("Loading network ...")
net = sumolib.net.readNet(NET)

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

incident_edge_shapes = [net.getEdge(ei["id"]).getShape() for ei in incident_edges]

# Incident POIs
incident_pois = []
for poi in etree.parse(INCIDENTS_ADD).iter("poi"):
    incident_pois.append({
        "x": float(poi.get("x")), "y": float(poi.get("y")),
        "name": poi.get("name"), "color": poi.get("color"),
    })

# Malfunction POIs
malfunction_pois = []
for poi in etree.parse(MALFUNCTIONS_ADD).iter("poi"):
    malfunction_pois.append({
        "x": float(poi.get("x")), "y": float(poi.get("y")),
        "name": poi.get("name"),
    })

# Polygons
print("Loading polygons ...")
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
    elif head in ("leisure", "tourism", "sport") or pt.startswith("landuse.") or pt.startswith("natural."):
        green_polys.append(pts)

# Vehicles
print(f"Parsing FCD at t≈{TARGET_T} ...")
best_step = None; best_dt = float("inf")
for _, ts in etree.iterparse(FCD, events=("end",), tag="timestep"):
    t = float(ts.get("time"))
    dt = abs(t - TARGET_T)
    if dt < best_dt: best_dt = dt; best_step = etree.tostring(ts)
    ts.clear()
step = etree.fromstring(best_step)
print(f"  Snapshot at t={step.get('time')} ({len(step)} agents)")

agents = []
for v in step:
    raw_type = v.get("type")
    base_type = raw_type.split("@", 1)[0] if raw_type else "?"
    agents.append({
        "x": float(v.get("x")), "y": float(v.get("y")),
        "type": base_type, "id": v.get("id"),
    })

TYPE_STYLE = {
    "cycle":         {"color": "#7fbf2a", "size":  6, "marker": "o", "z": 10},
    "moped":         {"color": "#d8a93d", "size":  7, "marker": "o", "z": 11},
    "motorcycle":    {"color": "#e8511e", "size":  8, "marker": "o", "z": 11},
    "delivery":      {"color": "#ff7700", "size":  9, "marker": "o", "z": 11},
    "auto":          {"color": "#1aa31a", "size": 11, "marker": "o", "z": 11},
    "car":           {"color": "#1f77b4", "size": 14, "marker": "o", "z": 12},
    "cab":           {"color": "#f0e020", "size": 14, "marker": "o", "z": 12},
    "tractor":       {"color": "#bf7320", "size": 22, "marker": "s", "z": 13},
    "truck":         {"color": "#5d4e3c", "size": 22, "marker": "s", "z": 13},
    "bus":           {"color": "#a83232", "size": 30, "marker": "s", "z": 13},
    "ambulance":     {"color": "#ff1f1f", "size": 280, "marker": "P", "z": 22},
    "police":        {"color": "#1818d8", "size": 280, "marker": "P", "z": 22},
    "fire":          {"color": "#cc0000", "size": 380, "marker": "P", "z": 22},
    "ped_jaywalker": {"color": "#e032d8", "size":  6, "marker": "^", "z": 14},
    "ped_cautious":  {"color": "#3050a8", "size":  6, "marker": "^", "z": 14},
    "wrecked_car":   {"color": "#a00000", "size": 60, "marker": "X", "z": 18},
    "broken_truck":  {"color": "#d06000", "size": 90, "marker": "X", "z": 18},
}

counts = {}
for v in agents:
    counts[v["type"]] = counts.get(v["type"], 0) + 1

xmin, ymin = net.getBBoxXY()[0]
xmax, ymax = net.getBBoxXY()[1]
w = xmax - xmin; h = ymax - ymin
fig_w = 22; fig_h = fig_w * (h / w)
fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=140)
ax.set_facecolor("#f2efe9")

if green_polys:
    ax.add_collection(PolyCollection(green_polys, facecolors="#cdebb0", edgecolors="none", zorder=1))
if water_polys:
    ax.add_collection(PolyCollection(water_polys, facecolors="#aad3df", edgecolors="#88b4c5", linewidths=0.3, zorder=2))
if buildings:
    ax.add_collection(PolyCollection(buildings, facecolors="#d9d0c9", edgecolors="#b8a99a", linewidths=0.15, zorder=3))

casing = []; casing_lws = []
for (color, lw), shapes in buckets.items():
    if lw >= 1.3: casing.extend(shapes); casing_lws.extend([lw + 0.7] * len(shapes))
if casing:
    ax.add_collection(LineCollection(casing, colors="#888888", linewidths=casing_lws, zorder=4, capstyle="round", joinstyle="round"))
for (color, lw), shapes in sorted(buckets.items(), key=lambda kv: kv[0][1]):
    ax.add_collection(LineCollection(shapes, colors=color, linewidths=lw, zorder=5, capstyle="round", joinstyle="round"))

ax.add_collection(LineCollection(incident_edge_shapes, colors="#cc0000", linewidths=4.5,
                                  zorder=7, capstyle="round", joinstyle="round", alpha=0.55))

# Plot non-emergency vehicles
non_emer = ["cycle", "moped", "motorcycle", "delivery", "auto", "car", "cab",
            "tractor", "truck", "bus", "ped_jaywalker", "ped_cautious",
            "wrecked_car", "broken_truck"]
for vtype in non_emer:
    if vtype not in TYPE_STYLE: continue
    style = TYPE_STYLE[vtype]
    pts = [(v["x"], v["y"]) for v in agents if v["type"] == vtype]
    if not pts: continue
    xs2, ys2 = zip(*pts)
    edge = "white" if vtype not in ("motorcycle", "delivery", "moped", "cycle",
                                     "ped_jaywalker", "ped_cautious") else "none"
    ax.scatter(xs2, ys2, s=style["size"], c=style["color"], marker=style["marker"],
               edgecolors=edge, linewidths=0.4 if edge != "none" else 0,
               zorder=style["z"], alpha=0.95)

# EMERGENCY VEHICLES with prominent halos + letter labels
def render_emergency(vtype, letter, halo_color, halo_radii):
    pts = [(v["x"], v["y"]) for v in agents if v["type"] == vtype]
    if not pts:
        return 0
    style = TYPE_STYLE[vtype]
    for x, y in pts:
        for r, a in halo_radii:
            ax.add_patch(plt.Circle((x, y), r, color=halo_color, alpha=a, zorder=20))
    xs2, ys2 = zip(*pts)
    ax.scatter(xs2, ys2, s=style["size"], c=style["color"], marker=style["marker"],
               edgecolors="white", linewidths=2.0, zorder=style["z"], alpha=1.0)
    for x, y in pts:
        ax.text(x, y, letter, ha="center", va="center", fontsize=10,
                fontweight="bold", color="white", zorder=style["z"] + 1)
    return len(pts)

n_amb = render_emergency("ambulance", "A", "#ff0000", [(110, 0.10), (70, 0.20), (35, 0.40)])
n_pol = render_emergency("police",    "P", "#1818d8", [(110, 0.10), (70, 0.20), (35, 0.40)])
n_fir = render_emergency("fire",      "F", "#cc0000", [(140, 0.10), (90, 0.20), (45, 0.45)])
print(f"  Rendered emergency: ambulance={n_amb}, police={n_pol}, fire={n_fir}")

# Incident markers with labels
for ipoi in incident_pois:
    rgba = [float(c) for c in ipoi["color"].split(",")]
    ax.add_patch(plt.Circle((ipoi["x"], ipoi["y"]), 35, color=rgba[:3], alpha=0.4, zorder=24))
    ax.add_patch(plt.Circle((ipoi["x"], ipoi["y"]), 18, color=rgba[:3], alpha=0.7, zorder=24))
    ax.scatter([ipoi["x"]], [ipoi["y"]], s=200, c=[rgba[:3]], marker="X",
               edgecolors="black", linewidths=1.2, zorder=25)
    txt = ax.text(ipoi["x"], ipoi["y"] + 50, ipoi["name"], ha="center", va="bottom",
                  fontsize=10, fontweight="bold", color="black", zorder=26)
    txt.set_path_effects([pe.withStroke(linewidth=3.5, foreground="white", alpha=0.9)])

# MALFUNCTIONING TRAFFIC LIGHTS
for mpoi in malfunction_pois:
    ax.add_patch(plt.Circle((mpoi["x"], mpoi["y"]), 50, color="#ffd700", alpha=0.20, zorder=23))
    ax.add_patch(plt.Circle((mpoi["x"], mpoi["y"]), 25, color="#ffd700", alpha=0.45, zorder=23))
    ax.scatter([mpoi["x"]], [mpoi["y"]], s=320, c="#ffd700", marker="D",
               edgecolors="black", linewidths=1.5, zorder=24)
    label = mpoi["name"].replace("\u26a0", "").strip()
    txt = ax.text(mpoi["x"], mpoi["y"] - 60, f"TLS: {label}",
                  ha="center", va="top",
                  fontsize=10, fontweight="bold", color="#000", zorder=26)
    txt.set_path_effects([pe.withStroke(linewidth=3, foreground="white", alpha=0.9)])

ax.set_xlim(xmin, xmax); ax.set_ylim(ymin, ymax)
ax.set_aspect("equal")
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_edgecolor("#333"); s.set_linewidth(1.2)

ax.set_title(f"Indian Heterogeneous Traffic SUMO — t={int(float(step.get('time')))}s "
             f"(emergencies + 5 incidents + {len(malfunction_pois)} TLS malfunctions)",
             fontsize=18, fontweight="bold", pad=12)

# Legend
handles = []
display_order = ["cycle", "moped", "motorcycle", "delivery", "auto", "car", "cab",
                 "tractor", "truck", "bus", "ambulance", "police", "fire",
                 "wrecked_car", "broken_truck", "ped_jaywalker", "ped_cautious"]
for vtype in display_order:
    n = counts.get(vtype, 0)
    if n == 0: continue
    style = TYPE_STYLE[vtype]
    label_size = max(7, min(style["size"] / 6, 14))
    handles.append(Line2D([0], [0], marker=style["marker"], color="w",
        markerfacecolor=style["color"], markeredgecolor="black",
        markersize=label_size,
        label=f"{vtype} ({n})"))
handles.append(Line2D([0], [0], marker="D", color="w",
    markerfacecolor="#ffd700", markeredgecolor="black", markersize=10,
    label=f"TLS malfunction ({len(malfunction_pois)})"))
ax.legend(handles=handles, loc="lower right", framealpha=0.95, fontsize=10,
          title=f"Active at t={int(float(step.get('time')))}s",
          title_fontsize=11, ncol=2)

total = sum(counts.values())
fig.text(0.5, 0.005,
         f"{total:,} agents · 13 vehicle classes + 2 pedestrian types · "
         f"5 incidents · {len(malfunction_pois)} malfunctioning traffic lights · "
         f"sublane 0.4m · wrong-side overtaking · signal jumping · bumper-to-bumper",
         ha="center", fontsize=11, color="#444", fontweight="bold")
plt.tight_layout()
plt.savefig(OUT, dpi=160, bbox_inches="tight", facecolor="#f2efe9")
print(f"Saved {OUT}")
print(f"Counts: {counts}")
