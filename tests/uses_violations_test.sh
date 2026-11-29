#!/usr/bin/env bash
# uses_violations_test.sh - solution_state.uses_violations (層を足すときの --uses の向きの検査の本体) を確かめる。
set -u
export LC_ALL=C
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SD="$ROOT/skills/add-project/scripts"
NS="$ROOT/skills/new-solution/scripts/new_solution.py"
AP="$ROOT/skills/csharp-test-first/scripts/add_project.py"
pass=0; fail=0
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
T="$(mktemp -d "${TMPDIR:-/tmp}/uvt.XXXXXX")"; trap 'rm -rf "$T"' EXIT
D="$T/App"; mkdir -p "$D"
python3 "$NS" "$D" --type wpf --layers data,logic --tests none >/dev/null 2>&1

# py <式>: solution_state を ss として import し、D を渡して式を実行する
py() { SD="$SD" D="$D" python3 -B -I -c "
import os, sys
sys.path.insert(0, os.environ['SD'])
import solution_state as ss
D = os.environ['D']
$1
" 2>&1; }

r=$(py "v = ss.uses_violations(D, 'X', 'data', ['LogicLayer']); print(len(v), '層の向きの違反' in v[0], 'X (data)' in v[0], 'LogicLayer (logic)' in v[0])")
ok "データ層が LogicLayer を --uses: 1 件 ($r)" "$([ "$r" = "1 True True True" ] && echo 1 || echo 0)"
r=$(py "print(ss.uses_violations(D, 'X', 'logic', ['DataLayer']))")
ok "ロジック層が DataLayer を --uses: 違反なし ($r)" "$([ "$r" = "[]" ] && echo 1 || echo 0)"
r=$(py "print(ss.uses_violations(D, 'X', 'logic', ['LogicLayer']))")
ok "同じ役割: 違反なし ($r)" "$([ "$r" = "[]" ] && echo 1 || echo 0)"
r=$(py "print(ss.uses_violations(D, 'X', 'data', ['NoSuch']))")
ok "ソリューションにない名前: 検査しない ($r)" "$([ "$r" = "[]" ] && echo 1 || echo 0)"
r=$(py "print(ss.uses_violations(D, 'X', 'other', ['LogicLayer']))")
ok "新しい層が other: 検査しない ($r)" "$([ "$r" = "[]" ] && echo 1 || echo 0)"
r=$(py "v = ss.uses_violations(D, 'X', 'data', ['DataLayer', 'LogicLayer', 'App']); print(len(v), 'LogicLayer' in v[0], 'App' in v[1])")
ok "複数: 違反をすべて報告 (LogicLayer と main の App) ($r)" "$([ "$r" = "2 True True" ] && echo 1 || echo 0)"

# 明示した役割 (CLAUDE.md の「- 層:」の logic:ExtLayer)
python3 "$AP" "$D" ExtLayer --kind lib >/dev/null 2>&1
r=$(py "print(ss.uses_violations(D, 'X', 'data', ['ExtLayer']))")
ok "CLAUDE.md に書かない ExtLayer は other: 検査しない ($r)" "$([ "$r" = "[]" ] && echo 1 || echo 0)"
sed -i 's/^- 層: data,logic$/- 層: data,logic,logic:ExtLayer/' "$D/CLAUDE.md"
r=$(py "v = ss.uses_violations(D, 'X', 'data', ['ExtLayer']); print(len(v), 'ExtLayer (logic)' in v[0])")
ok "CLAUDE.md に logic:ExtLayer と書くと、logic として検査 ($r)" "$([ "$r" = "1 True" ] && echo 1 || echo 0)"

# 既存の違反は、無関係な層の追加を止めない
sed -i 's#</Project>#<ItemGroup><ProjectReference Include="..\\LogicLayer\\LogicLayer.csproj" /></ItemGroup></Project>#' "$D/DataLayer/DataLayer.csproj"
r=$(py "print(ss.uses_violations(D, 'Y', 'logic', ['DataLayer']))")
ok "既存の違反があっても、無関係な層は違反なし ($r)" "$([ "$r" = "[]" ] && echo 1 || echo 0)"

echo "PASS=$pass FAIL=$fail"
[ "$fail" = 0 ]
