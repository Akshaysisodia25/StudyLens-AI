from .api.drive import router as drive_router
import tempfile, uuid
from pathlib import Path
import httpx
from .processing.streams import BLOCK, Oversized, batches, stage
from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import config as C, extract, chunker, llm, store, rag, images
app = FastAPI(title='StudyLens AI')
app.include_router(drive_router)
app.mount('/static', StaticFiles(directory=C.ROOT/'static'), name='static')

@app.exception_handler(httpx.HTTPError)
async def unavailable(request: Request, exc: httpx.HTTPError):
    return JSONResponse(status_code=503,content={'detail':'Ollama unavailable or model request failed. Check ollama serve and ollama list.'})

@app.get('/')
def home():
    return FileResponse(C.ROOT/'static/index.html')

@app.get('/health')
def health():
    return {'status':'ok','dry_run':C.FAKE}

@app.post('/upload')
def upload(file: UploadFile = File(...)):
    if not (file.filename or '').lower().endswith('.pdf'):
        raise HTTPException(400,'Only PDF files accepted')
    if file.size is not None and file.size > C.MAX_BYTES:
        raise HTTPException(413, 'PDF exceeds 100 MB')
    topic = uuid.uuid4().hex[:12]
    page_count = 0
    items = []
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'upload.pdf'

        def pages():
            nonlocal page_count
            # Track diagram eligibility without keeping all the chapter text.
            keywords = set()
            for page in extract.iter_pages(path):
                page_count += 1
                text = page['text'].lower()
                keywords.update(word for word in images.SOUND_WORDS if word in text)
                yield page
            if keywords == images.SOUND_WORDS:
                items.extend(images.sound_items())

        def embedded():
            for batch in batches(chunker.iter_chunks(pages()), 16):
                yield batch, llm.embed(['search_document: ' + c['text'] for c in batch])

        try:
            stage(path, iter(lambda: file.file.read(BLOCK), b''))
            with path.open('rb') as pdf:
                if pdf.read(5) != b'%PDF-':
                    raise HTTPException(400, 'File is not a real PDF')
            count = store.save_batches(topic, embedded(), items)
        except Oversized as e:
            raise HTTPException(413, 'PDF exceeds 100 MB') from e
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
    return {'topicId':topic,'pages':page_count,'chunks':count,'images':len(items),'dry_run':C.FAKE}

class ChatIn(BaseModel):
    topicId: str
    question: str = Field(min_length=2,max_length=500)

def get_topic(topic):
    try: result = store.load(topic)
    except ValueError: raise HTTPException(400,'Invalid topicId')
    if result is None: raise HTTPException(404,'Unknown topicId — upload a PDF first')
    return result

@app.post('/chat')
def chat(body: ChatIn):
    if len(body.question.strip())<2:
        raise HTTPException(422,'Enter a non-empty question')
    chunks,vectors,items = get_topic(body.topicId)
    result = rag.answer(body.question.strip(),chunks,vectors)
    return {**result,'image':images.pick_image(body.question,result,items)}

@app.get('/images/{topic_id}')
def list_images(topic_id: str):
    return get_topic(topic_id)[2]
