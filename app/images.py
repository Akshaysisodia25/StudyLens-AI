import json, re
import numpy as np
from . import config as C, llm

SOUND_WORDS = {'sound', 'vibration', 'frequency', 'rarefaction'}


def available(pages):
    # The supplied diagram collection belongs to the Sound chapter only.
    text = ' '.join(p['text'] for p in pages).lower()
    if not all(word in text for word in SOUND_WORDS):
        return []
    return sound_items()


def sound_items():
    items = json.loads((C.ROOT/'data/images.json').read_text())
    return [{**i,'url':'/static/images/'+i['filename']} for i in items if (C.ROOT/'static/images'/i['filename']).is_file()]

def pick_image(query, result, items):
    if not result['grounded'] or not items:
        return None
    vectors = llm.embed(['search_document: '+i['title']+' '+', '.join(i['keywords'])+' '+i['description'] for i in items])
    q,a = llm.embed(['search_query: '+query,'search_query: '+result['answer'][:500]])
    scores = .6*(vectors@q)+.4*(vectors@a)
    text = (query+' '+result['answer']).lower()
    for j,i in enumerate(items):
        scores[j] += min(.06,.02*sum(bool(re.search(r'\b'+re.escape(k.lower())+r'\b',text)) for k in i['keywords']))
    j = int(np.argmax(scores))
    return {**items[j],'score':round(float(scores[j]),3)} if scores[j]>=C.IMG_MIN_SIM else None
