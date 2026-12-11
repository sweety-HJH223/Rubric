from pathlib import Path

import yaml

from app.models import TestCaseSpec


def load_suite(path: str | Path) -> list[TestCaseSpec]:
    """Load a test suite from a YAML file and return validated TestCaseSpec objects."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))

    if not isinstance(data, dict) or "cases" not in data:
        raise ValueError(f"Suite file {path} must have a top-level 'cases' key")

    # Pydantic raises ValidationError here if a case has a bad field or type.
    cases = [TestCaseSpec.model_validate(raw) for raw in data["cases"]]

    ids = [case.id for case in cases]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise ValueError(f"Duplicate case ids in {path}: {duplicates}")

    return cases
