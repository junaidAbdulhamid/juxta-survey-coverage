"""Offline coverage of fictional static exhibit survey metadata."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import sys


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def bad_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=pairs, parse_constant=bad_constant)


def token(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def require_list(obj, key):
    if not isinstance(obj, dict) or not isinstance(obj.get(key), list):
        raise ValueError(f"{key} must be an array")
    return obj[key]


def assess(plan, manifest):
    target = {}
    floors = defaultdict(set)
    for zone in require_list(plan, "areas"):
        if not isinstance(zone, dict):
            raise ValueError("each area must be an object")
        floor, name, quota = (zone.get(k) for k in ("floor", "zone", "minimum"))
        mods = require_list(zone, "required")
        if (not token(floor) or not token(name) or type(quota) is not int or quota < 1
                or not mods or not all(map(token, mods)) or len(set(mods)) != len(mods)):
            raise ValueError("invalid area: require floor, zone, positive minimum, unique modalities")
        if (floor, name) in target:
            raise ValueError(f"duplicate area: {floor}/{name}")
        target[floor, name] = (quota, set(mods))
        floors[name].add(floor)
    if not target:
        raise ValueError("plan must include at least one area")
    rows = require_list(manifest, "surveys")
    ids = Counter(r["id"] for r in rows if isinstance(r, dict) and token(r.get("id")))
    eligible = Counter()
    rejected = []
    for index, row in enumerate(rows, 1):
        row = row if isinstance(row, dict) else {}
        id_, floor, name, mods = (row.get(key) for key in ("id", "floor", "zone", "modalities"))
        reasons = []
        if not token(id_):
            reasons.append("INVALID_ID")
        elif ids[id_] > 1:
            reasons.append("DUPLICATE_ID")
        area = (floor, name) if token(floor) and token(name) else None
        if area is None:
            reasons.append("INVALID_AREA_LABEL")
        elif area not in target:
            reasons.append("WRONG_FLOOR" if name in floors else "UNKNOWN_ZONE")
        well_typed = (isinstance(mods, list) and all(map(token, mods))
                      and len(set(mods)) == len(mods))
        missing = []
        if not well_typed:
            reasons.append("INVALID_MODALITIES")
        elif area in target:
            missing = sorted(target[area][1] - set(mods))
            if missing:
                reasons.append("MISSING_MODALITIES")
        if reasons:
            rejected.append({"row": index, "id": id_ if token(id_) else None,
                             "reasons": reasons, "missing": missing})
        else:
            eligible[area] += 1
    coverage = []
    for (floor, name), (quota, _) in sorted(target.items()):
        count = eligible[floor, name]
        coverage.append({"floor": floor, "zone": name, "valid": count,
                         "minimum": quota, "shortfall": max(0, quota - count)})
    gaps = sum(row["shortfall"] > 0 for row in coverage)
    return {"status": "REVIEW" if rejected or gaps else "READY",
            "total": len(rows), "eligible": sum(eligible.values()), "area_gaps": gaps,
            "coverage": coverage, "rejected": rejected}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="JSON area quotas")
    parser.add_argument("manifest", help="JSON survey manifest")
    args = parser.parse_args(argv)
    try:
        result = assess(load(args.plan), load(args.manifest))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["status"] == "READY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
