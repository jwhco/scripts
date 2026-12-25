---
tags:
- podcast-syndication
- podcast-publishing
- youtube-publishing
- podcast-content
- business-requirements
date: 2025-12-23
title: "YouTube Podcast Helper"
manager: Justin Hitt
author: Justin Hitt
status: S2-Review
---


#  Requirements for Podcast Helper -- BRD

## Summary

Support the finding and selection of YouTube content from media source directory. 

Speed up the upload (via third-party) of podcast duration media while maintaining metadata for tracking progress.

Make it easier to publish all relevant media and handling large files associated with podcast.

## Objectives

- Find podcast duration files, flag them with sidecar, then be able to export them to media for uploading.
- Once uploaded to YouTube use sidecar to track permalink to later use for AI description generation.
- Feed published videos to Fabric for description, meta, and social media generation. Thumbnail description.

## Scope

- Focus on "from laptop to published" workflow. Get initial ingested content ready to upload then create metadata.
- Don't create final descriptions. Only background necessary to write descriptions. Use Obsidian for final.
- Try to speed up process, gathering as much support details as possible with some search optimization.
- Use AI to extract transcripts, write summaries, and initial social posts. Enough to manually finalize.
- For every podcast, have five clips, ten social media, and two thumbnails. Have the script do the majority of the heavy lifting. When possible set up the use of specialized platforms. 
  - Including manifests and moving files to drives and folders. For example, finding candidates then dropping them in Google Drive to kick off automation in the cloud.
- In the case of select podcasts, convert video to audio based on the sidecar designation. Use sidecar as configuration. Try to make these one command to process a batch, or do files individually.
- When possible work from the index rather than scanning the entire hard drive. If the user can quickly identify podcast episodes not yet published, they can start those uploads while working on everything else.

## Requirements

- Prefer an available media-cache or episode-cache for reporting, filtering, and lookups. Do not scan a root or reread files whose required data is already available in cache.
  - Read source files only to resolve a cache miss or missing required value, and update the applicable cache when appropriate. Cache age alone must not cause an automatic scan.
  - When a command supports `--refresh`, it must read the relevant source files even when the cache is available, update the applicable cache, and then produce the result. Refresh is scoped to the command's selected roots and records.
  - A discovery command may scan for files not yet indexed because filesystem discovery is its explicit purpose. A report or lookup must not silently perform that scan.

- These tools aren't there to replace podcast development platforms like Descript, CastMagic, and such. It is to handle a local content and media libraries.
  - When a podcaster has a library of materials, how to find content ready to become an episode. Then how to keep track of back catalog elements for monetization.
  - When publishing, scripts manage the local copies of transcripts and promotions connecting podcast episodes to product offers.
  - The script stitch together outputs from many tools, as well as setting up inputs for the tools your team is using. And if you change tools, still fill in blanks.
  - Everything is tool agnostic, focusing on getting episodes produced, published, and promoted. Not for the sake of publishing the podcast, but producing clients.

- From a command with the filename as an argument, be able to determine the current state of such file.
  - Run, `status.py PXL_20260502_205946957.md` has a media markdown sidecar, because it exists the media is discovered.
  - Run, `status.py PXL_20260502_205946957.mp4` has a digital media file, if no sidecar exists, then discovery is needed. 
  - Run, `status.py PXL_20260502_205946957` without an extension needs to find the media file, sidecar, and can search a content library.
    - If found in a content library as a task then it is likely uploaded to third-party hosting, but not yet published.
    - If found in a `type: Podcast` markdown, then that media is `Unlisted` or published. That complete key stages.
  - The command line argument can be used with `--content-root` to determine where content is located.
    - The `--content-root` is options, as not every option needs it. Could be assumed as local directory.
    - Or with `--media-root` to find media cache file and related media files. 
  - Report would list,
    - Media file,
    - Media sidecar,
    - Podcast task,
    - Podcast sidecar,
  - A simple status report would look like linux boot. If the file exists, or other related tests are good, then a green "OK" would be printed.

- If a file mentioned in cache doesn't exist, then skip it. Some podcast episodes don't end up remaining in the media root.

- Use different scripts, so steps can be taken manually. Each script has a specific single purpose. All scripts read-write the sidecar following the same specifications.

- All reports have context under VsCode terminal. A mention of media file, or markdown sidecar will be Ctrl-clickable to open. Use relative path so it may also work in Obsidian or Zettlr.
- Use different sidecar files to represent workflow. Like Proposal --> Segement --> Description --> Transcript --> Promotion.

### Sidecar As State Reference


- Video content recorded on Google Pixel 7a, stored in REPO by Adobe Bridge,
- Once videos are found, a sidecar is produced, and then audio conversion.
- After uploading to YouTube, Fabric extracts keynotes from the video. Add to sidecar.
- The sidecar becomes the baseline for headlines, show notes, and promotion.
- The sidecar is both a configuration file for that individual media, metadata, and show notes.
- Maintain a list in the root directory of the media folder with the full path of podcast candidates.
- Every modification of the sidecar file updates the YAML front matter `updated: ` with the date `YYYY-MM-DD` format of the current date.
- The sidecar tracks parts, if the video is good for the audio podcast, and dates of activity. Use JSON front matter.
- The index needs to be a CSV that is edited rather than rebuilt. Once initialized, it is used to keep track of progress.
  - Especially if the script is running on multiple machines. A use case is to kick off the script on shared storage.
  - Maintain the base name of each source file, use it to derive sidecar and audio files.
  - Place flags to know the date certain modifications were made. Track workflow in the index and sidecar.
  - Be able to rebuild the index with the sidecar files. Never modify the index manually; it's a reference.
- When editing the sidecar, use Markdown to change out sections. For example, after a transcript is downloaded, it is put in the sidecar, or saved in a directory as `{BASENAME}_transcript.md`, then flagged as complete in the sidecar. 


### Building Cross-Script Inventory Index

- The media-cache goes with the media device or library, as well as syncronized with an episode-cache when a content library is defined.  
  - It isn't meant to be human-readable, it is a cache file for building sidecars. Maintain duration in minutes, reference file names, and use to allow multiple system processing. 
  - The index is updated with all available scripts, as well as read. Placing it in the media home directory is best. Use the same index file for all `PodcastHelper` scripts, based on root of media folder.
    - The goal is to make this index portable. In case media is on an external drive. This way drive can be plugged in, index read, and media found quickly.
  - Headers include `path` which is root directory of media, `media` which is filename of media, `minutes` which is duration, `sidecar` which is the filename of the sidecar. Finally include `date` which is recording date derived from the filename.
  - Include a `status` column that is updated when `filename` is found in `--content-root` markdown files. When the filename is found, it pulls status from the note to populate the index.
- When searching on a `filename` from the index in the `--content-root`, where it is found in the body but not in the YAML front matter, then add to the front matter. What ever media filename being searched for gets adeed as `filename:` value.


### Portability of Helper Scripts

- Be able to run the script from inside the media folder, or from tools root. Be careful about where the work is being done, define paths in advance. 
  - Paths can also be defined from the command line, however, that is not as practical as by a configuration file.

- A script to determine if every `permalink` in an RSS feed is represented in a markdown notes repository. This could be used to audit WordPress sites or Podcast feeds.
- Scripts run under Make. This way, if sidecar or files exist, the work will be skipped.

### Update Podcast Source Indexes

- The `spreaker` and `youtube` YAML front matter in content markdown represent source of origination for most podcast episodes. If the `platform: Spreaker` and `permalink` exists, then `spreaker:` gets set from ID in the URL. Additional origination platforms can be added in a library.
    - If the `platform: YouTube` and `permalink` exists, then extract `youtube:` key from the YouTube URL `https://youtu.be/{KEYVALUE}`. This would be in the same source library with patterns.
    - If the `platform: Zoom Clips` and `permalink` exists, then extract `zoomclips:` key from URL in permalink. It is possible for a Zoom clip or meeting to be creation point of a podcast episode.
    - The reason these keys are there is to identify the origination point of content. Where the content was created so syndication coverage can be determined.
- User runs the `update-podcast-source-index.py` 

- All scripts have the same arguments, same modality for reading directories and each understand the format of the sidecar. Make the scripts work together like functions in a larger application.

- Scripts are multithreaded, allow multiple files to be opened, read, and written because sidecar files are seperate from the media files which are read-only.
- Use the media-cache as something that can be referenced to make it faster to find files on disk. Run a few operations, then write back to the cache file to avoid data loss. 
- A lot of the YAML frontmatter can be stored in this dataframe or chunks as scripts are processing. Try to be memory efficient, while reducing the number of read writes on disk.
- The `discover.py` creates a media-cache, and `inventory.py` creates the episode-cache. From there all other tools can change, add, and flag rows to be deleted.
  - When the discovery or inventory does a syncronization (i.e. both `--media-root` and `--content-root` is specified) then records for deletion are reconciled.
  - Because each media device is assigned a media ID. A reconcile can happen during a syncronization adding to media metadata cached in the episode-cache.

## Stakeholders

- Subject-matter expert,
- YouTube platform,
- Channel manager,
- Channel subscriber,

## Constraints

- Bulk uploads need to be done on-site with high upload speeds using external media.
- Storage location for media is located on laptop hosted on external drive. NAS would be better.
- Need Kubernetes cluster running Fabric deployment and recipes. Access for analysis. If Fabric is slow batching may not be an option.
- Limited AI credits, while bulk finding of podcasts is good, processing by AI may need to be on a case by case basis. Limit initial inputs and outputs to single file.
  - This might be done by digesting materials with the script, then using sidecar to narrow focus of what might be given to AI to ingest.
- All commands have a `--limit` option to quit after the first X changes. That way scripts can be tested faster, they won't run for hours, and less impact on resources. Works like SQL LIMIT option.
- Podcasts may be uploaded out of order, or get out of sync with supporting documents. Make sure side-car include the base name of the media file.
- Video files typically don't have EXIF specific data. Python can pull EXIF from images and audio, but something else will be needed for video. 
  - To reach from image and audio, use Python `Pillow` for EXIF data.
- Metadata is not always accurate. For video date creation, it will need to be combination of file, metadata, and comparison with local assets. If there is an image in the same directory, then EXIF from that image may help too.

/EOF/
