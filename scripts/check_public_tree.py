"""Reject common credentials/private files without printing matched secret values."""

import ast
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache", "data", "build", "dist"}
FORBIDDEN = re.compile(
    r"(?i)(^|/)(Proyectos|Metadatos|Biblioteca_Local|secrets|\.notebooklm)(/|$)|"
    r"(^|/)(service_account[^/]*|storage_state[^/]*|master_token[^/]*|cookies[^/]*|credentials[^/]*)\.json$|"
    r"\.(pem|key|pyc|pdf|csv)$|receipt[^/]*\.json$"
)
PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "google_key": re.compile(r"AIza[0-9A-Za-z_-]{30,}"),
    "github_token": re.compile(r"(?:gh[pousr]_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{40,})"),
    "personal_absolute_path": re.compile(r"(?i)[A-Z]:[/\\]+Users[/\\]+[^/\\\s]+[/\\]"),
}


def public_files(root):
    root = Path(root)
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True
    )
    if result.returncode == 0 and Path(result.stdout.strip()).resolve() == root.resolve():
        output = subprocess.check_output(
            ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard", "-z"]
        )
        return [root / os.fsdecode(name) for name in output.split(b"\0") if name]
    paths = []
    for directory, dirs, files in os.walk(root):
        dirs[:] = [name for name in dirs if name not in EXCLUDED and not name.endswith(".egg-info")]
        paths.extend(
            Path(directory) / name for name in files if not name.startswith(".env") or name == ".env.example"
        )
    return paths


def scan(root, files=None):
    root = Path(root)
    findings = []
    paths = public_files(root) if files is None else files
    for path in paths:
        path = Path(path)
        relative = path.relative_to(root).as_posix()
        if (path.name.startswith(".env") and path.name != ".env.example") or FORBIDDEN.search(relative):
            findings.append({"file": relative, "rule": "private_file"})
            continue
        if not path.is_file():
            continue
        try:
            source = path.read_text(encoding="utf-8-sig")
        except (UnicodeError, OSError):
            continue
        for name, pattern in PATTERNS.items():
            for match in pattern.finditer(source):
                findings.append(
                    {"file": relative, "line": source.count("\n", 0, match.start()) + 1, "rule": name}
                )
        if path.suffix == ".py":
            try:
                tree = ast.parse(source)
            except SyntaxError:
                findings.append({"file": relative, "rule": "invalid_python"})
                continue
            for node in ast.walk(tree):
                if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                    continue
                value = node.value
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if (
                    isinstance(value, ast.Constant)
                    and isinstance(value.value, str)
                    and value.value
                    and any(
                        isinstance(target, ast.Name)
                        and re.search(r"(?i)(API_KEY|PASSWORD|SECRET|ACCESS_TOKEN|PRIVATE_KEY)$", target.id)
                        for target in targets
                    )
                ):
                    findings.append({"file": relative, "line": node.lineno, "rule": "credential_literal"})
    return findings


def main():
    findings = scan(ROOT)
    print(json.dumps({"status": "failed" if findings else "passed", "findings": findings}))
    if findings:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
