"""Rank one exported inventory or inspect trusted local media. Python 3.9+."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
from datetime import datetime, timezone

CONFIG = {}
DLL_HANDLES = []
MEDIA_EXTS = {'.mp4', '.mkv', '.webm', '.mov', '.m4v', '.avi', '.mp3', '.m4a', '.wav', '.flac', '.ogg'}


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    temp.replace(path)


def emit(value):
    print(json.dumps(value, ensure_ascii=False, allow_nan=False), flush=True)


def run(argv, **kwargs):
    return subprocess.run([str(x) for x in argv], capture_output=True, **kwargs)


def ff(name):
    exe = shutil.which(name, path=os.getenv("AV_FFMPEG_BIN"))
    if not exe:
        raise ValueError("Missing tool: " + name)
    return exe


def load_records(path):
    path = Path(path)
    if path.suffix.lower() in {'.csv', '.tsv'}:
        with path.open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.DictReader(stream, delimiter='\t' if path.suffix.lower() == '.tsv' else ','))
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if isinstance(data, list):
        return data
    for key in ['items', 'records', 'videos']:
        if isinstance(data.get(key), list):
            return data[key]
    raise ValueError('Expected a JSON array or an object with items/records/videos')


def probe(path):
    proc = run([ff('ffprobe'), '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path])
    if proc.returncode:
        raise ValueError('ffprobe failed for local media')
    data = json.loads(proc.stdout)
    duration = float(data.get('format', {}).get('duration') or 0)
    tracks = [s for s in data.get('streams', []) if s.get('codec_type') in {'audio', 'video'}]
    if duration <= 0 or not math.isfinite(duration) or not tracks:
        raise ValueError('Media has no readable duration or audio/video streams')
    return data


def metric(row):
    for key in ['likes_exact', 'like_count']:
        value = row.get(key)
        if value is not None and not isinstance(value, bool) and re.fullmatch(r'\d+', str(value)):
            number = int(value)
            return number, number, number, 'exact'
    display = row.get('likes_display', row.get('likes', ''))
    if display is None or isinstance(display, bool):
        return None
    text = str(display).strip().replace(',', '')
    match = re.fullmatch(r'(\d+(?:\.\d+)?)\s*([万亿wWkKmM]?)', text)
    if not match:
        return None
    number, unit = match.groups()
    if not unit and '.' not in number:
        n = int(number)
        return n, n, n, 'exact_display'
    if not unit:
        return None
    scale = {'万': 10000, '亿': 100000000, 'w': 10000, 'k': 1000, 'm': 1000000}[unit.lower()]
    decimals = len(number.split('.')[1]) if '.' in number else 0
    value, step = float(number) * scale, scale / 10 ** decimals
    # A conservative union of common rounding and truncation ranges; not a platform guarantee.
    return value, max(0, value - step / 2), value + step, 'abbreviated_assumed_range'


def rank_inventory(args):
    raw = load_records(args.inventory)
    unique, duplicates = {}, []
    for source in raw:
        row = dict(source)
        compound = row.get('type/id', '')
        video_id = str(row.get('id') or (compound.split('/')[-1] if compound else '')).strip()
        if not video_id:
            raise ValueError('Every inventory record needs id or type/id')
        row['id'] = video_id
        row.setdefault('kind', compound.split('/')[0] if '/' in compound else 'video')
        if video_id in unique:
            duplicates.append(video_id)
        else:
            unique[video_id] = row
    videos = [r for r in unique.values() if r.get('kind', 'video') not in {'article', 'note', 'image', '图文'}]
    known, unknown = [], []
    for row in videos:
        value = metric(row)
        if value is None:
            unknown.append(row)
        else:
            known.append((row, value))
    ranked = []
    for i, (row, (value, low, high, precision)) in enumerate(known):
        best = 1 + sum(other[1][1] > high for j, other in enumerate(known) if j != i)
        worst = 1 + sum(other[1][2] >= low for j, other in enumerate(known) if j != i)
        selected = best <= args.top
        ranked.append({**row, 'likes_approx': value, 'precision': precision,
                       'assumed_min': low, 'assumed_max': high,
                       'best_rank_within_known': best, 'worst_rank_within_known': worst,
                       'selection': 'boundary_candidate' if selected and worst > args.top else 'top_group' if selected else 'outside',
                       'selected': selected})
    ranked.sort(key=lambda r: (-r['likes_approx'], r['id']))
    values = [r['likes_approx'] for r in ranked]
    payload = {'collected_at': now(), 'requested_top': args.top,
               'raw_records': len(raw), 'unique_posts': len(unique), 'video_count': len(videos),
               'duplicates_removed': duplicates, 'unknown_metrics': unknown,
               'expected_count': args.expected_count,
               'count_matches_expected': len(unique) == args.expected_count if args.expected_count is not None else None,
               'scope': 'known visible inventory only; completeness must also be verified in the source UI',
               'precision_note': 'Abbreviations are not exact. Rank bounds use assumed rounding/truncation ranges. Unknown metrics may outrank every selected item.',
               'median_likes_approx': statistics.median(values) if values else None,
               'top_n_share_approx': sum(values[:args.top]) / sum(values) if sum(values) else None,
               'selected': [r for r in ranked if r['selected']], 'ranked': ranked}
    write_json(args.out, payload)
    emit({k: payload[k] for k in ['unique_posts', 'video_count', 'count_matches_expected', 'median_likes_approx'] } | {'selected': len(payload['selected']), 'unknown_metrics': len(unknown), 'out': str(Path(args.out).resolve())})
    return 1 if unknown or payload['count_matches_expected'] is False else 0


def prepare_dlls():
    path = Path(sys.prefix) / 'Lib/site-packages/torch/lib'
    if path.is_dir():
        if hasattr(os, 'add_dll_directory'):
            DLL_HANDLES.append(os.add_dll_directory(str(path)))
        os.environ['PATH'] = str(path) + os.pathsep + os.environ.get('PATH', '')


def transcribe(path, out, key, args, model_cache):
    import numpy as np
    target = out / 'transcripts' / f'{key}.json'
    if target.exists():
        existing = json.loads(target.read_text(encoding='utf-8'))
        if existing.get('language_requested') == args.language and existing.get('model_path') == CONFIG['whisper_model']:
            return str(target)
        raise ValueError('Transcript settings differ from existing evidence; choose a new output folder')
    if not model_cache:
        prepare_dlls()
        from faster_whisper import WhisperModel
        import ctranslate2
        device = args.device
        if device == 'auto':
            device = 'cuda' if ctranslate2.get_cuda_device_count() else 'cpu'
        model_cache['model'] = WhisperModel(CONFIG['whisper_model'], device=device,
                                            compute_type='float16' if device == 'cuda' else 'int8', local_files_only=True)
    # Decode via FFmpeg: local PyAV and faster-whisper versions may disagree on metadata_errors.
    proc = run([ff('ffmpeg'), '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', 'pipe:1'])
    if proc.returncode:
        raise ValueError('Full audio decode failed')
    audio = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    segments, info = model_cache['model'].transcribe(audio, language=None if args.language == 'auto' else args.language,
                                                    beam_size=3, vad_filter=False, condition_on_previous_text=False)
    items = [{'start': round(s.start, 3), 'end': round(s.end, 3), 'text': s.text.strip()} for s in segments]
    write_json(target, {'source_file': str(path), 'model_path': CONFIG['whisper_model'],
                        'language_requested': args.language, 'language_detected': info.language,
                        'machine_transcript_unreviewed': True, 'duration': info.duration, 'segments': items})
    target.with_suffix('.txt').write_text('\n'.join(f"[{x['start']:.2f}-{x['end']:.2f}] {x['text']}" for x in items), encoding='utf-8')
    return str(target)


def inspect_media(args):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    frames_dir = out / 'frames'
    frames_dir.mkdir(exist_ok=True)
    paths = []
    for name in args.input:
        path = Path(name).resolve()
        if path.is_dir():
            paths.extend(p for p in (path.rglob('*') if args.recursive else path.iterdir()) if p.is_file() and p.suffix.lower() in MEDIA_EXTS)
        elif path.is_file():
            paths.append(path)
        else:
            raise ValueError(f'Input not found: {path}')
    paths = sorted(set(paths))
    if not paths:
        raise ValueError('No local media found in the explicitly selected inputs')
    manifest_path = out / 'analysis.json'
    result = {}
    model_cache, failures = {}, 0
    font_path = Path(os.getenv('AV_FONT', ''))
    font = ImageFont.truetype(str(font_path), 16) if font_path.is_file() else ImageFont.load_default()
    for path in paths:
        key = hashlib.sha256(str(path).encode()).hexdigest()[:16]
        fingerprint = {'path': str(path), 'bytes': path.stat().st_size, 'mtime_ns': path.stat().st_mtime_ns}
        try:
            data = probe(path)
            duration = float(data['format']['duration'])
            video = next((s for s in data['streams'] if s.get('codec_type') == 'video'), None)
            audio = next((s for s in data['streams'] if s.get('codec_type') == 'audio'), None)
            record = {'path': str(path), 'duration': duration, 'video_codec': video.get('codec_name') if video else None,
                      'audio_codec': audio.get('codec_name') if audio else None,
                      'width': video.get('width') if video else None, 'height': video.get('height') if video else None,
                      'fingerprint': fingerprint, 'frames': [], 'frame_times': []}
            if video:
                times = [min(5, duration / 10), duration / 2, max(0, duration - min(8, duration / 10))]
                sheet = Image.new('RGB', (1470, 332), '#f5f5f2')
                draw = ImageDraw.Draw(sheet)
                draw.text((5, 4), path.stem[:95] if font_path.is_file() else key, font=font, fill='black')
                for i, t in enumerate(times):
                    frame = frames_dir / f'{key}-{i}.jpg'
                    proc = run([ff('ffmpeg'), '-hide_banner', '-loglevel', 'error', '-ss', str(t), '-i', path,
                                '-frames:v', '1', '-vf', 'scale=480:-2', '-y', frame])
                    if proc.returncode:
                        raise ValueError('Frame decode failed')
                    with Image.open(frame) as picture:
                        tile = ImageOps.contain(picture, (480, 270))
                        sheet.paste(tile, (i * 490 + (480 - tile.width) // 2, 30))
                    draw.text((i * 490 + 5, 305), f'{t:.1f}s / {duration:.1f}s', font=font, fill='black')
                    record['frames'].append(str(frame))
                record['frame_times'] = times
                sheet_path = out / f'{key}-contact-sheet.jpg'
                sheet.save(sheet_path, quality=92)
                record['contact_sheet'] = str(sheet_path)
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
                    digest.update(chunk)
            record['sha256'] = digest.hexdigest()
            record['status'] = 'verified'
            # Save completed visual evidence before starting a possibly unavailable ASR backend.
            result[key] = record
            write_json(manifest_path, {'updated_at': now(), 'validation': 'stream probe and three decoded frames; not full visual review', 'items': result})
            if args.transcribe and record.get('audio_codec'):
                record['transcript'] = transcribe(path, out, key, args, model_cache)
                record['audio_full_decode_ok'] = True
            elif args.transcribe:
                record['transcript_unavailable'] = 'No audio track'
            record.pop('last_error', None)
            emit({'path': str(path), 'status': record['status'], 'transcript': record.get('transcript'), 'contact_sheet': record.get('contact_sheet')})
        except Exception as error:
            failures += 1
            record = result.get(key, {'path': str(path), 'fingerprint': fingerprint})
            record['last_error'] = type(error).__name__ + ': ' + str(error)
            # Do not replace old fingerprints with those of changed sources.
            emit({'path': str(path), 'status': 'needs_attention', 'error': record['last_error']})
        result[key] = record
        write_json(manifest_path, {'updated_at': now(), 'validation': 'stream probe and three decoded frames; not full visual review', 'items': result})
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('rank', help='Rank a visible inventory and retain boundary candidates')
    p.add_argument('--inventory', required=True)
    p.add_argument('--top', type=int, default=10)
    p.add_argument('--expected-count', type=int)
    p.add_argument('--out', required=True)
    p.set_defaults(handler=rank_inventory)
    p = sub.add_parser('inspect', help='Probe, sample frames, and optionally transcribe local files')
    p.add_argument('--input', nargs='+', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--recursive', action='store_true')
    p.add_argument('--transcribe', action='store_true')
    p.add_argument('--language', default='auto')
    p.add_argument('--device', choices=['auto', 'cuda', 'cpu'], default='auto')
    p.set_defaults(handler=inspect_media)
    args = parser.parse_args()
    if args.command == 'rank' and args.top < 1:
        parser.error('--top must be positive')
    try:
        if args.command == "rank":
            if Path(args.out).exists():
                raise ValueError("Choose a new output file")
        else:
            if args.transcribe:
                model = os.getenv("AV_WHISPER_MODEL")
                if not model or not (Path(model) / "model.bin").is_file():
                    raise ValueError("Set AV_WHISPER_MODEL to an installed faster-whisper model directory")
                CONFIG["whisper_model"] = str(Path(model).resolve())
            if Path(args.out).exists():
                raise ValueError("Choose a new output folder")
        return args.handler(args)
    except (ImportError, ValueError, OSError, subprocess.SubprocessError) as error:
        emit({'status': 'failed', 'error': type(error).__name__ + ': ' + str(error)})
        return 1


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
