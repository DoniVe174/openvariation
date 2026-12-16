"""Command-line interface.

Usage::

    openvariation analyze examples/axial_gap.yaml
    openvariation analyze stack.yaml --distribution uniform --seed 1
    python -m openvariation analyze stack.yaml
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from openvariation import __version__
from openvariation.io.stack_file import StackFileError, load_stack


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="openvariation",
        description="Tolerance stack-up analysis for mechanical assemblies.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    analyze = sub.add_parser(
        "analyze",
        help="run worst case, RSS and Monte Carlo on a YAML stack file",
        description="Run worst case, RSS and Monte Carlo on a YAML stack file "
        "and print a report with capability and contributor ranking.",
    )
    analyze.add_argument("file", help="path to the stack YAML file")
    analyze.add_argument(
        "-n", "--samples", type=int, default=100_000,
        help="number of Monte Carlo samples (default: 100000)",
    )
    analyze.add_argument(
        "-d", "--distribution", choices=["normal", "uniform", "triangular"], default="normal",
        help="part distribution for Monte Carlo (default: normal)",
    )
    analyze.add_argument(
        "-s", "--sigma-level", type=float, default=3.0,
        help="standard deviations per half tolerance (default: 3)",
    )
    analyze.add_argument(
        "--seed", type=int, default=None,
        help="random seed for a reproducible Monte Carlo run",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "analyze":
        try:
            stack = load_stack(args.file)
            report = stack.summary(
                n=args.samples,
                distribution=args.distribution,
                sigma_level=args.sigma_level,
                seed=args.seed,
            )
        except FileNotFoundError:
            print(f"openvariation: file not found: {args.file}", file=sys.stderr)
            return 2
        except (StackFileError, ValueError) as exc:
            print(f"openvariation: {exc}", file=sys.stderr)
            return 2
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
