# Deployment Plan

## Environment

- Runs in WSL or Native Linux machine with direct access to media files. As command line tools a headless machine is good.
    - The scripts don't care if it is a virtual environment or Kubernetes, which allows for client-server shared resources.
    - In a shared services environment a central media and content library can serve many different users. However, not all at the same time.
    - Best case some kind of backend version control system is managing markdown sidecar files, while cache remains local to the user or device.
- Needs high speed storage because podcast media is large gig. This can be external or network media. Read and write access.
- The following application  need to be available in the WSL or Native Linux environment.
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

### Find And Audit Media Directory

Purpose:

- Determine which media is eligible to produce podcast.
- Determine which media is already published and not.

Steps:

1. Run, `python3 PodcastHelper/discovery.py --media-root /mnt/e/Media/` to inventory. This builds the `index.csv` file and sidecars.
   1. Determines what is eligible by searching the media root.
   2. Doesn't know anything about the content library.
2. Run, `python3 PodcastHelper/inventory.py --media-root /mnt/e/Media/ --channel PHM` to report what is eligible.
   1. Script also works sitting in the `--content-root` directory.
   2. Reports podcast media eligible for publication.
   3. Use the media sidecar in media root to track details,
3. To find media, search the media `filename` from the media root,
   1. Watch the video start to determine which `channel` to post,
      1. Capture `channel` in YAML front matter,
      2. Bullet point what is happening in the video.
   2. Upload everything that is mentioned as `Unlisted` if YouTube.
      1.  Unpublished if Spreaker.
4.  Update sidecar so eligible videos can be found in the future.
5. END

This queues up unpublished materials to be processed.

### From Podcast Episode to Syndication Sidecar

Purpose:

- The syndication sidecar identifies where a podcast episode is hosted on a third-party platform. Helps document content reuse, or where descriptions might need updated.

Steps:

1. Run, `python3 PodcastHelper/build-podcast-syndication.py --yaml-type Podcast --limit 100` to extract podcast episodes into syndication sidecar.
2. END

If ran in the Obsidian vault (or content library) the markdown syndication sidecars will be stored in the same directory as the podcast episode was found.

### Exporting Podcast Length Media

1. Make sure media directory is online,
2. Make sure export media attached,
3. Run `discovery.py` to find podcasts from media directory,
4. Run `export.py` to push to external media,
5. Provide a report to user,
6. END

## Rollback

- Backing out of any changes is done in GitHub.
- Each command needs a reset or check option.
- Sidcars need structure to be modified.

## Configuration

- `environment`, Are you running in WSL, Local, or K8S?
- `mediaRoot`, Where do podcast media files life? Audio and video in the same tree. Typically in date subdirectories like "YYYYMMDD" or "YYYY-MM-DD", as imported by Adobe Bridge, Adobe Lightroom, or other media management.
- `obsidianRoot`, Where does your Obsidian or markdown notes life? Used to audit media against what has been published.
- `minDuration`, How many minutes in seconds is the smallest media duration to be considered podcast?

/EOF/
