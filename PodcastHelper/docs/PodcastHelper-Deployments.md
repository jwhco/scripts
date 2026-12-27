# Deployment for Podcast Helper -- BRD

## Overview

- Software functionality deployment is done in GitHub. New features are captured in Issues, the specific project plan is located in [202601 Podcast Helper](https://github.com/orgs/jwhco/projects/3).
- Local deployment includes high level instructions for using these tools to maintain a large back catalog of episodic content.

## Environment

- Runs in WSL or Native Linux machine with direct access to media files. As command line tools a headless machine is good.
    - The scripts don't care if it is a virtual environment or Kubernetes, which allows for client-server shared resources.
    - In a shared services environment a central media and content library can serve many different users. However, not all at the same time.
    - Best case some kind of backend version control system is managing markdown sidecar files, while cache remains local to the user or device.
- Needs high speed storage because podcast media is large gig. This can be external or network media. Read and write access.
- The following application need to be available in the WSL or Native Linux environment.
    - Make
    - Python3
    - ffmpeg

- In the case where every user has access to the same media library and a version controlled version of the content library, using an SQL server would allow a universal cache.
    - An environment with a GPU could do media disovery, another with lots of memory can do inventory, and individual workstations for episode sidecars.
    - Every user can see the inventory of materials, then use filenames to pull up materials to work. As a client-server application media can also be pulled from a library rather than physical access.
    - Users can also have different level of access to the media library, such as read-only for everyone except for the individual running discovery to ingest media files.

- The user must always have access to the media files. Without this access there won't be a place to write media sidecars.
- This tool depends on access to both media and content libraries. It is possible to have access to different media libraries over time, however, there is a single content library.
    - Different media libraries can be removable drives, or different locations on a network.
    - Each content library represents a specific clients, or contains multiple podcasts with eposodic content.
    - If media is missing, the scripts may have false positives. The best environment has constant access to one primary media and content library.
        - That eventually all media ends up on a NAS or central media library. That users approach media on individual workstations can see the media library to which they have a content library representing.

- A content library can be any markdown plain-file based note-taking application like Obsidian, LogSeq, or Zettlr. Markdown sidecar files rely on YAML front matter.
    - When scanning for media, permalink, or other metadata around building sidecars, these tools are markdown + YAML sensative. Structure will be observed and maintained whenever possible.

## Deployment

- Script can run as a single thread, or multiple processors to run through volume quickly.

### Process Media Device to Determine Eligible Episodes

Purpose:

- Determine which media is eligible to produce podcast. This is done by length, then determine what is not published. Build a media sidecar if qualificaitons met.
- Determine which media is already published and not using an inventory tool. This means scanning of episode sidears to know what media is already published.
- Media sidecars with `channel`, `catalog`, or other descriptive details, and `filename` not represnented in an existing episode are more eligible.

Steps:

1. Run, `python3 PodcastHelper/discover.py --media-root /mnt/e/Media/` to inventory. This builds the media-cache and sidecars.
    1. Determines what is eligible by searching the media root for audio and video longer than 10 minutes.
    2. At this point it doesn't know anything about the content library. Focus is on the media device discovery.
2. Build or refresh the episode cache with `python3 PodcastHelper/inventory.py --content-root /mnt/c/Users/User/GitHub/obsidian/ --refresh`.
3. Run inventory with both roots to choose a picklist, for example `python3 PodcastHelper/inventory.py --media-root /mnt/e/Media/ --content-root /mnt/c/Users/User/GitHub/obsidian/ --published false --limit 10`.
4. Select episode from names provided.
5. END

### Find Status of an Episode or Media By Filename (Pending Feature)

Steps: (Pick one)

1. Run, `python3 PodcastHelper/discover.py --media-root /mnt/f/Media/ --filename PXL_20250705_233334157` to determine if this media file is on the device. Report.
2. Run, `python3 PodcastHelper/inventory.py --media-root /mnt/e/Media/ --content-root /mnt/c/Users/User/GitHub/obsidian/ --filename PXL_20250705_233334157` to determine if this media file is associated with an episode. Report.
3. Run, `python3 PodcastHelper/audit.py --media-root /mnt/e/Media/ --content-root /mnt/c/Users/User/GitHub/obsidian/ --filename PXL_20250705_233334157` to determine on which media device, if associated with an episode, and other checks to determine the current state. Report.

Notes:

- Once you find the media sidecar or episode sidecar additional edits can be made. Either the discovery, inventory, or audit tool can help find the right sidecar.
- When in the discovery stage, open the media sidecar, then watch the video or listen to audio to take notes about the episode.
    - Bullet point the key ideas and concepts from the video in the media sidecar. Note the scene, actions, and mentions.
    - Classify the video by `channel` and `catalog` via the YAML front matter. Mapping here may take research outside the media.

### From Podcast Episode to Syndication Sidecar (Pending Testing)

Purpose:

- The syndication sidecar identifies where a podcast episode is hosted on a third-party platform. Helps document content reuse, or where descriptions might need updated.

Steps:

1. Run, `python3 PodcastHelper/build-podcast-syndication.py --yaml-type Podcast --limit 100` to extract podcast episodes into syndication sidecar.
2. END

If ran in the Obsidian vault (or content library) the markdown syndication sidecars will be stored in the same directory as the podcast episode was found.

### Exporting Podcast Length Media (Pending Testing)

- Export media file to updload from a different machine, or for editing, or other processing.

Steps:

1. Make sure media directory is online,
   1. Make sure export media attached,
2. Run, "Process Media Device", to find eligible media.
3. Run, `export.py --media-root /mnt/f/Media/ --filename PXL_20250705_233334157 --export-root /mnt/g/` to push to external media. 
   1. Use this when uploading or working remote.
   2. Copy both media and media sidecar.
4. Provide a report to user,
5. END


### Migrate Media Out of Content Library (Pending Feature)

Purpose:

- Create media sidecars in a content library before moving that media to a media device. This leaves a place holder in the content library.
- The media can be moved, then the place holder referenced. The media purged from a git repo, shrinking the size of the content library.
- Media (e.g. .m4a, .wma) on a media device would be more secure, less likely to get corrupted with `git pull`. Consolidate media for future indexing.
- You would know the media existed because the sidecar can be referenced with a search-and-replace, `media-name.wma` to `media-name.md` in content library.

Steps:

1. Run, `python3 PodcastHelper/discover.py --media-root /path/to/content-library/` to build media sidecar.
2. Search and replace, `media-name.mp3` to `media-name.md` in any wikilink references. Do in VsCode with up to date repo.
3. Move all media files into a new media device. Best done on new external drive, rather than merging. Need to be able to verify.
   1. Can be done with Adobe Bridge, backing up while moving files. Work through one media type at a time.
4. Run, `python3 PodcastHelper/discover.py --media-root /path/to/new-media/` to build catalog. Compare results.
5. Once all the media is on the new device, then media can be purged from the content library. Including removing it from the repo.
6. The new media device can be merged with another media device after verifying you got all the files. Use a tool that would syncronize the media cache, then merge. (Pending Feature)
7. END

## Configuration

- `environment`, Are you running in WSL, Local, or K8S?
- `mediaRoot`, Where do podcast media files life? Audio and video in the same tree. Typically in date subdirectories like "YYYYMMDD" or "YYYY-MM-DD", as imported by Adobe Bridge, Adobe Lightroom, or other media management.
- `obsidianRoot`, Where does your Obsidian or markdown notes life? Used to audit media against what has been published.
- `minDuration`, How many minutes in seconds is the smallest media duration to be considered podcast?

/EOF/
