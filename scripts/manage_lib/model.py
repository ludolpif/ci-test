from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import argparse

class DepKind(str, Enum):
    HEADERS = "headers"
    BINARY = "binary"

@dataclass
class Dependency:
    name: str
    kind: DepKind = DepKind.BINARY


@dataclass
class ProjectConfig:
    type: str  # e.g., "sdk", "app", "companion", "mod"
    name: str
    ball_base: str
    ball_version: str
    ball_pkgrev: int
    repo_base: str
    repo_branch: str
    depends_on: list[Dependency] = field(default_factory=list)


@dataclass
class Manifest:
    projects: dict[str, ProjectConfig]

    def resolve_order(self, project_name: str, *, build_only: bool = True) -> list[ProjectConfig]:
        """
        Returns project sorted list (dependencies first)
        - build_only=True : include deps only if kind == DepKind.BINARY.
        - build_only=False : include all deps kind (headers + binary).
        """
        if project_name not in self.projects:
            raise KeyError(f"Unknown project name: '{project_name}'")

        visited: set[str] = set()
        order: list[ProjectConfig] = []

        def _dfs(name: str) -> None:
            if name in visited:
                return
            visited.add(name)
            proj = self.projects[name]
            for dep in proj.depends_on:
                if dep.name not in self.projects:
                    raise ValueError(f"Unknown dep '{dep.name}' for '{name}'")
                if build_only and dep.kind == DepKind.HEADERS:
                    continue
                _dfs(dep.name)
            order.append(proj)

        _dfs(project_name)
        return order

@dataclass
class OSInfo:
    sys_platform: str
    pretty: str
    ver: str
    variant: str

@dataclass
class AppContext:
    options: argparse.Namespace
    manifest: Manifest
    host: OSInfo
    workspace_dir: Path
