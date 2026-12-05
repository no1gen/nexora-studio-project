"""Download the organisers' data pack from Google Drive and unzip it into data/.

    python download_data.py

The data pack is NOT stored in this repository (the brief forbids committing it).
If the download does not work (no internet, Drive limit), download
uzspace_ch1_sardoba_flood_pack.zip by hand from the folder below and unzip it into data/.
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
import load_data  # noqa: E402  (reuses the list of files every run needs)

DRIVE_FOLDER = "https://drive.google.com/drive/folders/1-VxpSRYKDTXGnAU1JvUVgoM3QF-6IZ2s"
ZIP_NAME = "uzspace_ch1_sardoba_flood_pack.zip"
PACK_NAME = "uzspace_ch1_sardoba_flood_pack"


def main() -> None:
    parser = argparse.ArgumentParser(description="Download and unzip the data pack.")
    parser.add_argument("--dest", type=Path, default=ROOT / "data", help="folder to unzip the pack into")
    dest = parser.parse_args().dest.resolve()
    pack = dest / PACK_NAME

    # 1. Nothing to do if the pack is already here.
    if pack.is_dir():
        load_data.check_pack(pack)
        print(f"Data pack already present and complete: {pack}")
        return

    # 2. Download the Drive folder (README + zip) with gdown.
    try:
        import gdown
    except ImportError:
        sys.exit("ERROR: the 'gdown' package is missing. Run: pip install -r requirements.txt")
    download_dir = dest / "_download"
    download_dir.mkdir(parents=True, exist_ok=True)
    print(f"Downloading the data pack (about 88 MB) from\n  {DRIVE_FOLDER}")
    try:
        gdown.download_folder(DRIVE_FOLDER, output=str(download_dir), quiet=False)
    except Exception as error:  # network problem, Drive quota, folder moved...
        sys.exit(f"ERROR: download failed: {error}\nDownload {ZIP_NAME} by hand from the folder above and unzip it into {dest}")
    zip_path = download_dir / ZIP_NAME
    if not zip_path.is_file():
        sys.exit(f"ERROR: {ZIP_NAME} was not found in the downloaded folder. Download it by hand and unzip it into {dest}")

    # 3. Unzip and make sure every file the analysis needs is there.
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(dest)
    load_data.check_pack(pack)
    print(f"Data pack ready: {pack}\nNext: python run_all.py")


if __name__ == "__main__":
    main()
