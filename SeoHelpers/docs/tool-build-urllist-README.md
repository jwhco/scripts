# Build URL List

## Purpose

- The `urllist.txt` is an older convention for feeding URLs to spiders; however, it is still useful for pre-crawl to feed link-checking scripts.
- Dump the URLs for a designated website. Writes to standard output. Useful for finding hidden content or troubleshooting.

## Usage

Extract all URLs for a specific website:

  ```bash
  python3 SeoHelper/tool-build-urllist.py --url 'https://example.org/' > urllist.txt
  ```

The resulting format conforms to `urllist.txt` sitemap file best practices. Upload to your website when complete.

## Requirements

### Todo


- Check the header of every URL to verify it is canonical, without error, and not a redirect. Build a list of accessible URLs. Print to standard error a message briefly describing the problem.


- The script will produce no more than 50,000 URLs as per `urllist.txt` best practices. If there are more than 50,000 URLs, purge everything with URL arguments. Print only the first 50,000 URLs.
- Before printing URLs, sort, remove duplicates, and validate format. Use `urllib.parse.urlparse` to keep library use consistent.
- Always produce to standard output in the UTF-8 character set. This best preserves URL structure. User may pipe this output to another tool or a local `urllist.txt` file.

### Doing

- The `urllist.txt` output must only contain URLs for the designated domain presented on `--url`, in the format as verified to be canonical.

### Done

- The output includes both the `--url` value as the domain and the retrieved directory paths. The command `--url https://domain.tld/` will produce `https://domain.tld/page.html`, as is best practice for `urllist.txt` in SEO. #12



### Hold

- Command-line argument `--random` to randomly sort output before presenting. Any randomization happens after deduplication and URL validation.

> Copyright 2026-2027 [JWH Consolidated LLC](https://www.jwhco.com/?utm_source=repository&utm_medium=github.com&utm_content=tool-build-urllist) All rights reserved.
