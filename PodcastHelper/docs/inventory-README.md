# Inventory - List Eligible Media

## Purpose

- Find media that is eligible (by length) to be podcast episodes. Extract details about them to put in a media sidecar. Data is coming from the media sidecar.
- Use the media sidecar to capture `channel`, `tags`, `duration`, and other details necessary to determine what needs to be uploaded.
- After uploading to Spreaker or YouTube, the media sidecar provides cut-n-paste YAML front matter as well as highlights of the podcast found during discovery.

## Specification

- `--published true` selects media with a `published` date in the media sidecar or in a matching episode-cache record. `--published false` selects media with no published date in either source. The published value comes from YAML front matter; a valid `YYYY-MM-DD` date means published, while null or an empty value means unpublished.
- Episode-cache publication dates are associated to media by matching its filename against the episode record's `filename`, `media_path`, or `media_label` value. Refresh the episode cache after changing content sidecar front matter.
- A `published` date copied into the episode cache is sourced from that episode sidecar's YAML front matter; `Yes`/`No` strings are not publication dates.
- The `Published` output column contains the date, or is blank when neither source has a date.

### Optimize To Minimize Scanning Filesystem

- Prefer the media-cache and, when `--content-root` is supplied, the episode-cache for reporting and filtering. Do not walk either root or reread cache-covered sidecars during an ordinary inventory.
- If a required value is missing from a cache, read only the relevant source file(s) and update the applicable cache when appropriate. Cache age alone does not make an entry stale or trigger a scan.
- `--refresh` is the explicit opt-in to read relevant files from disk even when cache entries are available. Update the applicable cache from those files before producing the report.
- For example, `python3 PodcastHelper/inventory.py --media-root /mnt/f/Media/ --channel CEP --refresh` refreshes relevant media-sidecar data before reporting. When `--content-root` is also supplied, refresh the relevant episode-sidecar data as well.
- Refresh is limited to the roots and records relevant to the requested inventory; a full discovery of unindexed media remains the responsibility of `discover.py`.

### Command Line Arguments

- `--media-only` reports a list of filenames with relative path to the `--media-root` location. Nothing else.
- `--sidecar-only` reports a list of filenames with relative path to `--media-root` location. Nothing else.
- `--refresh` reads relevant source files and updates the applicable cache before reporting, even when cache entries are available.
- `--channel`
- `--catalog`
- `--published true|false` filters by the presence of a published date in media-sidecar YAML or a matching episode-cache record. Requires both `--media-root` and `--content-root`.
- `--yaml-type TYPE` filters content-root episode sidecars by front-matter `type`. It may be repeated. Without it, inventory uses `Podcast`, `Webinar`, and `Training`; `Proposal` and `Transcript` are excluded.
- Inventory reads Markdown line-by-line only through the closing YAML front-matter delimiter and parses that section with `yaml.safe_load()`. It does not read the Markdown body for inventory comparisons. Malformed front matter is reported and skipped rather than treated as empty metadata.
- Content-root discovery processes only `.md` and `.markdown` files. It skips hidden directories, directories whose names contain `Template` (including `Templates`), and Markdown filenames containing `Template`.



### YAML Front Matter

- `published`, date "YYYY-MM-DD" represented when podcast episode was published. This value syncs back to the media `filename` as indicated in the episode sidecar.
- `created`, date "YYYY-MM-DD" represents the media creation date derived by the filename, or otherwise in the media sidecar. This value syncs to the episode sidecar representing with the raw media, matching `filename` was created.
- `filename`, represents the filename of media being presented as podcast. The `filename` value exists in both the media and episode sidecar.
- `updated`, date "YYYY-MM-DD" is automatically updated when any value in the file is modified for media sidecar. And `updated` with date in the episode sidecar when any change is made to a published episode.
- `channel`, represents the brand or website channel.
- `catalog`, represents the project where the media belongs.


Notes:

- Syncronization is done by the tool mentioning both `--media-root` and `--content-root` which also uses a value that syncronizes.
- When the value is read, it is syncronized between the two media and episode cache. These updates give preference to the source.
- These syncronizations an be done by calling a media-cache or episode-cache script library. Typically triggered by a new value found in a media or episode sidecar.
  
## Requirements

- To find show notes for a podcast episode, look at the `type: Syndication` yaml `canonical` in the whole markdown `type: Post` and `platform: WordPress` then grab yaml `permalink` to update syndication sidebar.
  - Show notes typically contain a subheader with any one of these terms like "Chapters", "Mentioned", and "Takeways".


- Report on episodes in inventory via the episode-cache when only the `--content-root` is provided as a command line argument.
  - Run, `python3 PodcastHelper/inventory.py --content-root /mnt/c/Users/hittj/Github/obsidian/ --limit 100` to show the first 100 episode sidecars.
  - If there is nothing in the cache, then nothing returns. 
  - Run, `python3 PodcastHelper/inventory.py --content-root /mnt/c/Users/hittj/Github/obsidian/ --limit 100 --refresh` to build.
    - To refresh only Podcast records, run `python3 PodcastHelper/inventory.py --content-root /mnt/c/Users/hittj/Github/obsidian/ --limit 10 --refresh --yaml-type Podcast`.

- All media sidecars are Markdown with YAML front matter. Do everything possible to write compliant markdown and YAML front matter.

- Command line argument `--media-only` to print only the filename to standard output. Or `--sidecar-only` to print a list of sidecar files. 
  - Use this option to quickly see qualified podcast files to attend to. Reduces the details printed to screen.

- A `--random` and `-limit N` arguments so for any other option a shorter list of filenames comes back. This will faciliate a sprint or working session while reducing overwhelm for user.
  - The limit function in this case addresses how many filenames are printed to the screen, not what is written to index.
  - A `--limit` scopes the number of media side cars read with the desired filters, thereby reporting the same number of lines in reporting as the limit.
  - This use is for testing, or reporting on most recent synced videos. Using `--limit 10 --sort oldest` would show the *10 oldest media files.*
  - When you need to find something to publish, a `--sort oldest` would return oldest files, while a `--sort newest` would list most recent.

- If `filename` is put in the YAML front matter, then it will be easier to find in notes and sidecar files.
  - When the `filename` is found in the body of the `--content-root` notes file, but not in the YAML front matter, then write to YAML front matter if it doesn't already exist.
  - When reading files, provide some kind of status on the screen so I can tell if the script is running. 
    - When files are modified, mention that using standard output, then errors, use standard error. Progress is seperate of errors.

### To Find Unpublished Podcasts

- Determine the word count omitting subheads in the markdown `type: Podcast` episode sidecars. 
  - Short in order of smallest to largest. Those in the bottom quintile are likely to need updating.
  - Use a `--limit 10` to have a picklist. Check `permalink` to see if description hasn't been copied over.
- If the `type: Podcast` yaml is NOT `status: S4-Publish` or the `S4` or higher, then episode sidecar needs some work. Not likely published according to best practices.

### Clean Reporting Interface

- The media filename and sidecar both have the same name. Only the media sidecar can be edited under VsCode. When reporting, display the sidecar path relative to the selected root.
- The first column of reporting to standard output is the root-relative media-sidecar path followed by the duration of the media. The root path is not repeated in output or stored in either cache. The third column is a unique identifier for this device, if not available then leave it blank.
- Report details come out of the media cache in the `--media-root` directory, or the episode cache from `--content-root` if available on the command line.
  - If both `--media-root` and `--content-root` are mentioned, then extract from both media and episode cache.

### Inventory of Published or Unpublished Media

- The podcast episode will always be in a `type: Podcast`, `type: Webinar`, or `type: Training` markdown sidecar. Other content types, such as `Short`, are not included unless selected with `--yaml-type`. `Proposal` and `Transcript` are not episode inventory types.
- `published` in YAML front matter is a date (`YYYY-MM-DD`); null or an empty value means no published date.
- `--published true` includes a media item when its media-sidecar YAML or a matching episode-cache record contains a published date.
- `--published false` includes a media item when neither source contains a published date.
- Episode-cache records match media through their `filename`, `media_path`, or `media_label` fields. Refresh the episode cache after changing episode-sidecar metadata.

```sh
python3 PodcastHelper/inventory.py --published false --content-root /path/to/obsidian --media-root /path/to/media
```

- Omit `--published` to retain the default inventory output.

### Determine Sort Order On Command Line

- Allow a command line sort order, `--sort ` to include `oldest`, `newest`, `random`, and `alpha` which would be especially useful when screening media.
  - Also works with `--media-only` and `--sidecar-only` parameters.
- The `--random` is the same as `--sort random` and is always implemented after a `--limit` in processing. The limit always goes before the sort.

## Usage

### Identify Related Assets

- User wants to know which sidecars are available for a certain media file, existing sidecar, or by code. For each podcast episode there wil be a media, episode, and syndication sidecar. 
- Extract from each media and episode cache the names of each sidecar, note if any are missing, and current status.
- Run, `python3 PodcastHelper/inventory.py --catalog A1234B --media-only` to list media associated with podcast episodes. Reporting, "channel, catalog, media_filename, episode_permalink, syndication_canonical" 

### Extraction of Filenames

Print an inventory of available podcasts from media directory. Show only the filename.

```bash
python3 PodcastHelper/inventory.py --media-root /e/Media/ | awk -F' ' '{ print $1 }' | awk -F '/' '{ print $2 }'
```

If you are auditing media files, then pipe to `shuf -n 10` to see a few records. 

After you audit that sample, then you might as well do something else. When `inventory.py` can show unpublished, this works better.

## User Story

- User has already done a discovery, markdown sidecar files exist. Now they want to list certain files by status eligible to upload.
    - User runs script, it searches the `--media-root` then reports what is available to review.

 - A podcast channel manager wants to find new content, ready to publish for a specific channel. They have access to the media root and will be uploading files.
   - Run, `python3 PodcastHelper/inventory.py --media-root /mnt/e/Media/ --channel PHM --sort oldest --limit 10` 
   - When `--channel` is supplied, inventory reads the referenced media sidecar and lists only filenames whose `channel` value matches.
  



> Copyright 2026 [JWH Consolidated LLC](https://www.jwhco.com/?utm_source=repository&utm_medium=github.com&utm_content=inventory-podcast-helper) All rights reserved.

/EOF/
