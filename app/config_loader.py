from pathlib import Path
from typing import List, Union

import yaml

from app.models import RunConfig


def load_configs(path: Union[str, Path]) -> List[RunConfig]:
    """Load run configurations from a YAML file, preserving file order."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))

    if not isinstance(data, dict) or "configs" not in data:
        raise ValueError(f"Config file {path} must have a top-level 'configs' key")

    # Pydantic raises ValidationError here, including for chunk_overlap >= chunk_size.
    configs = [RunConfig.model_validate(raw) for raw in data["configs"]]

    names = [cfg.name for cfg in configs]
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if duplicates:
        raise ValueError(f"Duplicate config names in {path}: {duplicates}")

    return configs
