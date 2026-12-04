# 引き継ぎ: 2026-12-04 夜 (git-publish の実機の確認が終わった)

**最新の引き継ぎは、この文書。** `docs/HANDOFF-2026-12-04.md` (git-publish の経緯と、実機の確認の結果の表) と `docs/HANDOFF-2026-12-03.md` (全体の決めたこと・落とし穴) は、そのまま有効。この文書は、その上に重ねて読む。

リポジトリ: `macsignee/claude-windows-desktop-tools` (WSL: `~/src/claude-windows-desktop-tools`)。**main は v2.126.2** (配布済み。`~/.claude/skills/git-publish/VERSION` が 2.126.2、`SKILL.md` に `Device or resource busy` あり、と確認した)。`macsignee/claude-spec-workflow` は v1.9.3 (触っていない)。この文書の PR のほか、マージされていないブランチは、ない。

## 0. 次のセッションの、最初の依頼文
```
~/src/claude-windows-desktop-tools の docs/HANDOFF-2026-12-04-night.md を読んで、引き継いで。
まず git switch main && git pull (allowed_domains に github.com) で最新にして、cat VERSION を確認して (2.126.2 以上)。
そのあと、第 3 節の残りのうち、私が指示したものを進めて。コミット・PR は、私が指示したあと。
```

## 1. やったこと (2026-12-04 の夜。すべてマージ・配布済み)
| PR | 版 | 内容 |
|---|---|---|
| #382 | (文書のみ) | `git-publish` の実機の確認の結果を、`CHANGELOG.md` の 2.126.0 と `HANDOFF-2026-12-04.md` に記録 |
| #383 | v2.126.2 | `git-publish` の `SKILL.md`: (1) `.git/config` に書けないとき、先に読んで確かめる (2) 計画に、コミットに入るファイルを、足すものも含めて名前で挙げる (3) 計画の最後の行に、`main` への push の了承を毎回書く。テスト 3 件追加 (32 → 35 件) |

**git-publish の実機の確認は、終わった** (v2.126.1。場合 3 `GpStop1`・場合 4 `GpEmpty1`・場合 1 `GpNew1`・場合 2 `GpUrl1`、すべて合格)。GitHub の `claude-gp-check-1`〜`4` は、ユーザーが削除した (`gh repo view` で、4 つとも存在しないと確認した)。

## 2. 決めたこと (蒸し返さない)
- **`.git/config` の件の結論:** サンドボックスは、`git remote add` の書き込みを `error: could not write config file .git/config: Device or resource busy` で拒む (git が `.git/config.lock` を作り、本体へ rename で置き換えるのを、保護している)。`SKILL.md` の案内 (コマンドを示して、ユーザーが WSL のターミナルで実行) は、そのまま働く。`git init`・コミット・ウォッチャー経由の push (`git_once.sh --push --set-upstream`) は通る。
- **ただし、`gh repo create` が `origin` を書く回がある** (`GpStop1`。`GpEmpty1`・`GpNew1` では書かれなかった。理由は不明)。失敗したら、頼む前に、先に `git remote -v` を読む (v2.126.2 で、`SKILL.md` に入れた)。
- **アカウント:** Windows 側の Git Credential Manager には、`macsignee` と別のアカウントの 2 つが保存されていたが、4 回とも `macsignee` で push が通った。どちらが使われるかは、直接確認していない (通れば、問題にしない)。
- **ウォッチャー:** 確認用フォルダごとに起動する。起動していないと、push で `WATCHER_NOT_RUNNING` になり、セッションが起動を頼む (案内は働いた。直さない)。
- **コミット・push・PR は、ユーザーが「コミットして PR」と言ったときだけ。** マージ・配布・実機の確認は、ユーザー。

## 3. 残作業 (NEXT-STEP)
どれも急がない。**ユーザーが、どれを進めるか指示する。**

### 3-1. ユーザーの作業
- 確認用フォルダの削除: `GpNew1`・`GpUrl1`・`GpStop1`・`GpEmpty1` (`C:\Workspace\macsignee\source\repos\ClaudePlayground` の下)。前の引き継ぎの、`ScnWf1`・`ScnWpf1`・`ScnMfc1`・`DsWf1`・`DsWpf1`・`DsMfc1`・`TfmWf1` も、まだなら。
- マージ済みのローカルブランチの整理 (任意。`git branch --merged main` に、10 本ほど出る)。申し出たが、依頼されていない。

### 3-2. R18 の直し (v2.125.19) の実機の確認
ユーザーが、`/new-solution` を、WPF・WinForms で、2〜3 回やり、作成後に `MSBUILD_COMMON_DIR` とウォッチャーの質問が出ないことを確かめる (出る回と出ない回があるので、1 回では足りない)。出たら、その画面の文言を貼ってもらい、再発として直す。

### 3-3. v2.126.2 の、実機での再確認 (任意)
`origin` が先に設定される場合 (`GpStop1` と同じ) で、`git remote add` を頼まずに、push に進むか。次に、`git-publish` を使うときに、見ればよい。わざわざ、確認用フォルダを作る必要はない。

### 3-4. デモの稽古
保留 (`docs/demo/DEMO-PREP.md` の第 5 節)。

## 4. 落とし穴 (この日に分かったこと)
- **`.git/config` の書き込みは、サンドボックスの中から、できない。** 確認のための読み取り (`cat .git/config`・`git config --get`・`git remote -v`) は、できる。書き込みの失敗を、「リモートが付いていない」と決めつけず、先に読む。
- **セッションの報告は、裏づけてから信じる。** `GpStop1` では、セッションが「`origin` の追加が失敗した」と言ったが、実際には、`origin` が付いていた (`.git/config` の更新時刻と `git remote -v` で分かった)。報告の確認は、`git log`・`git remote -v`・`gh repo view`・`gh api repos/<オーナー>/<名前>/git/trees/main` (GitHub 側のファイル一覧) で行う。
- **サンドボックスの中から `git` を、`/mnt/c/...` のフォルダに、実行するとき、`cd` は不要。** `git -C <フォルダ>` か、`cd <フォルダ> && git ...` のどちらでもよい。シェルの cwd は、コマンドごとに、リセットされる。
- **`bind_pr` (PR をセッションに紐づける) は、auto mode の分類器に拒否されることがある** (`[Unsanctioned Communication]`)。PR の作成・push は通る。紐づけが要るなら、`mcp__ccd_pr__bind_pr` の許可ルールを、設定に足す (`update-config`)。
- ほかは、`docs/HANDOFF-2026-12-04.md` の第 5 節と、`docs/HANDOFF-2026-12-03.md` の第 4 節のとおり。
