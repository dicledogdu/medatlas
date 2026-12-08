"""Best-effort publication preflight. Never prints matched secrets or contacts."""

import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "private_key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "github_token": r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,}",
    "aws_access_key": r"AKIA[A-Z0-9]{16}",
    "openai_key": r"sk-(?:proj-)?[A-Za-z0-9_-]{30,}",
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def scan(text, location):
    findings = []
    for name, pattern in PATTERNS.items():
        for match in re.finditer(pattern, text):
            findings.append(
                {
                    "kind": name,
                    "location": location,
                    "fingerprint": hashlib.sha256(match[0].encode()).hexdigest()[:12],
                }
            )
    return findings


def main():
    raw = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
    )
    files = [p for p in raw.decode().split("\0") if p]
    current = []
    for name in files:
        path = ROOT / name
        if not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        try:
            current.extend(scan(path.read_text(), name))
        except UnicodeDecodeError:
            continue
    commits = subprocess.check_output(
        ["git", "rev-list", "--all"], cwd=ROOT, text=True
    ).splitlines()
    history = []
    contacts = set()
    for commit in commits:
        patch = subprocess.check_output(
            ["git", "show", "--format=", "--no-ext-diff", commit],
            cwd=ROOT,
            text=True,
            errors="replace",
        )
        history.extend(scan(patch, "commit:" + commit[:12]))
        for email in EMAIL.findall(
            "\n".join(
                line[1:] if line.startswith(("+", "-")) else line
                for line in patch.splitlines()
            )
        ):
            if email.endswith(
                (
                    "example.com",
                    "example.org",
                    "example.invalid",
                    "users.noreply.github.com",
                )
            ):
                continue
            contacts.add(hashlib.sha256(email.encode()).hexdigest()[:12])
    result = {
        "current_secret_matches": current,
        "history_secret_matches": history,
        "history_contact_fingerprints": sorted(contacts),
        "files_checked": len(files),
        "commits_checked": len(commits),
        "license_present": (ROOT / "LICENSE").is_file(),
        "data_ignored": subprocess.run(
            ["git", "check-ignore", "-q", "veri_toplama/veriler/corpus.sqlite3"],
            cwd=ROOT,
        ).returncode
        == 0,
        "limitations": "Pattern scan is best-effort, not a guarantee. Historical contacts require owner review; never rewrite remote history automatically.",
    }
    output = ROOT / "evaluation/runs/preflight.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
