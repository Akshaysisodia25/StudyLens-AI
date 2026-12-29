# StudyLens AI

**Assignment 2 · Google Drive Q&A** lets you ask a question across a shared Drive folder and see which files support the answer. StudyLens runs on your computer. Google Drive supplies the documents, and Ollama runs the embedding and answer models locally.

The [Assignment 1 chapter tutor](#assignment-1--run-on-macos) is still available at `/`. Its [demo video](https://drive.google.com/file/d/1LqVgv_Hw72gUSdnJX5AO_JZIQuudzM0D/view?usp=sharing) covers the original PDF workflow.

## Assignment 2 · Google Drive Q&A

**[Watch the Assignment 2 demo on Google Drive](https://drive.google.com/file/d/1QlohY8yu7SmuWOFxgwj2tD8md4rSnbtv/view?usp=sharing)** · 1 min 2 sec · Silent with on-screen captions

The demo shows how to sync Drive, select NCERT Class 11 Physics Chapter 9, *Mechanical Properties of Fluids*, and check citations for answers about Pascal’s law and viscosity. It also shows how StudyLens handles a question outside the chapter. Adding this PDF to the eight Nimbus documents below brought the demo index to **9 documents and 128 chunks**.

### What the live test showed

A live Google Drive sync returned HTTP 200 with `dry_run: false`. StudyLens indexed **8 documents into 37 chunks**. A repeat sync reused all 8 documents. The five skipped files were a scanned PDF, an encrypted PDF, a corrupt PDF, an empty text file and a PNG. The live run used the NumPy fallback and DOCX originals. FAISS and native Google Docs export were not exercised in that run.

| Question | Observed answer | Source |
| --- | --- | --- |
| What is our refund policy? | Customers may request a refund within 14 days of delivery. | `Refund_Policy.pdf` |
| What should I do if I lose my laptop? | Report a lost or stolen laptop to the IT helpdesk within 2 hours. | `IT_Security_SOP.txt` |
| What is our stock option policy? | I couldn't find that in the synced documents. | None |

These examples use the fictional Nimbus Retail data before the sample policy update. The model can vary its wording.

### Run from a fresh clone

Use Python 3.12, Git and Ollama. Start the Ollama app or run `ollama serve` in a separate terminal.

```bash
git clone https://github.com/Akshaysisodia25/StudyLens-AI.git
cd StudyLens-AI
python3.12 -m venv .venv-drive
source .venv-drive/bin/activate
python -m pip install -r requirements.txt
ollama pull nomic-embed-text
ollama pull llama3.2:3b
```

### Connect a Drive folder

1. Enable the [Google Drive API](https://console.cloud.google.com/apis/library/drive.googleapis.com) in your Google Cloud project. Create a dedicated service account without project roles. Store its JSON credential outside the repository, for example at `~/.config/studylens/service-account.json`. Never commit credentials.
2. Create a folder named `Nimbus_RAG_Test` in Google Drive. From the assignment ZIP, upload the **contents** of `drive_upload/` with subfolders intact. Keep `sync_changes/` separate. To test native Docs export, save the two DOCX files as Google Docs and move the originals outside the synced folder.
3. Share only the test folder with the service account email as **Viewer**. The account can read files in its subfolders. StudyLens skips directories named `Archive` and `Restricted` during indexing. Keep sensitive files outside the shared folder.
4. Copy the folder ID from the part of the Drive URL after `/folders/`. Set the values below in the terminal with the virtual environment active.

```bash
unset NIMBUS_ZIP FAKE_MODELS
export GOOGLE_APPLICATION_CREDENTIALS="$HOME/.config/studylens/service-account.json"
export DRIVE_FOLDER_ID="replace_with_folder_id"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8011
```

On macOS you can run `./Start-StudyLens.command` instead of the last command after setting the variables. It opens the browser automatically. Keep the terminal open. Press Control-C to stop the server.

Open [Drive Q&A](http://127.0.0.1:8011/drive), click **Sync documents**, then choose **Refund policy**. Open **Sources** to review skipped files or restrict a question to one exact filename. Run sync again after editing, renaming or removing files in Drive.

### Large PDF support

Both the chapter uploader and Drive sync accept files up to **100 MB** (104,857,600 bytes) per file, inclusive. Larger direct uploads return HTTP 413. Drive lists oversized files as skipped and continues processing the rest of the folder.

StudyLens copies files to temporary storage in 1 MiB blocks and extracts PDF text one page at a time. The chapter tutor embeds up to 16 chunks per batch and publishes its index only after all batches finish. Drive sync saves up to 32 chunks per batch in a SQLite transaction. Allow enough free disk space for the temporary PDF and the resulting index. Scanned pages still require OCR.

### API examples

Run these in a second terminal while the server is running. [Interactive API documentation](http://127.0.0.1:8011/docs) lists the request fields.

```bash
curl http://127.0.0.1:8011/health
curl -X POST http://127.0.0.1:8011/sync-drive
curl http://127.0.0.1:8011/ask -H 'Content-Type: application/json' -d '{"query":"What is our refund policy?"}'
curl http://127.0.0.1:8011/ask -H 'Content-Type: application/json' -d '{"query":"When are supplier deliveries?","file_name":"Supplier_Email.txt"}'
```

Example response from `POST /ask`

```json
{
  "answer": "Customers may request a refund within 14 days of delivery.",
  "sources": ["Refund_Policy.pdf"]
}
```

### How the pipeline works

| Stage | Implementation |
| --- | --- |
| Connect | [Drive connector](app/connectors/drive.py) uses read-only authentication, paginated folder listings, downloads and Google Docs text export. |
| Parse | [Document processing](app/processing/documents.py) extracts PDF pages, DOCX paragraphs and UTF-8 or Latin-1 text. Chunks contain up to 180 words with 30 words of overlap, preferring sentence boundaries. |
| Embed | [Batch embedding](app/embedding/batch.py) sends up to 32 passages at a time to Nomic Embed Text through Ollama. |
| Store and sync | [SQLite storage](app/search/library.py) persists text, normalized vectors, document ID, filename, page, revision and source. Sync compares revisions, replaces changed content and removes missing documents after a successful listing. |
| Retrieve | Search builds an in-memory FAISS inner-product index per query, with NumPy as a fallback. Keyword overlap reranks candidates. Up to four hits must meet the similarity floor and fall within 0.10 of the best candidate similarity. |
| Answer | [FastAPI routes](app/api/drive.py) return answers from [Ollama](app/llm.py) using Llama 3.2 3B. The model returns structured JSON. StudyLens checks citation IDs against the retrieved records and refuses unsupported answers. |

### Reproduce the offline checks

The assignment ZIP is supplied separately. Adjust the local path as needed.

```bash
python -m pytest -q
python -m scripts.check_nimbus "$HOME/Downloads/nimbus_sample_data.zip"
```

The test suite passed all 10 tests. The [Nimbus check](scripts/check_nimbus.py) verified 11 source or refusal cases and simulated an edit, rename and deletion. To repeat those changes in Drive, upload the replacement refund PDF as a new version, rename the IT SOP to `SOP-SEC-014.txt`, and move the leave policy to trash. Sync and verify the 10-day refund window, new citation name and removal of leave results.

For a separate offline preview, use a free port. This mode returns keyword excerpts without connecting to Google or running the LLM.

```bash
FAKE_MODELS=1 NIMBUS_ZIP="$HOME/Downloads/nimbus_sample_data.zip" python -m uvicorn app.main:app --port 8000
```

### Troubleshooting and limits

- **Server offline** — restart the server and use the same port as the browser. Check `/health`. For live mode, confirm `dry_run` is false and the sync result reports `gdrive`. Setting `NIMBUS_ZIP` overrides Google Drive.
- **Sync failed** — check the folder ID, Viewer permission, credential path, network access and Ollama models. Run `ollama list` to check both models.
- **Privacy** — run one worker on loopback for one trusted user. There is no per-user authorization. Previously synced text remains available until a successful resync. To purge the cache, stop the server and remove its `data/drive-*.sqlite` database.
- **Scope** — manual sync, small folders and text-based documents. No OCR. Injection filtering and citation checks cannot guarantee correct answers. Verify important claims in the cited files.

## Assignment 1 · Run on macOS
Install Python 3.10+ and Ollama. If needed: `brew install ollama`. Run `ollama serve` in a separate terminal unless already running.

```bash
ollama pull llama3.2:3b
ollama pull nomic-embed-text
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.

## Required assignment assets
Add the original Sound.pdf at the project root and six original PNGs under static/images/ (filenames in data/images.json). Metadata is provisional until you inspect the actual diagrams. Missing diagrams are skipped; no invented images are used. Upload the chapter again after adding images.

## Pipeline and design
PDF blocks are cleaned, ordered, split into up to 140-word chunks with 30-word overlap and page metadata. Normalized Nomic embeddings are stored in NumPy files with JSON text under a unique topic ID. Questions retrieve top four by dot product (equivalent to cosine for normalized vectors). Initial threshold 0.45; below it, no chat model call. Llama receives relevant text only. Its refusal suppresses sources and images. Image metadata is embedded and scored as 0.6 query similarity + 0.4 answer similarity + capped keyword bonus (0.06). Initial image threshold 0.50. These are starting values, not measured optima. Only the Sound diagram collection is supported; chapter detection is heuristic. Each upload creates a separate topic. No database required.

## Prompt
Exact system prompt and user template are in app/rag.py. Low temperature reduces variation, not hallucination. Prompt-injection pattern filtering and defensive instructions reduce risk but are not complete security guarantees. Retrieved page labels are evidence candidates, not independently verified citations.

## API
- POST /upload (multipart file) -> topicId, pages, chunks, images. Errors: 400 wrong format, 413 too large, 422 unreadable/no text.
- POST /chat (JSON topicId, question) -> answer, grounded, sources, image, debug. Errors: 400 invalid ID, 404 missing topic, 422 invalid question, 503 Ollama unavailable.
- GET /images/{topicId} -> available diagram metadata. Errors: 400/404.

```bash
curl -F 'file=@Sound.pdf' http://127.0.0.1:8000/upload
curl -H 'Content-Type: application/json' -d '{"topicId":"REPLACE","question":"How is sound produced?"}' http://127.0.0.1:8000/chat
curl http://127.0.0.1:8000/images/REPLACE
```

## Evaluation
```bash
python -m pytest -q
python -m scripts.calibrate Sound.pdf
python -m scripts.eval Sound.pdf
```
The 20-question starter golden set must be reviewed against actual chapter and images. Calibrate 80/140/250 word sizes; inspect retrieved chunks for true relevance, not just keyword matches. Adjust MIN_SIM and IMG_MIN_SIM via environment variables and rerun. Record before/after scores and manual grounding checks here. No measured real-model results yet; original assets and Ollama runtime are required. Pin the installed package versions using `pip freeze > requirements.txt` after testing in a clean environment.

## Limitations
No OCR, multi-turn memory, multilingual guarantee, authentication or public deployment security. Image embeddings are recomputed per request. Grounded flag means the retrieval gate passed and the model did not explicitly refuse, not verified factual accuracy. Dry-run mode (`FAKE_MODELS=1`) only tests plumbing; not real AI. Do not reuse topics between fake and real modes.

## Demo (2–4 min)
Show architecture, upload Sound.pdf, ask three questions with different diagrams, demonstrate refusal and injection handling, explain measured tuning results and one limitation. Test a fresh clone before submitting.

## Demo Video
[Watch Demo](https://drive.google.com/file/d/1LqVgv_Hw72gUSdnJX5AO_JZIQuudzM0D/view?usp=sharing)
