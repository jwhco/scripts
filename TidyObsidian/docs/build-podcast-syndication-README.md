# Build Podcast Syndication Maps

## Purpose

- Transform `type: Podcast` markdown sidecar content into `type: Syndication` files with YAML front matter. Extacting from the original as much detail to reduce manual editing.
- Be able to refresh existing `type: Syndication` for matching `permalink:` to centralize map for future analysis and auditing of show notes.
- Show notes are critical to provide a map of content for audio and video podcast episodes. As well as to highlight key points, map Named Entity Recognition (NER) for overall topical context of episodes. 
- Be able to determine which podcast episodes are syndicated where on third-party platforms. I'll be able to determine to determine which podcasts that are missing show notes.

## Usage

From the Obsidian vault root:

```bash
python3 TidyObsidian/build-podcast-syndication.py --catalog {CATALOG} --channel {CHANNEL} --limit {LIMIT}
```

After determining if in the Obsidian root, or some other repo of markdown files, use multiple processors to finish work quickly.

- Scan all documents with the YAML front matter `type: Podcast` as well as `type: Syndication` to build index on key `permalink:` to file in blanks.
- The `platform:` in `type: Podcast` will determine primary hosting locations. Any mention of known podcast syndication locations in URLs will highlight possible syndication.
- Address possible in description mention of related content, likely to be hosted on the same platform primary to the podcast episode. Likily identified by the same domains.

## Issues

- Use some kind of index to find permalinks, rather than searching every file on local disk. The cache mechanism comes from `get-permalink-by-type.py` libraries.


## Requirements

- When updating `type: Syndication` pull from YAML front matter values `channel`, `catalog`, `platform`, and `tags` for consistent mapping.
- If "Spreaker" then domain will contain `spreaker.com`, where `Apple Podcast` will contain domain `podcasts.apple.com` with YAML variable `applepodcast:` with URL as value.
  - Have a table in the front of script to track label relationships according to platforms.
  - Make this easy to update by the users so the script can stay up to date as podcast syndication changes.
- Use the `.tidyobsidian/url-inventory.csv` cache when possible to find documents that may contain details necessary to create `type: Syndication` sidecar documents.
  - Still have the ability to find on disk additional permalinks according to the `--yaml-type` command line argument.
- Must be able to refresh existing `type: Syndication` materials or at least identify which ones are out of date. 
- use of parallel scanning when reading materials, updating mapping, or disk intense work. use multiprocessing when ever possible.
- use of some kind of hash table to prevent dupliate syndication sidecars, or the same `canonical` representing show notes in multiple syndication maps.
- There will be a `type: Syndication` for every `type: Prodcast` episode. Be able to audit this parity without modifying disk, pointing out what is missing by count and list with `--audit` command line argument.
- The YouTube syndication is indicated with a `youtube: {SLUG}` in YAML front matter across `type: Podcast` sidecars. 
- There are podcast sidecars that represent syndicated content, so `--platform Spreaker` command line will identify which platform in canonical.

- The primary `permalink` location for the `type: Syndication` will be in parity with `channel: ABR` and domain `adbriefing.co.uk` and so on.
  - Provide a table in the script to maintain the parity between `channel` and `permalink` domains.

### YAML Definitions

- `permalink`, when `type: Postcast` represents where the podcast episode was published.
- `permalink` when `type: Syndication` represents the show notes location, and `canonical` where the podcast episode was originally published.
- The `platform` in all cases represent the third-party platform where media is hosted. When `type: Podcast` there will be fewer, when `type: Syndication` there will be many.
  - Each `platform` is known, such as Spreaker, Rumble, BitChute, Apple Podcast, Audible, and so on.
- `canonical` represents the primary original source of a show notes when in `type: Syndication` and referenced as `permalink` when in `type: Podcast` sidecar.
