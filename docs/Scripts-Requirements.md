# Scripts Requirements -- SDLC

- When using SQLite for media and episode caching, do not let it write on a network attached storage device. Assign device IDs, force inclusion of a `--content-root` or `--obsidian-root` to write cache locally.
- When scanning Markdown, process only text-based `.md` and `.markdown` files. Ignore hidden directories, any directory path containing "Template" (including "Templates"), and filenames containing "Template". Skipping templates avoids parsing template variables as ordinary YAML values.