# Scripts Requirements -- SDLC

- When using SQLite for media and episode caching, do not let it write on a network attached storage device. Assign device IDs, force inclusion of a `--content-root` or `--obsidian-root` to write cache locally.