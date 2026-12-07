#!/usr/bin/env bash
# git_branch_rule_test.sh - 生成する CLAUDE.md の「ブランチと PR」の節 (v2.127.0) と、PR.md の除外 (.gitignore)、USAGE.md の案内の検証 (Windows 不要)。
# Usage: tests/git_branch_rule_test.sh      終了コード: 0 すべて OK / 1 失敗あり
export LC_ALL=C.UTF-8
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NS="$ROOT/skills/new-solution/scripts/new_solution.py"
PASS=0; FAIL=0
ok() { if [ "$2" = 1 ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); echo "FAIL: $1"; fi; }
has() { grep -q -F -e "$2" "$1" && echo 1 || echo 0; }
all1() { case "$1" in *0*) echo 0 ;; *) echo 1 ;; esac; }
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT

# 1. ひな形 (4 つ) すべてが、節を足している
ok "new_solution.py: 4 つのひな形すべてが BRANCH_RULE を足している" "$([ "$(grep -c '^    out += BRANCH_RULE$' "$NS")" = 4 ] && echo 1 || echo 0)"

# 2. 生成された CLAUDE.md に節がある (C++ / WPF / WinForms / C# DLL)
gen() { # <名前> <引数...>
    local n="$1"; shift
    python3 "$NS" "$T/$n" "$@" >/dev/null 2>&1
    echo "$T/$n/CLAUDE.md"
}
C1="$(gen cpp --type console --layers none --tests none)"
C2="$(gen wpf --type wpf --layers none --tests none)"
C3="$(gen wf --type winforms --layers none --tests none)"
C4="$(gen dll --type csharp-dll --layers none --tests none)"
for pair in "C++:$C1" "WPF:$C2" "WinForms:$C3" "C# DLL:$C4"; do
    label="${pair%%:*}"; f="${pair#*:}"
    ok "$label の CLAUDE.md: ブランチと PR の節がある (git のリポジトリのときの条件つき)" "$([ -f "$f" ] && all1 "$(has "$f" '## ブランチと PR (git のリポジトリのとき)')$(has "$f" 'git switch -c <種別>/<名前>')$(has "$f" '`main` へ直接コミットしない')" || echo 0)"
    ok "$label の CLAUDE.md: PR.md・再読み込みの案内" "$([ -f "$f" ] && all1 "$(has "$f" '1 行目がタイトル')$(has "$f" '`PR.md`')$(has "$f" 'すべて再読み込み')$(has "$f" 'git log main..HEAD')$(has "$f" 'git diff main...HEAD --stat')$(has "$f" '.git/info/exclude')$(has "$f" '「PR を作って」と頼まれたら')$(has "$f" 'gh pr create --base main')$(has "$f" 'api.github.com')$(has "$f" 'マージしない')" || echo 0)"
    ok "$label の CLAUDE.md: 既存の規則 (コミットは指示があるときだけ・git-wsl.md) が残っている" "$([ -f "$f" ] && all1 "$(has "$f" '`git commit` / `git push` は、ユーザーの指示があるときだけ。')$(has "$f" 'git-wsl.md')" || echo 0)"
done

# 3. 節は短い (毎ターン、文脈に入る)
len="$(python3 -I - "$ROOT/skills/new-solution/scripts" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import new_solution as N
print(len(N.BRANCH_RULE))
PY
)"
ok "BRANCH_RULE は 700 文字以下 (今は $len)" "$([ "$len" -le 700 ] && echo 1 || echo 0)"

# 4. .gitignore (C++ / .NET) に PR.md
ok "C++ の .gitignore に PR.md" "$(has "$T/cpp/.gitignore" 'PR.md')"
ok ".NET の .gitignore に PR.md" "$(has "$T/wpf/.gitignore" 'PR.md')"
ok "既存の .gitignore の項目は残っている (.claude-logs/ と git_output.txt)" "$(all1 "$(has "$T/cpp/.gitignore" '.claude-logs/')$(has "$T/cpp/.gitignore" 'git_output.txt')")"

# 5. 既存の CLAUDE.md は、上書きしない (規則は、既存のプロジェクトに入らない)
mkdir -p "$T/keep" && printf '# CLAUDE.md (keep)\n' > "$T/keep/CLAUDE.md"
python3 "$NS" "$T/keep" --type console --layers none --tests none >/dev/null 2>&1
ok "既存の CLAUDE.md は、上書きしない (節は入らない)" "$([ "$(head -n 1 "$T/keep/CLAUDE.md")" = '# CLAUDE.md (keep)' ] && [ "$(has "$T/keep/CLAUDE.md" 'ブランチと PR')" = 0 ] && echo 1 || echo 0)"

# 6. USAGE.md
ok "USAGE.md: WSL の gh で PR を作る手順 (gh auth status・gh pr create・allowed_domains・Windows の gh は使わない・5.1 の文字化け)" "$(all1 "$(has "$ROOT/docs/USAGE.md" 'ブランチを切って、PR の説明を Claude に書かせ、PR を作らせる')$(has "$ROOT/docs/USAGE.md" 'gh auth status')$(has "$ROOT/docs/USAGE.md" 'gh pr create --base main')$(has "$ROOT/docs/USAGE.md" '`api.github.com`')$(has "$ROOT/docs/USAGE.md" 'Windows の PowerShell の `gh` は、使いません')$(has "$ROOT/docs/USAGE.md" '日本語が化ける')$(has "$ROOT/docs/USAGE.md" '実機で確認済み')")"
ok "rules/git-wsl.md: PR の作成は WSL の gh (マージはユーザー)" "$(all1 "$(has "$ROOT/rules/git-wsl.md" 'PR の作成は、頼まれたときだけ、WSL の `gh` で行う')$(has "$ROOT/rules/git-wsl.md" 'pull・merge・rebase・マージは、ユーザー (VS)')$(has "$ROOT/rules/git-wsl.md" '`api.github.com`')")"

echo "PASS=$PASS FAIL=$FAIL"
[ "$FAIL" = 0 ]
