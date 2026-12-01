#!/usr/bin/env python3
"""
Pre-commit security scanner for Bot Picadas.
Blocks accidental commits of secrets, cookies, PII, insecure bindings,
and any custom local denylist patterns stored in .git/security_denylist.txt.
"""
import os
import re
import subprocess
import sys

BLOCKED_FILENAME_PATTERNS = [
    re.compile(r"cookies.*\.json$", re.I),
    re.compile(r"horarios_config\.json$", re.I),
    re.compile(r"\.env(\..+)?$", re.I),
    re.compile(r"\.(har|pcap|pem|key|pfx|p12|token|secret)$", re.I),
]

CONTENT_RULES = [
    ("GitHub PAT", re.compile(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gho_[A-Za-z0-9]{20,})\b")),
    ("Private Key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Hardcoded Bearer Token", re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{20,}")),
    ("Session Cookie Value", re.compile(r"(ASP\.NET_SessionId|\.ASPXAUTH|\.AspNet\.Cookies)\s*[:=]\s*['\"][^'\"]{8,}['\"]", re.I)),
    ("Non-example Email Address", re.compile(r"\b[A-Za-z0-9._%+-]+@(?!empresa\.local\b|example\.com\b|tu-empresa\.com\b|localhost\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]

CODE_ONLY_RULES = [
    ("Insecure TLS verify=False", re.compile(r"verify\s*=\s*False\b")),
    ("Insecure 0.0.0.0 Bind", re.compile(r'HTTPServer\(\s*\(\s*["\']0\.0\.0\.0["\']')),
    ("Wildcard CORS Header", re.compile(r'Access-Control-Allow-Origin["\']\s*,\s*["\']\*["\']')),
]

TEXT_EXTS = {".py", ".html", ".js", ".css", ".md", ".txt", ".json", ".yml", ".yaml", ".bat", ".ps1", ".sh"}
CODE_EXTS = {".py", ".html", ".js", ".bat", ".ps1", ".sh"}


def load_local_denylist(repo_root: str):
    deny_path = os.path.join(repo_root, ".git", "security_denylist.txt")
    patterns = []
    if os.path.isfile(deny_path):
        with open(deny_path, "r", encoding="utf-8") as f:
            for line in f:
                term = line.strip()
                if term and not term.startswith("#"):
                    patterns.append((f"Local Denylist ({term[:3]}***)", re.compile(re.escape(term), re.I)))
    return patterns


def get_staged_files():
    out = subprocess.check_output(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], text=True)
    return [line.strip() for line in out.splitlines() if line.strip()]


def main() -> int:
    repo_root = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
    local_rules = load_local_denylist(repo_root)
    all_rules = CONTENT_RULES + local_rules
    staged = get_staged_files()
    issues = []

    for rel_path in staged:
        if rel_path.replace("\\", "/") == "scripts/security_check.py":
            continue
        for pat in BLOCKED_FILENAME_PATTERNS:
            if pat.search(rel_path):
                issues.append(f"[BLOCKED FILE] {rel_path}")
                break

        ext = os.path.splitext(rel_path)[1].lower()
        if ext not in TEXT_EXTS:
            continue

        abs_path = os.path.join(repo_root, rel_path)
        if not os.path.isfile(abs_path):
            continue
        try:
            with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except Exception:
            continue

        rules_to_apply = all_rules + (CODE_ONLY_RULES if ext in CODE_EXTS else [])
        for rule_name, regex in rules_to_apply:
            for m in regex.finditer(content):
                line_no = content[:m.start()].count("\n") + 1
                issues.append(f"[{rule_name}] {rel_path}:{line_no}")

    if issues:
        print("SECURITY CHECK FAILED — Commit blocked:")
        for item in issues:
            print(f"  - {item}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
