#!/usr/bin/env python3
"""Read-only runtime preflight. No installation, external requests or inference."""
import argparse
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import urllib.request
from pathlib import Path


def preflight(root, model):
    checks = {}
    checks['linux'] = platform.system() == 'Linux'
    checks['python_3_10'] = __import__('sys').version_info >= (3, 10)
    node = shutil.which('node')
    try:
        v = subprocess.check_output([node, '--version'], text=True, timeout=5).strip() if node else ''
        checks['node_20'] = bool(re.match(r'^v\d+\.', v)) and int(v.split('.')[0][1:]) >= 20
    except (OSError, subprocess.SubprocessError):
        checks['node_20'] = False
    checks['flock'] = shutil.which('flock') is not None
    for module in ('cv2', 'numpy', 'PIL'):
        checks[module] = importlib.util.find_spec(module) is not None
    checks['private_root_exists'] = root.is_dir()
    checks['private_root_writable'] = root.is_dir() and os.access(root, os.W_OK | os.X_OK)
    checks['private_root_permissions'] = root.is_dir() and (root.stat().st_mode & 0o077) == 0
    checks['outside_repository'] = not (root == Path(__file__).resolve().parents[1] or Path(__file__).resolve().parents[1] in root.parents)
    checks['local_model_ready'] = False
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open('http://127.0.0.1:11434/api/tags', timeout=3) as response:
            data = json.loads(response.read(1024 * 1024))
        checks['local_model_ready'] = any(x.get('name') == model and x.get('digest') for x in data.get('models', []))
    except (OSError, ValueError):
        pass
    return {'checks': checks, 'ready_for_local_pilot': all(checks.values()), 'persistent_host_verified': False, 'real_inference_verified': False, 'publication': False}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('private_root', type=Path)
    parser.add_argument('--model', default='qwen3-vl:4b', choices=['qwen3-vl:2b', 'qwen3-vl:4b', 'qwen3-vl:8b'])
    args = parser.parse_args()
    result = preflight(args.private_root.resolve(), args.model)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['ready_for_local_pilot'] else 2)
