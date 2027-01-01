"""Resolve explicitly supplied local project/material locations. No network or defaults."""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

def resolve_context(config=None, project_root=None):
    data = {}
    base = Path.cwd()
    if config:
        file = Path(config).expanduser().absolute()
        boundary = Path(__file__).resolve().parents[1]
        if file.resolve().is_relative_to(boundary):
            raise ValueError('用户配置应保存在仓库/Skill 目录之外')
        data = json.loads(file.read_text(encoding='utf-8-sig'))
        if not isinstance(data, dict) or data.get('schema') != 1:
            raise ValueError('配置需要 schema=1 对象')
        base = file.parent
    def locate(value):
        if value is None or value == '': return None
        if not isinstance(value, str): raise ValueError('路径应为字符串或 null')
        p = Path(value).expanduser()
        if not p.is_absolute(): p = base / p
        return str(p.resolve())
    project = locate(project_root or data.get('project_root'))
    assets = locate(data.get('asset_root'))
    endpoint = data.get('knowledge', {}).get('endpoint')
    if endpoint:
        u = urlsplit(endpoint)
        if u.scheme not in ('http', 'https') or not u.hostname or u.username or u.password:
            raise ValueError('知识入口应为不含凭据的 HTTP(S) 地址；本工具不会连接')
    available = bool(project and Path(project).is_dir())
    executors = {k: locate(v) for k, v in data.get('executors', {}).items()}
    skill_configs = {k: locate(v) for k, v in data.get('skill_configs', {}).items()}
    return {'status': 'ready' if available else 'needs_materials', 'project_root': project,
            'project_exists': available, 'asset_root': assets, 'knowledge_endpoint': endpoint,
            'knowledge_connection': 'not_tested' if endpoint else 'not_configured',
            'executors': executors, 'skill_configs': skill_configs,
            'next_step': '按实际任务读取系列规范与稿件' if available else
                '请提供真实项目/稿件/系列规范；或由现有 Manager 交给已有制作 Worker。可先使用 Skill 内写审规则，不猜测 Windows 路径或身份。'}

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config'); p.add_argument('--project-root')
    args = p.parse_args()
    try:
        print(json.dumps(resolve_context(args.config, args.project_root), ensure_ascii=False, indent=2))
    except (ValueError, OSError, TypeError) as exc:
        print(json.dumps({'status':'error', 'error':str(exc)}, ensure_ascii=False)); raise SystemExit(2)
