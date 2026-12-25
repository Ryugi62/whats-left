"""Run PyCharm's inspections without opening a window, and stop if the IDE hangs.  python tools/pycharm_inspect.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDE = "/Applications/PyCharm.app/Contents/MacOS/pycharm"


def main():
    out = Path(tempfile.mkdtemp(prefix="whats-left-inspect-")) / "result"
    profile = ROOT / ".idea" / "inspectionProfiles" / "Project_Default.xml"
    command = [IDE, "inspect", str(ROOT), str(profile), str(out), "-v1", "-d", str(ROOT / "src"), "-format", "json"]
    try:
        subprocess.run(command, capture_output=True, timeout=120, check=False)
    except subprocess.TimeoutExpired:
        sys.exit("PyCharm did not finish in 120 seconds")
    if not (out / ".descriptions.json").exists():
        sys.exit("PyCharm wrote no result")
    for report in sorted(out.glob("[!.]*.json")):
        for problem in json.loads(report.read_text())["problems"]:
            print(problem["file"].split("$PROJECT_DIR$/")[-1], problem["line"], problem["description"])
    print("inspection finished")


if __name__ == "__main__":
    main()
