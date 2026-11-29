#!/usr/bin/env python3
"""solution_state.py - ソリューションの現状を読む (読み取りだけ。何も書かない)。/add-project が、何を足せるかを決めるために使う。

Usage: python3 solution_state.py <SLN_DIR>

  SLN_DIR  .sln または .slnx があるフォルダ。プロジェクトは、<SLN_DIR>/<名前>/<名前>.vcxproj (C++) または .csproj (.NET) の形だけを読む
           (add_layer.py / add_project.py / new_solution.py が作る形)。

出力 (1 行が 1 項目。`キー: 値`):
  SOLUTION       ソリューションのパス
  KIND           cpp / dotnet / mixed (C++ のプロジェクトと、UI テスト以外の C# のプロジェクトが、両方ある)
  MAIN           メイン (CLAUDE.md の `- メイン:` があればそれ。なければ、最初の exe)
  CLAUDE_MD      present / absent と、読み取った 3 行 (メイン / 層 / テスト)
  PROJECT        名前 | 種類 | 役割 | テスト | プロジェクト参照 | include だけの参照 (C++)
                 種類: exe / console-exe / dll / lib / mfc-lib / mfc-ext-dll / mfc-std-dll / wpf-app / winforms-app / console-app / classlib / test / uitest
                 役割: main / data / logic / viewmodel / ui / test / uitest / other
  MISMATCH       CLAUDE.md と、実際の構成の食い違い (層の記録、テストの有無、「追加した層」の行のテストの有無)
  REF_ISSUES     層の参照の向きの違反 (下の層が、上の層を参照している。メイン → 画面 → ViewModel → ロジック → データ)
  SUGGEST_REF    どこからも参照されていない層と、参照するのが自然なプロジェクト (使う側 -> 層)
  PLATFORMS      C++ のプラットフォーム (x64 / Win32。全部のプロジェクトが持つもの。一部だけのときは、その旨)
  ADDABLE        足せるもの | 説明 | dry-run の例 (そのまま、実行できる形ではない。< > を埋める)

終了コード: 0 / 2 ソリューションが見つからない / 3 ソリューションが複数ある
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layer_rules import UI_WORDS, RANK, split_words, role_of_name, is_upward_ref  # noqa: E402,F401  (層の規則は layer_rules.py。公開名は、そのまま)
SCRIPTS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # Skill 群のフォルダ (このファイルの 3 つ上)。ホームでも、プロジェクトの .claude/skills でも、同じに求まる


def read_text(path):
    try:
        return open(path, encoding='utf-8-sig').read().replace('\r\n', '\n')
    except OSError:
        return ''


def find_solutions(sln_dir):
    return [f for f in sorted(os.listdir(sln_dir)) if f.lower().endswith(('.sln', '.slnx'))]


def classify_vcx(name, text):
    cfg = re.search(r'<ConfigurationType>(\w+)</ConfigurationType>', text)
    cfg = cfg.group(1) if cfg else ''
    mfc = re.search(r'<UseOfMfc>(Dynamic|Static)</UseOfMfc>', text) is not None
    defs = ' '.join(re.findall(r'<PreprocessorDefinitions>([^<]*)</PreprocessorDefinitions>', text))
    console = re.search(r'<SubSystem>Console</SubSystem>', text) is not None
    if cfg == 'Application':
        kind = 'console-exe' if console else 'exe'
    elif cfg == 'DynamicLibrary':
        kind = 'dll'
        if '_AFXEXT' in defs:
            kind = 'mfc-ext-dll'
        elif '_USRDLL' in defs and mfc:
            kind = 'mfc-std-dll'
    elif cfg == 'StaticLibrary':
        kind = 'mfc-lib' if mfc else 'lib'
    else:
        kind = 'other'
    refs = re.findall(r'<ProjectReference Include="\.\.\\([\w.]+)\\', text)
    uses = [u for u in dict.fromkeys(re.findall(r'\$\(ProjectDir\)\.\.\\([\w.]+)', text)) if u != name]
    return {'kind': kind, 'mfc': mfc, 'refs': list(dict.fromkeys(refs)), 'uses': uses, 'lang': 'cpp'}


def classify_cs(name, text):
    out_type = re.search(r'<OutputType>(\w+)</OutputType>', text)
    out_type = out_type.group(1) if out_type else 'Library'
    wpf = re.search(r'<UseWPF>\s*true\s*</UseWPF>', text, re.I) is not None
    wf = re.search(r'<UseWindowsForms>\s*true\s*</UseWindowsForms>', text, re.I) is not None
    is_ui_test = re.search(r'(UI|Ui)Tests$', name) is not None or 'FlaUI.' in text
    is_test = (not is_ui_test) and (name.endswith(('.Tests', 'Test', 'Tests'))
                                    or 'Microsoft.NET.Test.Sdk' in text
                                    or re.search(r'<IsTestProject>\s*true', text) is not None)
    if is_ui_test:
        kind = 'uitest'
    elif is_test:
        kind = 'test'
    elif wpf and out_type in ('WinExe', 'Exe'):
        kind = 'wpf-app'
    elif wf and out_type in ('WinExe', 'Exe'):
        kind = 'winforms-app'
    elif out_type in ('WinExe', 'Exe'):
        kind = 'console-app'
    else:
        kind = 'classlib'
    refs = re.findall(r'<ProjectReference Include="\.\.\\([\w.]+)\\', text)
    return {'kind': kind, 'mfc': False, 'refs': list(dict.fromkeys(refs)), 'uses': [], 'lang': 'cs'}


def test_target(name):
    for suf in ('.UITests', '.UiTests', '.Tests', 'Tests', 'Test'):
        if name.endswith(suf) and len(name) > len(suf):
            return name[:-len(suf)]
    return None


def scan(sln_dir):
    projects = {}
    for d in sorted(os.listdir(sln_dir)):
        full = os.path.join(sln_dir, d)
        if not os.path.isdir(full):
            continue
        for ext, fn in (('.vcxproj', classify_vcx), ('.csproj', classify_cs)):
            p = os.path.join(full, d + ext)
            if os.path.isfile(p):
                info = fn(d, read_text(p))
                if info['lang'] == 'cpp' and test_target(d) and d.endswith(('Test', 'Tests')):
                    info['kind'] = 'test'
                info['name'] = d
                projects[d] = info
                break
    return projects


def claude_settings(sln_dir):
    text = read_text(os.path.join(sln_dir, 'CLAUDE.md'))
    if not text:
        return None
    def line(key):
        m = re.search(r'^- ' + key + r':\s*(.+)$', text, re.M)
        return m.group(1).strip() if m else None
    return {'text': text, 'main': line('メイン'), 'layers': line('層'), 'tests': line('テスト')}


def main_of(projects, settings):
    if settings and settings['main']:
        m = re.match(r'(\S+)', settings['main'])
        return m.group(1), settings['main']
    for n, p in projects.items():
        if p['kind'] in ('exe', 'console-exe', 'wpf-app', 'winforms-app', 'console-app'):
            return n, f'{n} ({p["kind"]})'
    return None, None


EXPLICIT_ROLES = ('data', 'logic', 'viewmodel', 'ui')


def explicit_roles(settings):
    """CLAUDE.md の「- 層:」の行の、「役割:名前」(例 logic:ExtLayer) -> {名前: 役割}。名前に役割の語がない層の、役割を決める。"""
    out = {}
    for item in re.split(r'[,、]', (settings or {}).get('layers') or ''):
        m = re.match(r'\s*(data|logic|viewmodel|ui)\s*:\s*([\w.]+)', item)
        if m:
            out[m.group(2)] = m.group(1)
    return out


def assign_roles(projects, main_name, settings=None):
    explicit = explicit_roles(settings)
    for n, p in projects.items():
        if p['kind'] == 'test':
            p['role'] = 'test'
        elif p['kind'] == 'uitest':
            p['role'] = 'uitest'
        elif n == main_name or p['kind'] in ('exe', 'console-exe', 'wpf-app', 'winforms-app', 'console-app'):
            p['role'] = 'main'
        else:
            p['role'] = explicit.get(n) or role_of_name(n)


def tests_of(projects):
    """{対象の名前: テストプロジェクトの名前}"""
    out = {}
    for n, p in projects.items():
        if p['role'] == 'test':
            t = test_target(n)
            if t:
                out[t] = n
    return out


def uitests_of(projects):
    out = {}
    for n, p in projects.items():
        if p['role'] == 'uitest':
            t = test_target(n)
            if t:
                out[t] = n
    return out


def mismatches(projects, settings, main_name):
    out = []
    if not settings:
        return ['CLAUDE.md がない (設定の 3 行を読めない)']
    text = settings['text']
    libs = [n for n, p in projects.items() if p['role'] in ('data', 'logic', 'viewmodel', 'ui', 'other') and n != main_name]
    layers_line = settings['layers'] or ''
    default = {'data': 'DataLayer', 'logic': 'LogicLayer', 'viewmodel': 'ViewModels'}
    for n in libs:
        role = projects[n]['role']
        if n in text:
            continue
        if role in default and default[role] == n and role in layers_line:
            continue
        out.append(f'{n} ({projects[n]["kind"]}) が、CLAUDE.md のどこにも書かれていない (「- 層:」の行か、構成の表)')
    has_tests = any(p['role'] == 'test' for p in projects.values())
    t = settings['tests'] or ''
    if has_tests and t.startswith('なし'):
        out.append('テストプロジェクトがあるのに、CLAUDE.md の「- テスト:」が「なし」')
    if not has_tests and t.startswith('あり'):
        out.append('テストプロジェクトがないのに、CLAUDE.md の「- テスト:」が「あり」')
    if settings['layers'] is None:
        out.append('CLAUDE.md に「- 層:」の行がない')
    # 「- 追加した層: <名前> ...」の行 (層の表がないとき、/add-project が足す) の、テストの有無
    tests = tests_of(projects)
    for m in re.finditer(r'^- 追加した層:\s*`?([\w.]+)`?[^\n]*$', text, re.M):
        name, line = m.group(1), m.group(0)
        if name not in projects:
            continue
        if 'テストなし' in line and name in tests:
            out.append(f'CLAUDE.md の「追加した層: {name}」が「テストなし」だが、テスト {tests[name]} がある (後付けしたとき、この行を直す)')
        if 'テストあり' in line and name not in tests:
            out.append(f'CLAUDE.md の「追加した層: {name}」が「テストあり」だが、テストプロジェクトがない')
    return out


def ref_issues(projects):
    out = []
    for n, p in projects.items():
        if p['role'] not in RANK:
            continue
        for d in p['refs'] + p['uses']:
            q = projects.get(d)
            if q and is_upward_ref(p['role'], q['role']):
                out.append(f'{n} ({p["role"]}) が、上の層 {d} ({q["role"]}) を参照している')
    return out


def uses_violations(sln_dir, new_name, new_role, uses):
    """新しい層 (役割 new_role) が --uses で参照する名前の、層の向きの違反のメッセージ (なければ [])。
    既存の違反は見ない。ソリューションにない名前・順位のない役割 (other / test ほか) の相手は、検査しない。"""
    projects = scan(sln_dir)
    settings = claude_settings(sln_dir)
    main_name, _ = main_of(projects, settings)
    assign_roles(projects, main_name, settings)
    out = []
    for u in uses:
        u = os.path.normpath(u)     # LogicLayer/ や ./LogicLayer でも、すり抜けない
        q = projects.get(u)
        if q is None:       # 大文字小文字を区別しないファイルシステム (/mnt/c) での、綴りの違い
            q = next((v for k, v in projects.items() if k.lower() == u.lower()), None)
            if q:
                u = next(k for k in projects if k.lower() == u.lower())
        if q and is_upward_ref(new_role, q['role']):
            out.append(f'層の向きの違反: {new_name} ({new_role}) は、上の層 {u} ({q["role"]}) を --uses できない '
                       '(メイン → 画面 → ViewModel → ロジック → データ。下の層は、上の層を参照しない)')
    return out


def suggest_refs(projects):
    """どこからも参照されていない層 (data / logic / viewmodel / ui / other) と、参照するのが自然なプロジェクト。
    使う側は、同じ言語から選ぶ (C++ と C# の間の参照は、add_reference.py が断るので、提案しない)。"""
    referenced = set()
    for n, p in projects.items():
        if p['role'] in ('test', 'uitest'):
            continue
        referenced.update(p['refs'])
        referenced.update(p['uses'])
    out = []
    main = next((m for m, q in projects.items() if q['role'] == 'main'), None)
    for n, p in projects.items():
        if p['role'] not in ('data', 'logic', 'viewmodel', 'ui', 'other') or n in referenced:
            continue
        if p['role'] == 'other':               # 役割の語がない層: 順位がないので、使う側の既定は、メイン (言語が違うときは、参照しない)
            if main and projects[main]['lang'] == p['lang']:
                out.append(f'{main} -> {n}')
            continue
        rank = RANK[p['role']]
        cands = [(RANK[q['role']], m) for m, q in projects.items()
                 if q['role'] in RANK and RANK[q['role']] < rank and m != n and q['lang'] == p['lang']]   # C++ と C# の間は、参照しない
        if not cands:
            continue
        best = max(r for r, _ in cands)       # すぐ上の層。同じ高さが複数なら、名前順の先頭
        user = sorted(m for r, m in cands if r == best)[0]
        out.append(f'{user} -> {n}')
    return out


def cpp_platforms(sln_dir):
    """C++ の .vcxproj が持つプラットフォーム (x64 / Win32)。各プロジェクトが、すべて持つものと、一部だけが持つものを分ける。
    戻り値: (すべてが持つ, 一部が持つ)。C++ のプロジェクトがなければ、([], [])"""
    per = []
    for root, dirs, files in os.walk(sln_dir):
        dirs[:] = [d for d in dirs if d not in ('packages', 'obj', '.vs', '.git', 'x64', 'x86', 'Win32', 'Debug', 'Release', 'vcpkg_installed', 'ThirdParty', '.claude-logs')]
        for f in files:
            if f.lower().endswith('.vcxproj'):
                try:
                    t = open(os.path.join(root, f), encoding='utf-8-sig').read()
                except OSError:
                    continue
                per.append(set(re.findall(r'<Platform>(x64|Win32)</Platform>', t)))
    if not per:
        return [], []
    every = set.intersection(*per)
    some = set.union(*per) - every
    order = ('Win32', 'x64')
    return [x for x in order if x in every], [x for x in order if x in some]


def slnx_platform_issues(sln_dir, every):
    """.slnx が、C++ のプラットフォームを宣言していないときの説明 (空なら、問題なし)。
    .NET だけの .slnx に、C++ を足したあと、構成がないと、全体のビルドが MSB4126 で止まる (実機 PS3、v2.98.2)。"""
    out = []
    for f in find_solutions(sln_dir):
        if not f.lower().endswith('.slnx'):
            continue
        text = read_text(os.path.join(sln_dir, f))
        missing = [('x86' if pl == 'Win32' else pl) for pl in every
                   if not re.search(r'<Platform\s+Name="' + re.escape('x86' if pl == 'Win32' else pl) + '"', text)]
        if missing:
            out.append(f'{f} に、C++ のプラットフォーム ({", ".join(missing)}) の構成がない。全体のビルドが MSB4126 で止まる '
                       '(<Configurations> に <Platform Name="x64" /> を足す。.NET のプロジェクトは、Any CPU のまま)')
    return out


def addables(sln_dir, projects, kind, main_name):
    out = []
    tests = tests_of(projects)
    cpp = kind in ('cpp', 'mixed')
    sd = '<SLN_DIR>'
    if cpp:
        out.append(('layer', '層 (DLL / 静的ライブラリ / MFC 拡張・標準 DLL) と、そのテストを足す',
                    f'python3 {SCRIPTS}/cpp-test-first/scripts/add_layer.py "{sd}" <Name> [--kind dll|lib|mfc-lib|mfc-ext-dll|mfc-std-dll] [--tests gtest|none] [--uses <Other>...] --dry-run'))
        for n, p in projects.items():
            if p['kind'] in ('dll', 'lib', 'mfc-lib', 'mfc-ext-dll', 'mfc-std-dll') and p['role'] != 'ui' and n not in tests:
                out.append((f'tests-for:{n}', f'{n} に、テスト (GoogleTest) を後付けする',
                            f'python3 {SCRIPTS}/cpp-test-first/scripts/add_layer.py "{sd}" {n} --tests-only --dry-run'))
        out.append(('ui-host', '画面を持つ DLL (UI DLL) と、画面ホストの exe を足す',
                    f'python3 {SCRIPTS}/cpp-test-first/scripts/add_ui_host.py "{sd}" [--name UiLayer] [--kind mfc-std-dll|mfc-ext-dll] --dry-run'))
        every, some = cpp_platforms(sln_dir)
        for pl in (('Win32', 'x64') if (every or some) else ()):
            if pl not in every:
                out.append((f'platform:{pl}', f'{pl} の構成を、全部の C++ プロジェクト (と .slnx / .sln) に足す (いまは、{", ".join(every) or "なし"}' + (f'。一部だけ: {", ".join(some)}' if some else '') + ')',
                            f'python3 {SCRIPTS}/add-project/scripts/add_platform.py "{sd}" --platform {pl} --dry-run'))
    else:
        out.append(('layer', '層 (クラスライブラリ) と、そのテストを足す',
                    f'python3 {SCRIPTS}/csharp-test-first/scripts/add_project.py "{sd}" <Name> [--kind lib|data|logic|viewmodel] [--tests mstest|none] [--uses <Other>...] --dry-run'))
        for n, p in projects.items():
            if p['kind'] == 'classlib' and n not in tests:
                out.append((f'tests-for:{n}', f'{n} に、テスト (MSTest) を後付けする',
                            f'python3 {SCRIPTS}/csharp-test-first/scripts/add_project.py "{sd}" {n} --tests-only --dry-run'))
    # もう片方の言語の層 (混在になる)。片方の言語だけのソリューションから、混在への最初の 1 歩 (実機 2-70 で、この道がないことが分かった)
    if cpp:
        out.append(('layer:dotnet', '.NET の層 (クラスライブラリ) と、そのテストを足す (混在になる。C++ と C# の間の参照は、足さない)',
                    f'python3 {SCRIPTS}/csharp-test-first/scripts/add_project.py "{sd}" <Name> [--kind lib|data|logic|viewmodel] [--tests mstest|none] --dry-run'))
    else:
        out.append(('layer:cpp', 'C++ の層 (DLL ほか) と、そのテストを足す (混在になる。C++ と C# の間の参照は、足さない)',
                    f'python3 {SCRIPTS}/cpp-test-first/scripts/add_layer.py "{sd}" <Name> [--kind dll|lib] [--tests gtest|none] --dry-run'))
    try:
        import add_common
        plan_rows, c_src, _origin, c_mode = add_common.plan(sln_dir)
        plan_rows.append(('CLAUDE.md',) + add_common.plan_claude(sln_dir, c_mode, c_src)[:1] + (None, None))
        if any(k in ('add', 'replace', 'error') for _r, k, _m, _n in plan_rows):
            out.append(('common', '薄い Directory.Build.props / .targets と、build\\common\\ (msbuild-common) を足す (または、新しい版に更新する)',
                        f'python3 {SCRIPTS}/add-project/scripts/add_common.py "{sd}" --dry-run'))
    except SystemExit:
        pass   # 配る共通ファイルがない (new-solution が、配布されていない) ときは、足せるものに出さない
    uitests = uitests_of(projects)
    for n, p in projects.items():
        gui = p['kind'] in ('wpf-app', 'winforms-app') or (p['lang'] == 'cpp' and p['kind'] == 'exe')
        if gui and p['role'] == 'main' and n not in uitests:
            out.append((f'ui-tests:{n}', f'{n} に、UI テスト (FlaUI) を後付けする',
                        f'python3 {SCRIPTS}/new-solution/scripts/new_solution.py "{sd}" --ui-tests flaui --dry-run'))
    return out


def main():
    ap = argparse.ArgumentParser(description='ソリューションの現状を読む (読み取りだけ)')
    ap.add_argument('sln_dir')
    a = ap.parse_args()
    sln_dir = os.path.abspath(a.sln_dir)
    if not os.path.isdir(sln_dir):
        print(f'ERROR: フォルダがない: {sln_dir}', file=sys.stderr)
        return 2
    slns = find_solutions(sln_dir)
    if not slns:
        print(f'ERROR: .sln / .slnx が見つからない: {sln_dir}', file=sys.stderr)
        return 2
    if len(slns) > 1:
        print(f'ERROR: ソリューションが複数ある ({", ".join(slns)})。どれを使うか、ユーザーに確認すること', file=sys.stderr)
        return 3
    projects = scan(sln_dir)
    settings = claude_settings(sln_dir)
    main_name, main_label = main_of(projects, settings)
    assign_roles(projects, main_name, settings)
    has_cpp = any(p['lang'] == 'cpp' for p in projects.values())
    has_cs = any(p['lang'] == 'cs' and p['kind'] != 'uitest' for p in projects.values())
    kind = 'mixed' if has_cpp and has_cs else ('cpp' if has_cpp else 'dotnet')
    tests = tests_of(projects)
    uitests = uitests_of(projects)

    print(f'SOLUTION: {os.path.join(sln_dir, slns[0])}')
    print(f'KIND: {kind}')
    print(f'MAIN: {main_label or "(なし)"}')
    if settings:
        print(f'CLAUDE_MD: present (メイン={settings["main"]} / 層={settings["layers"]} / テスト={settings["tests"]})')
    else:
        print('CLAUDE_MD: absent')
    for n, p in projects.items():
        t = tests.get(n) or uitests.get(n) or '-'
        print(f'PROJECT: {n} | {p["kind"]} | {p["role"]} | {t} | {",".join(p["refs"]) or "-"} | {",".join(p["uses"]) or "-"}')
    if kind in ('cpp', 'mixed'):
        every, some = cpp_platforms(sln_dir)
        print(f'PLATFORMS: {", ".join(every) or "(なし)"}' + (f' (一部のプロジェクトだけ: {", ".join(some)})' if some else ''))
    for m in (slnx_platform_issues(sln_dir, every) if kind in ('cpp', 'mixed') else []):
        print(f'MISMATCH: {m}')
    for m in mismatches(projects, settings, main_name):
        print(f'MISMATCH: {m}')
    for m in ref_issues(projects):
        print(f'REF_ISSUES: {m}')
    for m in suggest_refs(projects):
        print(f'SUGGEST_REF: {m}')
    for i, d, c in addables(sln_dir, projects, kind, main_name):
        print(f'ADDABLE: {i} | {d} | {c}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
