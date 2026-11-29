#!/usr/bin/env bash
# layer_rules_test.sh - skills/add-project/scripts/layer_rules.py (層の規則の共有) を確かめる。
set -u
export LC_ALL=C
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SD="$ROOT/skills/add-project/scripts"
pass=0; fail=0
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }

# py <式>: layer_rules を lr として import して式を実行する
py() { SD="$SD" python3 -B -I -c "
import os, sys
sys.path.insert(0, os.environ['SD'])
import layer_rules as lr
$1
" 2>&1; }

r=$(py "print(lr.RANK, lr.UI_WORDS)")
ok "RANK と UI_WORDS ($r)" "$([ "$r" = "{'main': 0, 'ui': 1, 'viewmodel': 2, 'logic': 3, 'data': 4} ('ui', 'view', 'views', 'dialog', 'dialogs')" ] && echo 1 || echo 0)"

r=$(py "print([lr.role_of_name(n) for n in ('LogicLayer','DataLayer','ViewModels','MyViewModelHelper','GreetingDialog','UiLayer','Core','ViewManager')])")
ok "role_of_name ($r)" "$([ "$r" = "['logic', 'data', 'viewmodel', 'viewmodel', 'ui', 'ui', 'other', 'ui']" ] && echo 1 || echo 0)"

r=$(py "print(lr.is_ui_name('ViewModels'), lr.is_ui_name('GreetingView'), lr.is_ui_name('Core'))")
ok "is_ui_name: ViewModel は画面の層でない ($r)" "$([ "$r" = "False True False" ] && echo 1 || echo 0)"

r=$(py "print([lr.is_upward_ref(a, b) for a, b in (('data','logic'),('logic','data'),('logic','logic'),('data','main'),('main','data'),('ui','main'),('other','main'),('lib','main'),('test','logic'))])")
ok "is_upward_ref ($r)" "$([ "$r" = "[True, False, False, True, False, True, False, False, False]" ] && echo 1 || echo 0)"

# mfc_check の旧い向きの行列と、新しい式 ((lib → main) または is_upward_ref) が、全役割の組み合わせで同じ
r=$(py "
roles = ('main', 'ui', 'logic', 'data', 'lib', 'test')
def old(L, Q):
    if L == 'test' or Q == 'test':
        return False
    return (L == 'data' and Q in ('logic', 'main', 'ui')) or (L == 'logic' and Q in ('main', 'ui')) or (L in ('lib', 'logic', 'data', 'ui') and Q == 'main')
def new(L, Q):
    if L == 'test' or Q == 'test':
        return False
    return (L == 'lib' and Q == 'main') or lr.is_upward_ref(L, Q)
print([(a, b) for a in roles for b in roles if old(a, b) != new(a, b)])")
ok "mfc_check の行列と同じ結果 ($r)" "$([ "$r" = "[]" ] && echo 1 || echo 0)"

# wpf_check / winforms_check の旧い比較と、対応づけを通した is_upward_ref が、全組み合わせで同じ
r=$(py "
def cmp_old(rank, a, b):
    return rank[a] < rank[b]
wpf_rank = {'data': 0, 'logic': 1, 'vm': 2, 'ui': 3}
wpf_map = {'ui': 'main', 'vm': 'viewmodel', 'logic': 'logic', 'data': 'data'}
wf_rank = {'data': 0, 'logic': 1, 'ui': 2}
wf_map = {'ui': 'main', 'logic': 'logic', 'data': 'data'}
bad = []
for rank, m in ((wpf_rank, wpf_map), (wf_rank, wf_map)):
    for a in rank:
        for b in rank:
            if cmp_old(rank, a, b) != lr.is_upward_ref(m[a], m[b]):
                bad.append((a, b))
print(bad)")
ok "wpf・winforms の比較と同じ結果 ($r)" "$([ "$r" = "[]" ] && echo 1 || echo 0)"

# 定義は、layer_rules.py の 1 か所だけ
r=$(grep -rn "^UI_WORDS *=\|^RANK *=" "$ROOT/skills" --include=*.py | sed "s|$ROOT/||" | cut -d: -f1,3- | tr '\n' '|')
ok "UI_WORDS・RANK の定義は layer_rules.py だけ ($r)" "$([ "$r" = "skills/add-project/scripts/layer_rules.py:UI_WORDS = ('ui', 'view', 'views', 'dialog', 'dialogs')|skills/add-project/scripts/layer_rules.py:RANK = {'main': 0, 'ui': 1, 'viewmodel': 2, 'logic': 3, 'data': 4}|" ] && echo 1 || echo 0)"

# 配布先 (install.sh でコピーした場所) で、検査と作成のスクリプトが layer_rules を見つけられる
T="${TMPDIR:-/tmp}/layerrules_$$"; mkdir -p "$T"; trap 'rm -rf "$T"' EXIT
bash "$ROOT/install/install.sh" --skills-dir "$T/skills" --skills-only >/dev/null 2>&1
bad=""
for f in mfc-check/scripts/mfc_check.py wpf-check/scripts/wpf_check.py winforms-check/scripts/winforms_check.py cpp-test-first/scripts/add_ui_host.py add-project/scripts/solution_state.py; do
    (cd / && python3 -B -I "$T/skills/$f" --help >/dev/null 2>&1) || bad="$bad $f"
done
ok "配布先から、layer_rules を読める (失敗:${bad:- なし})" "$([ -z "$bad" ] && [ -f "$T/skills/add-project/scripts/layer_rules.py" ] && echo 1 || echo 0)"

echo "PASS=$pass FAIL=$fail"
[ "$fail" = 0 ]
