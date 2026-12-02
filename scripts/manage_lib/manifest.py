from pathlib import Path
from pprint import pprint, PrettyPrinter
import tomllib
from .model import DepKind, Dependency, ProjectConfig, Manifest

def _parse_dependencies(raw_deps: list[str | dict]) -> list[Dependency]:
    deps: list[Dependency] = []
    for item in raw_deps:
        if isinstance(item, str):
            deps.append(Dependency(name=item, kind=DepKind.BINARY))
        elif isinstance(item, dict):
            for key in ["name", "kind"]:
                if key not in item:
                    raise ValueError(f"Invalid dependency, missing '{key}' key: {item}")
            deps.append(
                Dependency(
                    name=item["name"],
                    kind=DepKind(item.get("kind")),
                )
            )
        else:
            raise TypeError(f"Invalid dependency, accepts only str or dict: {item!r}")
    return deps

def _additive_merge(base: dict, override: dict) -> dict:
    """Recursively merges override into base: dicts merge, lists append, scalars overwrite."""
    for key, value in override.items():
        if key in base:
            if isinstance(base[key], dict) and isinstance(value, dict):
                _additive_merge(base[key], value)
            elif isinstance(base[key], list) and isinstance(value, list):
                base[key].extend(value)
            else:
                base[key] = value
        else:
            base[key] = value
    return base


def load_manifest(manifest_dir: Path) -> Manifest:
    manifest_repo_path = manifest_dir / "manifest.repo.toml"
    manifest_local_path = manifest_dir / "manifest.local.toml"

    if not manifest_repo_path.is_file():
        raise FileNotFoundError(f"Manifest not found: {manifest_repo_path}")
    with manifest_repo_path.open("rb") as f:
        data = tomllib.load(f)

    if manifest_local_path.is_file():
        with manifest_local_path.open("rb") as f:
            local_data = tomllib.load(f)
            _additive_merge(data, local_data)

    defaults = data.get("project_defaults", {})
    default_ball_base = defaults.get("ball_base")
    default_repo_base = defaults.get("repo_base")

    projects = {
        name: ProjectConfig(
            name=name,
            type=cfg.get("type"),
            depends_on=_parse_dependencies(cfg.get("depends_on", [])),
            ball_base=cfg.get("ball_base", default_ball_base),
            ball_version=cfg.get("ball_version"),
            ball_pkgrev=cfg.get("ball_pkgrev"),
            repo_base=cfg.get("repo_base", default_repo_base),
            repo_branch=cfg.get("repo_branch"),
        )
        for name, cfg in data.get("projects", {}).items()
    }

    return Manifest(
        projects=projects,
    )

