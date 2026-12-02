import importlib.util
import logging
import shutil
from pathlib import Path
from typing import Callable, Optional
from pprint import pprint

from .model import AppContext
from .utils import get_project_dirname, run_cmd, git_clone, git_safe_checkout_and_pull
from .tree import list_like_find

logger = logging.getLogger(__name__)

def _get_target_project_name(context: AppContext) -> str:
    if getattr(context, "mod", None):
        return context.mod
    role = getattr(context, "role", "")
    if role in ("ci-mod", "modder") and not getattr(context, "mod", None):
        raise ValueError(f"role '{role}' needs --mod <nom_du_mod> option.")
    return "desktop"

def _load_project_hook(project_dir: Path, project_name: str, action_name: str) -> Optional[Callable]:
    func_name = f"do_{action_name}"

    hook_file = project_dir / "scripts" / "manage_hooks.py"
    if hook_file.is_file():
        module_name = f"ass_hook_{project_name.replace('-', '_')}"
        spec = importlib.util.spec_from_file_location(module_name, hook_file)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return getattr(module, func_name, None)
    return None

def _dispatch_to_projects(
    context,
    action_name: str,
    *,
    build_only: bool = True,
    allow_missing_dirs: bool = False,
) -> None:
    """run do_<action> on dependency-ordered projects list"""
    target = _get_target_project_name(context)
    ordered_projects = context.manifest.resolve_order(target, build_only=build_only)

    for proj in ordered_projects:
        proj_dir = context.workspace_dir / get_project_dirname(proj.name)

        if not proj_dir.is_dir():
            if allow_missing_dirs:
                logger.info(f"[{proj.name}] not found: {proj_dir}, ignoring.")
                continue
            raise FileNotFoundError(
                f"[{proj.name}] not found: {proj_dir}. "
                f"Did-you run 'manage.py {context.role} setup' before ?"
            )

        hook_fn = _load_project_hook(proj_dir, proj.name, action_name)
        if hook_fn is None:
            logger.debug(f"[{proj.name}] No do_{action_name} action, ignoring.")
            continue

        logger.info(f"[{proj.name}] Running do_{action_name}...")
        hook_fn(context, proj, proj_dir)


# =====================================================================
# Partially centralized actions
# =====================================================================
def do_doctor(context) -> None:
    logger.info(f"[ass] Checking host system prerequisites... ({context.host.sys_platform}/{context.host.pretty})")

    # build required program list
    reqlist = ["python3", "bash", "tar", "git"]
    if context.host.sys_platform == "win32":
        reqlist += ["dxc", "msbuild", "robocopy"]
    if context.host.sys_platform == "linux" or context.host.sys_platform == "steamrt":
        reqlist += ["meson", "gcc", "g++"]
    if context.host.sys_platform == "darwin":
        reqlist += ["xcodebuild"]

    # check program availability
    missing = 0
    for req in reqlist:
        reqpath = shutil.which(req)
        if reqpath:
            logger.info(f"[ass] {req} found in PATH: {reqpath}")
        else:
            missing += 1
            logger.error(f"[ass] {req} not found in PATH")

    if missing > 0:
        logger.error(f"[ass] {missing} requierements, exiting")
        sys.exit(2)

    # run project hooks if they are available
    _dispatch_to_projects(context, "doctor", build_only=False, allow_missing_dirs=True)


def do_setup(context) -> None:
    # Need to get projects on-disk before calling project per-hooks
    target = _get_target_project_name(context)
    ordered_projects = context.manifest.resolve_order(target, build_only=False)

    logger.info(f"[ass] workspace setup for '{context.options.role}' role (target: {target})")
    for proj in ordered_projects:
        proj_dir = context.workspace_dir / get_project_dirname(proj.name)
        if not proj_dir.is_dir():
            logger.info(f"[ass] creating {proj_dir}")
        else:
            logger.info(f"[ass] updating {proj_dir}")

        if context.options.role == "contributor":
            if not proj_dir.is_dir():
                git_clone(context.workspace_dir, proj.repo_base, proj.name, proj.repo_branch)
            else:
                git_safe_checkout_and_pull(proj_dir, proj.repo_branch)

        # TODO: other roles(contributor, modder, core-dev, ci-desktop, ci-mod, linux-distpackager), download sourceball or git clone/pull

    # run project hooks now they are available
    _dispatch_to_projects(context, "setup", build_only=False, allow_missing_dirs=True)

def do_tree(context) -> None:
    list_like_find(context.workspace_dir / "ass")

    target = _get_target_project_name(context)
    ordered_projects = context.manifest.resolve_order(target, build_only=False)
    for proj in ordered_projects:
        list_like_find(context.workspace_dir / get_project_dirname(proj.name))

# =====================================================================
# Mostly decentralized actions
# =====================================================================

def do_configure(context) -> None:
    _dispatch_to_projects(context, "configure", build_only=True)


def do_make(context) -> None:
    _dispatch_to_projects(context, "make", build_only=True)


def do_test(context) -> None:
    _dispatch_to_projects(context, "test", build_only=True)


def do_codesign(context) -> None:
    _dispatch_to_projects(context, "codesign", build_only=True)


def do_install(context) -> None:
    _dispatch_to_projects(context, "install", build_only=True)


def do_bundle(context) -> None:
    _dispatch_to_projects(context, "bundle", build_only=True)
