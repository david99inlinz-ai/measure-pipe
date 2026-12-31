# Measure Pipe

Serialize a small, explicitly unit-tagged JSON fixture to Sculta-style Pipe text. Every primitive, operation and assembly declares its unit. A mismatch reports the operand path and stops before writing output. No lengths are inferred or converted.

## Use

Requires Python 3.9+ and its standard library.

```sh
python measure_pipe.py example.json
```

The included all-millimetre fixture produces:

```text
units("mm")
part = (box(100, 100, 10)) | cut(cyl(1, 50, segs=32, axis=z))
```

Change just the cylinder's unit to `in` and the CLI exits with status 2, naming `root.items[1]`. Use `-` for stdin. For a Python client, call `measure_pipe.serialize(node)`; invalid data raises `ValueError`.

| Node | Fields in addition to op and unit |
| --- | --- |
| box | Positive numeric width, depth, height |
| cylinder | Positive numeric radius and height |
| cut, add, intersect | Exactly two nodes in items |
| hull, merge | One or more nodes in items |
| assembly | Root only. One or more shapes in items, assigned item1, item2, etc. |

The supported unit tags are `mm`, `m`, and `in`. Cylinders have fixed textual settings of 32 segments and the z axis. The grammar rejects missing fields, raw expressions, unknown fields, duplicate JSON keys and nested assemblies. All operands of a composition must agree with its unit, including nested operations.

## Upstream comparison

[VitorCoelho's Sculta issue #956](https://github.com/wrong-nebula/sculta/issues/956) reports that the Python serializer emits just one unit header and drops the other operand's declaration. We tested the [pinned methods](https://github.com/wrong-nebula/sculta/blob/36d0cfe89252ebdfd3bd8918f3783af2e897d275/python/sculta_api/__init__.py) on synthetic data. The original accepted an mm box and an inch cylinder for cut, add, intersect, hull, merge and Assembly.add. With cut, it wrote an mm header and still printed the cylinder radius as 1. No geometry or volume was evaluated.

The optional upstream patch adds an opt-in `strict_units()` context. Within that context, the six original combination APIs reject operands with different effective unit tags; compose shapes **inside** the context. The original API defaults an omitted unit to metres and cannot distinguish that value from an explicit metre tag. Use the JSON tool when every node must carry a declaration. The community discussion in #956 also covers implicit-unit compatibility, including a proposed change by william-ricchiuti.

Apply `patches/sculta-strict-units.patch` from a checkout of the pinned Sculta revision with `git apply --check` and then `git apply`. Use `git apply -R --check` and `git apply -R` with the same patch to reverse it.

```python
from sculta_api import box, cylinder, strict_units

with strict_units():
    text, labels = box(100, 100, 10, unit="mm").cut(
        cylinder(1, 50, unit="mm")
    ).to_pipe()
```

Run `python -B -m unittest discover -v` to verify the standalone CLI and library. This project validates text serialization only. It does not run a CAD engine, measure geometry, or verify downstream interoperability. Its output is for software fixtures, never for manufacturing or engineering safety decisions.

[MIT license](LICENSE). Patch context is from [Sculta](https://github.com/wrong-nebula/sculta), copyright wrong-nebula and Sculta contributors, under the [upstream MIT license](LICENSE.upstream).
