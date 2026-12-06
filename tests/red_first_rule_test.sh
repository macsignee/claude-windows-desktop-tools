#!/usr/bin/env bash
# red_first_rule_test.sh - v2.126.3: テストを先に書き、実装より前に Red (FAILED) を確認する規則と、本物の画面モデルを作る規則 (Fake の画面モデルは作らない) が、
# cpp-test-first と ui-test-first の SKILL.md に書かれていることを検証する。文書の検査だけ。
# Usage: tests/red_first_rule_test.sh      (最後に PASS/FAIL の件数。失敗があれば rc=1)
export LC_ALL=C.UTF-8
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
C="$ROOT/skills/cpp-test-first/SKILL.md"
U="$ROOT/skills/ui-test-first/SKILL.md"
pass=0; fail=0
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
has() { grep -qF -- "$2" "$1" && echo 1 || echo 0; }

ok "cpp-test-first: 画面モデルも、まずスタブで Red を確認する。Fake の画面モデルは作らない" "$([ "$(has "$C" '本物の画面モデルを作る場合も、まず、スタブ')" = 1 ] && [ "$(has "$C" 'Fake の画面モデルは作らない')" = 1 ] && echo 1 || echo 0)"
ok "cpp-test-first: テストより先に、スタブ以外の実装を書かない" "$(has "$C" 'テストより先に、スタブ以外の実装を書かない')"
ok "cpp-test-first: 最初の実行が PASSED なら Red ではない。基準を作らず、スタブに戻して FAILED を見せる" "$([ "$(has "$C" '最初の実行で `PASSED` になったときは、Red ではない')" = 1 ] && [ "$(has "$C" '基準 (`test_guard.py snapshot`) を作らずに')" = 1 ] && echo 1 || echo 0)"
ok "ui-test-first: 順序 (画面モデルの単体テスト → スタブで Red → 実装 → UI テスト → 最小の View で Red → 本物の画面モデルにつなぐ)" "$([ "$(has "$U" '**順序 (守る):**')" = 1 ] && [ "$(has "$U" '本物の画面モデル')" = 1 ] && echo 1 || echo 0)"
ok "ui-test-first: View の本体を UI テストより先に書かない。画面モデルの実装をその単体テストより先に書かない。Fake の画面モデルは作らない" "$([ "$(has "$U" 'View の本体 (動作) を、UI テストより先に書かない')" = 1 ] && [ "$(has "$U" '画面モデルの実装を、その単体テストより先に書かない')" = 1 ] && [ "$(has "$U" 'Fake の画面モデルは作らない')" = 1 ] && echo 1 || echo 0)"
ok "ui-test-first: 最初の実行が PASSED なら Red ではない。基準を作らずに手順を戻す" "$([ "$(has "$U" '最初の実行が `PASSED` なら、Red ではない')" = 1 ] || [ "$(has "$U" '最初の実行が `PASSED` なら Red ではない')" = 1 ] && echo 1 || echo 0)"
ok "cpp-test-first は 23KB 以下 (いま $(wc -c < "$C") バイト)、ui-test-first は 23KB 以下 (いま $(wc -c < "$U") バイト)" "$([ "$(wc -c < "$C")" -le 23552 ] && [ "$(wc -c < "$U")" -le 23552 ] && echo 1 || echo 0)"
D="$ROOT/skills/ui-test-first/references/dialogs.md"
ok "dialogs.md: モードレスは、連続操作のシナリオテストを、1 つのテストに Step でまとめる。1 操作ごとにテストを分けない" "$([ "$(has "$D" '連続操作のシナリオテストを、必ず含める')" = 1 ] && [ "$(has "$D" '1 操作ごとにテストを分けない')" = 1 ] && [ "$(has "$D" 'Step("説明"')" = 1 ] && echo 1 || echo 0)"
ok "dialogs.md: 失敗したらステップ名が出る。アプリは後始末で閉じられる (ユーザーが手で閉じなくてよい)" "$([ "$(has "$D" 'ステップ名が、メッセージの先頭と')" = 1 ] && [ "$(has "$D" 'ユーザーが、手で閉じなくてよい')" = 1 ] && echo 1 || echo 0)"
ok "ui-test-first SKILL.md: モードレスは Step で連続操作のシナリオ (dialogs.md への案内)" "$(has "$U" 'モードレスは、連続操作のシナリオテストを、1 つのテストに `Step` でまとめる')"
ok "ui-test-first: 最小の View にはハンドラ・メッセージマップ・画面モデルへの参照を書かない。UI テストが最初に PASSED なら止まってユーザーに質問する (v2.126.5)" "$([ "$(has "$U" 'ハンドラ・メッセージマップ・画面モデルへの参照を書かない')" = 1 ] && [ "$(has "$U" '止まって、ユーザーに「View を最小に戻して Red を取り直す / このまま続ける」を質問する')" = 1 ] && echo 1 || echo 0)"
ok "ui-test-first: 計画に進め方 (5 段階) を示す。報告に画面モデルの Red・UI テストの Red・TEST_GUARD の行 (そのまま写す) を書く (v2.126.5)" "$([ "$(has "$U" '進め方 (段階。承認の対象。計画の末尾に、そのまま示す)')" = 1 ] && [ "$(has "$U" '**そのまま写す。書き換えない**')" = 1 ] && echo 1 || echo 0)"
echo "PASS=$pass FAIL=$fail"
[ "$fail" = 0 ]
