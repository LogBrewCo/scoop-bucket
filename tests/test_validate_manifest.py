"""Behavior tests for Scoop manifest validation."""

from __future__ import annotations

import copy
import json
import pathlib
import unittest

from validate_manifest import validate_manifest_data, validate_manifest_text

MANIFEST_PATH = pathlib.Path(__file__).resolve().parent.parent / "bucket" / "logbrew.json"


class ValidateManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_tracked_manifest_passes_schema_validation(self) -> None:
        version, url, expected_hash = validate_manifest_text(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(version, self.manifest["version"])
        self.assertIn(f"/v{version}/", url)
        self.assertEqual(len(expected_hash), 64)

    def test_rejects_non_object_or_missing_field(self) -> None:
        with self.assertRaises(TypeError):
            validate_manifest_data([])

        broken = copy.deepcopy(self.manifest)
        del broken["checkver"]
        with self.assertRaises(ValueError):
            validate_manifest_data(broken)

    def test_rejects_invalid_hash_and_mismatched_url(self) -> None:
        bad_hash = copy.deepcopy(self.manifest)
        bad_hash["architecture"]["64bit"]["hash"] = "not-a-sha256"
        with self.assertRaises(ValueError):
            validate_manifest_data(bad_hash)

        bad_url = copy.deepcopy(self.manifest)
        bad_url["architecture"]["64bit"]["url"] = "https://example.com/logbrew.zip"
        with self.assertRaises(ValueError):
            validate_manifest_data(bad_url)

    def test_rejects_mismatched_autoupdate_template(self) -> None:
        bad_auto = copy.deepcopy(self.manifest)
        bad_auto["autoupdate"]["hash"]["url"] = "$url.md5"
        with self.assertRaises(ValueError):
            validate_manifest_data(bad_auto)


if __name__ == "__main__":
    unittest.main()
