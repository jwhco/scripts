# Discover - Find Eligible Media

## Purpose

- Find eligible media from a specified media root. This media root can be an external drive, or on the network. Where ever it finds media, there is a media sidecar created.
- Creates media sidecar to capture discovery information from scans, or manual reivew of video on a media device. 

## Requirements

- Only note a media sidecar for media files that meet the minimum duration. The objective of the discovery is to find eligible candidates to publish.
    - Only media long enough to publish as a podcast is going to have a media sidecar for taking notes and staging.
    - The scripts allow external media to be inventoried by a third party, then returned to plug into content libraries.
    - A sidecar for all media files is counter productive and more work on people indexing. It would identify too many files to upload.

- Use multithreading (concurrent.futures.ThreadPoolExecutor) will significantly speed up building media sidecars, provided you keep the threads focused on disk I/O (reading file headers and computing partial hashes) while funneling all SQLite writes through a single thread.
    - Focus multithreading on reading and assembling metadata from media files. Only a few at at time. Parallel reading, single-thread batch write.
    - Write batches with a single thread. Queue up the reads, then after a handful of operations write, then start back collecting metadata again.

- When using cache index, if a sidecar file doesn't not exist, then check if media file still exists.
    - If media file and sidecar does not exist, then remove the reference in the cache. Update a `cacheupdate` date value in cache file.
    - If the media file exists but the sidecar is missing, Recreate the media sidecar, then update the cache.
    - If the media sidecar exists but the media file does not, remove the line from cache, however, do not change files on disk.
    - Run `python3 PodcastHelper/discover.py --media-root /mnt/e/Media/ --update-cache` to check the existing cache. This removes stale cache references, not media files, and recreates missing sidecars when their media still exists. It does not scan for media absent from the cache; run discovery normally to find new files.

- Within the media root, treat all media files as READ-ONLY and only write to or manipulate CSV and Markdown. Specifically the YAML front matter in the Markdown files.

- Determine the media `created` date from the filename, or meta data in media.
    - Write `created` date to media sidecar.
    - Filename, `PXL_20261118_184412795.mp4` has format `PXL_YYYYMMDD_{SERIAL}.mp4` where the `YYYYMMDD` is the creation date.

- Command line argument to `--update-cache` which checks if files exist, then removes what doesn't.
    - Not a normal part of updating the cache file, but something that can be ran if error found elsewhere.

- Script will NOT overwrite an existing media sidecar, but will update YAML front matter fields that are blank. Such as missing `created` date, or `duration`.

- Discover MP4 type media files (video, audio) longer than a threshold length and create markdown sidecar file.
- Handle YAML front matter writing in markdown sidecar. This is where select metadata from the media will live, as well as status controls.
- Must work for all common media extensions. Anything that might be an audio or video podcast episode of desired length. Automatically use the right tool to pull metadata.
- Cache the directories so we aren't running down the entire media root everytime. Assume large number of media files in the tens of thousands.
- When printing file names to screen, or saving them in a sidecar, use something that in a VsCode terminal will be clickable. Ctrl-click to open.
- Place the filename in YAML front matter using `filename:` attribute. This is to later audit files on disk verses those mentioned in sidecars to determine what hasn't been published yet.
- Needs to skip recently produced media sidecars. If within the same 24 hours, no need spending the CPU cycles to extract from or check media.

### Continue Batch Operations On Per-File Duration-Probe Failures

- If the `discover.py` script runs into a corrupt or unreadable media file, print error and continue batch operations on per-file duration-probe failures.
  - When batch-processing a large library, the script must skip `ffprobe`  errors without crashing script or risking media cache corruption. 
  - The "Unable to read media duration" error from `ffprobe` is enough to display. Example:

```bash
ERROR: Unable to read media duration for /mnt/f/Media/20250714-Pixel-7a/Camera/PXL_20250706_175021179.mp4: [mov,mp4,m4a,3gp,3g2,mj2 @ 0x5d01f8311980] moov atom not found
/mnt/f/Media/20250714-Pixel-7a/Camera/PXL_20250706_175021179.mp4: Invalid data found when processing input
```

- The Operator uses the filename as a reference to find, download, and replace the file which could not be read.
- Operator will use file-size as a comparison, not a corruption test. If local is smaller, it could have been truncated in transfer.
  - Operator will need to play both files. Troubleshooting is required. However, the script  continues to run through the larger batch. 

## User Story

- Attaching an external drive of media, a User wants to quickly find media suitable for podcast episodes. Pure discovery.
    - Run, `python3 PodcastHelper/discover.py --media-root /mnt/e/Media/` to scan the device, create media sidecar, and extract relevant metadata.
    - Once discovered, the User can start uploading materials

- A channel manager receives an external drive with recent media. Use script to find eligible podcast media. User is starting the enhancement of media sidecar.
    - Run, `python3 PodcastHelper/discover.py --media-root /mnt/e/Media/ --limit 100` to create relevant media sidecar. Another tool `inventory.py` is used to report.
    - Using markdown tools with OS search for the markdown sidecar. The sidecar can be modified, or removed to reset.
    - Review each media file, take notes in media sidecar, and improve `channel` and `tags` YAML front matter. These give each media file context.

## Configuration

- Install `ffmpeg` before use.

> Copyright 2026 [JWH Consolidated LLC](https://www.jwhco.com/?utm_source=repository&utm_medium=github.com&utm_content=inventory-podcast-helper) All rights reserved.

/EOF/
