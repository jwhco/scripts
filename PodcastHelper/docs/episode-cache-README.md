# Episode Cache -- Maintain content library sidecars


## Purpose

- To reduce file reads for finding episode and sydication sidecars, as well as transcript related content. Include channel, catalog, and date information as it is available.
- Be located in the `--content-root` under a `.podcasthelper/episode-cache.db` SQLite type database. Discovery is done with the `inventory.py` script.
- Improve mapping and reporting about podcast episodes from that particular working session. Because it does not get checked into Github the cache is machine specific.
- Speed up mapping between media related sidecars when available to episode and syndication related sidecar files in the content library. Uses `permalink`, `canonical`, and episode IDs as keys.
- Will be ignored by `.gitignore` to prevent out of sync issues because of change in workstation. Make it easy to rebuild with a `python3 PodcastHelper/episode-cache.py --rebuild` that triggers the `inventory.py` script.


- Access to routines is located in a shared library so all other scripts can access to add, remove, and change records in the episode cache. 
- The majority of tools will only modify records discovered at their specific stage from markdown sidecar files. The majority of building of the cache comes from `inventory.py` reading from `type: Podcast` and `type: Webinar` markdown sidecar files.

- Prefer the episode-cache for content-root reports, filters, and lookups whenever it is available. Do not walk the content root or reread sidecars whose required data is already cached.
- A cache miss may require reading the relevant source sidecar and updating the cache; cache age alone does not trigger a scan. 
  - When a command supports `--refresh`, it must read relevant source sidecars even when matching cache entries exist, update the episode-cache, and then report from the refreshed data.
- When both media-cache and episode-cache are available, use each for the records it owns and correlate them through shared identifiers. Do not rescan either root solely to reconcile the two caches.

- Documentation needs to be clear enough that third-party applications can use the episode cache. This will allow for status dashboards and future graphical reports.

- The episode-cache needs to be able to store the device, full path, media label, or some other value to know which media is available. 
    - In an environment with removable media, the content library may reference media that is on a different device or location. So if a script is looking for missing media, it won't find it because of the wrong `--media-root`.
    - Needs to address the fact that a USB drive on `/mnt/e/` today may be a different physical device tomorrow. There needs to be device label in the media cache that gets carried over to a filename label in episode cache.

- The episode-cache retains all the media-cache references so media can be looked up without access to specific devices. 
  - This gives the episode-cache a means to verify `filename` matches between media and episode sidecars.
  - The audit tools can use only the episode-cache to determine where the `filename` exists even when that device isn't available.

## Functional

- The episode-cache always had authority over episode sidecar related YAML front matter, and content related files. This includes `type: Transcript` and `type: Proposal` markdown sidecars. Items located in the `--content-root` directory.