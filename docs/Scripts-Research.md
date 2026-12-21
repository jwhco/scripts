# Research -- Software Development Plan'ish


## GPU Opportunities, Ranked

1. **Named-entity extraction — High potential**
   - `extract-names-ner.py` loads a spaCy pipeline and processes prose through `nlp.pipe()` with configurable batching at `extract-names-ner.py`.
   - GPU acceleration is useful for large Markdown repositories, especially with larger spaCy models or a planned `--dossier` mode.
   - Recommended: configure a spaCy CUDA backend and run larger batches. CPU NLTK gazetteers and alias merging will remain CPU-bound.

2. **Document clustering and semantic mapping — High potential**
   - `visualize-content-clusters.ipynb` uses TF-IDF, `KMeans`, and `TruncatedSVD`.
   - A GPU could accelerate vectorization, dimensionality reduction, clustering, or, better, transformer embeddings for genuinely semantic grouping.
   - RAPIDS cuML is the closest replacement for the existing scikit-learn workflow. GPU embeddings would provide a larger improvement for large, diverse corpora.

3. **PDF OCR — High potential for bulk documents**
   - `Convert-PDF-to-Markdown.ipynb` uses PDF page conversion, grayscale/threshold processing, and pytesseract OCR.
   - Page conversion and OCR become substantially faster for many pages or high-resolution PDFs with GPU OCR engines such as EasyOCR or PaddleOCR.
   - Keep `pdf2image` for PDF-to-image conversion, but use GPU batching for recognition.

4. **Podcast transcription — High potential, planned feature**
   - `transcript-README.md` requires converting podcast media or downloaded transcripts into summaries and promotional copy.
   - Local speech-to-text such as Whisper or NVIDIA NeMo would benefit greatly from a GPU.
   - GPU acceleration would be most valuable for long-form media, batch episode processing, and repeated transcription.

5. **Future topic modeling and document embeddings — Moderate potential**
   - `topic-modeling-clusters-README.md` calls for clustering larger Markdown corpora and comparing documents to a root keyword.
   - GPU-backed embeddings, similarity search, and transformer topic models would help.
   - Likely useful only after replacing simple TF-IDF or when repositories become much larger.

6. **NER relationship and dossier analysis — Moderate potential**
   - `extract-names-ner-README.md` proposes a PERSON/ORGANIZATION/LOCATION matrix and relationship passes.
   - GPU acceleration helps if the implementation expands to joint NER, coreference, embeddings, or relationship extraction.
   - The current CSV and alias-merging workflow is mostly lightweight CPU work.

7. **Near-duplicate document comparison — Low, conditional potential**
   - `find-duplicate-blocks.py` already uses hashing and an inverted index to reduce comparisons.
   - A GPU could help with millions of blocks or an exhaustive pairwise Jaccard matrix, but it is unlikely to outperform the existing pruning on normal repositories.
   - `find-zettel-duplicates.py` is a simple serial-prefix grouping and should remain CPU-only.

8. **Hashing, metadata extraction, and file I/O — No meaningful GPU benefit**
   - Media discovery relies on `ffprobe`, directory traversal, partial hashes, and SQLite writes.
   - As described in `discover-README.md`, this work is better optimized with threading and caching.
   - SHA hashing, spelling checks, NLTK stopword filtering, YAML parsing, and text n-gram extraction are too small or I/O-bound for GPUs.

## Existing GPU References

- `available-gpu-acceleration.py` checks TensorFlow and PyTorch GPU availability.
- TensorFlow and PyTorch are currently only detection utilities; no repository script is visibly GPU-integrated.

**Best first implementation:** spaCy NER GPU acceleration, followed by GPU OCR or GPU-backed document embeddings.

Need to determine where to start. Need to determine if this can be done in a virtualized or kubernetes environment consistently. Use GPU testing script before drilling into this.

## Place for Scripts in SAAS World

- There are many high quality SAAS platforms to support Podcast and episodic content. Are scripts still viable? What place do these tools have?
- The central content and media library in a business environment. Running in parallel, multiple instances, and on headless machines in virtual environments.
- Most SAAS environments don't have access to marketing campaigns, in-house collaterial, private LLM models, customer personas, and other things private to an organization.

/EOF/