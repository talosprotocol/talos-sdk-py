import json
import os
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from jsonschema import ValidationError

from talos_sdk.validation import _VALIDATORS, IdentityValidationError, validate_identity

CONTRACTS_DIR = Path(
    os.environ.get(
        "TALOS_CONTRACTS_DIR", Path(__file__).resolve().parents[3] / "contracts"
    )
)
VECTORS_PATH = CONTRACTS_DIR / "test_vectors/sdk/identity_vectors.json"

def load_matrix():
    with open(VECTORS_PATH) as f:
        return json.load(f)

MATRIX = load_matrix()

def get_test_cases():
    cases = []
    for schema_type, categories in MATRIX.items():
        for category, vectors in categories.items():
            is_valid = (category == "valid")
            for v in vectors:
                cases.append((schema_type, v["data"], is_valid, v["name"]))
    return cases

@pytest.mark.parametrize("schema_type, data, expected_valid, case_name", get_test_cases())
def test_identity_conformance(schema_type, data, expected_valid, case_name):
    """Verify that SDK validation matches normative contract vectors."""

    if expected_valid:
        # Should not raise
        validate_identity(data, schema_type)
    else:
        # Should raise IdentityValidationError
        with pytest.raises(IdentityValidationError):
            validate_identity(data, schema_type)

def test_missing_schema():
    with pytest.raises(IdentityValidationError, match="Schema for missing not found"):
        validate_identity({}, "missing")

def test_invalid_id_casing():
    # Explicit check for lowercase uuidv7 as per spec
    bad_principal = {
        "schema_id": "talos.principal",
        "schema_version": "v2",
        "id": "01945533-3158-7C85-992D-9865F1715698", # UPPERCASE FAIL
        "principal_id": "p-1",
        "type": "user",
        "auth_mode": "bearer",
        "status": "active",
        "team_id": "01945533-3158-7c85-992d-9865f1715699"
    }
    with pytest.raises(IdentityValidationError, match="Validation failed"):
        validate_identity(bad_principal, "principal")

def test_extra_property_rejection():
    # proving additionalProperties: false
    leaky_org = {
        "schema_id": "talos.org",
        "schema_version": "v2",
        "id": "01945533-3158-7c85-992d-9865f1715698",
        "name": "Acme",
        "domain": "acme.com",
        "extra": "leak"
    }
    with pytest.raises(IdentityValidationError, match="Validation failed"):
        validate_identity(leaky_org, "org")


def test_unset_validator(monkeypatch):
    # Mock iter_errors to return a ValidationError with unset validator
    mock_validator = MagicMock()
    mock_validator.iter_errors.return_value = [
        ValidationError(message="Test error", path=["test_path"])
    ]
    monkeypatch.setitem(_VALIDATORS, "test_schema", mock_validator)

    with pytest.raises(IdentityValidationError, match="Validation failed") as exc_info:
        validate_identity({}, "test_schema")
    assert exc_info.value.validator_code is None

def test_string_validator(monkeypatch):
    # Mock iter_errors to return a ValidationError with string validator
    mock_validator = MagicMock()
    mock_validator.iter_errors.return_value = [
        ValidationError(message="Test error", path=["test_path"], validator="test_validator")
    ]
    monkeypatch.setitem(_VALIDATORS, "test_schema", mock_validator)

    with pytest.raises(IdentityValidationError, match="Validation failed") as exc_info:
        validate_identity({}, "test_schema")
    assert exc_info.value.validator_code == "test_validator"
