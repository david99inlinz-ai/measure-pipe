import argparse
from decimal import Decimal
import json
from pathlib import Path
import sys


UNITS = ("mm", "m", "in")
DIMENSIONS = {"box": ("width", "depth", "height"), "cylinder": ("radius", "height")}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError("dimensions must be JSON numbers")
    value = Decimal(str(value))
    if not value.is_finite() or value <= 0:
        raise ValueError("dimensions must be positive and finite")
    return str(value)


def render(node, expected, path):
    if not isinstance(node, dict):
        raise ValueError(f"{path}: expected a shape object")
    op = node.get("op")
    unit = node.get("unit")
    if not isinstance(op, str) or unit not in UNITS:
        raise ValueError(f"{path}: supply an operation and an explicit unit (mm, m, in)")
    if expected is not None and unit != expected:
        raise ValueError(f"{path}: expected {expected!r}, got {unit!r}")
    if op in DIMENSIONS:
        dims = DIMENSIONS[op]
        if set(node) != {"op", "unit", *dims}:
            raise ValueError(f"{path}: {op} requires exactly {', '.join(dims)}")
        values = ", ".join(number(node[key]) for key in dims)
        return f"box({values})" if op == "box" else f"cyl({values}, segs=32, axis=z)"
    if op not in ("add", "cut", "intersect", "merge", "hull", "assembly"):
        raise ValueError(f"{path}: unsupported operation {op!r}")
    if set(node) != {"op", "unit", "items"} or not isinstance(node["items"], list):
        raise ValueError(f"{path}: expected an items array")
    items = node["items"]
    if not items or (op in ("cut", "add", "intersect") and len(items) != 2):
        raise ValueError(f"{path}: invalid operand count for {op}")
    if op == "assembly" and expected is not None:
        raise ValueError(f"{path}: assembly must be the root")
    children = [render(item, unit, f"{path}.items[{i}]") for i, item in enumerate(items)]
    if op == "assembly":
        return "\n".join(f"item{i} = {expr}" for i, expr in enumerate(children, 1))
    if op in ("hull", "merge"):
        return f"{op}([{', '.join(children)}])"
    return f"({children[0]}) | {op}({children[1]})"


def serialize(node):
    expression = render(node, None, "root")
    body = expression if node["op"] == "assembly" else f"part = {expression}"
    return f'units("{node["unit"]}")\n{body}\n'


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field {key!r}")
        result[key] = value
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description="Serialize explicitly unit-tagged fixture data to Pipe text.")
    p.add_argument("input", help="local JSON fixture or - for stdin")
    args = p.parse_args(argv)
    try:
        data = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        result = serialize(json.loads(data, parse_float=Decimal, object_pairs_hook=unique_fields))
    except (ValueError, OSError, RecursionError) as error:
        p.exit(2, f"measure-pipe: {error}\n")
    sys.stdout.write(result)


if __name__ == "__main__":
    main()
