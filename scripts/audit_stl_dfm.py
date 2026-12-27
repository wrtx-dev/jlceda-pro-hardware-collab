#!/usr/bin/env python3
"""Preflight DFM audit for binary STL (stdlib only): mesh health + wall thickness.

Not a replacement for vendor DFM; it catches common 3D-print review failures:
open/non-manifold shells, degenerate triangles, multiple/loose components, and
surfaces whose inward-normal ray thickness is below the wall limit.

Usage:
  python3 audit_stl_dfm.py model.stl [--min-wall 1.0] [--samples 800]
                            [--expect-size 88,88,10.1] [--json]
"""
import argparse
import json
import math
import struct
import sys


def load_stl(path):
    data = open(path, "rb").read()
    if len(data) < 84:
        raise ValueError("file shorter than 84-byte binary STL header")
    n = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * n:
        raise ValueError("binary STL size mismatch (triangles=%d)" % n)
    tris = []
    mn = [float("inf")] * 3
    mx = [-float("inf")] * 3
    for i in range(n):
        off = 84 + i * 50
        vals = struct.unpack("<12fH", data[off:off + 50])
        a = vals[3:6]; b = vals[6:9]; c = vals[9:12]
        # geometric normal, area
        ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]
        vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
        nx = uy*vz - uz*vy; ny = uz*vx - ux*vz; nz = ux*vy - uy*vx
        ln = math.sqrt(nx*nx + ny*ny + nz*nz)
        area = 0.5 * ln
        normal = (nx/ln, ny/ln, nz/ln) if ln > 1e-12 else (0.0, 0.0, 0.0)
        tris.append({"a": a, "b": b, "c": c, "n": normal, "area": area})
        for p in (a, b, c):
            for k in range(3):
                if p[k] < mn[k]: mn[k] = p[k]
                if p[k] > mx[k]: mx[k] = p[k]
    volume = 0.0
    for t in tris:
        a, b, c = t["a"], t["b"], t["c"]
        volume += (a[0]*(b[1]*c[2]-b[2]*c[1])
                   - a[1]*(b[0]*c[2]-b[2]*c[0])
                   + a[2]*(b[0]*c[1]-b[1]*c[0])) / 6.0
    if volume < 0:
        volume = -volume
        for t in tris:
            t["n"] = (-t["n"][0], -t["n"][1], -t["n"][2])
    return tris, mn, mx, volume


def mesh_health(tris):
    # quantized vertex keys (0.001 mm) tolerate STL seam duplicates
    def q(p): return (round(p[0], 3), round(p[1], 3), round(p[2], 3))
    edges = {}
    degenerate = 0
    for t in tris:
        if t["area"] < 1e-8:
            degenerate += 1
            continue
        ks = [q(t["a"]), q(t["b"]), q(t["c"])]
        if len(set(ks)) < 3:
            degenerate += 1
            continue
        for i in range(3):
            a, b = ks[i], ks[(i+1) % 3]
            k = (a, b) if a <= b else (b, a)
            rec = edges.setdefault(k, [0, 0])
            rec[0] += 1
            rec[1] += 1 if a < b else -1
    boundary = sum(1 for v in edges.values() if v[0] == 1)
    nonmanifold = sum(1 for v in edges.values() if v[0] > 2)
    flipped = sum(1 for v in edges.values() if v[0] == 2 and v[1] != 0)
    return {
        "vertices_quantized_edges": len(edges),
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "inconsistent_edge_winding": flipped,
        "degenerate_triangles": degenerate,
        "watertight": boundary == 0 and nonmanifold == 0 and flipped == 0,
    }


def components(tris):
    # vertex union-find to count disconnected shells/islands
    parent = {}
    def q(p): return (round(p[0], 3), round(p[1], 3), round(p[2], 3))
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[rb] = ra
    for t in tris:
        ks = [q(t["a"]), q(t["b"]), q(t["c"])]
        union(ks[0], ks[1]); union(ks[0], ks[2])
    return len({find(k) for k in parent})


def ray_tri(o, d, t, eps=1e-6):
    # Moller-Trumbore; returns ray t > eps or None
    a, b, c = t["a"], t["b"], t["c"]
    e1x, e1y, e1z = b[0]-a[0], b[1]-a[1], b[2]-a[2]
    e2x, e2y, e2z = c[0]-a[0], c[1]-a[1], c[2]-a[2]
    px = d[1]*e2z - d[2]*e2y; py = d[2]*e2x - d[0]*e2z; pz = d[0]*e2y - d[1]*e2x
    det = e1x*px + e1y*py + e1z*pz
    if -1e-9 < det < 1e-9:
        return None
    inv = 1.0 / det
    tx, ty, tz = o[0]-a[0], o[1]-a[1], o[2]-a[2]
    u = (tx*px + ty*py + tz*pz) * inv
    if u < -1e-7 or u > 1.0 + 1e-7:
        return None
    qx, qy, qz = ty*e1z - tz*e1y, tz*e1x - tx*e1z, tx*e1y - ty*e1x
    v = (d[0]*qx + d[1]*qy + d[2]*qz) * inv
    if v < -1e-7 or u + v > 1.0 + 1e-7:
        return None
    dist = (e2x*qx + e2y*qy + e2z*qz) * inv
    return dist if dist > eps else None


def thickness_audit(tris, samples, min_wall):
    # deterministic sample: largest triangles + evenly spread across mesh
    idxs = list(range(len(tris)))
    idxs.sort(key=lambda i: tris[i]["area"], reverse=True)
    half = max(1, samples // 2)
    chosen = idxs[:half]
    step = max(1, len(tris) // max(1, samples - half))
    chosen += list(range(0, len(tris), step))
    chosen = sorted(set(chosen))[:samples]
    records = []
    for i in chosen:
        t = tris[i]
        if t["area"] <= 0:
            continue
        c = ((t["a"][0]+t["b"][0]+t["c"][0])/3.0,
             (t["a"][1]+t["b"][1]+t["c"][1])/3.0,
             (t["a"][2]+t["b"][2]+t["c"][2])/3.0)
        n = t["n"]
        d = (-n[0], -n[1], -n[2])
        eps = 0.02
        o = (c[0] + d[0]*eps, c[1] + d[1]*eps, c[2] + d[2]*eps)
        best = None
        for j, tt in enumerate(tris):
            if j == i:
                continue
            dist = ray_tri(o, d, tt, 1e-5)
            if dist is not None and (best is None or dist < best):
                best = dist
        if best is None:
            records.append({"triangle": i, "center": [round(x, 3) for x in c],
                            "thickness": None})
        else:
            thick = best + eps
            if thick < min_wall * 3.0:
                records.append({"triangle": i, "center": [round(x, 3) for x in c],
                                "thickness": round(thick, 4)})
    thin = [r for r in records if r["thickness"] is not None and r["thickness"] < min_wall]
    missed = [r for r in records if r["thickness"] is None]
    vals = [r["thickness"] for r in records if r["thickness"] is not None]
    return {
        "samples": len(chosen),
        "min_wall_mm": min_wall,
        "min_measured_thickness_mm": round(min(vals), 4) if vals else None,
        "thin_face_samples": len(thin),
        "thin_details": sorted(thin, key=lambda r: r["thickness"])[:20],
        "ray_missed_samples": len(missed),
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Stdlib STL preflight: mesh health + ray wall thickness")
    p.add_argument("stl")
    p.add_argument("--min-wall", type=float, default=1.0, help="minimum allowed wall thickness in mm")
    p.add_argument("--samples", type=int, default=800, help="surface sample count (largest + spread)")
    p.add_argument("--expect-size", help="X,Y,Z mm expected bbox size")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        tris, mn, mx, vol = load_stl(a.stl)
        health = mesh_health(tris)
        comp = components(tris)
        size = [mx[k] - mn[k] for k in range(3)]
        if a.expect_size:
            want = [float(x) for x in a.expect_size.split(",")]
            if len(want) != 3:
                raise ValueError("--expect-size needs X,Y,Z")
            if any(abs(size[k] - want[k]) > 0.01 for k in range(3)):
                raise ValueError("bbox size %s != expected %s" % ([round(x, 3) for x in size], want))
        wall = thickness_audit(tris, max(1, a.samples), a.min_wall)
        fail = []
        if not health["watertight"]:
            fail.append("mesh not watertight/manifold")
        if health["degenerate_triangles"]:
            fail.append("degenerate triangles")
        if comp != 1:
            fail.append("disconnected components: %d" % comp)
        if wall["thin_face_samples"]:
            fail.append("wall thinner than %.2fmm at %d samples" % (a.min_wall, wall["thin_face_samples"]))
        if wall["ray_missed_samples"]:
            fail.append("ray missed %d samples (open surface?)" % wall["ray_missed_samples"])
        res = {
            "file": a.stl, "triangles": len(tris),
            "bbox_min": [round(v, 4) for v in mn], "bbox_max": [round(v, 4) for v in mx],
            "bbox_size": [round(v, 4) for v in size], "volume_mm3": round(vol, 2),
            "mesh_health": health, "components": comp, "wall_thickness": wall,
            "pass": len(fail) == 0, "fail_reasons": fail,
        }
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(("PASS" if res["pass"] else "FAIL"), a.stl)
            print(" triangles=%d bbox=%s volume=%.2f components=%d" %
                  (len(tris), [round(x, 3) for x in size], vol, comp))
            print(" mesh:", health)
            print(" wall:", wall)
            for reason in fail:
                print("  FAIL:", reason)
        return 0 if res["pass"] else 1
    except Exception as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
