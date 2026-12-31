import json
from pathlib import Path
import subprocess
import sys
import unittest

from measure_pipe import serialize

ROOT = Path(__file__).parent
BOX, CYL = json.loads((ROOT / "example.json").read_text())["items"]


class Tests(unittest.TestCase):
    def test_compositions(self):
        for op in ("cut","add","intersect","merge","hull","assembly"):
            valid = {"op":op, "unit":"mm", "items":[BOX,CYL]}
            text = serialize(valid)
            self.assertTrue(text.startswith('units("mm")\n'))
            self.assertIn("cyl(1, 50, segs=32, axis=z)", text)
            self.assertIn("item1 =" if op == "assembly" else op+"(",text)
            for change in (dict(CYL,unit="in"), {k:v for k,v in CYL.items() if k!="unit"}):
                with self.assertRaises(ValueError):
                    serialize(dict(valid,items=[BOX,change]))

    def test_nested(self):
        node = {"op":"merge","unit":"mm","items":[BOX,CYL]}
        self.assertIn("merge([",serialize({"op":"cut","unit":"mm","items":[BOX,node]}))
        with self.assertRaises(ValueError):
            serialize({"op":"cut","unit":"in","items":[dict(BOX,unit="in"),node]})

    def test_invalid(self):
        for bad in (dict(CYL,radius=True),dict(CYL,height=0),dict(CYL,radius="1"),
                    dict(CYL,extra="raw"), {"op":"expr","unit":"m","raw":"box()"},
                    {"op":"add","unit":"mm","items":[CYL]},dict(CYL,unit=None)):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                serialize(bad)

    def test_cli(self):
        command = [sys.executable,str(ROOT/"measure_pipe.py"),"-"]
        good=subprocess.run(command,input=json.dumps(CYL),text=True,capture_output=True,check=True)
        self.assertIn('units("mm")',good.stdout)
        inp={"op":"cut","unit":"mm","items":[BOX,dict(CYL,unit="in")]}
        bad=subprocess.run(command,input=json.dumps(inp),text=True,capture_output=True)
        self.assertEqual((bad.returncode,bad.stdout),(2,""))
        self.assertIn("root.items[1]",bad.stderr)
        dup=subprocess.run(command,input='{"op":"box","op":"cut"}',text=True,capture_output=True)
        self.assertEqual((dup.returncode,dup.stdout),(2,""))
