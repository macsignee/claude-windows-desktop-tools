#!/usr/bin/env bash
# layer_gui_rule_test.sh - 「ロジック層・データ層に GUI を置かない」規則 (v2.127.3): C++ の CLAUDE.md のひな形と rules/mfc-cpp.md、
# 台本 (場面 3 の cpp-test-first の動き) の文言の検証 (Windows 不要)。
# Usage: tests/layer_gui_rule_test.sh      終了コード: 0 すべて OK / 1 失敗あり
export LC_ALL=C.UTF-8
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NS="$ROOT/skills/new-solution/scripts/new_solution.py"
PASS=0; FAIL=0
ok() { if [ "$2" = 1 ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); echo "FAIL: $1"; fi; }
has() { grep -q -F -e "$2" "$1" && echo 1 || echo 0; }
all1() { case "$1" in *0*) echo 0 ;; *) echo 1 ;; esac; }
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT

# 1. C++ のひな形 (層があるとき): UI 層の規則の次に、GUI の規則がある
python3 "$NS" "$T/mfc" --type mfc --layers data,logic --tests gtest >/dev/null 2>&1
C="$T/mfc/CLAUDE.md"
ok "C++ の CLAUDE.md (層あり): ロジック層・データ層に GUI を置かない + LAY001" "$([ -f "$C" ] && all1 "$(has "$C" 'ロジック層・データ層に、GUI の型・関数')$(has "$C" 'AfxMessageBox')$(has "$C" 'LAY001')$(has "$C" 'エラーの表示は UI 層が行い')" || echo 0)"
ok "C++ の CLAUDE.md: 「UI 層には、業務ルールを書かない」の直後の行にある" "$([ -f "$C" ] && grep -A1 -F 'UI 層には、業務ルールを書かない。' "$C" | tail -n 1 | grep -q 'GUI の型・関数' && echo 1 || echo 0)"
ok "C++ の CLAUDE.md: 既存の規則 (UI 層の業務ルール・git commit は指示があるときだけ) が残っている" "$([ -f "$C" ] && all1 "$(has "$C" 'UI 層には、業務ルールを書かない。')$(has "$C" '`git commit` / `git push` は、ユーザーの指示があるときだけ。')" || echo 0)"

# 2. 層がないとき (層の節ごと出ない) は、足さない
python3 "$NS" "$T/nolayer" --type console --layers none --tests none >/dev/null 2>&1
ok "層なしの C++ の CLAUDE.md: 層の節がないので、GUI の規則も出ない" "$([ "$(has "$T/nolayer/CLAUDE.md" 'GUI の型・関数')" = 0 ] && echo 1 || echo 0)"

# 3. 規約: rules/mfc-cpp.md
R="$ROOT/rules/mfc-cpp.md"
ok "rules/mfc-cpp.md: 「層と GUI」の節 (ロジック層・データ層に GUI を置かない・無人テストが止まる・LAY001)" "$(all1 "$(has "$R" '## 層と GUI')$(has "$R" 'ロジック層・データ層 (DLL・ライブラリ) に、GUI の型・関数')$(has "$R" '無人のテスト')$(has "$R" 'LAY001')$(has "$R" '表示は UI 層')")"
ok "rules/mfc-cpp.md: UTF-8 (BOM なし)・LF のまま" "$([ "$(head -c3 "$R" | od -An -tx1 | tr -d ' \n')" != "efbbbf" ] && ! grep -q $'\r' "$R" && echo 1 || echo 0)"

# 4. 台本: 場面 3 は、cpp-test-first の実際の動き (テストケースの表 → Red → Red の確定が承認)
S="$ROOT/docs/demo/DEMO-SCRIPT.md"
ok "DEMO-SCRIPT: 場面 3 の承認は Red の確定 (計画の承認ではない)" "$(all1 "$(has "$S" 'テストケースの表 → テスト先行 (Red) → Red の確定 (承認)')$(has "$S" '承認の場面は、**Red の確定**')$(has "$S" '「Red (仕様) の確定が承認」')")"
ok "DEMO-SCRIPT: 場面 3 に、古い『計画が示される…承認するまで、何も作らない』が残っていない" "$([ "$(has "$S" '計画が示される (どの層に、何を足すか・テスト・パッケージが要るか)')" = 0 ] && echo 1 || echo 0)"

echo "PASS=$PASS FAIL=$FAIL"
[ "$FAIL" = 0 ]
