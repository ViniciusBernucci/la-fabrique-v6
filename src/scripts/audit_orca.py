"""Read-only inspection of the Orca worktree adapter."""
import json
from pathlib import Path
import re
import sys


def audit(directory):
    root = Path(directory).resolve(strict=True)
    required = ["setup-backend-worktree.mjs", "setup-frontend-worktree.mjs",
                "docker-compose.worktree.yml", "lib/discover-pair.mjs"]
    missing = [name for name in required if not (root / name).is_file()]
    findings = []
    rules = {
        "setup-frontend-worktree.mjs": [
            ("MAIN_BACKEND_FALLBACK", r"FALLBACK_BACKEND_PORT\s*=\s*\d+"),
            ("PROXY_WITHOUT_ISSUE_PORT", r"""target:\s*["']http://127\.0\.0\.1["']"""),
            ("TERMINATION_BY_SAVED_PID", r"taskkill")],
        "docker-compose.worktree.yml": [
            ("EXTERNAL_NETWORK", r"external:\s*true")],
    }
    for name, patterns in rules.items():
        if name in missing:
            continue
        lines = (root / name).read_text(encoding="utf-8-sig").splitlines()
        for kind, pattern in patterns:
            for line, value in enumerate(lines, 1):
                if re.search(pattern, value):
                    findings.append({"file": name, "line": line, "finding": kind})
                    break
    return {"missing": missing, "findings": findings,
            "database_locality": "UNVERIFIED", "write_isolation": "UNVERIFIED",
            "execution_allowed": False}


if __name__ == "__main__":
    print(json.dumps(audit(sys.argv[1]), ensure_ascii=True))
