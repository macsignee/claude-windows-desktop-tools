#!/usr/bin/env python3
"""spec_import.py - new_solution.py --spec が、仕様書 (docs/specs/*.md) の内容を、新しいソリューションへ取り込む。

  1. 仕様書 (と、「元:」のメモ) を、ソリューションのフォルダの docs/specs/ (docs/ideas/) に置く (すでにそこにあれば、何もしない)。
  2. 仕様書の「具体例」「境界値と異常系」の表から、テストケースの種 (docs/specs/<名前>.cases.md) を作る。
     /add-feature の計画が、これを読んで、テスト名と期待値に確定する (テストなしなら、手動の確認項目になる)。
  3. CLAUDE.md に、「## 仕様書」の節を足す (仕様書とケースの種へのリンク。すでにあれば、足さない)。

このモジュールは、new_solution.py が読み込む。単独では、実行しない。コードやテストは、書かない。

注意: read_spec / _validate_v2 (仕様書の読み取り) は、claude-spec-workflow の skills/feature-spec/scripts/spec_report.py の
parse_spec と、意図して重複している。変えるときは、両方を同時に直し、同じ入力の固定の例 (共有の fixture) で、同じ結果・同じ
エラー文になることを、両方のテストで確かめる。
"""
import os
import re
import shutil

SECTION_MARK = '## 仕様書'
PLACEHOLDER = {'', '-', 'ー', '...', '…', '(なし)', 'なし', 'TBD'}


def _section(text, title):
    m = re.search(r'^## ' + re.escape(title) + r'[^\n]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    return m.group(1) if m else ''


def _table(body):
    """Markdown の表 -> (見出し行のセル or None, データ行のリスト)。区切り行と、すべて空・プレースホルダの行は除く。"""
    header, out = None, []
    lines = [ln.strip() for ln in body.split('\n') if ln.strip().startswith('|')]
    for i, ln in enumerate(lines):
        cells = [c.strip() for c in ln.strip('|').split('|')]
        if i == 0:
            header = cells
            continue
        if all(re.match(r'^:?-{2,}:?$', c) for c in cells if c):
            continue
        if all(c in PLACEHOLDER for c in cells):
            continue
        out.append(cells)
    return header, out


def _rows(body):
    """Markdown の表の、データ行 (見出し行と区切り行を除く)。すべて空・プレースホルダの行も除く。"""
    return _table(body)[1]


def read_cases(spec_text):
    """-> (具体例の行のリスト, 境界値の行のリスト)。行は、セルのリスト。"""
    return _rows(_section(spec_text, '具体例')), _rows(_section(spec_text, '境界値と異常系'))


class SpecError(ValueError):
    """仕様書の、未対応の版・構造の誤り。メッセージは利用者向けの 1 行 (呼び出し側が BAD_SPEC: を付ける)。"""


ID_RE = re.compile(r'^AC-([1-9]\d*)$')


def _validate_v2(counter, tables):
    """形式 2 の検査 (1 か所に集約)。tables: [(節の名前, 見出し行 or None, [行])]。-> [(節の名前, [ID 付きの行])]"""
    if counter is None:
        raise SpecError('形式 2 の仕様書に、「- AC 採番: <最大の番号>」の行がない (採番を示す行が必要)')
    seen, biggest, out = set(), 0, []
    for name, header, rows in tables:
        if header is None:
            out.append((name, []))
            continue
        if not header or header[0] != 'ID':
            raise SpecError(f'「{name}」の表の先頭の列が ID でない (形式 2 は、先頭が ID の列)。ID の列を先頭に置く')
        items = []
        for r in rows:
            rid = r[0]
            m = ID_RE.match(rid)
            if not m:
                raise SpecError(f'「{name}」の ID の形が不正: 「{rid}」 (AC-<数字> にする)')
            if rid in seen:
                raise SpecError(f'ID が重複している: {rid}')
            seen.add(rid)
            biggest = max(biggest, int(m.group(1)))
            items.append({'id': rid, 'cells': r[1:]})
        out.append((name, items))
    if counter < biggest:
        raise SpecError(f'AC 採番 ({counter}) が、最大の ID (AC-{biggest}) より小さい (採番を直す)')
    return out


def load_text(path):
    """仕様書を読む (utf-8-sig。CRLF は LF にする)。"""
    return open(path, encoding='utf-8-sig').read().replace('\r\n', '\n')


def check_file(path):
    """仕様書の版・構造を検査する。誤りは SpecError。ファイルがない・読めない場合は、何もしない (呼び出し側の既存の経路に任せる)。"""
    try:
        text = load_text(path)
    except (OSError, UnicodeDecodeError):
        return
    read_spec(text)


def read_spec(text):
    """-> {'format': 1|2, 'counter': int|None, 'examples': [{'id', 'cells'}], 'bounds': [...]}。誤りは SpecError。"""
    text = text.lstrip('\ufeff').replace('\r\n', '\n')
    head = re.split(r'^## ', text, maxsplit=1, flags=re.M)[0]
    m = re.search(r'^- 形式[ \t]*[:：][ \t]*(\S*)', head, re.M)
    fmt = 1
    if m:
        if not m.group(1):
            raise SpecError('「- 形式:」の値が空 (1 か 2 を書く)')
        if m.group(1) not in ('1', '2'):
            raise SpecError(f'未対応の形式: 「{m.group(1)}」 (対応は 1 と 2。このツールを更新する)')
        fmt = int(m.group(1))
    names = ('具体例', '境界値と異常系')
    tables = [(n, *_table(_section(text, n))) for n in names]
    mc = re.search(r'^- AC 採番[ \t]*[:：][ \t]*(\d*)', head, re.M)
    if fmt == 1:
        if mc or any(t[1] and t[1][0] == 'ID' for t in tables):
            raise SpecError('表に ID の列か「AC 採番」の行があるが、「- 形式: 2」の行がない')
        ex, bd = ([{'id': f'{p}{i}', 'cells': r} for i, r in enumerate(t[2], 1)]
                  for p, t in zip('EB', tables))
        return {'format': 1, 'counter': None, 'examples': ex, 'bounds': bd}
    counter = int(mc.group(1)) if mc and mc.group(1) else None
    (_, ex), (_, bd) = _validate_v2(counter, tables)
    return {'format': 2, 'counter': counter, 'examples': ex, 'bounds': bd}


def _title(spec_text, fallback):
    m = re.match(r'^#\s+(.+)$', spec_text.lstrip('﻿'), re.M)
    return m.group(1).strip() if m else fallback


def cases_text(spec_rel, title, examples, bounds, kind, fmt=1):
    """examples / bounds: read_spec の要素 ({'id', 'cells'}) のリスト。fmt=1 は E<n>/B<n>、fmt=2 は表の AC-n。"""
    out = [f'# {title}: テストケースの種', '',
           f'- 仕様書: {spec_rel}',
           f'- 種類: {kind}',
           '- 作成: new_solution.py --spec (自動生成)。**テストコードではない。** /add-feature の計画が、テスト名・入力・期待値に確定する。確定したら、チェックを付ける', '']
    out.append('## 具体例 (E)' if fmt == 1 else '## 具体例')
    if examples:
        for e in examples:
            c = e['cells']
            inp, exp = (c + ['', ''])[:2]
            note = f' ({c[2]})' if len(c) > 2 and c[2] not in PLACEHOLDER else ''
            out.append(f'- [ ] {e["id"]}: {inp} → {exp}{note}')
    else:
        out.append('- (仕様書の表に、行がない。/update-from-ideas で、具体例を足す)')
    out += ['', '## 境界値と異常系 (B)' if fmt == 1 else '## 境界値と異常系']
    if bounds:
        for e in bounds:
            c = e['cells']
            case, beh = (c + ['', ''])[:2]
            note = f' ({c[2]})' if fmt == 2 and len(c) > 2 and c[2] not in PLACEHOLDER else ''
            out.append(f'- [ ] {e["id"]}: {case} → {beh}{note}')
    else:
        out.append('- (仕様書の表に、行がない。/update-from-ideas で、境界値と異常系を足す)')
    return '\n'.join(out) + '\n'


def plan(folder, spec_path, tests_label):
    """何を書くかを、決める (書かない)。-> dict: {'copies': [(src, rel)], 'cases_rel', 'cases', 'spec_rel', 'counts'}"""
    spec_path = os.path.abspath(spec_path)
    text = load_text(spec_path)
    folder = os.path.abspath(folder)
    spec_rel = 'docs/specs/' + os.path.basename(spec_path)
    copies = []
    if os.path.abspath(os.path.join(folder, spec_rel)) != spec_path:
        copies.append((spec_path, spec_rel))
    m = re.search(r'^- 元:\s*(\S+)', text, re.M)
    if m and m.group(1).startswith('docs/ideas/'):
        # 仕様書の 2 つ上 (docs/specs/x.md -> プロジェクトのルート) からの、相対パス
        root = os.path.dirname(os.path.dirname(os.path.dirname(spec_path)))
        src = os.path.join(root, m.group(1))
        if os.path.isfile(src) and os.path.abspath(os.path.join(folder, m.group(1))) != os.path.abspath(src):
            copies.append((src, m.group(1)))
    spec = read_spec(text)
    examples, bounds = spec['examples'], spec['bounds']
    stem = os.path.splitext(os.path.basename(spec_path))[0]
    cases_rel = f'docs/specs/{stem}.cases.md'
    kind = tests_label if tests_label else '手動の確認項目 (テストなし)'
    return {'copies': copies, 'spec_rel': spec_rel, 'cases_rel': cases_rel,
            'cases': cases_text(spec_rel, _title(text, stem), examples, bounds, kind, spec['format']),
            'counts': (len(examples), len(bounds))}


def describe(p):
    out = [f'  + {p["cases_rel"]} (テストケースの種: 具体例 {p["counts"][0]} 件、境界値・異常系 {p["counts"][1]} 件)']
    out += [f'  + {rel} (仕様書の取り込み)' for _, rel in p['copies']]
    out.append('  ~ CLAUDE.md (「## 仕様書」の節)')
    return out


def apply(folder, p):
    for src, rel in p['copies']:
        dst = os.path.join(folder, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not os.path.exists(dst):
            shutil.copyfile(src, dst)
    dst = os.path.join(folder, p['cases_rel'])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):   # 確定済みのチェックを、上書きしない
        with open(dst, 'w', encoding='utf-8', newline='\n') as f:
            f.write(p['cases'])
    append_claude_md(folder, p)


def append_claude_md(folder, p):
    path = os.path.join(folder, 'CLAUDE.md')
    if not os.path.isfile(path):
        return
    raw = open(path, 'rb').read().decode('utf-8-sig')
    if SECTION_MARK in raw:
        return
    nl = '\r\n' if '\r\n' in raw else '\n'
    add = (f'{nl}{SECTION_MARK}{nl}'
           f'- 仕様書: `{p["spec_rel"]}` (`/add-feature` は、これを読む){nl}'
           f'- テストケースの種: `{p["cases_rel"]}` (テスト名・期待値に確定したら、チェックを付ける){nl}')
    with open(path, 'wb') as f:
        f.write((raw.rstrip('\r\n') + nl + add).encode('utf-8'))
