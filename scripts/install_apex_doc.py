"""Import the reviewed APEX_DOC engine into this application; never modifies master."""
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "backend" / "apex_doc"
PIN = "a963d4b3ad3d6150e6e814cda02064b2f5354f9e"
URL = "https://github.com/Spruked/APEX_2.0.git"


def main():
    if DEST.exists():
        raise SystemExit("Existing APEX_DOC copy preserved. Inspect before replacing.")
    with tempfile.TemporaryDirectory(dir=DEST.parent, prefix=".apex-import-") as tmp:
        checkout = Path(tmp) / "source"
        stage = Path(tmp) / "stage"
        subprocess.run(["git", "init", "-q", str(checkout)], check=True)
        subprocess.run(["git", "-C", str(checkout), "fetch", "--depth", "1", URL, PIN], check=True)
        subprocess.run(["git", "-C", str(checkout), "checkout", "--detach", "FETCH_HEAD"], check=True)
        actual = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
        if actual != PIN:
            raise RuntimeError("Engine revision mismatch.")
        stage.mkdir()
        for name in ("axiom", "assets", "profiles", "tests", "examples", "requirements.txt", "pyproject.toml", "pytest.ini", "LICENSE", "README.md"):
            src = checkout / name
            if src.is_dir():
                shutil.copytree(src, stage / name)
            else:
                shutil.copy2(src, stage / name)
        (stage / ".source-commit").write_text(PIN + "\n")
        stage.rename(DEST)
    print("Imported pinned engine into", DEST)


if __name__ == "__main__":
    main()
