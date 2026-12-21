#!/usr/bin/env python3
"""Distribute payloads / KSU drivers into each Gradle flavor's assets directory, by device
series + tested status.

Split rules (since 2026-10-26):
    all            every managed asset (= the original full package, the "one package does it all" fallback)
    s24/s25/...    the series' **tested** payloads + matching drivers (official package, small and safe)
    exp            every **untested** payload + matching drivers (cross-series, for testers)

"Tested" is snapshotted at build time with the same semantics the app uses at runtime:
tested=true in the server-side payloads.json wins; when the manifest has no entry it falls
back to the enum's code default.
Snapshot file app/tested_payloads.json (committed to the repo, refreshed with `--refresh-tested`).

Usage:
    python3 tools/split_assets.py --check            # report only
    python3 tools/split_assets.py                    # perform the distribution (idempotent)
    python3 tools/split_assets.py --refresh-tested   # refresh the tested snapshot from the server, then distribute
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_MAIN = os.path.join(ROOT, 'app/src/main/assets')
ENUM_KT = os.path.join(
    ROOT, 'app/src/main/kotlin/cn/nanoturtle/rootmys9280/manager/rootmy/RootViewModel.kt')
TESTED_SNAPSHOT = os.path.join(ROOT, 'app/tested_payloads.json')
ENTRIES_JSON = os.path.join(ROOT, 'app/series_entries.json')
MANIFEST_JSON = os.path.join(ROOT, 'app/series_assets_manifest.json')
PAYLOADS_URL = 'https://blog.nanoturtle.cn/rms24_api/payloads.json'

SERIES_FLAVORS = ['s24', 's25', 's23', 's26', 'fold', 'w']
ALL_FLAVORS = ['all'] + SERIES_FLAVORS + ['exp']

# 全系列共用、始终留在 main 的文件
UNIVERSAL_FILES = {'cve-2026-43499-root', 'cve-2026-43499', 'gpl-2.0.txt', 'gpl-3.0.txt'}

# 未在 enum 里按条目引用、但运行时按需加载的资产（必须内置）
EXTRA_ALL = [
    'ksud-czb2-32601', 'ksud-dzf2-32601', 'ksud-dzh3-32601',
    'ksud-bakasu-dzh3', 'bakasu-manager.apk', 'cve-2026-43499-root-bakasu',
    'dfr_lkm-android12-5.10.ko',
]

ENTRY_RE = re.compile(
    r'^\s{8}([A-Z][A-Z0-9_]*)\(\s*"([^"]+)",\s*"([^"]*)",\s*"([^"]*)",\s*"([^"]*)",'
    r'\s*Region\.([A-Z_]+),\s*"([^"]*)"(?:,\s*tested\s*=\s*(true|false))?', re.M)


def series_of_device(device: str) -> str:
    d = device
    if 'Z Flip' in d or 'Z Fold' in d or d.startswith('SM-F'):
        return 'fold'
    if '心系天下' in d or d.startswith('W9'):
        return 'w'
    if 'S91' in d:
        return 's23'
    if 'S92' in d:
        return 's24'
    if 'S93' in d:
        return 's25'
    if 'S94' in d:
        return 's26'
    return 's24'


def scan_entries():
    src = open(ENUM_KT, encoding='utf-8').read()
    rows = ENTRY_RE.findall(src)
    if not rows:
        sys.exit('Could not parse any FirmwareVersion entries from RootViewModel.kt')
    out = []
    for name, asset, oneui, device, rng, region, ksud, code_tested in rows:
        out.append({
            'name': name, 'asset': asset, 'device': device, 'ksud': ksud,
            'series': series_of_device(device),
            'code_tested': code_tested == 'true',
        })
    return out


def fetch_tested(entries, refresh):
    """Returns {entry name: bool}; the server value wins, falling back to the code default."""
    if refresh or not os.path.isfile(TESTED_SNAPSHOT):
        print('  Refreshing tested snapshot from server: %s' % PAYLOADS_URL)
        raw = urllib.request.urlopen(PAYLOADS_URL, timeout=30).read().decode('utf-8')
        server = json.loads(raw).get('entries', {})
        snap = {
            'fetched_at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'source': PAYLOADS_URL,
            'server_entries': {k: bool((v or {}).get('tested')) for k, v in server.items()},
        }
        with open(TESTED_SNAPSHOT, 'w', encoding='utf-8') as fh:
            json.dump(snap, fh, ensure_ascii=False, indent=2)
            fh.write('\n')
    snap = json.load(open(TESTED_SNAPSHOT, encoding='utf-8'))
    server = snap.get('server_entries', {})
    print('  Tested snapshot: %s (%d server entries)' % (snap.get('fetched_at', '?'), len(server)))
    return {e['name']: (server[e['name']] if e['name'] in server else e['code_tested'])
            for e in entries}


def list_assets():
    return [n for n in sorted(os.listdir(ASSETS_MAIN))
            if os.path.isfile(os.path.join(ASSETS_MAIN, n))]


def build_plan(entries, verified):
    files = set(list_assets())
    per = {f: set() for f in ALL_FLAVORS}
    entries_of = {f: [] for f in ALL_FLAVORS}

    for e in entries:
        if verified[e['name']]:
            per[e['series']].add(e['asset'])
            per[e['series']].add(e['ksud'])
            entries_of[e['series']].append(e['name'])
        # 未实测的载荷不进任何官方系列包，只随 exp / all
        entries_of['all'].append(e['name'])
        entries_of['exp'].append(e['name'])

    # all = 所有系列包并集 + 未实测资产 + 特殊资产
    for f in SERIES_FLAVORS:
        per['all'] |= per[f]
    for e in entries:
        if not verified[e['name']]:
            per['all'].add(e['asset'])
            per['all'].add(e['ksud'])
    per['all'] |= set(EXTRA_ALL)

    # exp = 全量包（资产与 all 相同），区别只在「默认打开未经测试开关」与版本后缀
    per['exp'] = set(per['all'])

    for f in ALL_FLAVORS:
        per[f] &= files
    return per, entries_of


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--refresh-tested', action='store_true')
    args = ap.parse_args()

    entries = scan_entries()
    verified = fetch_tested(entries, args.refresh_tested)
    plan, entries_of = build_plan(entries, verified)

    files = list_assets()
    referenced = set()
    for s in plan.values():
        referenced |= s
    universal = {n for n in files if n in UNIVERSAL_FILES or n not in referenced}

    def mb(ns):
        tot = 0
        for n in ns:
            p = os.path.join(ASSETS_MAIN, n)
            if os.path.exists(p):
                tot += os.path.getsize(p)
        return tot / 1048576

    nver = sum(1 for v in verified.values() if v)
    print('\nEntries: %d — tested %d / untested %d' % (len(entries), nver, len(entries) - nver))
    print('main keeps (shared): %s' % ', '.join(sorted(universal)) or '(none)')
    print()
    print('%-6s %5s %9s  %s' % ('flavor', 'files', 'size', 'entries'))
    for f in ALL_FLAVORS:
        print('%-6s %5d %7.1f MB  %d entries' % (f, len(plan[f]), mb(plan[f]), len(entries_of[f])))

    for f in ALL_FLAVORS:
        missing = [n for n in plan[f] if n not in files]
        if missing:
            sys.exit('!! %s references assets that do not exist: %s' % (f, ', '.join(missing)))

    if args.check:
        print('\n--check: no files changed')
        return 0

    for f in ALL_FLAVORS:
        dst = os.path.join(ROOT, 'app/src', f, 'assets')
        os.makedirs(dst, exist_ok=True)
        for n in os.listdir(dst):
            if n not in plan[f]:
                p = os.path.join(dst, n)
                if os.path.isfile(p) or os.path.islink(p):
                    os.remove(p)
        for n in sorted(plan[f]):
            src = os.path.join(ASSETS_MAIN, n)
            target = os.path.join(dst, n)
            if os.path.exists(target):
                os.remove(target)
            try:
                os.link(src, target)
            except OSError:
                import shutil
                shutil.copy2(src, target)

    for n in sorted(plan['all']):
        if n in universal:
            continue
        p = os.path.join(ASSETS_MAIN, n)
        if os.path.exists(p):
            os.remove(p)

    manifest = {'generated_by': 'tools/split_assets.py',
                'universal': sorted(universal),
                'flavors': {f: sorted(plan[f]) for f in ALL_FLAVORS}}
    # 保留手工维护的非托管 flavor（如一对一的 gamma），避免重跑分发时被抹掉
    unmanaged = {}
    if os.path.isfile(ENTRIES_JSON):
        try:
            prev = json.load(open(ENTRIES_JSON, encoding='utf-8')).get('flavors', {})
            unmanaged = {k: v for k, v in prev.items() if k not in ALL_FLAVORS}
        except Exception:
            unmanaged = {}
    entries_doc = {'generated_by': 'tools/split_assets.py',
                   'tested_snapshot': os.path.relpath(TESTED_SNAPSHOT, ROOT),
                   'flavors': {**{f: sorted(entries_of[f]) for f in ALL_FLAVORS}, **unmanaged}}
    for path, data in ((MANIFEST_JSON, manifest), (ENTRIES_JSON, entries_doc)):
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write('\n')
    print('\nDistributed. Manifests: app/series_assets_manifest.json + app/series_entries.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
