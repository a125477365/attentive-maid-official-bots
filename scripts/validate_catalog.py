#!/usr/bin/env python3
"""Validate catalog structure, package files and checksums. No executable package content is allowed."""
import hashlib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
source = catalog.get("source")
if source not in {"official", "community"}:
    raise SystemExit("catalog source must be official or community")
seen = set()
for package in catalog.get("packages", []):
    package_id = package.get("package_id", "")
    if package_id in seen or not re.fullmatch(r"(official|community)/[a-z0-9][a-z0-9/_-]*", package_id):
        raise SystemExit(f"bad or duplicate package_id: {package_id}")
    if not package_id.startswith(source + "/"):
        raise SystemExit(f"package namespace does not match catalog: {package_id}")
    seen.add(package_id)
    base = ROOT / package["path"]
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("package_id") != package_id or manifest.get("version") != package.get("version"):
        raise SystemExit(f"manifest mismatch: {package_id}")
    if package.get("bot_type", "professional") not in {"professional", "steward", "coordinator"}:
        raise SystemExit(f"bad bot_type: {package_id}")
    if package.get("bot_type", "professional") in {"steward", "coordinator"} and (source != "official" or package.get("bot_key") != package.get("bot_type")):
        raise SystemExit(f"template package must be official: {package_id}")
    if "capability.json" not in package.get("files", {}):
        raise SystemExit(f"capability card missing: {package_id}")
    card = json.loads((base / "capability.json").read_text(encoding="utf-8"))
    if not card.get("one_liner") or len(card.get("handles") or []) < 3 or not card.get("data_owned") or len(card.get("examples") or []) < 2 or not isinstance(card.get("needs_member"), bool):
        raise SystemExit(f"capability card incomplete: {package_id}")
    for name, expected in package.get("files", {}).items():
        if Path(name).suffix in {".py", ".js", ".ts", ".sh", ".exe", ".dll", ".so"}:
            raise SystemExit(f"executable file forbidden: {package_id}/{name}")
        data = (base / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise SystemExit(f"checksum mismatch: {package_id}/{name}")
print(f"OK: {len(seen)} {source} package(s)")
