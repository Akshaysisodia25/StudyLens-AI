"""Offline integration check using the unmodified assignment ZIP."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from app import config
from app.api.drive import Question, ask, sync_drive, target
from app.connectors.drive import sample
from app.search.library import sync


def changed_files(path):
    with ZipFile(path) as z:
        for f, download in sample(path):
            if f.name == 'Leave_Policy.docx':
                continue
            if f.name == 'IT_Security_SOP.txt':
                f.name = 'SOP-SEC-014.txt'
            if f.name == 'Refund_Policy.pdf':
                f.revision = 'replacement'
                def download(_):
                    return z.read('nimbus_sample_data/sync_changes/Refund_Policy.pdf')
            yield f, download


def check(path):
    os.environ['NIMBUS_ZIP'] = path
    config.FAKE = True
    print(sync_drive())
    assert sync_drive()['unchanged'] == 8
    with ZipFile(path) as z:
        questions = z.read('nimbus_sample_data/README.txt').decode().split('SAMPLE QUESTIONS')[1]
    queries = [Question(query=line.removeprefix('- ')) for line in questions.strip().splitlines()]
    expected = ['Refund_Policy.pdf', 'Compliance_Policy.docx', 'Leave_Policy.docx',
                'Travel_Expense_Policy.pdf', 'IT_Security_SOP.txt', 'IT_Security_SOP.txt',
                'Employee_Handbook.pdf', None, 'Supplier_Email.txt', None, None]
    for q, name in zip(queries, expected, strict=True):
        result = ask(q)
        print(q.query, result['sources'])
        assert result['sources'] == ([name] if name else [])
        assert '365 days' not in result['answer']
    assert '14 days' in ask(queries[0])['answer']
    report = sync(*target(), changed_files(path))
    assert report['removed'] == report['updated'] == 1
    assert '10 days' in ask(queries[0])['answer']
    assert not ask(queries[2])['sources']
    assert ask(queries[5])['sources'] == ['SOP-SEC-014.txt']
    print('Offline retrieval and incremental sync checks passed.')


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        config.DATA = Path(folder)
        check(sys.argv[1])
