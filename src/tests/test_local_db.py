import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from local_db import checked_database


class LocalDatabaseTests(unittest.TestCase):
    def test_unverified_paths_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            cases = ["relative.sqlite3", Path(folder) / ".." / "outside.db"]
            if os.name == "nt":
                cases.extend([r"\\localhost\C$\state.sqlite3", r"C:\state.sqlite3:stream"])
            for path in cases:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    checked_database(path)

    def test_sidecar_hardlink_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "state.sqlite3"
            other = Path(folder) / "existing"
            other.write_bytes(b"preserve")
            os.link(other, str(db) + "-wal")
            with self.assertRaises(ValueError):
                checked_database(db)
            self.assertEqual(other.read_bytes(), b"preserve")
            self.assertFalse(db.exists())

    def test_backup_verified_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            db = checked_database(Path(folder) / "state.sqlite3")
            copy = Path(folder) / "copy.sqlite3"
            subprocess.run([sys.executable, "-S", SCRIPTS/"store.py", db, "control"],
                           input="{}", capture_output=True, text=True, check=True)
            args = [sys.executable, "-S", SCRIPTS/"backup.py", db, copy]
            result = subprocess.run(args, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(result.stdout)["integrity"], "ok")
            before = copy.read_bytes()
            self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
            self.assertEqual(copy.read_bytes(), before)
