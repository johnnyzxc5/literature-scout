"""Install repository skills into a user-selected directory without overwriting by default."""

import argparse
import json
import shutil
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=str(Path.home() / ".agents" / "skills"))
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / ".agents" / "skills"
    target = Path(args.target).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    installed = []
    skipped = []
    for skill in sorted(source.iterdir()):
        if not skill.is_dir() or not (skill / "SKILL.md").is_file():
            continue
        destination = target / skill.name
        if destination.exists() and not args.overwrite:
            skipped.append(skill.name)
            continue
        shutil.copytree(skill, destination, dirs_exist_ok=args.overwrite)
        installed.append(skill.name)
    print(
        json.dumps(
            {"status": "success", "target": str(target), "installed": installed, "skipped_existing": skipped}
        )
    )


if __name__ == "__main__":
    main()
