# Aliganj (North Lucknow) — Realistic Traffic Simulation for Eclipse SUMO

Built from `map__6_.osm`, focused on the Aliganj / Mahanagar / Nirala Nagar
area of north Lucknow (~1.2 × 1.8 km, bbox 26.890–26.901°N, 80.928–80.946°E).

Includes everything from the previous Lucknow simulation, scaled down for
this focused area:
- 66 actuated traffic lights at major junctions
- Mixed Indian fleet: motorcycle, car, auto-rickshaw, bus, truck
- Ambulances with bluelight preemption
- Bumper-to-bumper following, lane jumping, signal jumping, varying speeds
- 47 named POIs visible as labels in sumo-gui

## Run it

```bash
sumo-gui -c aliganj.sumocfg     # graphical (labels appear automatically)
sumo     -c aliganj.sumocfg     # headless
```

## What's in this area

**Hospitals (10):** Saral Krishna Hospital, Jeevan Hospital And Trauma Centre,
Harsha Hospital, Aliganj Orthopadic and Orthoscopy Centre, Sushrut Hospital
Maternity and Trauma Centre, Arushi Medical Center, Kilkari Child and Mother
Care Centre, Indu Medical Center, Varshney Clinic and Hospital, The Doctors Corner

**Chowks (2):** Purania Chauraha, Belgarad Chauraha Marg

**Banks (3), Hotels (2), Worship sites (2), Stations (1), Shops (27)**

## Network stats

| Metric | Value |
|---|---|
| Edges | 1,601 |
| Junctions | 607 |
| Traffic lights | 66 |
| Projection | UTM zone 44N |
| Driving side | Left (Indian) |

## Vehicle demand (1 hour)

| Type | Count | Modal share |
|---|---|---|
| Motorcycle | 2,160 | ~50% |
| Car | 864 | ~20% |
| Auto-rickshaw | 778 | ~18% |
| Truck | 216 | ~5% |
| Bus | 173 | ~4% |
| Ambulance | 30 | (separate, emergency runs) |
| **Total** | **4,221** | |

## Verified

Headless run from t=0 → t=605:
- Loaded cleanly (6 seconds wall time)
- At t=600s: 181 vehicles active (94 motorcycles, 33 cars, 38 autos, 7 buses, 8 trucks, 1 ambulance)
- Avg speed ~38 km/h with rising waiting times — congestion building as designed

## Files

| File | Purpose |
|---|---|
| `aliganj.net.xml` | Road network with 66 traffic lights |
| `aliganj.poly.xml` | Buildings, water, parks for sumo-gui |
| `aliganj.pois.add.xml` | 47 named places (hospitals, chowks, etc.) |
| `lucknow.types.add.xml` | Vehicle type definitions (reused, network-agnostic) |
| `lucknow.gui.xml` | View settings — auto-shows POI/polygon labels |
| `routes_*.xml` | Per-class trip files |
| `aliganj.sumocfg` | SUMO config wiring it all together |
| `aliganj_labeled_preview.png` | Network with labels overlaid |
| `aliganj_traffic_snapshot.png` | Snapshot at t=600s with 181 vehicles |

All driving behavior parameters (minGap, lcAssertive, jmDriveAfterRedTime,
jmIgnoreFoeProb, ambulance bluelight) are identical to the previous Lucknow
simulation — see `lucknow.types.add.xml` for the per-class details.

## Toggle labels live in sumo-gui

Labels are on by default. To toggle:
- **POIs (chowks, hospitals, etc.):** View → Edit Visualisation Settings → POIs → "Show Name"
- **Polygons (buildings):** Same dialog → Polygons → "Show Name"
- **Streets:** Same dialog → Edges → "Show street name"
