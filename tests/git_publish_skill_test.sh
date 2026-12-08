#!/usr/bin/env bash
# git_publish_skill_test.sh - git-publish (v2.126.0): フォルダを、新しい GitHub リポジトリにして push するまで、を 1 回の依頼で行う Skill の、構造と規則を検証する。
# 文書の検査だけ (gh・git・ネットワークは使わない。実機の確認は、別に行う)。
# Usage: tests/git_publish_skill_test.sh      (最後に PASS/FAIL の件数。失敗があれば rc=1)
export LC_ALL=C.UTF-8
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
S="$ROOT/skills/git-publish/SKILL.md"
G="$ROOT/skills/git-publish/references/github.md"
pass=0; fail=0
ok() { if [ "$2" = 1 ]; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
has() { grep -qF -- "$2" "$1" && echo 1 || echo 0; }
line() { grep -nF -- "$2" "$1" | head -1 | cut -d: -f1; }

ok "SKILL.md と references/github.md がある" "$([ -f "$S" ] && [ -f "$G" ] && echo 1 || echo 0)"
ok "SKILL.md: name: git-publish、description に GitHub・push・1 回の依頼" "$(head -5 "$S" | grep -q '^name: git-publish$' && head -5 "$S" | grep -q 'GitHub' && head -5 "$S" | grep -q 'push' && head -5 "$S" | grep -q '1 回の依頼' && echo 1 || echo 0)"
ok "SKILL.md は 20KB 以下 (いま $(wc -c < "$S") バイト)" "$([ "$(wc -c < "$S")" -le 20480 ] && echo 1 || echo 0)"
ok "SKILL.md: <Skill群> を使うので、冒頭に「パスの書き方」がある。固定の ~/.claude/skills/<Skill 名> は書かない" "$(grep -q 'パスの書き方' "$S" && ! grep -q '~/\.claude/skills/[a-z]' "$S" "$G" && echo 1 || echo 0)"
ok "SKILL.md: UTF-8・LF・BOM なし (SKILL.md と github.md)" "$(! grep -q $'\r' "$S" "$G" && [ "$(head -c3 "$S" | xxd -p)" != efbbbf ] && [ "$(head -c3 "$G" | xxd -p)" != efbbbf ] && echo 1 || echo 0)"

# 流れの順序 (SKILL.md の見出しの行番号)
a="$(line "$S" '### 0. 確認')"; b="$(line "$S" '### 1. 計画を示して')"; c="$(line "$S" '### 2. `git init -b main`')"; d="$(line "$S" '### 3. `.gitattributes`')"; e="$(line "$S" '### 4. コミット前の確認')"; f="$(line "$S" '### 5. 最初のコミット')"; g="$(line "$S" '### 6. リモートをつなぐ')"; h="$(line "$S" '### 7. push')"; i="$(line "$S" '### 8. 報告')"
ok "流れの順序: 確認 → 計画 → init → .gitattributes → コミット前の確認 → 最初のコミット → リモート → push → 報告" "$([ -n "$a" ] && [ -n "$i" ] && [ "$a" -lt "$b" ] && [ "$b" -lt "$c" ] && [ "$c" -lt "$d" ] && [ "$d" -lt "$e" ] && [ "$e" -lt "$f" ] && [ "$f" -lt "$g" ] && [ "$g" -lt "$h" ] && [ "$h" -lt "$i" ] && echo 1 || echo 0)"
ok "SKILL.md: .gitattributes は最初のコミットより前 (正規化は要らない)" "$(grep -q '最初のコミットより前' "$S" && grep -q 'git add --renormalize. は要らない' "$S" && echo 1 || echo 0)"
ok "SKILL.md: git init -b main、承認は 1 回だけ、承認が出るまで何も作らない" "$(grep -q 'git -C <フォルダ> init -b main' "$S" && grep -q '承認を 1 回だけ' "$S" && grep -q '承認が出るまで、何も作らない' "$S" && echo 1 || echo 0)"
ok "SKILL.md: 入口は 2 つ。(b) URL は gh repo create を飛ばして git remote add origin。URL に認証情報があれば止まる" "$(grep -q '入口は 2 つ' "$S" && grep -q 'git -C <フォルダ> remote add origin <URL>' "$S" && grep -q 'トークン・パスワードが入っていたら' "$S" && echo 1 || echo 0)"
ok "SKILL.md: コミット前の確認 4 つ (空ファイル・ビルド出力・改行・user.name)。問題があれば止まって聞く" "$(sed -n "${e},${f}p" "$S" > /dev/null; sed -n "${e},${f}p" "$S" | grep -q '空ファイル' && sed -n "${e},${f}p" "$S" | grep -q 'ビルド出力' && sed -n "${e},${f}p" "$S" | grep -q '改行' && sed -n "${e},${f}p" "$S" | grep -q 'user.name' && sed -n "${e},${f}p" "$S" | grep -q '止まって' && echo 1 || echo 0)"
ok "SKILL.md: ステージは名前で渡す (git add -A / git add . は、使わない)。pathspec-from-file" "$(grep -q 'pathspec-from-file' "$S" && [ "$(grep -n 'git add -A' "$S" | grep -vc '使わない')" = 0 ] && echo 1 || echo 0)"
ok "SKILL.md: gh repo create の --push は付けない (コミットの後ろ)。push は git-remote の git_once.sh --push --set-upstream --allow-main。自分で git push しない" "$(grep -q '`--push` は付けない' "$S" && grep -q 'git_once.sh <フォルダ> --push --set-upstream --allow-main' "$S" && grep -q '自分で `git push` しない' "$S" && echo 1 || echo 0)"
ok "SKILL.md: 可視性は既定が非公開、公開は「公開」とはっきり言われたときだけ" "$(grep -q '可視性の既定は、非公開' "$S" && grep -q '「公開」と、はっきり言ったときだけ' "$S" && echo 1 || echo 0)"
ok "SKILL.md: gh の認証が要るときは、認証の操作をせず、WSL のターミナルで gh auth login と伝えて止まる" "$(grep -q 'gh auth login' "$S" && grep -q '認証の操作をせず' "$S" && echo 1 || echo 0)"
ok "SKILL.md: 認証情報を探さない・作らない。同名は別の名前を聞く (上書き・削除しない)。push が失敗してもリポジトリは削除しない" "$(grep -q '探さない・作らない・設定しない' "$S" && grep -q '別の名前を聞く' "$S" && grep -q '失敗しても、リモートのリポジトリは、削除しない' "$S" && echo 1 || echo 0)"
ok "SKILL.md: 計画で gh のアカウント名を見せ、push に使う Windows 側のアカウントと同じか 1 行で確認する" "$(grep -q 'gh のアカウント名' "$S" && grep -q 'Windows 側' "$S" && grep -q '1 行で' "$S" && echo 1 || echo 0)"
ok "SKILL.md: main への push (--allow-main) は、計画の承認が、はっきりした了承 (計画に書く)" "$(grep -q '承認が、`main` への push の、はっきりした了承' "$S" && echo 1 || echo 0)"
ok "SKILL.md: .git/config に書けないときは、止まって、コマンドを示して、ユーザーに実行してもらう" "$(grep -q 'could not lock config file' "$S" && grep -q 'ユーザーに、WSL のターミナルで実行してもらう' "$S" && echo 1 || echo 0)"
ok "SKILL.md: ネットワークは github.com と api.github.com (allowed_domains)。ウォッチャーは変えない。Azure DevOps は、まだない" "$(grep -q 'api.github.com' "$S" && grep -q 'allowed_domains' "$S" && grep -q 'ウォッチャーは、変えない' "$S" && grep -q 'Azure DevOps は、まだない' "$S" && echo 1 || echo 0)"
ok "SKILL.md: 持たない操作 (PR・pull・merge・強制 push・削除)。すでにリモートがあれば git-remote" "$(grep -q '強制 push' "$S" && grep -q '`git-remote`' "$S" && echo 1 || echo 0)"
ok "SKILL.md が参照する Skill のパス (<Skill群>/git-remote/scripts/git_once.sh・<Skill群>/new-solution/scripts/new_solution.py) が実在する" "$([ -f "$ROOT/skills/git-remote/scripts/git_once.sh" ] && [ -f "$ROOT/skills/new-solution/scripts/new_solution.py" ] && grep -q '<Skill群>/git-remote/scripts/git_once.sh' "$S" && grep -q '<Skill群>/new-solution/scripts/new_solution.py' "$S" && echo 1 || echo 0)"
ok "SKILL.md: GitHub 固有は references/github.md へ (手順 0 の前に読む)。SKILL.md に gh repo create の引数の完全な行を書かない" "$(grep -q 'references/github.md' "$S" && ! grep -q 'gh repo create <オーナー>' "$S" && echo 1 || echo 0)"

# references/github.md
ok "github.md: gh auth status・認証の失敗は止まる・トークンを引用しない" "$(grep -q 'gh auth status' "$G" && grep -q 'gh auth login' "$G" && grep -q '引用しない' "$G" && echo 1 || echo 0)"
ok "github.md: オーナー (gh api user/orgs) と同名の確認 (gh repo view)。見つかったら別の名前を聞く" "$(grep -q 'gh api user/orgs' "$G" && grep -q 'gh repo view' "$G" && grep -q '別の名前を聞く' "$G" && echo 1 || echo 0)"
ok "github.md: gh repo create <オーナー>/<名前> --private --source=. --remote=origin。--push は付けない。--public は、はっきり言われたときだけ" "$(grep -q 'gh repo create <オーナー>/<名前> --private --source=. --remote=origin' "$G" && grep -q '`--push` は付けない' "$G" && grep -q '`--public` は、ユーザーが「公開」と、はっきり言ったときだけ' "$G" && echo 1 || echo 0)"
ok "github.md: github.com と api.github.com。URL の入口 (HTTPS を勧める・トークン入りの URL は使わない)" "$(grep -q 'github.com' "$G" && grep -q 'api.github.com' "$G" && grep -q 'HTTPS' "$G" && grep -q 'トークンが入った URL' "$G" && echo 1 || echo 0)"
ok "github.md: --push を含む行は、すべて「付けない」(--push を付ける例がない)" "$([ "$(grep -n -- '--push' "$G" | grep -vc '付けない')" = 0 ] && echo 1 || echo 0)"

# 空のフォルダ・内部ファイル (v2.126.1)
ok "SKILL.md: 空のフォルダは質問しない (.gitattributes だけのコミット)" "$(grep -q '`.gitattributes` だけのコミット' "$S" && grep -q '問題にしない (質問しない)' "$S" && echo 1 || echo 0)"
ok "SKILL.md: .claude/・.remember/ をステージから外す (grep -zv)" "$(grep -qF -e 'grep -zv' "$S" && grep -qF -e "'^\\.claude/'" "$S" && grep -qF -e "'^\\.remember/'" "$S" && echo 1 || echo 0)"

# 実機の確認で見つかった 3 点 (v2.126.2)
ok "SKILL.md: .git/config の失敗 (could not write config file・Device or resource busy) では、先に設定が入っていないか読み、入っていれば続ける" "$(grep -q 'could not write config file' "$S" && grep -q 'Device or resource busy' "$S" && grep -q 'すでに入っていないか読む' "$S" && echo 1 || echo 0)"
ok "SKILL.md: gh repo create や git remote add が、エラーを返しても、必ず remote -v を読み、目的の origin があれば手順 7 へ (remote add を頼まない)" "$(sed -n "${g},${h}p" "$S" | grep -q 'エラーを返しても、必ず' && sed -n "${g},${h}p" "$S" | grep -q 'remote -v' && sed -n "${g},${h}p" "$S" | grep -q '手順 7 に進む' && echo 1 || echo 0)"
ok "SKILL.md: 計画に、足すもの (.gitattributes・.gitignore) も含めて、コミットに入るファイルを名前で挙げる。最後の行に main への push の了承を毎回書く" "$(sed -n "${b},${c}p" "$S" | grep -q '足すもの (`.gitattributes`・`.gitignore`) も含めて' && sed -n "${b},${c}p" "$S" | grep -q 'この計画の承認を、`main` への push の了承とします。' && echo 1 || echo 0)"

# origin は git-remote の --remote-add で付ける (v2.129.0)
ok "SKILL.md: 手順 6 は、origin を git-remote の --remote-add で付ける (手動のコマンドは、付かないときだけ)" "$(grep -q 'git_once.sh <フォルダ> --remote-add <URL>' "$S" && grep -q 'それでも付かないとき' "$S" && echo 1 || echo 0)"
ok "references/github.md: gh repo create で origin が付かないときも、--remote-add (ユーザーに頼まない)" "$(grep -q -- '--remote-add' "$ROOT/skills/git-publish/references/github.md" && echo 1 || echo 0)"

# 導線 (README・USAGE・CHANGELOG・VERSION・Skill の数)
n="$(ls "$ROOT/skills" | wc -l)"
ok "README.md: git-publish に触れ、Skill の数 ($n) が、skills/ と一致する" "$(grep -q 'git-publish' "$ROOT/README.md" && grep -q "Skill は $n 個ある" "$ROOT/README.md" && grep -q "Skill ($n 個" "$ROOT/README.md" && echo 1 || echo 0)"
ok "USAGE.md: 表と節に git-publish (承認は 1 回・既定は非公開・gh auth login)" "$(grep -q '(`git-publish`)' "$ROOT/docs/USAGE.md" && grep -q '承認は、1 回だけ' "$ROOT/docs/USAGE.md" && grep -q 'gh auth login' "$ROOT/docs/USAGE.md" && echo 1 || echo 0)"
ok "DESIGN.md 4.100 と CHANGELOG.md 2.126.0 が、git-publish を記録している" "$(grep -q '### 4.100 新しいリポジトリを作って push する' "$ROOT/docs/DESIGN.md" && grep -q '## \[2.126.0\]' "$ROOT/CHANGELOG.md" && grep -q 'git-publish' "$ROOT/CHANGELOG.md" && echo 1 || echo 0)"

echo "PASS: $pass / FAIL: $fail"
[ "$fail" = 0 ]
