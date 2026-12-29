import hashlib, re
import numpy as np
import httpx
from . import config as C

def embed(texts):
    if C.FAKE:
        m = np.zeros((len(texts), 256), dtype=np.float32)
        for i, text in enumerate(texts):
            for w in re.findall(r'\w+', text.split(': ', 1)[-1].lower()):
                m[i, int(hashlib.sha256(w.encode()).hexdigest(), 16) % 256] += 1
    else:
        r = httpx.post(C.URL + '/api/embed', json={'model': C.EMBED, 'input': texts}, timeout=120)
        r.raise_for_status()
        m = np.asarray(r.json()['embeddings'], dtype=np.float32)
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)

def chat(system, user, *, json_mode=False):
    if C.FAKE:
        return '[Dry run only — not an AI answer] ' + user.split('QUESTION:', 1)[0][:400]
    payload = {'model': C.CHAT, 'stream': False,
               'options': {'temperature': 0 if json_mode else .2, 'num_ctx': 4096},
               'messages': [{'role':'system','content':system},{'role':'user','content':user}]}
    if json_mode:
        payload['format'] = {
            'type': 'object',
            'properties': {'answer': {'type':'string'},
                           'citations': {'type':'array', 'items': {'type':'integer'}}},
            'required': ['answer', 'citations']
        }
    r = httpx.post(C.URL + '/api/chat', json=payload, timeout=180)
    r.raise_for_status()
    return r.json()['message']['content'].strip()
