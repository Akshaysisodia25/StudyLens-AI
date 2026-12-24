# StudyLens AI
Local PDF tutor built with FastAPI, PyMuPDF, NumPy and Ollama. Upload a chapter, retrieve relevant text, generate a grounded answer and optionally select one supplied diagram.

## Run on macOS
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
