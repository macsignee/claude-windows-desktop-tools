# GitHub 版 (`gh`)

`SKILL.md` から分けた文書。**GitHub のリモートを作る・つなぐときに、手順 0 の前に読む。** `gh` (GitHub CLI) は、WSL にある (`gh --version`)。

## ネットワーク
`gh auth status`・`gh repo view`・`gh repo create` は、**`github.com` と `api.github.com`** に届く必要がある。Bash の `allowed_domains` に、両方を入れる。届かないときは、`<sandbox_violations>` に、ホストが出る。

## 手順 0 の確認 (読み取りだけ)
1. **認証:**
   ```bash
   gh auth status
   ```
   - 成功: `Logged in to github.com account <アカウント名>` と出る。**アカウント名を、計画に書く。** 出力に、トークン (`Token: ...`) が、伏せ字でも出るが、**引用しない。**
   - 失敗 (`You are not logged into any GitHub hosts`・`authentication required`・`HTTP 401`): **認証の操作 (`gh auth login`・トークンの設定) を、しない。** 「WSL のターミナルで `gh auth login` を実行してください」と伝えて、止まる。
2. **オーナー:** 指定がなければ、`gh auth status` のアカウント名 (個人)。組織を言われたら、そのまま使う。迷うときは、候補を調べて、聞く:
   ```bash
   gh api user/orgs --jq '.[].login'
   ```
3. **同名のリポジトリ:**
   ```bash
   gh repo view <オーナー>/<名前> --json name 2>&1
   ```
   終了コード 0 (見つかった) なら、**別の名前を聞く** (上書き・削除しない)。`Could not resolve to a Repository` (見つからない) なら、使える。ほかの失敗 (ネットワーク・認証) は、止まって伝える。
4. **名前:** 英数字・`-`・`_`・`.`。フォルダ名と同じが既定。違う名前を、言われたら、それ。

## 手順 6a: リモートに、リポジトリを作る
```bash
gh repo create <オーナー>/<名前> --private --source=. --remote=origin
```
- **`--private` が既定。** `--public` は、ユーザーが「公開」と、はっきり言ったときだけ。
- **`--push` は付けない。** コミットの後ろに置く (最初のコミットが済んでから、`git-remote` で push する)。
- 作業フォルダ (`cd <フォルダ>`) で実行する (`--source=.`)。説明を付けるなら `--description "<文>"`。
- 成功すると、`https://github.com/<オーナー>/<名前>` が出る。続けて、`git -C <フォルダ> remote -v` で、`origin` が付いたことを確かめる。
- **`.git/config` に書けないとき** (サンドボックスが拒む): `gh repo create` は、GitHub 側にリポジトリを作るが、`origin` を付けられないことがある。その場合は、**`git-remote` の `--remote-add` で `origin` を付ける** (`bash <Skill群>/git-remote/scripts/git_once.sh <フォルダ> --remote-add https://github.com/<オーナー>/<名前>.git`。Windows の git が書く。ユーザーに頼まない)。付いたら、手順 7 に進む。付かないときだけ、**作られたことと URL を伝え**、ユーザーに、次を、WSL のターミナルで実行してもらう (コマンドは、そのまま示す)。「実行した」と言われたら、手順 7 に進む。
  ```bash
  git -C <フォルダ> remote add origin https://github.com/<オーナー>/<名前>.git
  ```
- **失敗したら:** エラーの原文を、そのまま伝える。作りかけのリポジトリを、削除しない。

## 手順 6b: URL を渡されたとき
`gh repo create` を、飛ばす。`git remote add origin <URL>` だけ。URL は、`https://github.com/<オーナー>/<名前>(.git)` の形。`git@github.com:...` (SSH) は、Windows 側の認証と合わないことがあるので、HTTPS を勧める。トークンが入った URL (`https://<token>@github.com/...`) は、使わない。

## push の前の確認 (計画に書く 1 行)
`gh` のアカウントは、WSL 側の認証。push は、Windows 側の Git (Visual Studio と同じ保管先) で行うので、**アカウントが違う**ことがある。計画に、「push に使う Windows 側のアカウントが、`<アカウント名>` と同じであること」を書き、承認で、確かめる。違うと、`AUTH_REQUIRED` か `REJECTED` (権限なし) になる。
