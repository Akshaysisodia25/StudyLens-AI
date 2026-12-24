import sys,json
import numpy as np
from app import config as C, extract,chunker,llm,rag,images

def run(pdf):
    if C.FAKE: raise SystemExit('Real model evaluation requires FAKE_MODELS=0')
    pages=extract.extract_pages(pdf); chunks=chunker.chunk_pages(pages)
    vectors=np.vstack([llm.embed(['search_document: '+c['text'] for c in chunks[i:i+16]]) for i in range(0,len(chunks),16)])
    items=images.available(pages); gold=json.loads((C.ROOT/'tests/golden.json').read_text()); a=b=k=0
    for g in gold:
        r=rag.answer(g['q'],chunks,vectors); im=images.pick_image(g['q'],r,items); iid=im['id'] if im else None
        gate=r['grounded'] != g.get('expect_refusal',False); words=all(w.lower() in r['answer'].lower() for w in g.get('expect_words',[])); image_ok=iid==g['expect_image']
        a+=gate;b+=image_ok;k+=gate and words
        print(json.dumps({'question':g['q'],'score':r['debug']['top_score'],'gate_ok':gate,'keywords_ok':words,'image_ok':image_ok,'image':iid,'answer':r['answer']},ensure_ascii=False))
    print(f'Gating {a}/{len(gold)} | Keyword proxy {k}/{len(gold)} | Images {b}/{len(gold)}; manually review grounding against sources.')
if __name__=='__main__': run(sys.argv[1])
