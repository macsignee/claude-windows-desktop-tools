#!/usr/bin/env bash
# state_paths_rule_test.sh - 状態の経路の洗い出し (v2.130.0): build-test-loop/references/state-paths.md と、それを指す cpp-test-first / csharp-test-first の案内を、静的に確かめる。
# Usage: tests/state_paths_rule_test.sh      (最後に PASS/FAIL の件数。失敗があれば rc=1)
export LC_ALL=C.UTF-8
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOC="$ROOT/skills/build-test-loop/references/state-paths.md"
CPP="$ROOT/skills/cpp-test-first/SKILL.md"
CS="$ROOT/skills/csharp-test-first/SKILL.md"
pass=0; fail=0
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
has() { grep -qF -- "$2" "$1" && echo 1 || echo 0; }

ok "state-paths.md exists" "$([ -f "$DOC" ] && echo 1 || echo 0)"
[ -f "$DOC" ] || { echo "PASS=$pass FAIL=$fail"; exit 1; }
D="$(cat "$DOC")"
ok "state-paths.md: the 8 phases are listed (startup / new / load / edit / save / undo / reset / end)" "$(for w in 起動直後 新規作成 '読み込み (開く)' 編集 保存 '取り消し / やり直し' '全消去 / リセット' '終了 (閉じる)'; do grep -qF -- "$w" "$DOC" || { echo 0; exit; }; done; echo 1)"
ok "state-paths.md: the reverse lookup from code is described (writers of the state and notification receivers; initialization can reset it through a notification)" "$([ "$(has "$DOC" 'コードから、逆引きする')" = 1 ] && [ "$(has "$DOC" '通知を受けて状態を書き換えるコード')" = 1 ] && [ "$(has "$DOC" '通知を介して')" = 1 ] && echo 1 || echo 0)"
ok "state-paths.md: layers that cannot be unit-tested go to a manual check item or a UI test row" "$([ "$(has "$DOC" '手動の確認項目')" = 1 ] && [ "$(has "$DOC" 'ui-test-first')" = 1 ] && echo 1 || echo 0)"
ok "state-paths.md: framework-independent (no framework / widget names: MFC, CDocument, WPF, WinForms, ViewModel, SetModifiedFlag, INotifyPropertyChanged, OnNewDocument)" "$(! grep -qE 'MFC|CDocument|WPF|WinForms|ViewModel|SetModifiedFlag|INotifyPropertyChanged|OnNewDocument|CView|Window|Form\b' "$DOC" && echo 1 || echo 0)"
ok "state-paths.md: says it is a procedure to make the writer look, and the approval gate is the last net (does not claim to prevent oversights)" "$([ "$(has "$DOC" '最後の網')" = 1 ] && echo 1 || echo 0)"
ok "state-paths.md: stays small (<= 5000 bytes)" "$([ "$(wc -c < "$DOC")" -le 5000 ] && echo 1 || echo 0)"
for f in "$CPP" "$CS"; do
    n="$(basename "$(dirname "$f")")"
    ok "$n: SKILL.md points to state-paths.md, also when the plan's test cases are used" "$([ "$(has "$f" '<Skill群>/build-test-loop/references/state-paths.md')" = 1 ] && [ "$(has "$f" '計画のテストケースを使うときも、先に')" = 1 ] && [ "$(has "$f" '計画の修正をユーザーに提案する')" = 1 ] && echo 1 || echo 0)"
done
ok "csharp-test-first: SKILL.md stays within its 32000-byte limit" "$([ "$(wc -c < "$CS")" -le 32000 ] && echo 1 || echo 0)"
echo "PASS=$pass FAIL=$fail"
[ "$fail" -eq 0 ]
