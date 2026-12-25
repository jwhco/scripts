# Media Cache Specification


## Purpose

- Define the shared media cache mechanism for the Podcast Helper tool. 
- Consistently store and access details about media with cache in media root.
- A portable way to know what is on a large disk without reading all the files.

## Functional

- A `media-cache.py` script is used for cache maintainance and integrity checking only.
  - Maintainance includes compacting, reindexing, and removing specific records. Use `--check-maintain` CLI argument.
  - Integrity checking includes determining if media metadata is incoded correctly.  Use `--check-integrity` CLI argument.


- When writing in other documentation, the media cache will be described as such. Media cache, or `media-cache`, or `media index` are all the same.

- The goal is save concurrent reads, proper locking for writing. Some kind of queing mechanism for writes.
- Zero start up load. There are tens of thousands of markdown sidecar and media files.
- Incremental changes when possible, write changes to the media cache rather than keeping all records in memory.
- Fast string filtering build into reading of media cache. Streamline comparaisons and finds in the record set.
- Maintain compact storage with very few external dependencies. Store YAML fields without taking up a lot of space.

### Syncronize Media Cache

- Roll up all media cache files into a central one under `--content-root` so offline filename searches can be done. Answering the question, "Where is `media-filename.mp4` or the files related to `episode-sidecar.md` located?"
- Some checks would be limited to the physical files on the media device available in the `--media-root` specification. If the script needs to access the physical file like in `discover.py` discovery.
- Avoid the overhead of updating media caches in two locations. Write primarily in the one that is a local media library. If the media library is on a shared drive, then write to the media cache in the content library.
- On the first access of a media cache, then sync between the content library media cache and device media cache. Flag any records to delete, handle those first. 
- On the last write to a media cache, syncronize from the local `--media-root` cache to the content library cache. Using date fields to determine freshness.
- Any cache rebuilds will require both `--media-root` and `--content-cache` to be defined. Because the reboot can use the syncronization to get the latest versions of everything that may not be on the media library device available at the time.

## Technical


- The media-cache always had authority over media sidecar related YAML front matter, and physical media files. Items in the `--media-root` directory.

### Media Cache Is Portable


 - Assign the device at `--media-root` a unique identifier to include on the row of each record created in the media-cache for media files that live physically on that drive.

- A media cache in a `--content-root` library will contain details about many different media devices. The unique identifier will help an Operator find physical files.
  - It is important that a tool knows which files ought to be on the device it can access beause syncing media cache records could allow filename checks to run without the physical device mounted.
  - This is similar to how Adobe Lightroom handles removable media. The media device has an ID, a catalog of images is in Adobe Lightroom to search, some media can be changed, however it syncs when the device is returned.
- Any function that checks the integrity of the media cache by reviewing local files needs to know which media device is available at `--media-root`. Use a `media-cache.json` control file in the root next to the database to identify.

### Rebuild Media Cache

- In the rare case the media cache needs rebuilt, run `python3 PodcastHelper/media-cache.py --rebuild` which tiggers `discover.py` to rebuild the cache.
- The media cache is located on a media device in the `--media-root` directory. This file goes with the media, that's why rebuild isn't as necessary.
- When original media moves around, gets ingested, or is archived the media cache is local. There is more likely to be an integrity issue related to deleting or moving unnecessary media.
- A media label needs captured to know what physical location the files on the disk are located. Because media cache wil rebuild based on today's local files, or `--media-root` location.
    - the episode cache could have identified a file as missing which isn't because another drive has the file. A media label in the rebuild will take this media cache as representative of these files on the same device.


### Cache File Composition

- To save space in the cache file, store the media file's path relative to `--media-root`, including its extension, plus the filename without an extension and metadata. Do not store the root path itself.
-   The meta data includes date created, last modified, cache row update, and calculated fields like date derived from filename or metadata.

-   Use `sqlite3` as the storage media (as bottlenecks have developed with CSV). Needs safe concurrent reads, incremental updates, and fast string filtering.
-   The same cache system will be used by all tools in the PodcastHelper suite, holding details to know the current state of a podcast episode from the media file.
- The best key is the root relative path of a media file. 
  - Example, `basename.mp4` has key as `basename`, which may not be unique across a media library. 
  - However, `path/basename.mp4` is a unique expression of that media file. A hash of string is slower than comparing the string in Python.
  - This assumes media file stay in the same place relative to the root. That those files are not moved around or renamed.
  - Due to the size of media files hashing every file would be a lot of processor and reads. Don't do it.

### Key Design Tricks for Speed

1. WITHOUT ROWID: Because your primary key is the file path (a string), adding WITHOUT ROWID stores the data directly in the primary key B-tree, cutting disk space and lookup times roughly in half.
2. Pipe-delimited tags (|tag1|tag2|): Wrapping tags in pipes allows fast, exact substring matching in SQL (WHERE tags LIKE '%|draft|%') without false positives (like matching drafting when searching for draft).
3. JSON column (extra_meta): Store less common YAML front matter or media dimensions/EXIF in a JSON string. Python's json.loads() is extremely fast, and SQLite's built-in json_extract() lets tools query nested fields directly in SQL when needed.
4. Batch your writes: When scanning the 35K files, collect your updates into a list of tuples and execute them inside a single with conn: transaction using executemany(). Updating 35,000 rows in one transaction takes ~0.1 seconds.

### Name And Location

-   The cache lives in the root of the media library. It should be a hidden directory `.podcasthelper` so not to distract from directory structure.

```bash
.podcasthelper/media-cache.db
.podcasthelper/media-cache.db-wal
.podcasthelper/media-cache.db-shm
```

- The sqlite files can be ignored by any version control system. They can be easily be rebuilt with tools. They must be on a LOCAL operating systems. It is necessary to refuse to write on network shares.
  - Since the cache is built by reading physical files, it will always be on the local to those files. Python will need to use `psutil` to determine if `--media-root` is mounted locally.


## Functional

- The media cache is located in the `--media-root` of a physical file system on a unique device. Capture the device media label, or some unique reference to find that device if it is removed.
    - All functions around the media library and tool usage needs to understand a media library can be off-line. Or be located at the same path when removable devices are switched.
    - It is also possible for a media device on `/mnt/e/Media` today to be on `/mnt/d/Media` tomorrow due to the order USB drives are inserted in a machine. Or change in mount point between two systems.
- Maintain dates in rows that define when the row was updated, when the media files and sidecars were updated. 
  - Cache-backed reports and lookups must use existing cache values without scanning the media root or rereading cache-covered files; a cache entry's age alone does not trigger a disk read.
  - Use timestamps to compare source and cached values only when an explicit refresh or cache miss requires reading the source; timestamps must not automatically trigger a disk scan.
  - Ensure newly created media and changed sidecars are reconciled when a source read is explicitly requested.
    - Maintain the last modified date of both the media sidecar and media file in cache to know if outside file has changed when refreshing or resolving a cache miss.
  - To prevent multiple parts of the tools running concurrently from needlessly updating cache entries.

## Tool Interaction With Cache

- When a command supports `--refresh`, read relevant media and sidecar files even if matching cache entries exist, update the media-cache, then return results from the refreshed cache.
- Inventory reads only each media sidecar's YAML front matter for metadata comparisons; the Markdown body is not needed for this operation.
- Any tool that uses `--update-cache` will execute specific task relevant to the tool, then only update those elements in cache.
  - Every tool will have its own rules about what consitutes as good cache entry related to that tool.
  - These functions are used by the `PodcastHelper/media-cache.py --check-logic` which is the only function looking at data.
  - Individual supporting tools like `discover.py` and `inventory.py` can only check then modify what they own in the scope of the tool.

### Types of Cache Values

- Each tool can put different values in cache. Exchanging values between tools and sessions is done in the cache.
- Every row has `cache_created`, `cache_modified`, and `cache_state` to improve multiple tool interactions.
- Maintain a library for these functions that can be used across tools. Every tool uses the same functions.

/EOF/
