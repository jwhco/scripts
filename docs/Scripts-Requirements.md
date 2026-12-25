# Scripts Requirements -- SDLC

- When using SQLite for media and episode caching, do not let it write on a network attached storage device. Assign device IDs, force inclusion of a `--content-root` or `--obsidian-root` to write cache locally.
- In all instances of scanning files, ignore "Templates" directories or files with "Template" in the filename. Skiping templates prevents errors where YAML front matter may contain template variables.