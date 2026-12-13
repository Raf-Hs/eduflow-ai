"""End-to-end data pipeline CLI: Bronze -> Silver -> Gold.

Usage:
    python -m pipelines.run_pipeline [--force-download] [--stage bronze|silver|gold|all]
"""

from __future__ import annotations

import argparse
import time

from pipelines.bronze import build_bronze
from pipelines.gold import build_gold
from pipelines.paths import ensure_data_dirs
from pipelines.silver import build_silver


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the EduFlow data pipeline")
    parser.add_argument(
        "--stage", choices=["bronze", "silver", "gold", "all"], default="all"
    )
    parser.add_argument("--force-download", action="store_true")
    args = parser.parse_args()

    ensure_data_dirs()
    started = time.time()
    if args.stage in ("bronze", "all"):
        build_bronze(force_download=args.force_download)
    if args.stage in ("silver", "all"):
        build_silver()
    if args.stage in ("gold", "all"):
        counts = build_gold()
        print(f"[gold] wrote {len(counts)} analytical tables")
    print(f"Pipeline finished in {time.time() - started:.1f}s")


if __name__ == "__main__":
    main()
