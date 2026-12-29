from .api.drive import router as drive_router
import tempfile, uuid
from pathlib import Path
import httpx, numpy as np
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
    data = file.file.read(C.MAX_BYTES+1)
    if len(data)>C.MAX_BYTES:
        raise HTTPException(413,'PDF exceeds 20 MB')
    if not data.startswith(b'%PDF-'):
        raise HTTPException(400,'File is not a real PDF')
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'upload.pdf'; path.write_bytes(data)
        try:
            pages = extract.extract_pages(path)
        except ValueError as e:
            raise HTTPException(422,str(e)) from e
    chunks = chunker.chunk_pages(pages)
    if not chunks:
        raise HTTPException(422,'No usable text')
    vectors = np.vstack([llm.embed(['search_document: '+c['text'] for c in chunks[i:i+16]]) for i in range(0,len(chunks),16)])
    topic = uuid.uuid4().hex[:12]
    items = images.available(pages)
    store.save(topic,chunks,vectors,items)
    return {'topicId':topic,'pages':len(pages),'chunks':len(chunks),'images':len(items),'dry_run':C.FAKE}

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
