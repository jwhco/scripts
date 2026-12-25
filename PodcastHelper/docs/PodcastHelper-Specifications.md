# Specifications for Podcast Helper -- BRD

## Functional

- Scripts help inventory, find, and track syndication of podcast episodes. This includes building sidecar files necessary to track episode metadata.
- There will be a sidecar for the original "Podcast" episode, "Syndication", and "Transcript", where one podcast episode has the others.
    - These map together to provide a complete picture of the podcast episode.
    - Together they are the source of any show notes or episode promotion.

### Command Linke Arguments

- `--refresh` is the explicit opt-in to reread relevant source files and update the applicable cache before reporting.
    - Under certain conditions the script will use sidecars to update missing and aged values in a cache.
    - Matching `--refresh --media-root /mnt/f/Media/` will refresh the media-cache. And other operations the tool may perform.
    - Matching `--refresh --content-root /mnt/Users/User/GitHub/obsidian/` will refresh the episode-cache. And other operations the tool may perform.
- `--media-root`, represents a media device with audio and video materials for episodic content. Where the media-cache and media sidecars live.
- `--content-root`, represents the content library with episode sidecars of episodic content. Where transcripts, syndication, social media, and content around episodes lives.
- `--filename`, the name of a specific file without extension. Typically used to determine if that media file and related sidecars exist.
    - The prefix for a media file, as well as the media sidecar is the same filename.
    - Example: If `filename: PXL_20250705_233334157` then `PXL_20250705_233334157.mp4` is the media file, and `PXL_20250705_233334157.md` is the media sidecar.

### Procedural Approach

1. Find podcast-length media files,
    1. Build a list in the media root,
    2. Capture full relative path,
2. Create a sidecar with YAML meta,
    1. Meta includes creation date,
    2. Includes duration,
3. Place the sidecar next to the media,
    1. Name sidecar basename `.md`
4. END

- If an `.xmp` file exists, then extract `exif:DateTimeOriginal` for sidecar `created` value in "YYYY-MM-DD" format.
- If a sidecar already exists, don't create it again, instead update the current file. When searching for files, give preference to sidecar.
    - Save disk reads by using values in sidecar rather than extracting it from the media.
- Express duration as "HH:mm:ss" rather than number of minutes.

### Cache-First Data Access

- When a relevant media-cache or episode-cache is available, use it as the preferred source for reporting, filtering, and lookups.
    - Do not walk the corresponding directory tree or reread cache-covered files just to produce those results.
- The media-cache covers media-root records and media-sidecar metadata.
    - The episode-cache covers content-root episode and related sidecar records.
    - When both are available, use both for their respective data and correlate records through their shared identifiers; do not rescan disk to reconcile the caches.
- If a required record or value is missing from cache, read only the source file(s) needed to resolve that cache miss and update the cache when appropriate. A cache entry's age alone does not trigger a disk scan.
- `--refresh` is the explicit override: read the relevant source files on disk even when a cache is available, update the applicable cache, then produce the requested result. Limit refresh work to the roots and records in scope for the command.
- Commands whose purpose is to discover files not yet indexed (such as media discovery) must scan the relevant filesystem as part of that task; ordinary cache-backed reports and lookups must not silently become discovery scans.

### Commands

- (discover.py) Find media eligible for podcast.
    - `discover.py {MEDIA_SOURCE} {MINUTES}`
    - Returns any media at this length or longer.
- (export.py) Copy specific media to external disk.
    - `export.py {MEDIA_SOURCE} {DESTINATION_DIR}`
- (inventory.py) Use to determine, with insight from sidecar, what files are available.
    - `inventory.py --catalog=A1234B` returns anything flagged for that catalog code, prints a list like `ls -l` to screen.
    - Attributes for each listed item would include the status. Is the media published?
    - Find desirable content, report it to screen, and get an idea of what can be published.
    - `inventory.py --min-duration 600 --media-root /mnt/e/Media/` would list media that fits the duration from the media cache under the media root.

## Technical

### Markdown Sidecar Type and Stage Mapping

- There are several types of sidecars depending on stage of podcast production. Each sidecar represents a stage in the podcast workflow. Eventually every item will exist per each episode.

- Markdown sidecar types:
    - `media`, audio or video is recorded. Contains initial reviews of media, classifications, and media metadata. `type: Media` or none since it lives on a device that only contains media. Via wikilink the media sidecar may link to related content.
    - `episode`, the media is in progress for publishing, or has been published. Contains state of episode, where published, metadata, and description. The `type: Podcast` and `type: Webinar` map back to media `filename` and define `permalink` for published podcasts.
    - `syndication`, the media has been published, there is an episode sidecar. Contains other locations original episode is published. The `type: Syndication` maps post sidecar as show notes which is `permalink` value. Also maps to original episode as `canonical` from episode sidecar.
    - `post`, represents show notes where the original podcast episode is embedded. This document also points to all third-party hosting via syndication sidecar. This is the in-house media for any social, email, or promotional references.

```mermaid
---
title: Podcast Episode Workflow
width: 90%
---
graph LR

A[Capture] --> B[Review] --> C[Upload] --> D[Publish] --> E[Promote]
F[Propose] -.-> A & D
B -.-> F & D
```

Where:

- `Capture` relates to the media sidecar. The media file will be used in `Review` and `Publish`.
- `Review` is captured in media sidecar. Capturing key ideas and concepts from review of media. Details inform `Propose` and `Publish`.
- `Upload` is noted in episode sidecar. Updating `permalink` and `platform`. Capture `channel` and `catalog` in media sidecar.
- `Publish` is noted in episode sidecar,
- `Promote` creates additional notes, informed by proposal note, transcript, episode sidecar, and campaign.
- `Propose` is a stand alone note, or draft episode sidecar prior to recording. It informs the media sidecar in `Capture` or descriptions in episode sidecar at `Publish`.

### List Output

When returning a list of media files, standardize format.

Share relevant status details first, then duration, date, and filename.

```
{STATUS}  {DURATION} {YYYY-MM-DD HH:mm} {FILENAME}
```

After first run, cache the duration and status in a sidecar.

This is the duration of the raw file, which tends to be the same over time.

The status can be updated with a seperate tool after reading Obsidian.

Assume everything is a default status, or `Unknown` if no details are available.

These lists are for podcast eligible files, not everything.

If a bunch of b-roll is in a directory, that is likely below the duration threshhold.

The script is most likely to return longer form items unless asked otherwise.

### Determine Duration of Mp4

```bash
ffprobe -i PXL_20250301_191304585.mp4 -show_format -v quiet | grep duration
```

- Extracts duration in seconds,
- Works with `ffmpeg` installed,

### Creation of Media Sidecar

- See [[Example_sidecar.md]] for details about sidecar. It looks very much like a note for Obsidian or Zettlr.
    - Where:
        - `created`, is the date the media source was created with format `YYYY-MM-DD`,
        - `date`, is document first creation date with format `YYYY-MM-DD`,
        - `duration`, in format `HH:mm:ss` obtained with `ffmpeg` or related tool from original media.
        - `filename`, the full name of the media file from root or stand alone.
- Much of the front matter is borrowed from the `Podcast` template in Obsidian.
- Don't put too much in this that is beyond describing the media file. If there is social content, headlines, or other materials, think about putting that in a different sidecar.
    - Don't clutter up the file. Make it easy to go from scanning of media to publishing of materials. Especially if {Social, Description, Featured Image, Metadata, Transcript} can be generated individually.
- Everything in the markdown sidecar is automatically created in discovery. This would inclue a summary which would come from metadata or additional supporting files.
- The file is always prefixed with the media name. So would any supporting documents.
    - A user might create a `MEDIANAME-Proposal.md` which would get picked up to automate sidecar details.

### Figure Out What To Publish

- Publisher wants to publish podcast episodes, including episodes longer than 10 minutes. User runs a script to query the index, then if requested metadata may be extracted from a sidecar file.
- The sidecar may indicate which content has already been published, or is in progress.
- There may be channel and catalog details to find the show notes in a notes repository. The user may be looking for media files with a specific campaign.
- User needs to be able to go through sidecards, update metadata, then extract into a report so files can be uploaded.
- An inventory tool to develop a pick list. Media can be published, the report format supports ctrl-click in vscode to edit files on the screen.


### Definition of YAML Values

- `published`, date YYYY-MM-DD. When the media, that makes up an episode, as published on a third-party platform for the audience.
- `created`, date YYYY-MM-DD. When the media that makes up an episode was originally created.
- `date`, date YYYY-MM-DD. The date a sidecar was first created. Often signaling when work was started. Not changed after initial creation of the sidecar.
- `updated`, date YYYY-MM-DD. When a cache record row, sidecar, or details on a third-party pertaining to an episode is updated.

These YAML front matter values are consistent, whether stored in a cache, or sidecar. They don't change in this specification.

/EOF/
