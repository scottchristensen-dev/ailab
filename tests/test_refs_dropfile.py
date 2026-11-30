"""📂 MASTER P7 M5 (lab folder access A5): a dropped file → <project>/sources/files/, inside the project only."""
import base64
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ailab import refs


def durl(b: bytes, mime="application/pdf") -> str:
    return f"data:{mime};base64," + base64.b64encode(b).decode()


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "proj"
        self.root.mkdir()
        self.log = mock.patch("ailab.access.log").start()

    def tearDown(self):
        mock.patch.stopall()
        self.tmp.cleanup()

    def test_saved_inside_project_never_overwrites(self):
        a = refs.add_file(self.root, "Notes.pdf", durl(b"%PDF-1"))
        b = refs.add_file(self.root, "Notes.pdf", durl(b"%PDF-2"))
        self.assertEqual((a["path"], b["path"]), ("sources/files/Notes.pdf", "sources/files/Notes-2.pdf"))
        self.assertEqual((self.root / a["path"]).read_bytes(), b"%PDF-1")
        self.log.assert_called()

    def test_path_tricks_stay_inside(self):
        r = refs.add_file(self.root, "../../.ssh/id_rsa.txt", durl(b"x", "text/plain"))
        self.assertTrue(r["ok"] and r["path"] == "sources/files/id_rsa.txt")
        self.assertTrue((self.root / "sources/files/id_rsa.txt").exists())

    def test_refuses_odd_kinds_and_empty(self):
        self.assertFalse(refs.add_file(self.root, "run.sh", durl(b"echo", "text/x-sh"))["ok"])
        self.assertFalse(refs.add_file(self.root, "a.txt", "data:text/plain;base64,")["ok"])
        self.assertFalse(refs.add_file(self.root, "a.txt", "not a data url")["ok"])


if __name__ == "__main__":
    unittest.main()
