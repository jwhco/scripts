# Deployment Plan

## Environment

- Runs in WSL or Native Linux machine with direct access to media files. As command line tools a headless machine is good.
- Needs high speed storage because podcast media is large gig. This can be external or network media. Read and write access.
- The following application  need to be available in the WSL or Native Linux environment.
  - Make
  - Python3
  - ffmpeg

- The user must always have access to the media files. Without this access there won't be a place to write media sidecars.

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