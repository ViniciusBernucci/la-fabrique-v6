import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import store
from local_db import checked_database


class ContractGate(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = checked_database(Path(temp.name) / "state.sqlite3")
        self.call("control", {})
        with closing(sqlite3.connect(self.db)) as con, con:
            for key in ("a", "b"):
                con.execute("INSERT INTO issues(id,source_hash,metadata_hash,revision,state,eligible,priority,created,source,plan) VALUES(?,?,?,1,'READY',1,1,'today','{}','{}')", (key, key, key))

    def call(self, op, data):
        output = io.StringIO()
        with patch.object(sys, "argv", ["store", str(self.db), op]), patch.object(sys, "stdin", io.StringIO(json.dumps(data))), redirect_stdout(output):
            store.main()
        return json.loads(output.getvalue())

    def test_gate_expires_on_contract_change(self):
        with self.assertRaises(ValueError):
            self.call("verify-approval", {"id":"a"})
        self.call("approve-batch", self.call("approval-preview", {}))
        self.call("verify-approval", {"id":"a"})
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute("UPDATE issues SET plan=? WHERE id='a'", ('{"risk":"R4"}',))
        with self.assertRaises(ValueError):
            self.call("verify-approval", {"id":"a"})

    def test_stale_second_issue_rolls_back_batch(self):
        batch = self.call("approval-preview", {})
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute("UPDATE issues SET revision=2 WHERE id='b'")
        with self.assertRaises(ValueError):
            self.call("approve-batch", batch)
        with self.assertRaises(ValueError):
            self.call("verify-approval", {"id":"a"})
