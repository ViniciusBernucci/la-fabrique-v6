"""Publish the engine's stable Markdown file from inside the LF Maestro terminal."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess


def publish(project_dir, issue, maestri):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,100}", issue):
        raise ValueError("ID inválido")
    if not os.environ.get("MAESTRI_PIPE"):
        raise RuntimeError("Abra o terminal LF Maestro no workspace operacional")
    root = project_dir.resolve(strict=True)
    note = root / "notes" / ("LF-ISSUE-" + issue + ".md")
    if not note.is_file() or note.resolve() != note or not (root/"project.json").is_file():
        raise ValueError("Projeção da Issue ausente ou redirecionada")
    journal = root / "canvas-registry"
    journal.mkdir(exist_ok=True)
    receipt = journal / (issue + ".imported")
    claim = journal / (issue + ".pending")
    if receipt.exists():
        return "REGISTERED"
    try:
        with claim.open("x", encoding="utf-8") as target:
            json.dump({"issue": issue, "path": str(note)}, target)
            target.flush()
            os.fsync(target.fileno())
    except FileExistsError:
        raise RuntimeError("Importação anterior incerta. Confira o canvas antes de reconciliar.")
    result = subprocess.run([maestri, "note", "import", note], timeout=60,
                            capture_output=True)
    if result.returncode:
        raise RuntimeError("Importação incerta. Consulte maestri list no canvas.")
    os.replace(claim, receipt)
    return "IMPORTED"


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--project-dir", required=True, type=Path)
    cli.add_argument("--issue", required=True)
    cli.add_argument("--maestri", default="maestri")
    args = cli.parse_args()
    print(publish(args.project_dir, args.issue, args.maestri))
