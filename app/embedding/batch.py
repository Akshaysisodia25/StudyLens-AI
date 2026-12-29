from app import llm


def vectors(parts):
    for i in range(0, len(parts), 32):
        batch = ['search_document: ' + text for _, text in parts[i:i+32]]
        result = llm.embed(batch)
        if len(result) != len(batch):
            raise RuntimeError('Incomplete embedding batch')
        for vector in result:
            yield vector.astype('float32').tobytes()
