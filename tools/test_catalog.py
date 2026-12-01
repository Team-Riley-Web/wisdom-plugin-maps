#!/usr/bin/env python3
"""Regression checks for pinned downloads and user-mediated author pages."""
import copy
import unittest
import tomllib

import jsonschema
import validate


class CatalogTests(unittest.TestCase):
    def setUp(self):
        # ToneGrid: closed-source freeware with direct, pinned downloads (listed by rule, 2026-12-01).
        self.path = validate.ROOT / "catalog" / "tonegrid.toml"
        self.entry = tomllib.loads(self.path.read_text())

    def problems(self, entry):
        return list(jsonschema.Draft202012Validator(validate.CATALOG_SCHEMA).iter_errors(entry)) or validate.catalog_rules(self.path, entry)

    def author_page_entry(self):
        """The same freeware delivered through its author's page (sign-up downloads)."""
        entry = copy.deepcopy(self.entry)
        entry["downloads"] = []
        entry["pages"] = [
            {"platform": p, "version": "1.0.0", "url": "https://example.com/plugin", "requirements": "Email sign-up."}
            for p in ["macos-universal", "windows-x86_64"]
        ]
        return entry

    def test_freeware_needs_no_exception(self):
        self.assertFalse(self.problems(self.entry))
        self.assertEqual(self.entry["license_kind"], "freeware")
        self.assertNotIn("exception", self.entry)

    def test_author_page_is_not_a_download(self):
        entry = self.author_page_entry()
        self.assertFalse(self.problems(entry))

    def test_incomplete_or_ambiguous_pages_are_refused(self):
        for change in [
            lambda e: e.update(pages=[]),
            lambda e: e["pages"][0].update(url="http://example.com"),
            lambda e: e["pages"][0].update(requirements=""),
            lambda e: e["pages"][0].update(sha256="a" * 64),
            lambda e: e["pages"].append(copy.deepcopy(e["pages"][0])),
            lambda e: e["pages"].pop(),
        ]:
            entry = self.author_page_entry()
            change(entry)
            self.assertTrue(self.problems(entry))

    def test_downloads_still_require_pins(self):
        for key in ["size", "sha256"]:
            bad = copy.deepcopy(self.entry)
            del bad["downloads"][0][key]
            self.assertTrue(list(jsonschema.Draft202012Validator(validate.CATALOG_SCHEMA).iter_errors(bad)))


if __name__ == "__main__":
    unittest.main()
