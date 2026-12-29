import os
import re
from dataclasses import dataclass
from zipfile import ZipFile
from pathlib import PurePosixPath

import httpx
from app.processing.streams import BLOCK

FOLDER = 'application/vnd.google-apps.folder'
DOC = 'application/vnd.google-apps.document'
TYPES = {DOC: 'txt', 'text/plain': 'txt', 'application/pdf': 'pdf',
         'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx'}
EXCLUDED = {'archive', 'restricted'}


@dataclass
class File:
    id: str
    name: str
    revision: str
    kind: str
    size: int = 0
    native: bool = False


def files(client, parent):
    token = None
    while True:
        params = dict(q=f"'{parent}' in parents and trashed = false",
                      fields='nextPageToken,incompleteSearch,files(id,name,mimeType,version,size)',
                      pageSize=1000, supportsAllDrives='true', includeItemsFromAllDrives='true')
        if token:
            params['pageToken'] = token
        page = client.get('files', params=params).raise_for_status().json()
        if page.get('incompleteSearch'):
            raise RuntimeError('Incomplete listing')
        for f in page['files']:
            mime = f['mimeType']
            if mime == FOLDER:
                if f['name'].strip().casefold() not in EXCLUDED:
                    yield from files(client, f['id'])
            else:
                yield File(f['id'], f['name'], f['version'], TYPES.get(mime, ''),
                           int(f.get('size', 0)), mime == DOC)
        token = page.get('nextPageToken')
        if not token:
            break


def drive(root):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', root):
        raise ValueError('Invalid folder ID')
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    auth = service_account.Credentials.from_service_account_file(
        os.environ['GOOGLE_APPLICATION_CREDENTIALS'],
        scopes=['https://www.googleapis.com/auth/drive.readonly'])
    auth.refresh(Request())
    with httpx.Client(base_url='https://www.googleapis.com/drive/v3/', timeout=60,
                      headers={'Authorization': 'Bearer ' + auth.token}) as client:
        def download(f):
            route = f'files/{f.id}'
            params = {'alt': 'media', 'supportsAllDrives': 'true'}
            if f.native:
                route += '/export'
                params = {'mimeType': 'text/plain'}
            with client.stream('GET', route, params=params) as response:
                response.raise_for_status()
                yield from response.iter_bytes(chunk_size=BLOCK)
        for f in files(client, root):
            yield f, download


def sample(path):
    with ZipFile(path) as archive:
        def download(f):
            with archive.open(f.id) as stream:
                yield from iter(lambda: stream.read(BLOCK), b'')

        for item in archive.infolist():
            p = PurePosixPath(item.filename)
            if item.is_dir() or 'drive_upload' not in p.parts:
                continue
            if EXCLUDED.intersection(s.casefold() for s in p.parts):
                continue
            yield File(item.filename, p.name, str(item.CRC), p.suffix[1:].lower(),
                       item.file_size), download
