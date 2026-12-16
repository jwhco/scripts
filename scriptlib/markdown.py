import os
import re
from pathlib import Path
from typing import Dict, Iterator, Optional, Tuple
from urllib.parse import urlsplit, urlunsplit

import yaml


FRONT_MATTER_PATTERN = re.compile(
    r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)",
    re.DOTALL,
)


def parse_yaml_front_matter(text: str) -> Tuple[Dict[str, object], str]:
    match = FRONT_MATTER_PATTERN.match(text)
    if not match:
        return {}, text

    try:
        metadata = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return {}, text

    if not isinstance(metadata, dict):
        return {}, text

    return metadata, text[match.end():]


def read_markdown(path: Path) -> Tuple[Path, Optional[str], Optional[object]]:
    try:
        stat = path.stat()
        text = path.read_text(encoding="utf-8")
        return path, text, stat
    except (OSError, UnicodeDecodeError):
        return path, None, None


def find_markdown_files(root: Path) -> Iterator[Path]:
    for directory, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name for name in dirnames
            if not name.startswith(".")
        )
        for filename in sorted(filenames):
            if filename.startswith(".") or not filename.lower().endswith(".md"):
                continue
            yield Path(directory) / filename


def resolve_vault_root(directory: Optional[Path] = None) -> Path:
    if directory:
        return Path(directory).expanduser().resolve()

    configured_root = os.environ.get("OBSIDIAN_VAULT")
    if configured_root:
        return Path(configured_root).expanduser().resolve()

    current = Path.cwd().resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".obsidian").is_dir():
            return candidate
    return current


def clean_url(raw_url: str) -> str:
    return str(raw_url).strip().rstrip(".,;:")


def standardize_url(raw_url: str) -> Optional[str]:
    url = clean_url(raw_url)
    if not url:
        return None

    parsed = urlsplit(url)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None

    hostname = parsed.hostname.lower() if parsed.hostname else parsed.netloc.lower()
    netloc = f"{hostname}:{parsed.port}" if parsed.port else hostname
    path = parsed.path or ""
    if path != "/":
        path = path.rstrip("/")

    return urlunsplit((parsed.scheme.lower(), netloc, path, parsed.query, ""))


def metadata_string(metadata: Dict[str, object], key: str) -> str:
    value = metadata.get(key)
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    if value is None:
        return ""
    return str(value).strip()


def safe_yaml_value(value: Optional[str], force_unquoted: bool = False) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    if force_unquoted:
        return text
    if re.search(r'[:\n\r]|^\s|\s$|["\'{}\[\],&*#?\-<>=!%@`]', text):
        text = text.replace('"', '\\"')
        return f'"{text}"'
    return text
