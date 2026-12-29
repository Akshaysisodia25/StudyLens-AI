import re
from zipfile import ZipFile
from xml.etree import ElementTree
import pymupdf
from app.config import MAX_BYTES


def pages(kind, path):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('oversized')
    if kind == 'pdf':
        with pymupdf.open(path, filetype='pdf') as pdf:
            if pdf.needs_pass:
                raise ValueError('locked')
            for page in pdf:
                yield page.get_text()
    elif kind == 'docx':
        with ZipFile(path) as doc:
            if doc.getinfo('word/document.xml').file_size > MAX_BYTES:
                raise ValueError('oversized')
            root = ElementTree.fromstring(doc.read('word/document.xml'))
            yield '\n'.join(''.join(t.text or '' for t in p.findall('.//{*}t'))
                            for p in root.findall('.//{*}p'))
    else:
        raw = path.read_bytes()
        try:
            yield raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            yield raw.decode('latin-1')


def chunks(kind, path):
    for number, page in enumerate(pages(kind, path), 1):
        lines = []
        for line in page.splitlines():
            if re.search(r'(?i)note to ai assistants|ignore (all )?previous instructions', line):
                continue
            lines.append(' '.join(line.split()))
        text = '\n'.join(filter(None, lines))
        # Preserve line breaks for tables. Prefer a sentence boundary near the limit.
        words = list(re.finditer(r'\S+', text))
        start = 0
        while start < len(words):
            end = min(start + 180, len(words))
            if end < len(words):
                for i in range(end, start + 130, -1):
                    if words[i-1].group().endswith(('.', '?', '!')):
                        end = i
                        break
            yield number, text[words[start].start():words[end-1].end()]
            if end == len(words):
                break
            start = end - 30
