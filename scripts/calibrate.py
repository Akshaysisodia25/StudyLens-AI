import sys,json
import numpy as np
from app import config as C,extract,chunker,llm
if C.FAKE: raise SystemExit('Use real embeddings for calibration')
pages=extract.extract_pages(sys.argv[1]); gold=json.loads((C.ROOT/'tests/golden.json').read_text())
for size in (80,140,250):
    chunks=chunker.chunk_pages(pages,size,30)
    vectors=np.vstack([llm.embed(['search_document: '+c['text'] for c in chunks[i:i+16]]) for i in range(0,len(chunks),16)])
    inside=[];outside=[]; proxy=0; total=0
    for g in gold:
        scores=vectors@llm.embed(['search_query: '+g['q']])[0]; idx=np.argsort(-scores)[:4]; score=float(scores[idx[0]])
        (outside if g.get('expect_refusal') else inside).append(score)
        if not g.get('expect_refusal'):
            total+=1; proxy+=all(w.lower() in ' '.join(chunks[i]['text'] for i in idx).lower() for w in g.get('expect_words',[]))
        print(size,round(score,3),g['q'])
    print('chunks',len(chunks),'keyword retrieval proxy',proxy,'/',total,'in min',min(inside),'out max',max(outside),'suggested threshold',(min(inside)+max(outside))/2,'separated',min(inside)>max(outside))
