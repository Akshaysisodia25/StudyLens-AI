import re
import pymupdf
NOISE = re.compile(r'^(Reprint \d{4}-\d{2}|SCIENCE|SOUND|OUND|\d{1,3})$', re.I)

def iter_pages(pdf):
    characters = 0
    try:
        with pymupdf.open(pdf) as doc:
            for n, page in enumerate(doc, 1):
                blocks = [b for b in page.get_text('blocks') if b[6] == 0]
                mid = page.rect.width / 2
                # Use column order only when distinct narrow left/right blocks exist.
                left = any(b[2] <= mid + 20 for b in blocks)
                right = any(b[0] >= mid - 20 for b in blocks)
                blocks.sort(key=lambda b: (int(b[0] >= mid - 20) if left and right else 0, round(b[1]), b[0]))
                lines = []
                for b in blocks:
                    for line in b[4].splitlines():
                        line = line.strip()
                        if line and not NOISE.fullmatch(line) and (not lines or line != lines[-1]):
                            lines.append(line)
                if lines:
                    text = '\n'.join(lines)
                    characters += len(text)
                    yield {'page': n, 'text': text}
    except Exception as e:
        raise ValueError('Unreadable PDF') from e
    if characters < 200:
        raise ValueError('No extractable text; scanned PDFs require OCR (not supported).')


def extract_pages(pdf):
    return list(iter_pages(pdf))
