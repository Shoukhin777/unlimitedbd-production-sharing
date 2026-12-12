# Created and owned by Shoukhin.
import unittest,tempfile,json,copy
from pathlib import Path
from unittest.mock import patch
from core import run,publish,verify,MARKER,READY
E=json.loads(Path(__file__).with_name("example.json").read_text())
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        r=Path(self.t.name);self.src=r/"source";self.src.mkdir();self.primary=r/"primary";self.primary.mkdir();self.backup=r/"backup";self.backup.mkdir()
        for p in (self.primary,self.backup):(p/MARKER).write_text(E["dataset_id"])
        for n in E["files"]:(self.src/n).write_bytes(("synthetic "+n).encode())
    def test_plan(self):self.assertEqual(run(E)["files"],sorted(E["files"]))
    def test_primary(self):
        r=publish(E,self.src,self.primary,self.backup);self.assertEqual(r["path_role"],"primary");self.assertTrue(verify(E,self.primary,self.backup)["complete"])
    def test_fallback(self):
        self.primary.rename(self.primary.with_name("offline"));r=publish(E,self.src,self.primary,self.backup);self.assertEqual(r["path_role"],"secondary");self.assertTrue(verify(E,self.primary,self.backup)["complete"])
    def test_wrong_marker(self):
        (self.primary/MARKER).write_text("wrong");self.assertRaises(ValueError,publish,E,self.src,self.primary,self.backup);self.assertFalse((self.backup/E["job_id"]).exists())
    def test_no_overwrite(self):
        publish(E,self.src,self.primary,self.backup);self.assertRaises(FileExistsError,publish,E,self.src,self.primary,self.backup);self.assertFalse((self.backup/E["job_id"]).exists())
    def test_corruption(self):
        publish(E,self.src,self.primary);p=self.primary/E["job_id"]/E["files"][0];b=p.read_bytes();p.write_bytes(b"x"*len(b));self.assertRaises(ValueError,verify,E,self.primary)
    def test_incomplete(self):
        with patch("core.copy_verified",side_effect=OSError("synthetic failure")):
            self.assertRaises(OSError,publish,E,self.src,self.primary,self.backup)
        self.assertFalse((self.primary/E["job_id"]/READY).exists());self.assertFalse((self.backup/E["job_id"]).exists());self.assertRaises(OSError,verify,E,self.primary,self.backup)
    def test_traversal(self):
        for n in ("../bad","AUX.txt","ready.json","x.","a/b"):
            self.assertRaises(ValueError,run,dict(E,files=[n]))
    def test_case_collision(self):self.assertRaises(ValueError,run,dict(E,files=["a.PNG","A.png"]))
    def test_missing_source(self):
        (self.src/E["files"][0]).unlink();self.assertRaises(OSError,publish,E,self.src,self.primary);self.assertFalse((self.primary/E["job_id"]).exists())
    def test_extra_file(self):
        publish(E,self.src,self.primary);(self.primary/E["job_id"]/"unexpected").touch();self.assertRaises(ValueError,verify,E,self.primary)
    def test_empty_asset(self):
        (self.src/E["files"][0]).write_bytes(b"");publish(E,self.src,self.primary);self.assertTrue(verify(E,self.primary)["complete"])
