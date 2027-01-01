import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import pypi_release as pypi
from release import Version
from release_checks import CheckFailure, distribution_hashes


class PyPITests(unittest.TestCase):


    def setUp(self):
        self.version = Version("2.1.0-rc.1")
        self.dist = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for suffix in ("-py3-none-any.whl", ".tar.gz"):
            (self.dist / ("kusto_query_cli-2.1.0rc1" + suffix)).write_text(suffix)
        self.expected = distribution_hashes(self.dist, self.version)


    def test_expected_archives_only(self):
        with self.assertRaises(CheckFailure):
            distribution_hashes(self.dist, Version("2.1.0"))
        (self.dist / "extra.txt").touch()
        with self.assertRaises(CheckFailure):
            distribution_hashes(self.dist, self.version)


    def test_rc_uses_normalized_version(self):
        data = {"urls": [{"filename": name, "digests": {"sha256": digest}}
                         for name, digest in self.expected.items()]}
        with patch.object(pypi, "urlopen", return_value=io.BytesIO(json.dumps(data).encode())) as get:
            self.assertEqual(pypi.published_files(self.version), self.expected)
            get.assert_called_once_with("https://pypi.org/pypi/kusto-query-cli/2.1.0rc1/json", timeout=20)


    def test_only_404_means_absent(self):
        missing = HTTPError("https://pypi.org", 404, "missing", {}, None)
        with patch.object(pypi, "urlopen", side_effect=missing):
            self.assertIsNone(pypi.published_files(self.version))
        for error in (HTTPError("https://pypi.org", 403, "denied", {}, None), URLError("offline")):
            with patch.object(pypi, "urlopen", side_effect=error), self.assertRaises(CheckFailure):
                pypi.published_files(self.version)
        for invalid in (b"error", b"{}", b'{"urls": []}'):
            with patch.object(pypi, "urlopen", return_value=io.BytesIO(invalid)), self.assertRaises(CheckFailure):
                pypi.published_files(self.version)


    def test_retry_accepts_matching_subset_then_requires_both_files(self):
        partial = self.expected.copy()
        partial.popitem()
        with patch.object(pypi, "published_files", return_value=partial), patch.object(pypi.time, "sleep"):
            pypi.verify_publication(self.version, self.dist, before_upload=True)
            with self.assertRaisesRegex(CheckFailure, "incomplete"):
                pypi.verify_publication(self.version, self.dist)
        with patch.object(pypi, "published_files", side_effect=[None, partial, self.expected]), patch.object(pypi.time, "sleep"):
            result = pypi.verify_publication(self.version, self.dist)
            self.assertEqual(result["sha256"], self.expected)
            self.assertEqual(result["version"], "2.1.0rc1")


    def test_wrong_hash_or_extra_file_stops_release(self):
        for name in ("extra", next(iter(self.expected))):
            conflict = {**self.expected, name: "0" * 64}
            for before in (True, False):
                with patch.object(pypi, "published_files", return_value=conflict), self.assertRaises(CheckFailure):
                    pypi.verify_publication(self.version, self.dist, before_upload=before)
