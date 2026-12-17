#!/usr/bin/env python3
"""Build and audit podcast syndication sidecars."""

import argparse
import csv
import hashlib
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scriptlib.markdown import (  # noqa: E402
    find_markdown_files,
    parse_yaml_front_matter,
    resolve_vault_root,
    standardize_url,
)


CACHE_DIRNAME = ".tidyobsidian"
CACHE_FILENAME = "url-inventory.csv"

PLATFORM_MAP = {
    "Rumble": ("rumble.com", "rumble"),
    "Spotify": ("spotify.com", "spotify"),
    "Odysee": ("odysee.com", "odysee"),
    "Podcast Addict": ("podcastaddict.com", "podcastaddict"),
    "Apple Podcast": ("podcasts.apple.com", "applepodcast"),
    "Spreaker": ("spreaker.com", "spreaker"),
    "YouTube": ("youtube.com", "youtube"),
    "Bitchute": ("bitchute.com", "bitchute"),
    "Audible": ("audible.com", "audible"),
    "Zoom Clips": ("zoom.us", "zoomclips"),
}

CHANNEL_MAP = {
    "ABR": "adbriefing.co.uk",
    "ISR": "insidestrategicrelations.com",
    "SWS": "sustainablewealthsecrets.com",
    "PHM": "prosperityhomestead.org",
    "CEP": "commercialelectricalprofits.com",
    "FMD": "jwhco.com",
}


def list_value(value: object) -> List[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if value is None:
        return []
    text = str(value).strip()
    return [item.strip() for item in text.split(",") if item.strip()] if text else []


def string_value(metadata: Dict[str, object], key: str) -> str:
    value = metadata.get(key)
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return "" if value is None else str(value).strip()


def scan_markdown(path: Path, root: Path) -> Optional[Dict[str, object]]:
    try:
        stat = path.stat()
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    metadata, body = parse_yaml_front_matter(text)
    if not metadata:
        return None
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        relative = str(path)
    return {
        "path": path,
        "relative": relative,
        "metadata": metadata,
        "body": body,
        "text": text,
        "mtime": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
    }


def scan_documents(root: Path, workers: int = 1) -> List[Dict[str, object]]:
    paths = list(find_markdown_files(root))
    if workers > 1:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            records = list(executor.map(lambda path: scan_markdown(path, root), paths))
    else:
        records = [scan_markdown(path, root) for path in paths]
    return [record for record in records if record is not None]


def load_cache(root: Path) -> Dict[str, List[str]]:
    cache_path = root / CACHE_DIRNAME / CACHE_FILENAME
    result: Dict[str, List[str]] = {}
    if not cache_path.is_file():
        return result
    try:
        with cache_path.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                url = row.get("url", "").strip()
                file_name = row.get("file", "").strip()
                modified = row.get("file_modified", "").strip()
                if not url or not file_name:
                    continue
                path = root / file_name
                if not path.is_file():
                    continue
                try:
                    current = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
                except OSError:
                    continue
                if modified and modified != current:
                    continue
                result.setdefault(url, []).append(file_name)
    except (OSError, csv.Error):
        return {}
    return result


def update_cache(root: Path, documents: Iterable[Dict[str, object]]) -> None:
    cache_path = root / CACHE_DIRNAME / CACHE_FILENAME
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "file", "file_key", "file_created", "file_modified", "last_scan",
        "type", "channel", "catalog", "title", "source",
        "url", "domain", "slug", "utm_source", "utm_medium",
        "utm_campaign", "utm_content", "utm_term", "valid",
    ]
    rows = []
    now = datetime.now(timezone.utc).isoformat()
    for document in documents:
        metadata = document["metadata"]
        for key in ("permalink", "canonical"):
            value = metadata.get(key)
            values = value if isinstance(value, list) else [value]
            for item in values:
                url = standardize_url(str(item)) if item else None
                if not url:
                    continue
                parsed = urlsplit(url)
                path_parts = [part for part in parsed.path.split("/") if part]
                relative = document["relative"]
                rows.append({
                    "file": relative,
                    "file_key": hashlib.sha256(relative.encode("utf-8")).hexdigest(),
                    "file_created": now,
                    "file_modified": document["mtime"],
                    "last_scan": now,
                    "type": string_value(metadata, "type"),
                    "channel": string_value(metadata, "channel"),
                    "catalog": string_value(metadata, "catalog"),
                    "title": string_value(metadata, "title"),
                    "source": "yaml",
                    "url": url,
                    "domain": parsed.netloc.lower(),
                    "slug": path_parts[-1] if path_parts else "",
                    "utm_source": "", "utm_medium": "", "utm_campaign": "",
                    "utm_content": "", "utm_term": "", "valid": "True",
                })
    with cache_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def domain_for_url(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def domain_matches(url: str, domain: str) -> bool:
    hostname = domain_for_url(url)
    return hostname == domain or hostname.endswith("." + domain)


def platform_names(metadata: Dict[str, object]) -> List[str]:
    return list_value(metadata.get("platform"))


def extract_spreaker_episode_id(permalink: str, metadata: Dict[str, object]) -> Optional[str]:
    value = metadata.get("spreaker")
    if value:
        text = str(value).strip()
        if text.isdigit():
            return text
        match = re.search(r"--(\d+)(?:/?$)|/episode/(\d+)(?:/?$)", text)
        if match:
            return next(group for group in match.groups() if group)

    if not domain_matches(permalink, "spreaker.com"):
        return None
    parsed = urlsplit(permalink)
    match = re.search(r"--(\d+)(?:/?$)|/episode/(\d+)(?:/?$)", parsed.path)
    if match:
        return next(group for group in match.groups() if group)
    return None


def extract_platform_value(platform: str, permalink: str, metadata: Dict[str, object]) -> Optional[str]:
    if platform.lower() == "youtube":
        for key in ("youtube", "youtube_slug"):
            value = metadata.get(key)
            if value:
                return str(value).strip()
        parsed = urlsplit(permalink)
        if "youtu.be" in (parsed.hostname or ""):
            return parsed.path.strip("/").split("/")[0]
        match = re.search(r"[?&]v=([^&#]+)", permalink)
        if match:
            return match.group(1)
    if platform.lower() == "spreaker":
        episode_id = extract_spreaker_episode_id(permalink, metadata)
        if episode_id:
            return episode_id
    for key in ("spreaker", "rumble", "spotify", "odysee", "podcastaddict",
                "applepodcast", "bitchute", "audible", "zoomclips"):
        if metadata.get(key):
            return str(metadata[key]).strip()
    return permalink if domain_matches(permalink, PLATFORM_MAP.get(platform, ("", ""))[0]) else None


def keyword_phrase(metadata: Dict[str, object], path: Path) -> str:
    match = re.match(r"^\d{12,14}\s+(.+)$", path.stem)
    if match:
        return match.group(1).strip()
    title = string_value(metadata, "title") or path.stem
    words = re.findall(r"[A-Za-z0-9]+", title)
    return " ".join(word.title() for word in words[:3]) or "Podcast Episode"


def zettel_filename(metadata: Dict[str, object], path: Path, identifier: Optional[str] = None) -> str:
    if identifier is None:
        read_timestamp = datetime.now(timezone.utc)
        identifier = read_timestamp.strftime("%Y%m%d%H%M")
    base = keyword_phrase(metadata, path)
    return f"{identifier} {base}.md"


def unique_syndication_target(
    root: Path,
    target_dir: Path,
    metadata: Dict[str, object],
    podcast_path: Path,
) -> Path:
    read_timestamp = datetime.now(timezone.utc)
    date_prefix = read_timestamp.strftime("%Y%m%d")
    sequence = int(read_timestamp.strftime("%H%M"))
    used_sequences = set()

    for path in find_markdown_files(root):
        match = re.match(rf"^({date_prefix})(\d{{4}})\s+", path.stem)
        if match:
            used_sequences.add(int(match.group(2)))

    while True:
        identifier = f"{date_prefix}{sequence:04d}"
        if sequence in used_sequences:
            sequence += 1
            if sequence > 9999:
                sequence = 1
            continue
        filename = zettel_filename(metadata, podcast_path, identifier)
        target = target_dir / filename
        if not target.exists():
            return target
        sequence += 1
        if sequence > 9999:
            sequence = 1


def frontmatter_yaml(metadata: Dict[str, object]) -> str:
    lines = ["tags:"]
    tags = list_value(metadata.get("tags"))
    if tags:
        lines.extend(f"  - {tag}" for tag in tags)

    lines.append(f"author: {metadata.get('author') or ''}")
    lines.append(f"date: {metadata.get('date') or ''}")
    lines.append(f"type: {metadata.get('type') or ''}")
    platforms = list_value(metadata.get("platform"))
    if platforms:
        lines.append("platform:")
        lines.extend(f"  - {platform}" for platform in platforms)
    else:
        lines.append("platform:")

    ordered_platform_keys = (
        "youtube", "spreaker", "rumble", "spotify", "odysee",
        "podcastaddict", "applepodcast", "bitchute", "audible", "zoomclips",
    )
    for key in ordered_platform_keys:
        if key in metadata:
            value = metadata[key]
            lines.append(f"{key}: {'' if value is None else value}")

    lines.append(f"canonical: {metadata.get('canonical') or ''}")
    lines.append(f"permalink: {metadata.get('permalink') or ''}")
    lines.append(f"status: {metadata.get('status') or ''}")
    lines.append(f"workflow: {metadata.get('workflow') or ''}")
    lines.append(f"channel: {metadata.get('channel') or ''}")
    lines.append(f"catalog: {metadata.get('catalog') or ''}")
    return "---\n" + "\n".join(lines) + "\n---\n"


def load_frontmatter(path: Path) -> Dict[str, object]:
    try:
        metadata, _ = parse_yaml_front_matter(path.read_text(encoding="utf-8"))
        return metadata
    except (OSError, UnicodeDecodeError):
        return {}


def refresh_syndication(path: Path, podcast: Dict[str, object], dry_run: bool) -> bool:
    metadata = load_frontmatter(path)
    if not metadata:
        print(f"Missing permalink or canonical: {path}", file=sys.stderr)
        return False

    source = podcast["metadata"]
    changes: Dict[str, object] = {}
    fields = ("author", "channel", "catalog", "date", "tags")
    for key in fields:
        if key in source and source[key] not in (None, "", []):
            if key not in metadata or metadata[key] in (None, "", []):
                changes[key] = source[key]
            elif metadata[key] != source[key]:
                print(f"Field contains value conflict: {key} ({path})", file=sys.stderr)

    canonical = string_value(source, "permalink")
    if not canonical:
        print(f"Missing permalink or canonical: {podcast['relative']}", file=sys.stderr)
        return False
    if "canonical" not in metadata or not metadata["canonical"]:
        changes["canonical"] = canonical
    elif str(metadata["canonical"]).strip() != canonical:
        print(f"Field contains value conflict: canonical ({path})", file=sys.stderr)

    if "platform" not in metadata or not metadata["platform"]:
        platforms = platform_names(source)
        if platforms:
            changes["platform"] = platforms
    for platform in platform_names(source):
        mapping = PLATFORM_MAP.get(platform)
        if not mapping:
            continue
        yaml_key = mapping[1]
        value = extract_platform_value(platform, canonical, source)
        if value:
            if yaml_key not in metadata or not metadata[yaml_key]:
                changes[yaml_key] = value
            elif str(metadata[yaml_key]).strip() != str(value).strip():
                print(f"Field contains value conflict: {yaml_key} ({path})", file=sys.stderr)

    if not changes or dry_run:
        return bool(changes)
    metadata.update(changes)
    try:
        body = parse_yaml_front_matter(path.read_text(encoding="utf-8"))[1]
        path.write_text(frontmatter_yaml(metadata) + "\n" + body.lstrip("\n"), encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        print(f"Unable to refresh syndication sidecar: {path}: {error}", file=sys.stderr)
        return False
    return True


def create_syndication(root: Path, podcast: Dict[str, object], dry_run: bool) -> Optional[Path]:
    source = podcast["metadata"]
    canonical = string_value(source, "permalink")
    if not canonical:
        print(f"Missing permalink or canonical: {podcast['relative']}", file=sys.stderr)
        return None

    metadata: Dict[str, object] = {
        "tags": list_value(source.get("tags")),
        "author": string_value(source, "author"),
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "type": "Syndication",
        "platform": platform_names(source),
        "canonical": canonical,
        "permalink": "",
        "status": "S1-Draft",
        "workflow": "Pending",
        "channel": string_value(source, "channel"),
        "catalog": string_value(source, "catalog"),
    }
    for platform in platform_names(source):
        mapping = PLATFORM_MAP.get(platform)
        if not mapping:
            continue
        value = extract_platform_value(platform, canonical, source)
        if value:
            metadata[mapping[1]] = value

    target_dir = podcast["path"].parent
    if dry_run:
        target = unique_syndication_target(root, target_dir, source, podcast["path"])
        print(target)
        return target

    content = frontmatter_yaml(metadata) + "\n"
    while True:
        target = unique_syndication_target(root, target_dir, source, podcast["path"])
        identifier = target.name[:12]
        target = target_dir / zettel_filename(source, podcast["path"], identifier)
        try:
            with target.open("x", encoding="utf-8") as handle:
                handle.write(content)
            break
        except FileExistsError:
            continue
    return target


def matches_type(metadata: Dict[str, object], yaml_type: Optional[str]) -> bool:
    if not yaml_type:
        return True
    values = list_value(metadata.get("type"))
    return bool(values) and yaml_type.lower() in [value.lower() for value in values]


def metadata_filter(metadata: Dict[str, object], key: str, expected: Optional[str]) -> bool:
    if expected is None:
        return True
    values = list_value(metadata.get(key))
    return expected.lower() in [value.lower() for value in values]


def audit(root: Path, documents: List[Dict[str, object]], catalog: Optional[str],
          channel: Optional[str], platform: Optional[str]) -> int:
    podcasts = []
    syndications = []
    for document in documents:
        metadata = document["metadata"]
        if string_value(metadata, "type").lower() == "podcast":
            if metadata_filter(metadata, "catalog", catalog) and metadata_filter(metadata, "channel", channel):
                if platform is None or platform.lower() in [item.lower() for item in platform_names(metadata)]:
                    podcasts.append(document)
        if string_value(metadata, "type").lower() == "syndication":
            syndications.append(document)

    canonical_index: Dict[str, List[Dict[str, object]]] = {}
    for document in syndications:
        canonical = string_value(document["metadata"], "canonical")
        if canonical:
            canonical_index.setdefault(canonical, []).append(document)

    missing = []
    duplicates = []
    conflicts = []
    for podcast in podcasts:
        canonical = string_value(podcast["metadata"], "permalink")
        if not canonical:
            missing.append(podcast["relative"])
            print("Missing permalink or canonical.", file=sys.stderr)
            continue
        matches = canonical_index.get(canonical, [])
        if not matches:
            missing.append(podcast["relative"])
        elif len(matches) > 1:
            duplicates.append(podcast["relative"])
            print("Duplicate syndication sidecar.", file=sys.stderr)
        else:
            syndication = matches[0]["metadata"]
            if string_value(syndication, "channel") != string_value(podcast["metadata"], "channel"):
                conflicts.append(podcast["relative"])
                print("Channel domain mismatch.", file=sys.stderr)
            if string_value(syndication, "catalog") and string_value(syndication, "catalog") != string_value(podcast["metadata"], "catalog"):
                conflicts.append(podcast["relative"])
                print("Channel domain mismatch.", file=sys.stderr)

    for relative in missing:
        print(relative)
    print(f"Missing syndication sidecars: {len(missing)}")
    print(f"Duplicate syndication sidecars: {len(duplicates)}")
    print(f"Relationship conflicts: {len(conflicts)}")
    return 1 if missing or duplicates or conflicts else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build and audit syndication sidecars for Podcast markdown files.",
    )
    parser.add_argument("directory", nargs="?", default=".")
    parser.add_argument("--vault-root")
    parser.add_argument("--catalog")
    parser.add_argument("--channel")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--yaml-type", choices=["Podcast", "Syndication"], help="Limit to a Markdown type")
    parser.add_argument("--platform")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--update", "--refresh", dest="refresh", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be zero or greater")
    if args.workers < 1:
        parser.error("--workers must be at least 1")

    root = resolve_vault_root(Path(args.vault_root).expanduser() if args.vault_root else
                              (Path(args.directory).expanduser() if args.directory != "." else None))
    if not root.is_dir():
        parser.error(f"vault root not found: {root}")

    documents = scan_documents(root, args.workers)
    cache = load_cache(root)
    if not args.dry_run and not args.audit and args.limit is None:
        update_cache(root, documents)

    if args.limit == 0:
        return 0
    if args.audit:
        return audit(root, documents, args.catalog, args.channel, args.platform)
    if args.yaml_type == "Syndication":
        seen = set()
        for document in documents:
            metadata = document["metadata"]
            if string_value(metadata, "type").lower() != "syndication":
                continue
            if not metadata_filter(metadata, "catalog", args.catalog):
                continue
            if not metadata_filter(metadata, "channel", args.channel):
                continue
            permalink = string_value(metadata, "permalink")
            if permalink and permalink not in seen:
                seen.add(permalink)
                print(permalink)
        return 0

    selected = []
    for document in documents:
        metadata = document["metadata"]
        if not matches_type(metadata, args.yaml_type or "Podcast"):
            continue
        if string_value(metadata, "type").lower() != "podcast":
            continue
        if not metadata_filter(metadata, "catalog", args.catalog):
            continue
        if not metadata_filter(metadata, "channel", args.channel):
            continue
        if args.platform:
            platform_names_lower = [item.lower() for item in platform_names(metadata)]
            if args.platform.lower() not in platform_names_lower:
                continue
        selected.append(document)

    if args.limit is not None:
        selected = selected[:args.limit]

    processed = 0
    for podcast in selected:
        source = podcast["metadata"]
        canonical = string_value(source, "permalink")
        if not canonical:
            print(f"Missing permalink or canonical: {podcast['relative']}", file=sys.stderr)
            continue

        channel = string_value(source, "channel")
        channel_domain = CHANNEL_MAP.get(channel)
        if channel_domain and not domain_matches(canonical, channel_domain):
            print(f"Channel domain mismatch: {podcast['relative']}", file=sys.stderr)

        for platform in list_value(source.get("platform")):
            mapping = PLATFORM_MAP.get(platform)
            if mapping and not domain_matches(canonical, mapping[0]):
                print(f"No link for identified platform: {platform} ({podcast['relative']})", file=sys.stderr)
                print(f"Domain and Platform mismatch: {platform} ({podcast['relative']})", file=sys.stderr)

        matches = []
        for document in documents:
            metadata = document["metadata"]
            if string_value(metadata, "type").lower() != "syndication":
                continue
            if string_value(metadata, "canonical") == canonical:
                matches.append(document)
        if not matches:
            cached_matches = cache.get(canonical, [])
            cached_exists = False
            for relative in cached_matches:
                cached_path = root / relative
                if cached_path.is_file():
                    cached_metadata = load_frontmatter(cached_path)
                    if string_value(cached_metadata, "canonical") == canonical:
                        cached_exists = True
                        break
            if not cached_exists:
                create_syndication(root, podcast, args.dry_run)
                processed += 1
        elif len(matches) > 1:
            print("Duplicate syndication sidecar.", file=sys.stderr)
        elif args.refresh:
            if refresh_syndication(matches[0]["path"], podcast, args.dry_run):
                processed += 1

    if args.dry_run:
        print(f"Planned syndication operations: {processed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
