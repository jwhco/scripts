# Build Podcast Syndication Sidecar

## Purpose

- Transform `type: Podcast` markdown sidecar content into `type: Syndication` files with YAML front matter. Extracting from the original as much detail to reduce manual editing.
- Be able to refresh existing `type: Syndication` for matching `permalink:` to centralize map for future analysis and auditing of show notes.
  - There will be one `type: Syndication` sidecar per original `type: Podcast` episode sidecar. 
- Show notes are critical to provide a map of content for audio and video podcast episodes. As well as to highlight key points, map Named Entity Recognition (NER) for overall topical context of episodes. 
  - The NER mapping is in the public representation of episodes both in podcast description and show note landing page. 
  - Syndication sidecar points to where these descriptions might exist. As well as podcast episode syndication locations to reference from the show notes.
  - Descriptions are not part of the YAML front matter and beyond the scope of this script. This script is about URL related pointers to platforms where this text may exist.
- Be able to determine which podcast episodes are syndicated where on third-party platforms. I'll be able to determine to determine which podcasts that are missing show notes.
- Help focus publishing on the original post, while tracking is derived or extracted from usage.
	- The `type: Syndication` file can also be read later to create HTML snippets used in show notes.
	- Everything about this is writing the show notes faster. Being able to store complete episodes in both the public sphere and content library.

## Usage

From the Obsidian vault root:

```bash
python3 build-podcast-syndication.py --catalog {CATALOG} --channel {CHANNEL} --limit {LIMIT}
```


Where:
- `--catalog` limits processing to sidecars `type: Podcast` with the catalog value indicated in YAML front matter.
- `--channel` limits processing to sidecars `type: Podcast` with channel as value indicated in YAML front matter.
- `--limit` only processes that number of `type: Podcast` looking for matching `type: Syndication`. So reach in that amount, then process.
- `--yaml-type` defaults to `Podcast`, so sidecar creation processes only documents whose YAML `type` is exactly `Podcast`. Set it to `Syndication` to list existing syndication permalinks.
- `--platform` looks specifically at a single platform mention in `type: Podcast` to make sure `type: Syndication` exists. 
  - The platform name will narrow the scope of reads on `type: Podcast` episode sidecars. Everything else processes the same.
  - If used with `--dry-run` then it reports filenames with full path sutible for clicking in VsCode terminal.
- `--audit` modifier is making sure there is one syndication sidecar for every podcast episode, that the `canonical` in the `type: Syndication` matches the `permalink` in the `type: Podcast`, and that `channel` + `catalog` values match between two sidecars.
- `--dry-run` means don't write anything to disk. Present a simple report to the standard out. List at minimum `type: Podcast` `permalink` missing a syndication sidecar.

Notes:

- After determining if in the Obsidian root, or some other repo of markdown files, use multiple processors to finish work quickly.
  - Use multiple processors for reading, assemble tables in memory using *pandas* then write in a single stream. 
    - Write in batch rather than parallel.
  - Workers are dividing up the analysis after reading in files or cache to determine YAML front matter.
  - Use a means of queing for writes, building a few sidecars at a time, then writing them as to be memory aware.
  - Avoid duplicate creation, partial updates, and writing too many files at one time. Write in the same folder where the `type: Podcast` sidecar was found.

- Scan all documents with the YAML front matter `type: Podcast` as well as `type: Syndication` to build index on key `permalink:` to file in blanks.
- The `platform:` in `type: Podcast` will determine primary hosting locations. Any mention of known podcast syndication locations in URLs will highlight possible syndication.
- Address possible in description mention of related content, likely to be hosted on the same platform primary to the podcast episode. Likely identified by the same domains.

## Issues

- The script isn't looking for syndication beyond the basics. Needs to understand mapping especially where a third-party uses the same episode ID.

- Use some kind of index to find permalinks, rather than searching every file on local disk. The cache mechanism comes from `get-permalink-by-type.py` libraries.
- It is possible for both a `platform` YouTube and Spreaker to have the same show notes page. 
  - That's because Spreaker can syndicate to YouTube. Or could be the audio on a headless video.
  - If this is the case, a modified native upload of the audio in video format to YouTube has it's own syndication sidecar.
  - If the audio only version syndicates without modification from Spreaker to YouTube, then only one syndication sidecar for Spreaker original.

## Specifications

- Maintain the parity between different types YAML front matter elements in sidecars, as well as identify errors in relationships.
  - For example, if the `channel: ABR` doesn't have a matching domain `adbriefing.co.uk` in the `permalink` for a `type: Syndication` sidecar, then there is an error. The field could be blank, then no error.
    - `channel`, `domain`
    - ISR, `insidestrategicrelations.com`
    - SWS, `sustainablewealthsecrets.com`
    - PHM, `prosperityhomestead.org`
    - CEP, `commercialelectricalprofits.com`
    - FMD, `jwhco.com`
- Reporting of errors is to standard error, simple single line string that facilitates making a correction. Standard errors may include:
  - "Channel domain mismatch."
  - "No link for identified platform."
  - "Missing permalink or canonical."
- When refreshing YAML front matter in `type: Syndication` sidecar markdown, do not overwrite existing values that may have been manually edited. 
  - Only fill in the blanks. 
  - Idenify any conflicts.


- No network access is required. Assuming URLs in fields are accureate, not scanning remote pages to check for good link or certain text.
  - No need to rate limit because the URL will be treated like text and not used to access any networking.


- There will be ONE syndication sidecar per every podcast episode. A single unique podcast episode is represented by a `type: Podcast` sidecar `permalink` defined in the YAML front matter.

- Find a `type: Podcast` sidecar, pull `permalink` from YAML front matter, then use that `permalink` to find a `type: Syndication` file containing the value string.
  - These two sidecar markdown files are a pair. If more than one `type: Syndication` is found, then error "Duplicate syndication sidecar."
  - The `type: Podcast` `permalink` will be `type: Syndication` `canonical` in a complete set representing episode original and third-party syndication locations.
  - The `type: Syndication` `permalink` will need to be manually determined. Leave blank in the created file. That would have to be determined by a human operator.
  - The cache file may already include the `type: Podcast` YAML front matter necessary to find and populate `type: Syndication` sidecars.

- Because each `platform` has it's own YAML value in the `type: Syndication` sidecar, there will NOT be multiple third-party domains in a single pointer to third-party hosting.
  - These domains will match on the YAML labels for platforms, then be checked in the URL they contain.
  - These domain and platform checks prevent shortened links, or obviously broken links from existing.
  - If there is no match, then print an error, "Domain and Platform mismatch."


- Do not use `null` or other placeholder values in YAML front matter created for `type: Syndication` sidebar.
- Make sure YAML front matter is written accurately, use a Python `yaml` related package. Make sure syntax is within the YAML standard.

### Format of Spreaker URL

- The `platform: Spreaker` link contains an episode ID. That ID is used when referencing `spreaker: {SpreakerID}` in the `type: Syndication` sidecar.
  - Example, for permalink `https://www.spreaker.com/episode/49780953`, the `{SpreakerID}` is `spreaker: 49780953` as displayed in `type: Syndication` sidecar YAML front matter.
  - Example, for permalink `https://www.spreaker.com/episode/one-exercise-that-guarantees-better-copy-conversion--53412860` the `{SpreakerID}` is `spreaker: 53412860` as displayed in `type: Syndication` sidecar YAML front matter.
  - When the Podcast `permalink` is the show's own notes page, extract the ID from its Spreaker `download` URL, such as `https://api.spreaker.com/download/episode/56980702/episode.mp3`. Keep the Podcast permalink as the Syndication `canonical`.
- The command line `--yaml-type: Podcast --platform Spreaker --audit` will find all `https://www.spreaker.com/` URL references to extract the episode ID. 
  - Then use the episode ID to determine if there is a `type: Podcast` markdown sidecar for that episode. 
  - If there is no `type: Podcast` markdown sidecar for the episode, then print to standard error "Spreaker episode `{SpreakerID}` file not found."

## Requirements

- Every podcast has a sidecar markdown file capturing metadata about the episode. 
  - The YAML front matter `type: Podcast` represents the episode publication, descriptions, and keywords. 
    - It will not have a `canonical` value as the original location URL is in the `permalink` YAML value.
  - The YAML front matter `type: Syndication` represents all the places that original podcast is also presented.
  - It is possible the `permalink` representing a show location in the `type: Podcast` sidecar may exist in other types of documents.
  - It is possible for the `permalink` in the `type: Syndication` to exist in other types of documents, but won't be the same as the `canonical` URL.
  - Running the command `build-podcast-syndication.py --platform Spreaker` then it will look for `type: Podcast` documents with the `platform: Spreaker` and thereby the `permalink` domain is going to include `spreaker.com` for it to be correct. Anything else is a type match error.
    - The `type: Podcast` with `platform` containing "Spreaker" is the source for `permalink` to do the `type: Syndication` match.

- If script has an `--update` or `--refresh` function, then library script interactions for the cache file at `.tidyobsidien/url-inventory.csv` located in the root of the Obsidian vault.
  - Make sure this cache is always updated the same way for all scripts in this tool set that might use it. 
  - Include a `--dry-run` command line argument to see what might be changed. Combine with `--limit n` to do a small test to see a few results.
  - The `--refresh` command line option only updates fields that are blank. If the field already has a value, but it is different, then report "Field contains value conflict."
  - Read the cache on load, use it to determine what needs to be found on disk. Write new information from cache on completion.

- When updating `type: Syndication` pull from YAML front matter values `channel`, `catalog`, `platform`, and `tags` for consistent mapping.
- If "Spreaker" then domain will contain `spreaker.com`, where `Apple Podcast` will contain domain `podcasts.apple.com` with YAML variable `applepodcast:` with URL as value.
  - Have a table in the front of script to track label relationships according to platforms.
    - `platform`, `domain`, `yaml`
    - Rumble, `rumble.com`, `rumble:`
    - Spotify, `spotify.com`, `spotify:`
    - Odysee, `odysee.com`, `odysee:`
    - Podcast Addict, `podcastaddict.com`, `podcastaddict:`
  - Make this easy to update by the users so the script can stay up to date as podcast syndication changes.
- Use the `.tidyobsidian/url-inventory.csv` cache when possible to find documents that may contain details necessary to create `type: Syndication` sidecar documents.
  - Still have the ability to find on disk additional permalinks according to the `--yaml-type` command line argument.
- The cache is an inventory aid, not proof that a syndication sidecar exists. Read current Markdown YAML front matter from disk and only consider a matching `type: Syndication` document with the same `canonical` to be an existing sidecar. This allows manual changes and files not represented in the cache to be respected.
- Must be able to refresh existing `type: Syndication` materials or at least identify which ones are out of date. 
- use of parallel scanning when reading materials, updating mapping, or disk intense work. use multiprocessing when ever possible.
- Use of some kind of hash table to prevent duplicate syndication sidecars, or the same `canonical` representing the original podcast epsidoe (but only in a single syndication map.)
- There will be a `type: Syndication` for every `type: Podcast` episode. Be able to audit this parity without modifying disk, pointing out what is missing by count and list with `--audit` command line argument.
- The YouTube syndication is indicated with a `youtube: {SLUG}` in YAML front matter across `type: Podcast` sidecars. 
- There are podcast sidecars that represent syndicated content, so `--platform Spreaker` command line will identify which `platform` in `type: Podcast` and place it in  `canonical` in the `type: Syndication` episode sidecar.

- The primary `permalink` location for the `type: Syndication` will be in parity with `channel: ABR` and domain `adbriefing.co.uk` and so on.
  - Provide a table in the script to maintain the parity between `channel` and `permalink` domains.

- If the `--yaml-type` command line argument says "Podcast", then the script will NOT look at any other type of sidecar YAML front matter. 
  - The `--yaml-type Podcast` is the default value. The purpose of this script is to create syndication sidecars for podcast episodes.
  - For the markdown repository (Obsidian vault) the only thing representing a podcast episode is document `type: Podcast`. 
  - When searching for files, the YAML front matter `type` is always part of how files are filtered.


- Filenames of any created `type: Syndication` files will include the zettelkasten unique identifier plus keyword phrase. Assign right before write, only writing one file at a time.
  - Create the zettelkasten unique identifier of `YYYYMMDDhhmm` or `YYYYMMDDnnnn` to prevent duplicates.
  - Carry over the three work keyword phrase from the `type: Podcast` sidecar.
  - No need to create a `type: Syndication` sidecar if one already exists no matter what name it may have.
  - Find the existing `type: Syndication` files by looking at front matter for markdown that matches the `permalink` identified in a `type: Podcast` sidecar.

### Scan Specific Syndication

- It is know that a Spreaker podcast episode can end up on Apple Podcast, Spotify, and other channels.
	- For known podcast syndication, loop through each to check for the episode identification.
	- Extract third-party URLs to post to syndication sidecar, have some kind of template to present consistent URLs.
- In later version a search can be made of the internet to find the exact title match, then print to screen platform links.

### Updating Syndication Sidecar

- How to update a `type: Syndication` sidecar from evidence in the overall content library.
	- The approach is to search for a known `type: Podcast` and `platform` combination to then find references in all other content.
	- Sometimes the `type: Podcast` sidecar contains mention of the same episode on another platform.
	- The `spreaker: {ID}` and `youtube: {ID}` are the most consistent source references of a podcast episode that may be syndicated.

- If the user is running `--yaml-type Podcast --platform YouTube --update` they want to figure out where "YouTube" content is being syndicated.
    - That would mean looking up the YouTube episode ID in `type: Podcast` sidecars to see if any other platform is mentioned.
        - platform, permalink, episodeID
        - YouTube, `https://youtu.be/bmnSig0YRZs`, `bmnSig0YRZs`
        - YouTube, `https://www.youtube.com/watch?v=kUNFhQFrtjo`, `kUNFhQFrtjo`
        - Odysee, `https://odysee.com/@ProsperityHomestead:e/immediately_after_land_clearing:1`, `immediately_after_land_clearing:1`
    - Typically `platform: YouTube` syndicates to Odysee, BitChute, and Rumble. The `platform: Odysee` contains the YouTube episode ID.


### Type Syndication YAML Front Matter

The following is an example of the YAML front matter for a syndication related markdown sidecar. The `tags` come from the `type: Podcast` original.


```yaml
tags:
  - organic-farming
  - organic-waste
  - animal-manure
author: Justin Hitt
date: 2026-10-26
type: Syndication
platform:
  - YouTube
  - Rumble
youtube: shgRvqyAlHc
canonical: https://youtu.be/shgRvqyAlHc
rumble: https://rumble.com/v111boe-the-value-of-manure-on-small-farms-for-organic-gardening.html
permalink: 
status: S1-Draft
workflow: Pending
channel: PHM
```

Where:

- `date` represents date of sidecar creation.
- `author`, `tags`, `channel`, and `catalog` are carried over from the `type: Podcast` sidecar.
- `status: S1-Draft` and `workflow: Pending` are defaults for files created, yet not changed on refreshes.


Notes: 

- The syndication file represents where an original podcast episode may already be presented on third-party websites. 

- For example, `platform: YouTube` content syndicates to Rumble and Bitchute. The syndication sidecare YAML front matter will capture this relationship.
- When the source has multiple `catalog` codes, then post them to YAML front matter as list, not comma seperated.

### Type Podcast YAML Front Matter

Script will READ the `type: Podcast` YAML front matter here for reference. Not all values will be used by this script, but this is typically what it will look like.

```yaml
tags:
    - copywriting-tips
    - discovery-call
author: Justin Hitt
date: 2023-09-28
created:
published:
updated:

type: Podcast
channel: ABR
catalog:
platform: Spreaker
episode:
duration: 18:55
permalink: https://www.adbriefing.co.uk/how-freelance-copywriters-handle-the-hiring-interview/
download: https://api.spreaker.com/download/episode/56980702/how_to_handle_the_hiring_interview.mp3
title: How To Handle The Hiring Interview
```

- When `type: Podcast` YAML front matter has `utm_source` and `utm_campaign`, carry them over to `type: Syndication` YAML front matter. 

### Universal YAML Value Definitions

- `permalink`, when `type: Podcast` represents where the podcast episode was published.
- `permalink` when `type: Syndication` represents the show notes location, and `canonical` where the podcast episode was originally published.
- The `platform` in all cases represent the third-party platform where media is hosted. When `type: Podcast` there will be fewer, when `type: Syndication` there will be many.
  - Each `platform` is known, such as Spreaker, Rumble, BitChute, Apple Podcast, Audible, and so on.
- `canonical` represents the primary original source of a show notes when in `type: Syndication` and referenced as `permalink` when in `type: Podcast` sidecar.


## User Story

### Discover Short Batch of Syndication Sidecars for Manual Editing

- A channel manager published a handful of new podcast episodes. Creating a podcast markdown sidecar with YAML front matter.
- User wants to update syndication sidecar markdown for the "ABR" channel for podcass hosted at "Spreaker", just 100 episodes.
  - From the Obsidian vault, `python3 ../scripts/PodcastHelper/build-podcast-syndication.py --platform Spreaker --limit 100 --channel ABR`
  - This will only look at podcast episodes for the "PHM" podcast, on the platform "Spreaker", only scanning 100 podcast sidecars.
- If the total inventory of podcast sidecars is 1000, the first 100 with this criteria will be scanned. Due to formatting less than 100 might get produced.
- It is possible that no syndication sidecars are produced because they may already exist. The same time will be taken doing the scanning.

### Syndication Sidecar Refresh Before Prompting Third-Party

- A podcast channel manager is working with YouTube content, specifically for the SWS channel. Determine third party hosting.
	- They want to refresh the syndication related sidecar markdown before writing show notes.
	- Run, `python3 ../scripts/PodcastHelper/build-podcast-syndication.py --yaml-type Podcast --platform YouTube --channel SWS` focuses on podcast markdown for YouTube content.
	- The script cans all `type: Podcast` sidecars, however, only processes those related to the specific channel.
	- The `type: Syndication` sidecars are created for any podcast that doesn't already have one. 
- Updates are made if new context is added the the content repository. Third-party syndication locations need to be defined in notes.
- Once syndication files are created, the original reference to third-party sites can be removed from notes.
	- These details would only remain if a podcast episode description was changed on a third-party syndication site.
	- If descriptions or link coding is changed, then have a `type: Podcast` markdown sidecar for that platform to hold the modified description.
	- That third-party platform is still considered a syndication of the original podcast episode.
- Extract from syndication sidecars to create pointers on show notes, or get links for promoting on a specific platform.

/EOF/