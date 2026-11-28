import argparse
import sys
from pathlib import Path

from mutagen import MutagenError
from mutagen.mp4 import MP4


def process_collection(collection_root: Path, apply_changes: bool = False) -> int:
    if not collection_root.is_dir():
        print(f"Collection folder does not exist: [{collection_root}]", file=sys.stderr)
        return 1

    scanned: int = 0
    with_metadata: int = 0
    without_metadata: int = 0
    errors: int = 0

    for path in sorted(collection_root.rglob("*")):
        if not path.is_file() or path.suffix.lower() != ".mp4":
            continue

        scanned += 1
        try:
            mp4_file: MP4 = MP4(path)
            if not mp4_file.tags:
                without_metadata += 1
                continue

            with_metadata += 1
            action: str = "Removing" if apply_changes else "DRY-RUN: would remove"
            print(f"{action} {len(mp4_file.tags)} metadata tag(s) from [{path}]")
            if apply_changes:
                mp4_file.delete()
        except (MutagenError, OSError) as ex:
            errors += 1
            print(f"Failed to process [{path}]: {ex}", file=sys.stderr)

    mode: str = "APPLY" if apply_changes else "DRY-RUN (no files changed)"
    print(
        f"{mode}: scanned [{scanned}], with metadata [{with_metadata}], "
        f"without metadata [{without_metadata}], errors [{errors}]"
    )
    if errors:
        return 1
    if not apply_changes and with_metadata:
        print("Review the files above, then rerun with --apply to remove their metadata.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Remove Mutagen-supported metadata tags from MP4 files in a collection."
    )
    parser.add_argument("collection_root", type=Path, help="Collection folder to scan recursively")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Modify files. Without this option, the script only performs a dry-run.",
    )
    args = parser.parse_args()
    return process_collection(args.collection_root, args.apply)


if __name__ == "__main__":
    raise SystemExit(main())
