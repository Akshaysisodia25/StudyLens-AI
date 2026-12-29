# StudyLens AI
Local PDF tutor built with FastAPI, PyMuPDF, NumPy and Ollama. Upload a chapter, retrieve relevant text, generate a grounded answer and optionally select one supplied diagram.

## Assignment 2 · Google Drive Q&A

The original chapter tutor remains at /. Open [Drive Q&A](http://127.0.0.1:8000/drive) after starting the server. Use one local server per trusted user. No login or per-user Drive permissions are implemented.

### Setup

Use Python 3.12 and Ollama. From the repository root, create a fresh environment if needed.

```bash
python3.12 -m venv .venv-drive
source .venv-drive/bin/activate
python -m pip install -r requirements.txt
# Start ollama serve in a separate terminal if needed.
ollama pull nomic-embed-text
ollama pull llama3.2:3b
```

1. Enable the Google Drive API in your Google Cloud project. Create a service account and keep its JSON key outside this repository. Never commit or paste it into chat.
2. Create Nimbus_RAG_Test in Drive. Upload the contents of drive_upload with subfolders intact. Convert Compliance_Policy and Leave_Policy to native Google Docs and remove the two DOCX originals. Keep sync_changes outside this folder.
3. Give the service account email Viewer access to the test folder. Use only fictional data. The connector skips Archive and Restricted by folder name. This convention does not enforce access control.
4. Set the two values below. The folder ID is the part after /folders/ in the URL.

```bash
unset NIMBUS_ZIP FAKE_MODELS
export GOOGLE_APPLICATION_CREDENTIALS="$HOME/.config/studylens/service-account.json"
export DRIVE_FOLDER_ID="replace_with_folder_id"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Click **Sync documents**, then ask a question. Alternatively run these commands from a second terminal.

```bash
curl -X POST http://127.0.0.1:8000/sync-drive
curl http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"query":"What is our refund policy?"}'
curl http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"query":"When are supplier deliveries?","file_name":"Supplier_Email.txt"}'
```

Expected answers from the sample documents, pending live model verification

```json
{"answer":"Customers can request refunds within 14 days of delivery. Items must be unused and in their original packaging. Perishables and gift cards are excluded. Approved refunds go to the original payment method within 7 working days with no restocking fee.","sources":["Refund_Policy.pdf"]}
{"answer":"Deliveries arrive every Tuesday and Friday.","sources":["Supplier_Email.txt"]}
```

For the second sync, upload the replacement PDF as a new version of the current refund policy, rename the IT SOP to SOP-SEC-014.txt and trash the leave policy. Sync again and verify the 10-day window, new filename and absence of leave results.

### Local checks

```bash
python -m pytest -q
python -m scripts.check_nimbus "$HOME/Downloads/nimbus_sample_data.zip"
# Optional offline UI, without Google or Ollama
FAKE_MODELS=1 NIMBUS_ZIP="$HOME/Downloads/nimbus_sample_data.zip" python -m uvicorn app.main:app
```

NIMBUS_ZIP overrides Drive. Omit FAKE_MODELS to run the ZIP with real Ollama models. Offline mode returns keyword excerpts only. The supplied ZIP produced 37 chunks across 8 documents, 5 skipped files, and 8 reused documents on repeat sync. All 11 source/refusal checks and simulated changes passed offline. These checks do not measure LLM accuracy or validate live Drive authentication.

### Architecture and limitations

- app/connectors/drive.py lists folders recursively with pagination, downloads binary files and exports native Docs as plain text. The ZIP adapter reads only drive_upload.
- app/processing/documents.py extracts PDF pages, DOCX paragraphs and UTF-8 or Latin-1 text. It keeps line breaks and splits near sentence ends at up to 180 words with 30 words of overlap. Locked, corrupt, empty, scanned and unsupported files are reported. No OCR. Filtering known injection phrases is only a partial defense.
- app/embedding/batch.py sends batches of up to 32 chunks to Ollama. app/search/library.py persists normalized vectors, text, page, file name, source, ID and revision in SQLite. Successful syncs replace changed revisions and remove missing files. Failed listings roll back. Cached content remains available until the next successful sync, including after permission changes. Delete local drive-*.sqlite files with the server stopped to purge cached text.
- app/api/drive.py exposes sync and query routes. Search filters by optional exact filename, builds a FAISS inner-product index in memory per query, and reranks with keyword overlap. NumPy provides a fallback if FAISS is unavailable. This approach targets small folders. The four best candidates above MIN_SIM are sent to Ollama. Only cited record IDs within the retrieved set are accepted. Check answers against the originals.
- Run a single worker. Keep the server on loopback. No public deployment, scheduled sync or credential storage in the browser.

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
