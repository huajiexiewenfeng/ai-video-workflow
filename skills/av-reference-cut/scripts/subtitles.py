"""Convert local timed text without overwriting the source."""
import argparse
import html
import json
import math
from pathlib import Path
import re


def timestamp(value):
    parts = value.replace(',', '.').split(':')
    return sum(float(p) * 60 ** i for i, p in enumerate(reversed(parts)))


def subtitle_text(value):
    value = re.sub(r'<[^>]*>', '', str(value))
    return re.sub(r'\s+', ' ', html.unescape(value)).strip()


def parse_subtitles(path):
    path = Path(path)
    raw = path.read_text(encoding='utf-8-sig')
    cues = []
    if path.suffix.lower() in {'.json3', '.json'}:
        data = json.loads(raw)
        if 'events' in data:
            cues = [{'start': e.get('tStartMs', 0) / 1000,
                     'end': (e.get('tStartMs', 0) + e.get('dDurationMs', 0)) / 1000,
                     'text': subtitle_text(''.join(s.get('utf8', '') for s in e.get('segs', [])))}
                    for e in data['events'] if e.get('segs')]
        elif 'body' in data:
            cues = [{'start': e['from'], 'end': e['to'], 'text': subtitle_text(e['content'])} for e in data['body']]
    else:
        lines = raw.replace('\r\n', '\n').split('\n')
        pattern = re.compile(r'^\s*([\d:]+[.,]\d+)\s*-->\s*([\d:]+[.,]\d+)(?:\s+.*)?$')
        i = 0
        while i < len(lines):
            match = pattern.match(lines[i])
            if not match:
                i += 1
                continue
            body = []
            i += 1
            while i < len(lines) and lines[i].strip():
                body.append(lines[i])
                i += 1
            cues.append({'start': timestamp(match[1]), 'end': timestamp(match[2]), 'text': subtitle_text(' '.join(body))})
    cues = [c for c in cues if c['text'] and math.isfinite(float(c['start'])) and math.isfinite(float(c['end']))
            and float(c['start']) >= 0 and float(c['end']) > float(c['start'])]
    if not cues:
        raise ValueError('No readable timed subtitle cues')
    return sorted(cues, key=lambda c: (c['start'], c['end']))


def clock(value):
    milliseconds = round(float(value) * 1000)
    seconds, ms = divmod(milliseconds, 1000)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def plain_text(cues):
    # Only the derived prose drops repeated overlapping rolling-caption text.
    # Timed outputs retain all original cues and no semantic rewriting is performed.
    paragraphs, current = [], ''
    previous_text, previous_end, paragraph_start = '', -1, 0
    for cue in cues:
        text = cue['text']
        if cue['start'] < previous_end and previous_text:
            for size in range(min(len(previous_text), len(text)), 2, -1):
                if previous_text[-size:] == text[:size]:
                    text = text[size:].lstrip()
                    break
        if current and (cue['start'] - previous_end > 2 or len(current) >= 220 or cue['start'] - paragraph_start >= 30):
            paragraphs.append(current)
            current = ''
        if text:
            if not current:
                paragraph_start = cue['start']
            separator = ' ' if current and re.search(r'[A-Za-z0-9]$', current) and re.match(r'[A-Za-z0-9]', text) else ''
            current += separator + text
        previous_text, previous_end = cue['text'], cue['end']
    if current:
        paragraphs.append(current)
    return '\n\n'.join(paragraphs) + '\n'


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    cues = parse_subtitles(args.source)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "cues.json").write_text(json.dumps(cues, indent=2, ensure_ascii=False), encoding="utf-8")
    (args.out / "text.txt").write_text(plain_text(cues), encoding="utf-8")
    print(len(cues), "cues")
