#!/usr/bin/env python3
import argparse
import csv
import json
import sys

MAX_LEVEL = 30  # S2 max level (standard across implementations)

def parse_args():
    ap = argparse.ArgumentParser(
        description="Read a JSON array of S2 Cell IDs and output their S2 levels."
    )
    ap.add_argument("filename", help="Path to JSON file (array or {cells|ids|data: [...]})")
    ap.add_argument(
        "-f", "--format",
        choices=["json", "csv"],
        default="json",
        help="Output format (default: json)",
    )
    return ap.parse_args()

def load_input(filename):
    with open(filename, "r", encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError as e:
            sys.exit(f"Invalid JSON in {filename}: {e}")

def extract_array(raw):
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for k in ("cells", "ids", "data"):
            if k in raw and isinstance(raw[k], list):
                return raw[k]
    sys.exit("Input must be a JSON array, or an object containing an array under keys: cells / ids / data")

def to_uint64(item):
    """
    Convert JSON value to (original_str, uint64) or raise ValueError.
    Accepts numbers or strings (decimal or 0x... hex).
    """
    if isinstance(item, int):
        if item < 0:
            raise ValueError("negative ID not allowed")
        if item > (1 << 64) - 1:
            raise ValueError("ID exceeds uint64")
        return str(item), item
    if isinstance(item, float):
        # Must be an integer-safe float to represent a 64-bit ID
        if item.is_integer():
            i = int(item)
            if i < 0:
                raise ValueError("negative ID not allowed")
            if i > (1 << 64) - 1:
                raise ValueError("ID exceeds uint64")
            return f"{i}", i
        raise ValueError("ID is not an integer-safe number")
    if isinstance(item, str):
        s = item.strip()
        try:
            # Auto-detect base; supports "0x..." for hex
            i = int(s, 0)
        except ValueError:
            raise ValueError("cannot parse ID string")
        if i < 0:
            raise ValueError("negative ID not allowed")
        if i > (1 << 64) - 1:
            raise ValueError("ID exceeds uint64")
        return s, i
    # Last resort: try to stringify then parse as int
    s = json.dumps(item, separators=(",", ":"))
    try:
        i = int(s, 0)
    except Exception:
        raise ValueError("unsupported ID type")
    if i < 0:
        raise ValueError("negative ID not allowed")
    if i > (1 << 64) - 1:
        raise ValueError("ID exceeds uint64")
    return s, i

def s2_level_from_cellid(u: int):
    """
    Compute S2 level from a 64-bit CellID.

    Key references (explain the encoding and formula):
      - S2 Developer Guide — cell hierarchy & trailing-1 bit:
        https://s2geometry.io/devguide/s2cell_hierarchy
      - Go s2 package docs (same rule; 2*(MaxLevel - k) relation):
        https://pkg.go.dev/github.com/golang/geo/s2
      - s2js & s2sphere mirrors noting identical formula/details:
        https://s2js.org/types/s2js.s2.cellid.CellID.html
        https://s2sphere.readthedocs.io/en/latest/api.html

    ───────────────────────────────────────────────────────────────────────────
    ASCII diagram of the 64-bit S2 CellID layout

      [63………61][60……………………………………2*(MAX_LEVEL-k)+1][2*(MAX_LEVEL-k)] [2*(MAX_LEVEL-k)-1……0]
      +---------+------------------------------------------+---------------+--------------------+
      |  face   |   (i,j) bit pairs for each subdivision   |   sentinel 1  |     trailing 0s    |
      +---------+------------------------------------------+---------------+--------------------+

      • Top 3 bits [63:61] encode face ∈ {0..5}.
      • For a level k cell, the least significant 1-bit (LSB) — the “trailing 1”
        — sits at bit index 2*(MAX_LEVEL - k).  (Bit index is 0-based from the LSB.)
      • All lower bits are 0; bits above encode the path via (i,j) pairs.
      • Therefore:
            shift = index_of_trailing_1(u)
            k     = MAX_LEVEL - (shift // 2)
        with the constraint that shift must be EVEN.
    ───────────────────────────────────────────────────────────────────────────
    """
    if u == 0:
        return None  # invalid by construction

    # The top 3 bits encode the face ∈ [0..5].
    face = u >> 61
    if face > 5:
        return None  # invalid face

    # lsb = lowest-numbered 1 bit (“trailing 1”).
    # From docs: level is determined by the position of this bit.
    lsb = u & -u
    shift = lsb.bit_length() - 1  # 0-based index of that single set bit

    # Valid CellIDs have the trailing 1 on an EVEN bit index.
    if (shift % 2) != 0:
        return None

    # For a level k cell, trailing 1 is at bit 2*(MAX_LEVEL - k) → k = MAX_LEVEL - shift//2
    level = MAX_LEVEL - (shift // 2)
    if level < 0 or level > MAX_LEVEL:
        return None
    return level

def as_results(arr):
    results = []
    for item in arr:
        try:
            id_str, u = to_uint64(item)
        except ValueError as e:
            results.append({"id": str(item), "level": None, "error": str(e)})
            continue

        level = s2_level_from_cellid(u)
        if level is None:
            results.append({"id": id_str, "level": None, "error": "invalid S2 CellID"})
        else:
            results.append({"id": id_str, "level": level})
    return results

def write_json(results):
    print(json.dumps(results, indent=2))

def write_csv(results):
    w = csv.writer(sys.stdout)
    w.writerow(["id", "level", "error"])
    for r in results:
        level_str = "" if r.get("level") is None else str(r["level"])
        w.writerow([r.get("id", ""), level_str, r.get("error", "")])

def main():
    args = parse_args()
    raw = load_input(args.filename)
    arr = extract_array(raw)
    results = as_results(arr)
    if args.format == "json":
        write_json(results)
    else:
        write_csv(results)

if __name__ == "__main__":
    main()
