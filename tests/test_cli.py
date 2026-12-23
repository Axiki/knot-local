import os
from pathlib import Path
import subprocess
import sys
import tempfile
import json
import unittest

class CliTests(unittest.TestCase):
    def test_actual_cli_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"history.db"
            def command(*args,input=None):
                return subprocess.run([sys.executable,"-m","knot_local","--db",str(db),*args],input=input,text=True,capture_output=True,check=True)
            idx=command("add","--kind","clipboard",input="Bonjour مرحبا bro!").stdout.strip()
            command("edit",idx,input="Edited text")
            hit=json.loads(command("search","مرحبا").stdout)
            self.assertEqual(hit[0]["raw"],"Bonjour مرحبا bro!")
            self.assertEqual(hit[0]["edited"],"Edited text")
            self.assertEqual(json.loads(command("search","Edited").stdout)[0]["id"],int(idx))
            out=Path(tmp)/"history.json"
            command("export",str(out))
            self.assertTrue(out.exists())
            command("delete",idx)
            self.assertEqual(json.loads(command("search").stdout),[])
