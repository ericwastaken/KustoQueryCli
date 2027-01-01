"""Read-only PyPI checks shared by preflight and the tag publisher."""

import json
import re
import time
from urllib.error import HTTPError
from urllib.request import urlopen

from release_checks import CheckFailure, distribution_hashes, python_version


PROJECT = "kusto-query-cli"


def project_url(version):
    return f"https://pypi.org/project/{PROJECT}/{python_version(version)}/"


def published_files(version):
    url = f"https://pypi.org/pypi/{PROJECT}/{python_version(version)}/json"
    try:
        with urlopen(url, timeout=20) as response:
            data = json.load(response)
        files = {item["filename"]: item["digests"]["sha256"] for item in data["urls"]}
        if (not files or len(files) != len(data["urls"])
                or any(not re.fullmatch("[0-9a-f]{64}", digest) for digest in files.values())):
            raise ValueError("invalid file set")
        return files
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise CheckFailure(f"PyPI check incomplete for {url}: {exc}") from exc
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise CheckFailure(f"PyPI check incomplete for {url}: {exc}") from exc


def verify_publication(version, dist, *, before_upload=False):
    expected = distribution_hashes(dist, version)
    for attempt in range(7):
        if attempt:
            time.sleep(10)
        actual = published_files(version) or {}
        if not actual.items() <= expected.items():
            raise CheckFailure(f"PyPI file or SHA-256 conflict at {project_url(version)}")
        # A retry may need to upload only one of the two distributions.
        if before_upload or actual == expected:
            return {"url": project_url(version), "version": python_version(version), "sha256": expected}
    raise CheckFailure(f"PyPI publication incomplete at {project_url(version)}")
