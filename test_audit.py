import sqlite3
import unittest
from unittest.mock import patch

import audit


class Controls(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_boundaries_and_overlap(self):
        audit.load(self.db, [
            (1, "A", 100, 20, 10, 60),
            (2, "A", 100, 20, 10, 160),
            (3, "B", 100, 20, 10, None),
            (4, "B", 100, 20, 10, 59),
            (5, "C", 40000, 0, 0, 40000),
            (6, "C", 40000, 0, 0, 40001),
            (7, "D", 100, 0, 0, -1),
            (8, "D", 100, 0, 100, 0),
            (9, "E", 100, 0, 10, 141),
        ])
        expected = [(3, "B", None, 1, 0, 0), (4, "B", -51, 0, 0, 1),
                    (6, "C", 1, 0, 1, 0), (7, "D", -101, 0, 1, 1),
                    (9, "E", 51, 0, 0, 1)]
        for check in (audit.baseline, audit.batch):
            self.assertEqual(check(self.db), expected)

    def test_empty(self):
        audit.load(self.db, [])
        self.assertEqual(audit.benchmark(self.db)[0], [])

    def test_seed_and_equivalence(self):
        rows = list(audit.synthetic(5000, 42))
        self.assertEqual(rows, list(audit.synthetic(5000, 42)))
        audit.load(self.db, rows)
        self.assertTrue(audit.baseline(self.db))
        self.assertEqual(audit.baseline(self.db), audit.batch(self.db))

    def test_reject_mismatch(self):
        audit.load(self.db, [])
        with patch("audit.batch", return_value=[("wrong",)]):
            with self.assertRaises(ValueError):
                audit.benchmark(self.db)
