from pathlib import Path
import json, re
import numpy as np
from . import config as C

def directory(topic):
    if not re.fullmatch(r'[a-zA-Z0-9]{1,64}', topic):
        raise ValueError('Invalid topicId')
    return C.DATA / 'topics' / topic

def save(topic, chunks, vectors, images):
    d = directory(topic)
    d.mkdir(parents=True, exist_ok=False)
    (d/'chunks.json').write_text(json.dumps(chunks, ensure_ascii=False))
    np.save(d/'vectors.npy', vectors)
    (d/'images.json').write_text(json.dumps(images))

def load(topic):
    d = directory(topic)
    if not (d/'chunks.json').exists():
        return None
    return json.loads((d/'chunks.json').read_text()), np.load(d/'vectors.npy', allow_pickle=False), json.loads((d/'images.json').read_text())


def save_batches(topic, batches, items):
    """Publish JSON and NPY together only after all embedding batches succeed."""
    import tempfile
    target = directory(topic)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    width = None
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staging = Path(temp) / 'topic'
        staging.mkdir()
        raw = Path(temp) / 'vectors.bin'
        with raw.open('wb') as matrix, (staging / 'chunks.json').open('w') as out:
            out.write('[')
            for parts, vectors in batches:
                if vectors.ndim != 2 or len(parts) != len(vectors):
                    raise RuntimeError('Incomplete embedding batch')
                if width is not None and width != vectors.shape[1]:
                    raise RuntimeError('Embedding dimension changed during upload')
                width = vectors.shape[1]
                vectors.astype('float32', copy=False).tofile(matrix)
                for part in parts:
                    if count:
                        out.write(',')
                    json.dump(part, out, ensure_ascii=False)
                    count += 1
            out.write(']')
        if not count:
            raise ValueError('No usable text')
        mapped = np.memmap(raw, mode='r', dtype='float32', shape=(count, width))
        np.save(staging / 'vectors.npy', mapped)
        del mapped
        (staging / 'images.json').write_text(json.dumps(items))
        staging.rename(target)
    return count
