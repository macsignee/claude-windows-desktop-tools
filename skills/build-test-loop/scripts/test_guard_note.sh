#!/usr/bin/env bash
# test_guard_note.sh - テストの改変の検査 (test_guard.py check) の結果を、`TEST_GUARD:` の行で、出力の末尾に出す。
#
# Usage: test_guard_note.sh <solution_dir>
# 何も出さない場合: 基準 (.claude-logs/test_guard_base/) がなく、今回の実行がテストの失敗 (FAILED) でない or すでに知らせた / テストファイルがない / python3 がない / フォルダがない。
#   基準がないときに「作れ」と促さないのは、Green のあとに snapshot を取られると、改変が、基準に取り込まれてしまうため
#   (基準を作るのは、Red を確認した直後だけ。cpp-test-first / csharp-test-first / ui-test-first の手順)。
# 出力 (1〜6 行。終了コードは、常に 0。ビルドとテストの結果には、影響しない):
#   TEST_GUARD: OK (error 0 / warning 0 / review 0)
#   TEST_GUARD: REVIEW (warning N / review N) -- 全文は、`test_guard.py check` で
#   TEST_GUARD: ERROR (error N / ...)  + error の行 (最大 5 行) + 「元に戻すか、止まって確認する」
#   TEST_GUARD: NO_BASELINE -- ... (基準がなく、テストが失敗したとき、ソリューションごとに 1 回だけ。v2.131.0)
# build_test_once.sh (uitest_once.sh は、自分の出力の末尾で呼ぶ) が、終了時に呼ぶ。
DIR="${1:-}"
[ -n "$DIR" ] && [ -d "$DIR" ] || exit 0
if [ ! -d "$DIR/.claude-logs/test_guard_base" ]; then
    # 基準がない: 今回の実行が、テストの失敗 (test_result.txt が FAILED。Red の瞬間) で、まだ知らせていないときだけ、1 回、知らせる。
    #   PASSED / BUILD_FAILED などでは出さない (Green のあとに snapshot を促すと、改変を基準に取り込んでしまう)。
    #   知らせたら、目印 (.claude-logs/test_guard_nobase_hint) を置く。snapshot が、基準を作るとき、目印を消す。
    hint="$DIR/.claude-logs/test_guard_nobase_hint"
    if [ -f "$DIR/test_result.txt" ] && [ ! -e "$hint" ] \
       && [ "$(tr -d '\r\n ' < "$DIR/test_result.txt" 2>/dev/null)" = "FAILED" ]; then
        mkdir -p "$DIR/.claude-logs" 2>/dev/null && : > "$hint" 2>/dev/null
        echo "TEST_GUARD: NO_BASELINE -- テストの基準がない (この表示は、1 回だけ)。いまの失敗が、Red (スタブ起因のアサーション失敗) なら、確認したあとに snapshot を取る (手順は、cpp-test-first / csharp-test-first / ui-test-first)。通常の失敗なら、無視してよい。Green のあとには、取らない"
    fi
    exit 0
fi
command -v python3 >/dev/null 2>&1 || exit 0
guard="$(dirname "${BASH_SOURCE[0]}")/test_guard.py"
[ -f "$guard" ] || exit 0
TG="$(cd "$(dirname "$guard")" && pwd)/test_guard.py"   # 全文を出すコマンドに、実際のパスを使う (ホームでも、プロジェクトの .claude/skills でも)

out="$(python3 -I "$guard" check "$DIR" --max-lines 400 2>/dev/null)"
rc=$?
summary="$(printf '%s\n' "$out" | head -n 1)"
case "$summary" in "test_guard: error "*) ;; *) exit 0 ;; esac   # 基準なし (rc 3)・引数の誤りなどは、出さない
counts="${summary#test_guard: }"; counts="${counts%% (*}"      # error N / warning N / review N

if [ "$rc" = 1 ]; then
    echo "TEST_GUARD: ERROR ($counts)"
    printf '%s\n' "$out" | grep -a -E '^TMG[0-9]+ +error ' | head -n 5
    echo "  -> Red のあとに、テストが改変された。ユーザーの明示的な許可なしに、通してはいけない: 元に戻すか、止まって確認する (承認されたら、snapshot --approved で基準をやり直す。**承認なしに、snapshot を取り直さない**)。全文: python3 -I \"$TG\" check \"\$SLN_DIR\""
else
    warn="$(printf '%s' "$counts" | sed -n 's/.*warning \([0-9]*\).*/\1/p')"
    rev="$(printf '%s' "$counts" | sed -n 's/.*review \([0-9]*\).*/\1/p')"
    if [ "${warn:-0}" != 0 ] || [ "${rev:-0}" != 0 ]; then
        echo "TEST_GUARD: REVIEW ($counts) -- warning / review は、変更前後を、ユーザーに見せる。全文: python3 -I \"$TG\" check \"\$SLN_DIR\""
    else
        echo "TEST_GUARD: OK ($counts)"
    fi
fi
exit 0
