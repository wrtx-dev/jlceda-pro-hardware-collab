#!/usr/bin/env python3
"""Check binary STL integrity, triangle count and bounding box (mm).

Usage:
  python3 check_stl.py file.stl [--expect-size 88,88,12] [--json]
"""
import argparse
import json
import os
import struct
import sys


def check(path):
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 84:
        raise ValueError("file shorter than 84-byte STL header")
    tris = struct.unpack("<I", data[80:84])[0]
    expected = 84 + 50 * tris
    size_ok = len(data) == expected
    if not size_ok:
        raise ValueError("size mismatch: %d != 84 + 50*%d (=%d)" % (len(data), tris, expected))
    mn = [float("inf")] * 3
    mx = [-float("inf")] * 3
    for i in range(tris):
        off = 84 + i * 50 + 12
        vals = struct.unpack("<9f", data[off:off + 36])
        for j in range(3):
            for k, v in enumerate(vals[j * 3:j * 3 + 3]):
                if v < mn[k]:
                    mn[k] = v
                if v > mx[k]:
                    mx[k] = v
    return {
        "path": path,
        "bytes": len(data),
        "triangles": tris,
        "bbox_min": [round(v, 4) for v in mn],
        "bbox_max": [round(v, 4) for v in mx],
        "size": [round(mx[i] - mn[i], 4) for i in range(3)],
        "single_mesh_binary": True,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Check binary STL bbox/triangles/size")
    p.add_argument("stl", help="binary STL path")
    p.add_argument("--expect-size", help="comma separated X,Y,Z mm expected bbox size")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    try:
        res = check(args.stl)
        if args.expect_size:
            want = [float(x) for x in args.expect_size.split(",")]
            if len(want) != 3:
                raise ValueError("--expect-size needs X,Y,Z")
            if any(abs(res["size"][i] - want[i]) > 0.01 for i in range(3)):
                raise ValueError("size %s != expected %s" % (res["size"], want))
            res["expected_size"] = want
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else
              "OK %s triangles=%d size=%s bbox=%s..%s" %
              (os.path.basename(args.stl), res["triangles"], res["size"], res["bbox_min"], res["bbox_max"]))
        return 0
    except Exception as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
