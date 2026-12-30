import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from manifest import data_url, manifest_url, validate_manifest

GOOD = {
    "event_count": 730794,
    "compressed_bytes": 519885998,
    "sha256": "28ad008cd42656ca58a432740ff4aa572dbf505e53d709c099882fe7a40d50a2",
}


def test_urls():
    assert manifest_url("2026-10-14-12").endswith("/2026-10-14-12.manifest.json")
    assert data_url("2026-10-14-3").endswith("/2026-10-14-3.json.gz")


def test_validate_good():
    assert validate_manifest(dict(GOOD)) == GOOD


def test_validate_rejects_bad():
    for bad in (
        {},
        {**GOOD, "event_count": -1},
        {**GOOD, "compressed_bytes": 0},
        {**GOOD, "sha256": "not-a-checksum"},
    ):
        try:
            validate_manifest(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted bad manifest: {bad}")


if __name__ == "__main__":
    test_urls()
    test_validate_good()
    test_validate_rejects_bad()
    print("manifest tests passed")
