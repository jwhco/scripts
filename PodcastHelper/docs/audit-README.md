# Audit - Determine Current State

## Use Case

### State of a Episode

- For a specific `filename` or `platform`, determine if Markdown episode sidecar has been created. Ability to for episode sidecars by channel, platform, filename, and report.
- Be able to produce an inventory from cache, scanning content, and as specifically defined. Limit discovery depth as another tool can do that.
- Prefer the media-cache and episode-cache for audit lookups when available. 
  - Read only relevant source files for cache misses; an explicit `--refresh` must read the relevant files even when cache entries exist and update the applicable cache before reporting.


- Be able to determine if a podcast episode (by media filename, permalink, or episode id) doesn't have a transcript, show notes, social media, or syndication.
    - These things may need to be produced, or otherwise captured through a different process. They are considered missing as an audit tries to determine how far the current state of an episode is from a defined best practice.

### Find Missing Linkage

- Unable to find a file, or a file was corrupt. Trying to determine where the file is located and recover it.
- Run, `python3 PodcastHelper/audit.py --media-root /mnt/f/Media/ --content-root /mnt/c/Users/User/GitHub/obsidian/ --filename PXL_20250705_233334157` to report.
- Report contains where file is referenced, from meida and episode sidecars.
- Then check to see if the file is missing. If there is a mention, but no media file, then highlight that in results.
- May need to store in the media cache the type of camera. If a "Google Pixel 7a" then user will know to look at Google Photos to find an original.

## Requirements


- The ability to audit {Media, Syndication, Episode} along the podcast workflow. Primarily looking for sidecar characteristics, or kicking off a secondary tool to refresh information.

- Ignore files with `Template` in file name or path.
- The inventory of Zoom Clips, allows subsitution of other platforms. Scan all markdown in a content library, find the Zoom Clip link reference. Write into the podcast helper task as most Zoom Clips are `type: Podcast` or `type: Webinar` sidecar.
- Be able to do an episode audit on different media types. Including specific file names and certain platforms. Platforms to support, Zoom Clips, media file names, and third-party recording platforms like Riverside, Fire Fly, and cloud hosted.

- User wants to discover files beyond the cache, then `--discover` kicks off the `discover.py` script with appropriate options. This scans for unindexed media and updates the cache before the audit continues.
- Audit reports like the boot up on a Linux machine. Run audits according to command line option, going through the checks reporting {OK, ERR, NA} depending on return state.

## Specifications

### Format of Zoom Clips Export

- The CSV identified as the Zoom Clips export by `--zoom-clips` has a header including the following: -`Clip Name`, is complete title of the Zoom Clip to use as a key for finding the Markdown episode sidecar in the `--directory` repository. -`Clip Duration`, the duration of the clip that needs to be converted for YAML front matter `duration` as formatted `HH:MM:SS` or `MM:SS` when under an hour. -`Owner Name`, this is equivalent to YAML front matter `author`. -`Create Time`, is equivalent to YAML front matter `date` formatted as `YYYY-MM-DD` from format provided.

## User Story

### Channel Manager Auditing Episodes From Media

- A channel manager has a list of media that is eligible for podcast publication. They want to determine which media is already represented by an episode sidecar. 
  - Place all media files in a plain text document, for example, `inventory.txt` or `inventory.md` in the content library.
  - Audit tool extracts filenames, then looks for the individually in cache. If they are not contained in cache, associated with an episode sidecar, and cache dates old then advise a refresh.
  - Extract the `filename` from the designated file, then search for each in the content library. Do a check for episode sidecar, extracting the date and status.
  - Run, `python3 PodcastHelper/audit.py --manifest inventory.md --media-root /mnt/e/Media/` which defaults to report to screen. Then runs each check by default for episode sidecar.

### Update Missing Details in YAML Front Matter

- User wants an inventory of via an audit of YAML front matter in Markdown episode sidecars according to a Zoom Clips export.
    - Runs, `zoom-clips-audit.py --zoom-clips PodcastHelper/tests/zoom_clips__20260519.csv --directory  /workspaces/obsidian/ --update --dry-run`
    - Script uses `Clip Name` from Zoom Clips export as key. Search with `git grep` the to find sidecar.
    - Determine if YAML front matter in Markdown extension sidecar are accurate.
- Use the `--check-yaml` function for just a check, this always does a `--dry-run` yet identifies where sidecar exists but data is out of date.

## Usage

By default the audit tool runs a series of best practices checks according to the available `--media-root` or `--content-root`, when both then all checks ran.

```bash
python3 PodcastHelper/audit.py --media-root /mnt/e/Media --content-root /mnt/c/User/GitHub/obsidian
```

Every available check will be ran on all available files, then reported to the screen. It's going to look like a Linux boot up where each episode represents a subsystem.

Various command line options will help check specific things, including file formats, or missing sidecar, or content markdown. The goal is to find things that need fixed in promoting of podcast episodes.

The value is in promoting a podcast episode, not recording or publishing. The episode starting a relationship with the prospect so show notes is closer to finish than syndication.


## Reference

> Copyright 2026 [JWH Consolidated LLC](https://www.jwhco.com/?utm_source=repository&utm_medium=github.com&utm_content=zoom-clips-audit) All rights reserved.

/EOF/
