#!/usr/bin/env python3
"""Verify East Whittier Sawmill + BMR Yard Fix against installed base + BMR 0.2.16 + Chilly 1.1.5."""
import copy
import json
import math
import os
import sys

sys.path.insert(0, "/home/jamesp/railroadermods/sylvatie/tools")
from track import bez, fwd, length

HERE = os.path.dirname(os.path.abspath(__file__))
PATCH_PATH = os.path.join(HERE, "..", "Data", "Map.json")
MODS = os.path.expanduser(
    "~/.local/share/Steam/steamapps/compatdata/1683150/pfx/drive_c/users/steamuser/Documents/Railroader/Mods/"
)
BASE = os.path.expanduser(
    "~/.local/share/Steam/steamapps/common/Railroader/Railroader_Data/StreamingAssets/AssetPacksCore/nc-bryson-terrain/Data/Map.json"
)


def merge(t, p):
    for k, v in p.items():
        if v is None:
            t.pop(k, None)
        elif isinstance(v, dict) and isinstance(t.get(k), dict):
            merge(t[k], v)
        else:
            t[k] = copy.deepcopy(v)


def radius(pts):
    r = 1e9
    for i in range(1, len(pts) - 1):
        a, b, c = [(p[0], p[2]) for p in pts[i - 1 : i + 2]]
        A = math.dist(a, b)
        B = math.dist(b, c)
        C = math.dist(a, c)
        area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2
        if area > 1e-9:
            r = min(r, A * B * C / (4 * area))
    return r


G = 1.435 / 2


def rails(P):
    L, R = [], []
    for i in range(len(P)):
        j = min(i + 1, len(P) - 1)
        k = max(j - 1, 0)
        dx, dz = P[j][0] - P[k][0], P[j][2] - P[k][2]
        l = math.hypot(dx, dz)
        rx, rz = dz / l, -dx / l
        L.append((P[i][0] - rx * G, P[i][1], P[i][2] - rz * G))
        R.append((P[i][0] + rx * G, P[i][1], P[i][2] + rz * G))
    return L, R


def cross(P, Q):
    for i in range(1, len(P)):
        for j in range(1, len(Q)):
            p0, p1, q0, q1 = P[i - 1], P[i], Q[j - 1], Q[j]
            d = (p1[0] - p0[0]) * (q1[2] - q0[2]) - (p1[2] - p0[2]) * (q1[0] - q0[0])
            if abs(d) < 1e-12:
                continue
            t = ((q0[0] - p0[0]) * (q1[2] - q0[2]) - (q0[2] - p0[2]) * (q1[0] - q0[0])) / d
            u = ((q0[0] - p0[0]) * (p1[2] - p0[2]) - (q0[2] - p0[2]) * (p1[0] - p0[0])) / d
            if 0 < t <= 1 and 0 < u <= 1 and i > 2:
                return i, p0[1] + t * (p1[1] - p0[1]), q0[1] + u * (q1[1] - q0[1])
    return None


def main():
    m = json.load(open(BASE))
    for mod_dir in ("bmr-east-whittier-yard", "chilly-east-whitter-sawmill"):
        merge(m, json.load(open(os.path.join(MODS, mod_dir, "Data", "Map.json"))))
    merge(m, json.load(open(PATCH_PATH)))

    N = m["graph"]["nodes"]
    S = m["graph"]["segments"]

    adj = {k: [] for k in N}
    pairs = {}
    errors = []
    for sid, sd in S.items():
        a, b = sd.get("a"), sd.get("b")
        if a not in N or b not in N:
            errors.append(f"Missing node in segment {sid}: {a} -> {b}")
            continue
        adj[a].append((sid, b))
        adj[b].append((sid, a))
        key = tuple(sorted((a, b)))
        pairs.setdefault(key, []).append(sid)

    for key, sids in pairs.items():
        if len(sids) > 1:
            p = N[key[0]]["position"]
            if 12200 <= p[0] <= 13650 and 4200 <= p[2] <= 5250:
                errors.append(f"Duplicate segment between {key}: {sids}")

    # Check all switches in Whittier area
    print("=== Whittier Switch Audit ===")
    for nid, nb in sorted(adj.items()):
        p = N[nid]["position"]
        if not (12200 <= p[0] <= 13650 and 4200 <= p[2] <= 5250):
            continue
        if len(nb) == 0:
            errors.append(f"Orphan node {nid} at {p}")
            continue
        if len(nb) < 3:
            continue
        if len(nb) > 3:
            errors.append(f"Node {nid} has degree {len(nb)}: {nb}")
            continue
        f = fwd(N[nid]["rotation"])
        fwd_legs, rev_legs = [], []
        for sid, other in nb:
            p1 = N[other]["position"]
            v = [p1[i] - p[i] for i in range(3)]
            if sum(v[i] * f[i] for i in range(3)) > 0:
                fwd_legs.append((sid, other))
            else:
                rev_legs.append((sid, other))
        pair = fwd_legs if len(fwd_legs) == 2 else (rev_legs if len(rev_legs) == 2 else None)
        if pair is None:
            errors.append(f"Bad switch split at {nid}")
            continue
        A = bez(N[nid], N[pair[0][1]], 300)
        B = bez(N[nid], N[pair[1][1]], 300)
        AL, AR = rails(A)
        BL, BR = rails(B)
        c = cross(AL, BR) or cross(AR, BL)
        if not c:
            errors.append(f"No frog at switch {nid} legs={pair}")
        else:
            dy_cm = abs(100 * (c[2] - c[1]))
            dist = length(A[: c[0] + 1])
            if dy_cm > 2.0:
                errors.append(f"Frog vertical mismatch at {nid}: {dy_cm:.2f} cm")
            if nid in ("Nsc50mlco", "Nsc506r0l", "N3dmxn2t0", "yb3rgn"):
                print(f"  [OK] {nid:10s} legs={[x[1] for x in pair]} frog@{dist:5.1f}m dy={dy_cm:.2f}cm")

    # Check curves and monotonicity of modified segments
    print("\n=== Modified Segment Geometry ===")
    for sid in ("S3dmxv9zk", "S3dmx434x", "Ssc50v8a0", "Ssc504673", "S3dmxoqvm"):
        sd = S[sid]
        pts = bez(N[sd["a"]], N[sd["b"]], 200)
        crs = [
            (pts[i][0] - pts[i - 1][0]) * (pts[i + 1][2] - pts[i][2])
            - (pts[i][2] - pts[i - 1][2]) * (pts[i + 1][0] - pts[i][0])
            for i in range(1, len(pts) - 1)
        ]
        mono = (max(crs) <= 1e-6) or (min(crs) >= -1e-6)
        print(
            f"  {sid:10s} {sd['a']:10s} -> {sd['b']:10s}  len={length(pts):6.1f}m  minR={radius(pts):6.1f}m  monotonic={mono}"
        )

    # Clearances along S3dmx434x
    b2 = bez(N["N3dmxkn5p"], N["N3dmxtc65"], 200)
    nearest = []
    for sid, sd in S.items():
        if sid in ("S3dmx434x", "S3dmxv9zk", "S3dmxhqac"):
            continue
        pa, pb = N[sd["a"]]["position"], N[sd["b"]]["position"]
        if math.hypot(pa[0] - 12980, pa[2] - 4480) > 250 and math.hypot(pb[0] - 12980, pb[2] - 4480) > 250:
            continue
        pts = bez(N[sd["a"]], N[sd["b"]], 80)
        d = min(math.hypot(q[0] - r[0], q[2] - r[2]) for q in b2[::4] for r in pts[::2])
        nearest.append((d, sid, sd["a"], sd["b"]))
    print("\n=== Nearest Tracks to Realigned Bypass (S3dmx434x) ===")
    for d, sid, a, b in sorted(nearest)[:5]:
        print(f"  {d:5.2f} m -> {sid} ({a} -> {b})")

    if errors:
        print("\nERRORS FOUND:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("\nALL CHECKS PASSED (0 errors).")


if __name__ == "__main__":
    main()
