---
name: git-publish
description: フォルダを、新しい Git リポジトリにして、GitHub に公開 (push) するまでを、1 回の依頼で行う手順。「このフォルダを GitHub に上げて」「新しいリポジトリを作って push して」「この URL のリポジトリにつないで push して」といった依頼で使う。確認 (読み取りだけ) → 計画を示して 1 回承認 → git init -b main → .gitattributes → コミット前の確認 → 最初のコミット → gh repo create (または git remote add) → push (git-remote 経由)、までを通す。可視性の既定は非公開。すでにリモートがあるリポジトリの push は git-remote。GitHub だけ (Azure DevOps は、まだない)。PR の作成・pull・merge・強制 push は持たない。
---

# Git 公開 (フォルダを、新しいリポジトリにして、push するまで)

> **パスの書き方:** `<Skill群>` = この Skill のフォルダ (Base directory) の 1 つ上。ほかの Skill も、そこにある。コマンドでは、実際のパスに置き換える。

**作業全体を、1 回の依頼で任せられる。** 計画を示して、**承認を 1 回だけ**取り、そのあとは、止まらずに進める。止まるのは、問題が見つかったときだけ (手順 4・「止まって聞く場合」)。
GitHub 固有の手順 (`gh` の確認・オーナー・`gh repo create`) は、**`references/github.md`**。**手順 0 の前に、読む。** Azure DevOps は、まだない (必要になったら足す)。

## いつ使うか
- 「このフォルダを GitHub に上げて」「新しいリポジトリを作って push して」「`<URL>` につないで push して」。
- 対象: **まだリモートのないフォルダ** (git のリポジトリでない、または、リポジトリだが、リモートがない)。すでにリモートがあるなら、**`git-remote`** (push・fetch)。
- 持たない: PR の作成、pull・merge・rebase、強制 push、リポジトリの削除・上書き。

## 入口は 2 つ
- **(a) 名前・可視性・オーナーを言われた** → `gh repo create` でリモートに、リポジトリを作る (手順 6a)。
- **(b) URL を渡された** (すでにある空のリポジトリ) → `gh repo create` を**飛ばして**、`git remote add origin <URL>` (手順 6b)。URL に、トークン・パスワードが入っていたら、使わず、止まって、伝える。

## 流れ

### 0. 確認 (読み取りだけ。何も変えない)
1. `references/github.md` の確認 (`gh auth status`・オーナー・同名のリポジトリ)。
2. フォルダの状態: `git -C <フォルダ> rev-parse --is-inside-work-tree` (リポジトリか)、`git -C <フォルダ> branch --show-current`、`git -C <フォルダ> log --oneline -1` (コミットがあるか)、`git -C <フォルダ> remote -v` (リモートがないこと)、`git -C <フォルダ> status --short`。
3. `.gitattributes` の有無 (`ls <フォルダ>/.gitattributes`)。`.gitignore` の有無。
4. `git config user.name` と `user.email` (リポジトリの中なら、そのまま。なければ、`git config --global` を見る)。
5. コミットに入る予定のファイルの下見 (手順 4 の確認項目を、ここで先に調べて、計画に載せる)。

### 1. 計画を示して、1 回承認を取る
次の項目を、短い一覧で示す。**承認が出るまで、何も作らない・変えない。**
- フォルダ、ブランチ (`main`)、すでにリポジトリか (そうなら、`init` と最初のコミットを飛ばす)。
- リモート: 入口 (a) は、`<オーナー>/<名前>`・**可視性** (既定は非公開)。(b) は URL。
- **gh のアカウント名**。「push に使う Windows 側 (Visual Studio の Git) のアカウントが、これと同じであること」を、**1 行で、確認する** (違えば、承認の前に、そう言ってもらう)。
- `.gitattributes` を足すか (なければ足す。`new-solution` の最小版)。
- 最初のコミットに入るファイルを、**足すもの (`.gitattributes`・`.gitignore`) も含めて、すべて名前で挙げる** (件数だけにしない)。**入れないもの** (空ファイル・ビルド出力・`.claude/`・`.remember/`。手順 4)。**実ファイルが 1 つもない (空のフォルダ) ときは、「`.gitattributes` だけのコミット」と書く** (質問しない)。`user.name` / `user.email`。
- push: `main` に、`--set-upstream --allow-main` で、初めて push する。**この計画の承認が、`main` への push の、はっきりした了承になる。** 計画の最後の行に、毎回、そのまま書く: 「この計画の承認を、`main` への push の了承とします。」
**承認の言い方:** 「はい、この内容で進めてください」。はっきりした肯定の返事だけ。ほかの質問への答えは、承認でない。

### 2. `git init -b main` と設定
- リポジトリでなければ、`git -C <フォルダ> init -b main`。すでにリポジトリなら、飛ばす (ブランチは、そのまま)。
- 設定 (`rules/git-wsl.md`): `core.autocrlf false`・`core.fileMode false`。`user.name` / `user.email` が、どこにもなければ、**止まって聞く** (勝手に作らない)。
- **`.git/config` に書けない** (`could not lock config file`・`could not write config file`・`Device or resource busy`・`Operation not permitted`・`Read-only file system`) ときは、**先に、その設定が、すでに入っていないか読む** (`git config --get <キー>`・`git remote -v`)。入っていれば、続ける (ユーザーに頼まない)。なければ、**止まって、実行するコマンドを、そのまま示し、ユーザーに、WSL のターミナルで実行してもらう。** 「実行した」と言われたら、続ける。

### 3. `.gitattributes` (最初のコミットより前)
- なければ、`python3 <Skill群>/new-solution/scripts/new_solution.py <フォルダ> --add-gitattributes` で、最小版を作る (計画で承認ずみ)。**最初のコミットの前なので、`git add --renormalize` は要らない** (出力の、その案内は、読み飛ばす)。
- すでにコミットがあるリポジトリには、足さない (改行だけの変更が、大量に出る)。「`new-solution` の `references/gitattributes.md`」の手順を、案内するだけ。

### 4. コミット前の確認 (問題があれば、止まって聞く)
次を、`git status --short` と `git ls-files` などで調べる。**1 つでも当てはまれば、コミットせずに、止まって、内容を伝え、どうするか聞く** (勝手に消さない・`.gitignore` を書き換えない)。
**次は、問題にしない (質問しない):** 実ファイルがない空のフォルダ (手順 3 の `.gitattributes` が入るので、最初のコミットは成り立つ)。`.claude/`・`.remember/` は、Claude Code の内部ファイルなので、**黙って、ステージから外す** (手順 5。計画の「入れないもの」に書く)。
1. **空ファイル (0 バイト)。** サンドボックスが重ねる `.bashrc`・`.profile`・`.gitconfig`・`.mcp.json`・`.vscode`・`.idea`・`.claude/*` など (`rules/git-wsl.md` 「コミットの前に」の 4)。本物の空ファイルとの区別は、ユーザーに聞く。
2. **ビルド出力・生成物:** `bin/`・`obj/`・`x64/`・`Debug/`・`Release/`・`.vs/`・`vcpkg_installed/`・`.claude-logs/`・`git_*.txt` が、コミットに入る予定に出ている (`.gitignore` がない、または、足りない)。`.gitignore` の追加は、**提案して、承認を得る**。
3. **改行:** `.gitattributes` があるのに、`git ls-files --eol` で、`w/mixed` が出る。
4. **`user.name` / `user.email` が、ない。**

### 5. 最初のコミット
- すでにコミットがあるなら、飛ばす (未コミットの変更が、あれば、**伝えるだけ**。勝手にコミットしない)。
- **ステージは、一覧を作って、名前で渡す** (`git add -A` / `git add .` を使わない)。
  ```bash
  git -C <フォルダ> ls-files -z --others --exclude-standard | grep -zv -e '^\.claude/' -e '^\.remember/' | git -C <フォルダ> add --pathspec-from-file=- --pathspec-file-nul
  ```
  (`.gitignore` で除外された分と、`.claude/`・`.remember/` は入らない。手順 4 で止めた分は、解決してから。)
- メッセージは、ユーザーの指定があればそれ。なければ「最初のコミット」。コミットが、**push の前** (リモートの作成より前) に、済んでいること。

### 6. リモートをつなぐ
- **(a) `references/github.md`** の手順で、`gh repo create` を実行する (非公開・`--source=.`・`--remote=origin`)。**`--push` は付けない** (コミットが済んでから、手順 7 で push する)。**同名があれば、別の名前を聞く (上書き・削除しない)。**
- **(b)** `origin` を付ける。`.git/config` は、サンドボックスで書けないので、**`git-remote` に頼む:** `bash <Skill群>/git-remote/scripts/git_once.sh <フォルダ> --remote-add <URL>` (GitHub の HTTPS の URL だけ。`REMOTE_PENDING` と出たら、数秒後に `git -C <フォルダ> remote -v` で確かめる)。(a) で `origin` が付かなかったときも、同じ (URL は `https://github.com/<オーナー>/<名前>.git`)。WATCHER_NOT_RUNNING なら、ウォッチャーの起動を頼む。**それでも付かないとき**だけ、手動のコマンド `git -C <フォルダ> remote add origin <URL>` を示す。
- つないだあと、**`gh repo create` や `git remote add` が、エラーを返しても、必ず**、`git -C <フォルダ> remote -v` を読む (`gh repo create` は、`origin` を書いたあとで、別の書き込みに失敗することがある)。**目的の URL の `origin` が付いていれば、成功として、手順 7 に進む** (ユーザーに `remote add` を頼まない)。付いていなければ、止まって、報告する (上の手動のコマンドを示す)。

### 7. push (`git-remote` 経由)
Windows の `git.exe` (認証は VS の Git と同じ) で、push する。**自分で `git push` しない。**
```bash
bash <Skill群>/git-remote/scripts/git_once.sh <フォルダ> --push --set-upstream --allow-main
```
- 結果の読み方は、**`git-remote` の SKILL.md の表** (`OK`・`AUTH_REQUIRED`・`REJECTED`・`WATCHER_NOT_RUNNING` など)。`UPSTREAM_PENDING:` と出たら、数秒待って、`--status` で、上流を確かめる。
- **失敗しても、リモートのリポジトリは、削除しない。** 状況 (どこまで済んだか) を伝えて、止まる。`AUTH_REQUIRED` なら、VS (Git > プッシュ) で、1 回サインインしてもらい、もう一度、この手順 7 だけ実行する。
- ウォッチャーは、起動済みとして、そのまま実行する (起動しているかは、質問しない。`WATCHER_NOT_RUNNING` のときだけ、起動を頼む)。

### 8. 報告して、終わる
次を、短く書く: リモートの URL、可視性、ブランチ、コミットの件数、`.gitattributes` を足したか、`UPSTREAM` の状態、注意 (`git_*.txt` を `.gitignore` に入れるか、など)。

## 守ること
- **可視性の既定は、非公開。** 公開 (`--public`) は、ユーザーが「公開」と、はっきり言ったときだけ。
- **gh の認証が要る** (`gh auth status` が、認証の失敗を返す・`authentication required`) ときは、**認証の操作をせず**、「WSL のターミナルで `gh auth login` を実行してください」と伝えて、止まる。
- **認証情報 (トークン・パスワード・鍵) を、探さない・作らない・設定しない。** URL に埋め込む案も、出さない。`gh auth status` の出力に、トークンが見えても、引用しない。
- **同名のリポジトリがあれば、別の名前を聞く。** 上書き・削除・強制 push は、しない。
- **`main` への push (`--allow-main`) は、計画に書いて、承認されたときだけ。**
- **ネットワーク:** `gh repo create` と `gh repo view` は、`github.com` と `api.github.com` に届く必要がある (Bash の `allowed_domains`)。
- ウォッチャーは、変えない。結果のファイル (`git_result.txt` など) は、コミットしない。

## 止まって聞く場合 (まとめ)
`gh` の認証が要る・`user.name` がない・手順 4 の問題 (空ファイル・ビルド出力・改行)・同名のリポジトリがある・`.git/config` に書けない・URL に認証情報が入っている・`AUTH_REQUIRED`・`REJECTED`。**止まるときは、何が起きたか、どこまで済んだか、次に、何をするかを、短く書く。**
