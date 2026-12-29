import os
from pathlib import Path
import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from app import config as C
from app.connectors import drive
from app.search import library

router = APIRouter()


def target():
    path = os.getenv('NIMBUS_ZIP')
    if path:
        return 'sample', str(Path(path).expanduser().resolve())
    folder = os.getenv('DRIVE_FOLDER_ID')
    if not folder or not os.getenv('GOOGLE_APPLICATION_CREDENTIALS'):
        raise HTTPException(503, 'Set DRIVE_FOLDER_ID and GOOGLE_APPLICATION_CREDENTIALS or configure NIMBUS_ZIP.')
    return 'gdrive', folder


@router.get('/drive')
def workspace():
    return FileResponse(C.ROOT / 'static/index.html')


@router.post('/sync-drive')
def sync_drive():
    source, root = target()
    entries = drive.sample(root) if source == 'sample' else drive.drive(root)
    try:
        return library.sync(source, root, entries)
    except httpx.HTTPError as exc:
        if exc.request.url.host == 'www.googleapis.com':
            raise HTTPException(502, 'Drive request failed. Check folder access and Drive API settings.') from exc
        raise
    except Exception as exc:
        raise HTTPException(503, 'Sync failed. Check credentials, dependencies and source. Previous index preserved.') from exc


class Question(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    file_name: str | None = Field(default=None, max_length=255)


@router.post('/ask')
def ask(body: Question):
    if len(body.query.strip()) < 2:
        raise HTTPException(422, 'Enter a question.')
    return library.ask(*target(), body.query.strip(), body.file_name)
