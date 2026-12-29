import re
HEAD = re.compile(r'^\d{1,2}\.\d(?:\.\d)?\s+[A-Za-z].{2,80}$')
SENT = re.compile(r'(?<=[.!?])\s+')

def iter_chunks(pages, target_words=140, overlap_words=30):
    if not 0 <= overlap_words < target_words:
        raise ValueError('Invalid overlap')
    chunks, buf = [], []
    count = 0
    section = 'Introduction'
    fresh = False
    def flush(keep=False):
        nonlocal buf, fresh, count
        if buf and fresh:
            chunks.append({'id':f'c{count:03d}', 'text':' '.join(w for w,p in buf), 'pages':sorted({p for w,p in buf}), 'section':section})
            count += 1
        buf = buf[-overlap_words:] if keep and overlap_words else []
        fresh = False
    for page in pages:
        para = []
        def add(text):
            nonlocal fresh
            for sentence in SENT.split(text):
                words = sentence.split()
                if len(buf) + len(words) > target_words and fresh:
                    flush(True)
                for w in words:
                    buf.append((w,page['page']))
                    fresh = True
                    if len(buf) >= target_words:
                        flush(True)
        for line in page['text'].splitlines():
            if HEAD.fullmatch(line):
                add(' '.join(para)); para = []
                flush(); section = line
            else:
                para.append(line)
        add(' '.join(para))
        yield from chunks
        chunks.clear()
    flush()
    yield from chunks


def chunk_pages(pages, target_words=140, overlap_words=30):
    return list(iter_chunks(pages, target_words, overlap_words))
