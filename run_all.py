"""Reproduce every result from the raw data pack with one command.

    python run_all.py
    python run_all.py --pack /some/other/folder/uzspace_ch1_sardoba_flood_pack

Nothing is hard-coded to one computer: the only input is the data pack folder.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import access_routes  # noqa: E402  (must come after the path line above)
import build_web  # noqa: E402
import flood_pipeline  # noqa: E402
import load_data  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the whole flood analysis.")
    parser.add_argument("--pack", type=Path, default=load_data.DEFAULT_PACK, help="folder of the unzipped data pack")
    pack = parser.parse_args().pack.resolve()
    flood_pipeline.PACK = pack  # every later step reads from the same folder

    print("=" * 70 + "\nSTEP 2 - load, check and clip the data\n" + "=" * 70)
    load_data.run(pack, flood_pipeline.OUT)

    print("\n" + "=" * 70 + "\nSTEPS 3-5 - flood mask, the four numbers, sample check\n" + "=" * 70)
    flood_pipeline.main()

    print("\n" + "=" * 70 + "\nSTEP 6 - web map layers\n" + "=" * 70)
    build_web.main()

    print("\n" + "=" * 70 + "\nSTEP 7 - routes on dry roads to the priority places\n" + "=" * 70)
    access_routes.main()
    print("\nDone. Results are in outputs/, the web map is docs/index.html.")


if __name__ == "__main__":
    main()
