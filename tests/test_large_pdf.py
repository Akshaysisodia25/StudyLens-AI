from contextlib import closing
from zipfile import ZipFile

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app import config as C, llm, store
from app.connectors.drive import File
from app.main import app
from app.search import library


def make_pdf():
    with pymupdf.open() as doc:
        for n in range(70):
            page = doc.new_page()
            page.insert_textbox((40, 40, 540, 720), f'Page {n+1}. ' +
                                'Fluids flow under pressure. ' * 20)
        return doc.tobytes()


def test_multiple_batches(tmp_path, monkeypatch):
    monkeypatch.setattr(C, 'DATA', tmp_path)
    monkeypatch.setattr(C, 'FAKE', True)
    monkeypatch.setenv('NIMBUS_ZIP', str(tmp_path / 'test.zip'))
    calls = []
    embed = llm.embed

    def tracked(texts):
        calls.append(len(texts))
        return embed(texts)

    monkeypatch.setattr(llm, 'embed', tracked)
    client = TestClient(app)
    pdf = make_pdf()
    result = client.post('/upload', files={'file': ('test.pdf', pdf)})
    assert result.status_code == 200
    data = result.json()
    chunks, vectors, _ = store.load(data['topicId'])
    assert data['pages'] == 70
    assert len(calls) > 1 and max(calls) <= 16
    assert len(chunks) == len(vectors) == sum(calls) == data['chunks']
    assert [c['id'] for c in chunks] == [f'c{i:03d}' for i in range(len(chunks))]
    assert {n for c in chunks for n in c['pages']} == set(range(1, 71))
    calls.clear()
    with ZipFile(tmp_path / 'test.zip', 'w') as archive:
        archive.writestr('drive_upload/test.pdf', pdf)
    report = client.post('/sync-drive').json()
    assert calls == [32, 32, 6]
    assert report['chunks'] == 70


def test_size_boundaries(tmp_path, monkeypatch):
    assert C.MAX_BYTES == 100 * 1024 * 1024
    monkeypatch.setattr(C, 'DATA', tmp_path)
    monkeypatch.setattr(C, 'FAKE', True)
    pdf = make_pdf()
    monkeypatch.setattr(C, 'MAX_BYTES', len(pdf))
    client = TestClient(app)
    assert client.post('/upload', files={'file': ('file.pdf', pdf)}).status_code == 200
    assert client.post('/upload', files={'file': ('file.pdf', pdf+b' ')}).status_code == 413
    entries = [
        (File('1','accepted.pdf','1','pdf',len(pdf)), lambda f: iter([pdf])),
        (File('2','skip.pdf','1','pdf',len(pdf)+1), lambda f: pytest.fail('downloaded oversized file')),
        (File('3','unknown.pdf','1','pdf'), lambda f: iter([pdf, b' '])),
    ]
    report = library.sync('gdrive', 'size', entries)
    assert report['updated'] == 1
    assert [s['reason'] for s in report['skipped']] == ['oversized', 'oversized']


def test_late_batch_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(C, 'DATA', tmp_path)
    monkeypatch.setattr(C, 'FAKE', True)
    def broken(*args):
        for i in range(35):
            yield i, 'Test content'
        raise ValueError('bad page')
    monkeypatch.setattr(library, 'chunks', broken)
    report = library.sync('gdrive', 'root', [(File('1','broken.pdf','1','pdf'), lambda f:b'pdf')])
    assert report['chunks'] == 0 and report['skipped'][0]['reason'] == 'unreadable'
    with closing(library.database('gdrive','root')) as db:
        assert db.execute('SELECT COUNT(*) FROM chunks').fetchone()[0] == 0
