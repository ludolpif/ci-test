#!/usr/bin/env python3
# Minimal imports in first place
import os
import sys
import logging
logger = logging.getLogger(__name__)

if sys.version_info < (3, 11):
    logger.error("Python 3.11+ is needed, sorry.")
    sys.exit(1)

import argparse
import platform
from dataclasses import dataclass
from pathlib import Path

from pprint import pprint

# Constants
ROOT_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = ROOT_DIR.parent

# Import stuff from ./scripts/manage/*.py
sys.path.insert(0, str(ROOT_DIR/"scripts"))
from manage_lib.actions import do_doctor, do_setup, do_tree, do_configure, do_make, do_test, do_codesign, do_install, do_bundle
from manage_lib.manifest import load_manifest
from manage_lib.model import AppContext, Manifest
from manage_lib.utils import detect_os

def main():

    # Build argument parser with one subparser per action
    parser = argparse.ArgumentParser(
            prog="python3 ./manage.py",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            description=" Helps humans, CI and AI to prepare source-tree and build-tree, run tests, bundle artifacts",
            epilog="""
  All environment variables are passed to build tools.
  Specific environnement variables recognized by this program:
    BUILD_TYPE=Debug (default)
    BUILD_TYPE=RelWithDebInfo
    MANIFEST_DIR=./something                Manifest are read from this dir instead of "./meta" dir
    TARGET_MOD=mod-your-awesome-thing       Target is to build this mod, using pre-built programs around it
    TARGET_CONTRIB=(desktop|tx|ffmpeg...)   Target is to build this part, using pre-built programs around it
    VERBOSE=1                               Enable verbose mode just as -v do

  Please report any discomfort about using this script by opening an issue.""",
            )
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("role", metavar="<role>", choices=["contributor", "modder", "core-dev", "ci-desktop", "ci-mod", "linux-distpackager"],
                        help="Hopefully setup and do in the way you need it (%(choices)s)")

    action_subparsers = parser.add_subparsers(
            dest="action", required=True, metavar="<action>",
            help=f"You can ask specific action help with {parser.prog} all someaction -h")

    parser_doctor = action_subparsers.add_parser("doctor", help="Checks all if all system prerequisites are met")
    parser_doctor.set_defaults(func=do_doctor)

    parser_setup = action_subparsers.add_parser("setup", help="Setup source-tree depending on a particular --role")
    parser_setup.add_argument("--sdk-version", help="SDK version to get and build against")
    parser_setup.set_defaults(func=do_setup)

    parser_tree = action_subparsers.add_parser("tree", help="Show source-tree (useful to log on CI)")
    parser_tree.set_defaults(func=do_tree)

    parser_configure = action_subparsers.add_parser("configure", help="GNU ./configure equivalent on chosen per-OS build-systems")
    parser_configure.set_defaults(func=do_configure)

    parser_make = action_subparsers.add_parser("make", help="Generate version files, compile, link, copy needed files at runtime in the build-tree")
    parser_make.add_argument("-j", "--jobs", type=int, help="Specifies the number of jobs (commands) to run simultaneously while compiling")
    parser_make.set_defaults(func=do_make)

    parser_test = action_subparsers.add_parser("test", help="Run all tests (requires a physical GPU by default, but --without-gpu available)")
    parser_test.add_argument("--without-gpu", action="store_true", help="Only run tests that don't require a real GPU")
    parser_test.set_defaults(func=do_test)

    parser_codesign = action_subparsers.add_parser("codesign", help="Sign executables (not for mods)")
    parser_codesign.set_defaults(func=do_codesign)

    parser_install = action_subparsers.add_parser("install", help="Install the app in --install-prefix subdirectory (for packaging)")
    parser_install.add_argument("--install-prefix", required=True, help="Root directory to install in")
    parser_install.set_defaults(func=do_install)

    parser_bundle = action_subparsers.add_parser("bundle", help="Produce artifact for end-users (binary by default, but --source-only-bundle available)")
    parser_bundle.add_argument("--source-only-bundle", action="store_true", help="Produce a source-only artifact")
    parser_bundle.set_defaults(func=do_bundle)

    # Parse command-line arguments
    options = parser.parse_args()

    # Augment with env var values
    if not options.verbose:
        v = os.getenv("VERBOSE", "").lower()
        options.verbose = v in {"1", "true"}

    for key in {"BUILD_TYPE", "TARGET_MOD", "TARGET_CONTRIB", "MANIFEST_DIR"}:
        setattr(options, key.lower(), os.getenv(key))

    mf = os.getenv("MANIFEST_DIR")
    options.manifest_dir = Path(mf).resolve() if mf else ROOT_DIR / "meta"

    # Configure the root logger (and not only the current module logger)
    if options.verbose:
        level = logging.INFO
    else:
        level = logging.WARN
    logging.basicConfig(format="%(funcName)s: %(message)s", level=level)

    # Run the matched do_someaction() function
    context = AppContext(
        options=options,
        host=detect_os(),
        manifest=load_manifest(options.manifest_dir),
        workspace_dir=WORKSPACE_DIR
    )
    options.func(context)

if __name__ == "__main__":
    main()
