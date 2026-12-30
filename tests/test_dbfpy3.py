#!/usr/bin/env python

"""Tests for `dbfpy3` package."""


from io import BytesIO
import unittest

from dbfpy3.dbf import Dbf


class TestDbfpy3(unittest.TestCase):
    """Tests for `dbfpy3` package."""

    def test_append_to_existing_dbf_updates_record_count(self):
        """Appending records to an existing DBF persists record_count."""
        stream = BytesIO()

        dbf = Dbf(stream, new=True)
        dbf.add_field(("C", "NAME", 10))
        rec = dbf.new()
        rec["NAME"] = "Alice"
        dbf.write(rec)
        dbf.flush()
        self.assertEqual(dbf.record_count, 1)

        # Re-open existing DBF from stream (header starts with changed=False)
        existing = Dbf(stream)
        self.assertFalse(existing.header.changed)
        self.assertEqual(existing.record_count, 1)

        rec2 = existing.new()
        rec2["NAME"] = "Bob"
        existing.write(rec2)

        rec3 = existing.new()
        rec3["NAME"] = "Charlie"
        existing.append(rec3)

        self.assertTrue(existing.header.changed)
        existing.flush()
        self.assertFalse(existing.header.changed)

        # Re-parse header from stream to confirm record_count was persisted
        reopened = Dbf(stream)
        self.assertEqual(reopened.record_count, 3)
        self.assertEqual(len(reopened), 3)
        self.assertEqual(reopened[0]["NAME"], "Alice")
        self.assertEqual(reopened[1]["NAME"], "Bob")
        self.assertEqual(reopened[2]["NAME"], "Charlie")

