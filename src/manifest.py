"""Fetch and validate OpenDigger hourly manifests.

Each hour at gharchive.open-digger.net has a ``YYYY-MM-DD-H.manifest.json``
next to the ``.json.gz`` event file. The manifest records how many events the
file should contain, its compressed size and its SHA-256 checksum, so a
download can be verified before any events are trusted.
"""

import json
import re
import urllib.request

BASE_URL = "https://gharchive.open-digger.net"
HOUR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{1,2}$")
REQUIRED_FIELDS = ("event_count", "compressed_bytes", "sha256")


def check_hour(hour):
    """Return the hour string if it looks like YYYY-MM-DD-H, else raise."""
    if not HOUR_RE.match(hour):
        raise ValueError(f"hour must look like YYYY-MM-DD-H, got {hour!r}")
    return hour


def manifest_url(hour):
    return f"{BASE_URL}/{check_hour(hour)}.manifest.json"


def data_url(hour):
    return f"{BASE_URL}/{check_hour(hour)}.json.gz"


def validate_manifest(manifest):
    """Check the fields we rely on; return the manifest unchanged."""
    for field in REQUIRED_FIELDS:
        if field not in manifest:
            raise ValueError(f"manifest is missing {field!r}")
    if not isinstance(manifest["event_count"], int) or manifest["event_count"] < 0:
        raise ValueError("event_count must be a non-negative integer")
    if not isinstance(manifest["compressed_bytes"], int) or manifest["compressed_bytes"] <= 0:
        raise ValueError("compressed_bytes must be a positive integer")
    sha = manifest["sha256"]
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("sha256 must be 64 lowercase hex characters")
    return manifest


def fetch_manifest(hour, timeout=60):
    """Download and validate the manifest for one UTC hour."""
    request = urllib.request.Request(
        manifest_url(hour), headers={"User-Agent": "sustained-github-trending"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        manifest = json.load(response)
    return validate_manifest(manifest)


if __name__ == "__main__":
    import sys

    hour = sys.argv[1] if len(sys.argv) > 1 else "2026-10-14-12"
    result = fetch_manifest(hour)
    print(hour, result["event_count"], result["compressed_bytes"], result["sha256"])
