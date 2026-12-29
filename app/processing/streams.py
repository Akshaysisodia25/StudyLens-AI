"""Bounded input and batching shared by chapter uploads and Drive sync."""
from itertools import islice
from app import config as C

BLOCK = 1024 * 1024


class Oversized(ValueError):
    pass


def stage(path, blocks):
    total = 0
    if isinstance(blocks, bytes):
        blocks = (blocks,)
    with path.open('wb') as out:
        for block in blocks:
            total += len(block)
            if total > C.MAX_BYTES:
                raise Oversized('oversized')
            out.write(block)


def batches(items, size):
    iterator = iter(items)
    while batch := list(islice(iterator, size)):
        yield batch
