"""Maintain the seven student notebooks in place without replacing commentary.

The notebooks are the canonical teaching source. This maintenance command fixes
portable path setup, bounds CPU workers, and fills required notebook cell fields.
"""
from __future__ import annotations
import json
from pathlib import Path
import platform

APPROACH_ROOT = Path(__file__).resolve().parents[1]


def generate_all_notebooks() -> list[str]:
    maintained = []
    for path in sorted((APPROACH_ROOT / 'notebooks').glob('0[1-7]_*.ipynb')):
        notebook = json.loads(path.read_text(encoding='utf-8'))
        for cell in notebook['cells']:
            if cell['cell_type'] != 'code':
                continue
            code = ''.join(cell['source'])
            old = "APPROACH_ROOT = Path('.').resolve().parent if Path('.').resolve().name == 'notebooks' else Path('.').resolve()"
            new = ("# Locate the same source tree from repository, notebooks or Approach-1 cwd.\n"
                   "working_directory = Path.cwd()\n"
                   "root_candidates = [working_directory, *working_directory.parents, working_directory / 'Approch-1']\n"
                   "APPROACH_ROOT = next(p for p in root_candidates if (p / 'src' / 'config.py').is_file())\n"
                   "from threadpoolctl import threadpool_limits\n"
                   "threadpool_limits(limits=2)")
            code = code.replace(old, new).replace('n_jobs=-1', 'n_jobs=2')
            cell['source'] = code.splitlines(keepends=True)
            cell.setdefault('execution_count', None)
            cell.setdefault('outputs', [])
        notebook['metadata']['language_info']['version'] = platform.python_version()
        path.write_text(json.dumps(notebook, indent=2, ensure_ascii=False), encoding='utf-8')
        maintained.append(path.name)
    if len(maintained) != 7:
        raise AssertionError(f'Expected 7 notebooks, found {len(maintained)}')
    print('Maintained seven canonical notebooks:', ', '.join(maintained))
    return maintained

if __name__ == '__main__':
    generate_all_notebooks()
