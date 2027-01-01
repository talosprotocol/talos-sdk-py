import base64
import hashlib
import json
import os
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from talos_sdk import (
    CONTRACT_MANIFEST_HASH,
    SDK_VERSION,
    SUPPORTED_PROTOCOL_RANGE,
    __version__,
)


def _expected_contract_manifest_hash() -> str:
    contracts_dir = Path(
        os.environ.get(
            "TALOS_CONTRACTS_DIR", Path(__file__).resolve().parents[3] / "contracts"
        )
    )
    manifest_path = contracts_dir / "sdk/contract_manifest.json"
    payload = json.loads(manifest_path.read_text())
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    digest = hashlib.sha256(canonical).digest()
    return base64.urlsafe_b64encode(digest).decode("utf-8").rstrip("=")


def test_sdk_version_exports_are_present():
    try:
        expected_version = version("talos-sdk-py")
    except PackageNotFoundError:
        expected_version = "0+unknown"
    assert __version__ == SDK_VERSION == expected_version
    assert SUPPORTED_PROTOCOL_RANGE == ("1.0", "1.x")


def test_contract_manifest_hash_matches_canonical_contract_manifest():
    assert CONTRACT_MANIFEST_HASH == _expected_contract_manifest_hash()
    assert ":" not in CONTRACT_MANIFEST_HASH
