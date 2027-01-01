"""Plan lines before recording. No model, audio, or voice library required."""
import argparse
import json
from pathlib import Path
import re

CONFIG = {"role_map": {}, "max_chars_per_chunk": 80}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def split_text(text):
    limit=CONFIG['max_chars_per_chunk']
    pieces=re.findall(r'.+?(?:[。！？!?；;\n]+[”’」』]?|$)',text,flags=re.S)
    chunks=[]
    current=''
    for piece in pieces:
        while len(piece)>limit:
            if current:
                chunks.append(current);current=''
            chunks.append(piece[:limit]);piece=piece[limit:]
        if len(current)+len(piece)>limit:
            chunks.append(current);current=''
        current+=piece
    if current:
        chunks.append(current)
    assert ''.join(chunks)==text
    return chunks


def plan(input_path, role_map_path=None):
    role_map=dict(CONFIG['role_map'])
    if role_map_path:
        role_map.update(read(role_map_path))
    raw=Path(input_path).read_text(encoding='utf-8-sig')
    if Path(input_path).suffix.lower()=='.json':
        turns=json.loads(raw)
        if isinstance(turns,dict):
            turns=turns['turns']
    else:
        turns=[]
        for line in raw.splitlines():
            match=re.match(r'^([^：:\n]{1,32})[：:]\s*(.*)$',line)
            if match:
                turns.append(dict(role=match[1].strip(),text=match[2]))
            elif line.strip():
                if not turns:
                    raise ValueError('正文前缺少角色标记；例如 提问者：问题内容')
                turns[-1]['text']+='\n'+line
    if not isinstance(turns,list) or not turns:
        raise ValueError('对话文案为空或格式不正确')
    result=[]
    for i,t in enumerate(turns,1):
        role=t['role'].strip()
        text=t['text'].strip()
        if not text:
            raise ValueError('第%d条正文为空'%i)
        voice = role_map.get(role, role)
        for j,chunk in enumerate(split_text(text),1):
            result.append(dict(index=len(result)+1,turn=i,chunk=j,role=role,
                voice_label=voice,text=chunk))
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--limit", default=80, type=int)
    ap.add_argument("--role-map", type=Path)
    args = ap.parse_args()
    if args.limit < 1:
        ap.error("--limit must be positive")
    CONFIG["max_chars_per_chunk"] = args.limit
    rows = plan(args.input, args.role_map)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print(len(rows), "chunks")
