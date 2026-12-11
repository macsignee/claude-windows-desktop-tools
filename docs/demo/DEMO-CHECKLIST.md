# デモの事前準備: チェックリスト (ConnSet 30 分版)

**事前準備の項目だけを、列挙した文書。** 当日の進行は `DEMO-RUNBOOK.md`、手順の詳細は `DEMO-PREP.md`、場面の考え方は `DEMO-SCRIPT.md`。

**状態の欄:** ✅ 済み (確認の根拠あり) / ⬜ 未了 / ❓ 未確認 (済みかもしれないが、確かめていない)。**状態は、2026-12-11 10:54 時点。** 確かめた日を、更新のたびに書き換える。

## A. 環境 (Windows・WSL)

| # | 項目 | 担当 | 状態 | 確かめ方 |
|---|---|---|---|---|
| A1 | `claude-windows-desktop-tools` が v2.131.0 以上、配布済み | ユーザー | ✅ | `cat VERSION` / `~/.claude/skills/new-solution/VERSION` |
| A2 | ウォッチャーが、`HOST_VERSION` 2.129.0 以上 | ユーザー | ❓ | ウォッチャーの起動画面。結果ファイルの `RESULT_INFO` の `watcher=` |
| A3 | Windows 側: `MSBUILD_COMMON_DIR`・Visual Studio (MFC・C++ デスクトップ開発)・vcpkg | ユーザー | ✅ | 事前実行で、ビルド・テストが通った (2026-12-09) |
| A4 | GitHub と vcpkg のサーバーに、ホストから届く | ユーザー | ❓ | 場面 5 の `vcpkg search` で確かめる (稽古) |
| A5 | 解像度・表示倍率 (DPI) が、稽古と本番で同じ。画面共有の準備が済んでいる | ユーザー | ⬜ | |

## B. 素材 (入力・資料)

| # | 項目 | 担当 | 状態 | 確かめ方 |
|---|---|---|---|---|
| B1 | 手書きスケッチ `conn-dialog.png` (読み取りの確認済み) | ユーザー | ✅ | `DEMO-ASSETS\docs\conn-dialog.png` (読み取り「確信 高」) |
| B2 | 要件書 `requirement-B.txt` | ユーザー | ✅ | `DEMO-ASSETS\requirement-B.txt` |
| B3 | 成果ページ `conn-result.html` | ユーザー | ✅ | `DEMO-ASSETS\docs\conn-result.html` (リポジトリの版と同じ 152,574 バイト) |
| B4 | `build-test-loop.html` | ユーザー | ⬜ | `DEMO-ASSETS\docs\` に、最新版をコピー |
| B5 | 台本・準備・進行書 (`DEMO-SCRIPT.md`・`DEMO-PREP.md`・`DEMO-RUNBOOK.md`) | ユーザー | ⬜ | `DEMO-ASSETS` のルートは、12-09 の古い版のまま。最新版をコピー |
| B6 | 成果ページと `build-test-loop.html` が、ブラウザで正しく開く (表示・ホバー) | ユーザー | ❓ | 目視 |

**コピーのコマンド (B4・B5):**
```powershell
$src = "\\wsl.localhost\Ubuntu\home\shigene_makoto\src\claude-windows-desktop-tools\docs\demo"
$dst = "C:\Workspace\macsignee\source\repos\ClaudePlayground\DEMO-ASSETS"
Copy-Item "$src\DEMO-RUNBOOK.md","$src\DEMO-PREP.md","$src\DEMO-SCRIPT.md" $dst -Force
Copy-Item "$src\build-test-loop.html","$src\conn-result.html" "$dst\docs" -Force
```

## C. 事前実行の成果 (フォルダ・セッション)

| # | 項目 | 担当 | 状態 | 確かめ方 |
|---|---|---|---|---|
| C1 | P2: `ConnSet.after-scene1` (`/new-solution` 直後。ベースライン `PASSED`) | ユーザー | ✅ | フォルダがある。1-A 案 1 で使う |
| C2 | P3・P4: `ConnSet.pre` (事前実行の完成形。`PASSED`、`TEST_GUARD:` の行あり) | ユーザー | ✅ | 609 ファイル。`build_result.txt` = SUCCESS、`test_result.txt` = PASSED |
| C3 | 事前実行の会話が、残っている。別のコンソールで `claude --resume` により開ける | ユーザー | ❓ | `ConnSet` フォルダで `claude --resume` の一覧に出る |
| C3b | 別のコンソールで、見せる 2 か所 (Red の 9 件失敗・`TEST_GUARD` の ERROR) の位置まで、スクロールしてある。何も入力していない | ユーザー | ⬜ | 稽古で、位置と切り替えの時間 (10〜15 秒) を確かめる |
| C4 | 成果ページの末尾に、セッションの見せ場 (4 か所) の位置がある | 観察係 | ✅ | `conn-result.html` 第 7 節 |
| C5 | セッションと成果ページに、個人情報・社外秘が、写り込んでいない | ユーザー | ❓ | 目視 (コンソールで見せる 2 か所・端末のタイトルバー・フォルダのパス) |

## D. 当日用のフォルダ (`ConnSet.live`)

| # | 項目 | 担当 | 状態 | 確かめ方 |
|---|---|---|---|---|
| D1 | `ConnSet.live` を、`ConnSet.pre` から作成 | ユーザー | ✅ | 573 ファイル (`.vs`・`.remember`・`.git` を除く) |
| D2 | 仕込み: パスワード欄の `ES_PASSWORD` を外す (場面 3 のため) | ユーザー | ✅ | `ConnSet.rc` の `IDC_PASSWORD` の行に `ES_PASSWORD` がない |
| D3 | ベースラインのコミット (`f828326`)。`bin/` を `.gitignore` に追加済み。`git status` がきれい | ユーザー | ✅ | `git log` の先頭が `f828326` |
| D4 | `ConnSet.live.base` に、`.git` を含めて保存 | ユーザー | ✅ | `ConnSet.live` と差分なし (2026-12-11 確認) |
| D5 | 稽古のあと、`ConnSet.live` を `.base` に戻す (`/XD .vs .claude`) | ユーザー | ⬜ | 稽古のたびに実施。戻したあと、ビルド・テストが通り、`git status` がきれい |

## E. GitHub (push・PR まで見せる場合のみ)

| # | 項目 | 担当 | 状態 | 確かめ方 |
|---|---|---|---|---|
| E1 | 非公開リポジトリ `macsignee/ConnSetDemo` がある。`main` に、ベースラインが push 済み | ユーザー | ✅ | GitHub 上で `f828326` を確認 (2026-12-10) |
| E2 | `ConnSet.live` の `origin` が、`ConnSetDemo` を向いている | ユーザー | ✅ | `.git/config` |
| E3 | `gh auth status`: 有効なアカウントが `macsignee` | ユーザー | ❓ | `gh auth status` (2 つのアカウントが、ログイン済み) |
| E4 | 稽古のあと、`feature/host-length` ブランチと PR を、閉じて削除 | ユーザー | ⬜ | 稽古のたびに実施 (push・PR まで見せた場合) |

## F. 起動する物 (稽古・本番の直前)

| # | 項目 | 担当 | 状態 | 確かめ方 |
|---|---|---|---|---|
| F1 | ウォッチャー (`run_watcher.cmd`) を、**`ConnSet.live` に向けて**起動 | ユーザー | ⬜ | 結果ファイルの時刻が、更新される (別のフォルダを向いていないこと) |
| F2 | 演者の Claude Code を、`ConnSet.live` で、新しく起動 (**auto mode は、選ばない**) | ユーザー | ⬜ | |
| F3 | VS を用意 (1-A 案 1: `ConnSet.after-scene1` を開く / 場面 6: `ConnSet.live`) | ユーザー | ⬜ | |
| F4 | 開いておく: 成果ページ・`build-test-loop.html`・事前実行の会話のコンソール (ライブ用とは別) | ユーザー | ⬜ | |
| F5 | 通知を切る。他のウィンドウを閉じる | ユーザー | ⬜ | |

## G. 案 2 (1-A をライブにする場合のみ。**稽古の実測のあとで、標準に格上げするか決める**)

**格上げの判断 (稽古 1 周目のあと):** ① 場面 0〜8 の通しが、30 分に収まる見込みで、`build-test-loop` の解説 (4-0。2 分) の時間が確保できている。かつ ② 案 2 の 1-A (承認・ビルド・構造の説明) が、3 分に収まった。**①②とも満たせば、G を標準の準備にし、RUNBOOK の 1-A を案 2 にする (失敗したら案 1 に切り替える)。満たさなければ、案 1 のまま。** 実測は、`DEMO-PREP.md` 第 6 節の表 (案 2 の実測欄) に記録する。

| # | 項目 | 担当 | 状態 | 確かめ方 |
|---|---|---|---|---|
| G1 | 空のフォルダ `ConnSet.new` を作る | ユーザー | ⬜ | |
| G2 | ウォッチャーを、`ConnSet.new` に向ける。Claude Code も、そこで起動 | ユーザー | ⬜ | |
| G3 | 1-A のあと、ウォッチャーと Claude Code を、`ConnSet.live` に切り替える手順を、決めておく | ユーザー | ⬜ | 稽古で、切り替えの時間を測る |
| G4 | 稽古のたびに、`ConnSet.new` を空に戻す | ユーザー | ⬜ | |

## H. 許可の設定 (稽古の結果で決める)

| # | 項目 | 担当 | 状態 | 確かめ方 |
|---|---|---|---|---|
| H1 | `ConnSet.live\.claude\settings.local.json` を置くか決める (1 周目は、置かない) | ユーザー | ⬜ 未決 | 1 周目の記録で、確認が出た操作を見て決める |
| H2 | 置く場合: 案を、場面 5・7 の縮小に合わせて直す (`gh pr create` などは、外せる) | 観察係 | ⬜ | `docs/RECOMMENDED-SETTINGS.md` の形に合わせる |

## 稽古の前に、最低限そろえるもの

**B4・B5 (コピー) → F1 (ウォッチャー) → F2 (演者の Claude)。** 案 2 を試す場合は、G1・G2 も。

## 準備のあとで、決まっていないこと

- 許可の設定を置くか (H1)。
- 案 2 (ライブの `/new-solution`) を、標準に格上げするか (稽古の実測のあと。基準は、区分 G の冒頭)。
- `conn-result.html` の第 6・7 節 (発表者用) を、聴衆向けと分けるか。
