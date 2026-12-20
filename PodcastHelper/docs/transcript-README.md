# Transcript - Manipulating Verbatium Text

## Use Case

- Turn a transcript into headlines, description, show notes, and other podcast collaterial. Don't write the content, instead build the parts for human writer to choose from.
- A channel manager needs to work with copywriters, marketers, and principles to bring together content into podcast description, social media, show notes, and bounce backs for promotion.
- Use `python3 PodcastHelper/transcript.py --audit --channel ABR --missing` to specifically check for missing transcripts from content library.

## Requirements

- Be able to find transcripts from media filename, episode ID, platform, channel, or campaign. Determine if such file exists, show filename of sidecar in VsCode clickable format.
    - Use a `--audit` command line argument to show the matching sidecars, as well as date related details.
    - Use a `--missing` to determine which sidecars are not available for the specific episode. Use episode cache when possible.

- Download and format a transcript from YouTube or podcast episode. User provides a URL, the script looks for a transcript to download into a Markdown file. USE VIDIQ.
- When possible pull a transcript from a public presentation, rather than using local resources to build. Allow plug into a MCP or service to automate submission.  Sites like [Riverside](https://riverside.com/transcription), Adobe Podcast, [VidIQ YouTube Trascript Generator](https://vidiq.com/youtube-transcript-generator/), or [Discript](https://www.descript.com/) have better utility when producing podcasts. 

## User Story

### From Transcript to Promotional

- User downloads transcript with VIDIQ. Playing the text into a Markdown file.
- Use the `transcript.py /path/to/transcript.md --media-file PXL_20260426_200955198.mp4` to digest transcript into a podcast sidecar containing collateral.
- User opens podcast sidecar to see YAML front matter extracted from filename, short description, list of headlines, and related note reference to transcript note.

> Copyright 2026 [JWH Consolidated LLC](https://www.jwhco.com/?utm_source=repository&utm_medium=github.com&utm_content=transcript-podcast-helper) All rights reserved.

/EOF/

