import logging
import platform
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from .model import OSInfo

logger = logging.getLogger(__name__)

def detect_os() -> OSInfo:
    if sys.platform == "win32":
        ver = platform.release()
        pretty = f"windows{ver}"
        variant = None

    if sys.platform == "darwin":
        ver = platform.mac_ver()[0]
        pretty = f"macos{ver}"
        variant = None

    if sys.platform == "linux":
        osr = platform.freedesktop_os_release() or {}
        distro = osr.get("ID", "unknown")
        ver = osr.get("VERSION_ID", "")
        pretty = f"{distro}{ver}"
        variant = osr.get("VARIANT", "")

    return OSInfo(sys_platform=sys.platform, pretty=pretty, ver=ver, variant=variant)

def get_project_dirname(project_name: str) -> str:
    if project_name == "ass":
        return "ass"
    return f"ass-{project_name}"

def run_cmd(cwd: Path, cmd: list[str|Path], *, capture: bool = False) -> str:
    logging.warn(shlex.join(map(str, cmd)))
    res = subprocess.run(cmd, cwd=cwd, capture_output=capture, text=True, check=True)
    return res.stdout if capture else ""

def git_clone(cwd: Path, repo_base: str, project_name: str, branch: str, depth: int = None) -> None:
    url = f"{repo_base}/{get_project_dirname(project_name)}"
    if depth:
        run_cmd(cwd, ["git", "clone", "--depth", depth, "-b", branch, url])
    else:
        run_cmd(cwd, ["git", "clone", "-b", branch, url])

def git_safe_checkout_and_pull(cwd: Path, branch:str, remote: str = "origin") -> None:
    status = run_cmd(cwd, ["git", "status", "--porcelain"], capture=True)
    if status.strip():
        raise RuntimeError(f"Aborted: uncommitted changes in {repo}:\n{status.rstrip()}")
    run_cmd(cwd, ["git", "fetch", remote])
    run_cmd(cwd, ["git", "checkout", branch])
    run_cmd(cwd, ["git", "pull", "--ff-only", remote, branch])
