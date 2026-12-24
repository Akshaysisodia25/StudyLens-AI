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
