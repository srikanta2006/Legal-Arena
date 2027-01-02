"""Run the unchanged Batch 2.1 protocol into separate ledgers."""
import sys
from pathlib import Path
from shutil import copyfile

here = Path(__file__).resolve().parent
archive = here.parent / "batch21"
sys.path.insert(0, str(archive))
from run import main
import run

if __name__ == "__main__":
    if sys.argv[1:] not in (["after", task] for task in ("claims", "controls", "search")):
        raise SystemExit("Specify after and one of claims, controls or search")
    if not (here/"inputs.json").exists():
        copyfile(archive/"inputs.json", here/"inputs.json")
    run.HERE = here
    main()
