#!/usr/bin/env python3
"""history.json(뷰어·앱 업데이트 기록)을 git 기록과 지금 파일에서 다시 만듭니다.
버전을 올린 뒤, commit 하기 전에 실행합니다: python3 -I history.py"""
import datetime, json, os, re, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
KST = datetime.timezone(datetime.timedelta(hours=9))
APPS = {'index.html': 'Viewer', 'Terminal.html': 'Terminal', 'file_box.html': '파일함',
        'geometry_run.html': 'Geometry Run', 'line_drop.html': 'Line_Drop', 'mathemia.html': 'MATHEMIA',
        'music-player.html': '음악 플레이어', 'photo_box.html': '사진 보관함', 'starlight_dash.html': 'Starlight Dash',
        'starlight-beat.html': 'Starlight Dash', 'terminal_dojo.html': '터미널 훈련소', 'tongtong_run.html': 'tongtong_run'}
VIEWER = [r'id=["\']viewerVer["\'][^>]*>\s*v([\d.]+)', r"html-viewer-v([\d.]+)"]
APP = [r'<meta\s+name=["\'](?:app-)?version["\']\s+content=["\']v?([\d.]+)',
       r'\b(?:APP_)?VERSION\s*=\s*["\']v?([\d.]+)["\']', r'\bid=["\']ver["\'][^>]*>\s*v([\d.]+)\s*<',
       r'>\s*v(\d+(?:\.\d+)*)\s*</']

def git(*a):
    return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, errors='replace').stdout

def norm(v):  # v1.9 = v1.09, v6 = v6.00
    a = v.strip('.').split('.')
    return 'v' + a[0] + '.' + (a[1] if len(a) > 1 else '00').zfill(2)

def find(patterns, text):
    for p in patterns:
        m = re.search(p, text, 0 if 'VERSION' in p else re.I)
        if m:
            return norm(m.group(1))

def version(path, read):
    if path == 'index.html':
        return find(VIEWER[:1], read('index.html')) or find(VIEWER[1:], read('sw.js'))
    return find(APP, read(path))

def stamp(t):
    return t.astimezone(KST).strftime('%Y-%m-%d %H:%M')

def build():
    # 이미 적힌 줄은 그대로 두고 새 버전만 더함 (git 기록이 일부만 있어도 지워지지 않음)
    seen, rows = {}, []
    try:
        with open(os.path.join(ROOT, 'history.json'), encoding='utf-8') as f:
            rows = json.load(f)[::-1]
    except OSError:
        pass
    for _, name, v in rows:
        seen.setdefault(name.replace(' 초기', ''), set()).add(v)
        if name == 'Viewer':
            seen['_counted'] = True
    def add(when, path, v):
        name = APPS[path]
        if v and v not in seen.setdefault(name, set()):
            seen[name].add(v)
            # 1.xx 로 세기 전의 정수 번호(v1~v42)는 '초기'로 구분
            early = path == 'index.html' and v.endswith('.00') and int(v[1:-3]) >= 1 and not seen.get('_counted')
            if path == 'index.html' and not v.endswith('.00'):
                seen['_counted'] = True
            rows.append([when, name + (' 초기' if early else ''), v])
    for line in git('log', '--reverse', '--format=%H %cI').split('\n'):
        if not line:
            continue
        sha, iso = line.split()
        when = stamp(datetime.datetime.fromisoformat(iso))
        changed = git('diff-tree', '--root', '--no-commit-id', '--name-only', '-r', sha).split('\n')
        read = lambda p: git('show', f'{sha}:{p}')
        for path in APPS:
            if path in changed or (path == 'index.html' and 'sw.js' in changed):
                add(when, path, version(path, read))
    now = stamp(datetime.datetime.now(KST))
    def read(p):
        try:
            with open(os.path.join(ROOT, p), encoding='utf-8', errors='replace') as f:
                return f.read()
        except OSError:
            return ''
    for path in APPS:
        add(now, path, version(path, read))
    return sorted(rows, key=lambda r: r[0])[::-1]

if __name__ == '__main__':
    rows = build()
    with open(os.path.join(ROOT, 'history.json'), 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows) + '\n]\n')
    print(len(rows))
