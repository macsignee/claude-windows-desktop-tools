# 変更履歴

形式: [バージョン] 日付 / 変更の要点。契約 (ファイル名・結果の値・終了コード) を変えたときは、そのことを明記する。

## [2.131.0] 2026-12-09 (`build-test-loop`: 基準がないとき、テストが失敗した実行で、`TEST_GUARD: NO_BASELINE` を 1 回だけ知らせる)

- **きっかけ:** 稽古 (12-07) で、Red のあとに `snapshot` を取り忘れると、`test_guard` が黙って動かない (基準がない) ことに気づけなかった。毎回出す案は、テストファーストを使わないプロジェクトで雑音になるので、出す条件を設計した (HANDOFF-2026-12-08 の第 4 節 5)。
- **変えたこと:**
  1. **`test_guard_note.sh`:** 基準がなく、`test_result.txt` が `FAILED` (Red の瞬間) で、目印 `.claude-logs/test_guard_nobase_hint` がないときだけ、`TEST_GUARD: NO_BASELINE -- ...` を 1 行出し、目印を置く。`PASSED`・`BUILD_FAILED`・結果なしでは出さない (Green のあとに `snapshot` を促すと、改変を基準に取り込むため)。`build_test_once.sh` と `uitest_once.sh` は、どちらも、この note を呼ぶので、変更なし。
  2. **`test_guard.py snapshot`:** 基準を作るとき、目印を消す (基準が消えたら、また 1 回知らせる)。
  3. **`references/results.md`:** 行の意味を書いた。
- **テスト:** `tests/test_guard_test.sh` に 7 件 (PASSED・BUILD_FAILED・結果なしで出ない / FAILED で 1 行・1 回だけ / snapshot で目印が消える / 基準があるときは出ない)。
- **限界:** 通常のテストを使うプロジェクトでも、最初の失敗で、1 回だけ出る。目印を書けない環境では、毎回出る。終了コード・1 行目の結果は、変わらない。
- **配布:** `install.sh --skills-only`。

## [2.130.0] 2026-12-08 (`cpp-test-first`・`csharp-test-first`・`build-test-loop`: 状態を持つ項目の、局面ごとの洗い出しを足した)

- **きっかけ:** 稽古 (MiniCad) で、新規ドキュメントが、起動直後から「変更あり」になる不具合を、実機で見つけた。仕様は「ファイルを開いただけでは変更ありにしない」だけで、新規作成の局面が書かれておらず、テストも、書かれた局面だけを確かめていた。同じ版を、独立したレビュアーに読ませた実験 (2026-12-08) では、仕様と、フレームワークの標準の動作から、不具合を見つけた。ここでは、**書かせる側の手順**として、安い規則を足す。
- **変えたこと:**
  1. **`skills/build-test-loop/references/state-paths.md` (新):** 状態を持つ項目を挙げ、局面 (起動直後・新規作成・読み込み・編集・保存・取り消し / やり直し・全消去 / リセット・終了) を一度ずつ通して、期待する状態を決める。コードから、状態を書き換える箇所と、通知を受けて書き換える箇所を、逆引きする。局面ごとの行を、テストケースの表に足す。単体テストできない層の局面は、手動の確認項目か UI テストの行にする。**フレームワークによらない** (特定の部品名を書かない。テストが確かめる)。
  2. **`cpp-test-first`・`csharp-test-first` の手順 1:** 「状態を持つ項目があるときは、計画のテストケースを使うときも、先に `state-paths.md` を読む。局面の行が足りなければ、テストを書く前に、計画の修正をユーザーに提案する」を 1 行足した (`csharp-test-first` は 31,872 / 32,000 バイト)。
- **置き場所の理由:** `/add-feature` から呼ばれると、手順 1 は計画のテストケースをそのまま使う。そのため、`/add-feature` の計画の段階でも読ませる (`claude-spec-workflow` 側の対応は、別の版)。
- **テスト:** `tests/state_paths_rule_test.sh` (10 件)。
- **限界:** 規則は、書かせるだけで、見落としを防げない。承認のゲートで、ユーザーが表を見る運用が、最後の網。`implementation-validator` (独立した検証) は、保留。
- **配布:** `install.sh --skills-only`。

## [2.129.0] 2026-12-08 (`git-remote`・`git-publish`・ウォッチャー: `origin` の追加 (`--remote-add`) を、Windows の git に頼めるようにした。ユーザーに `git remote add` を頼まなくてよい)

- **きっかけ:** `git-publish` で GitHub に公開するとき、`.git/config` に書けない (サンドボックスが拒む) ので、`git remote add origin <URL>` の実行をユーザーに頼んでいた。Windows 側の git.exe なら書ける。
- **変えたこと:**
  1. **`git_once.sh --remote-add <URL>` (新)** と、ウォッチャーの `remote-add <URL>` (`host-tools/lib/git-remote.ps1`): `origin` が**ないときだけ**追加する。**GitHub の HTTPS の URL だけ** (認証情報・クエリ・`..`・SSH・ほかのホストは、`BAD_ARGS`)。名前は `origin` だけ。`origin` がすでに同じ URL なら何もしない (`REMOTE_EXISTS:`)。**別の URL なら断る** (付け替えない)。`--fetch` / `--push` / `--status` と併用しない。
  2. **`.git/config` は、実行中は書けない** (`UPSTREAM_PENDING` と同じ)。そのため、**結果を返したあと**に、ウォッチャーが追加する (`REMOTE_PENDING:`。最大 30 秒、1 秒おきに再試行)。`--status` の `REMOTE:` で確かめる。
  3. **`git-publish` の手順 6 と `references/github.md`:** `origin` を `--remote-add` で付ける。手動のコマンドをユーザーに示すのは、それでも付かないときだけ。
  4. **`git-remote` の `SKILL.md`・`host-tools/README.md`:** 手順・結果・「持たない操作」(付け替え・別のリモート・SSH) を書いた。
- **テスト:** `tests/git_once_test.sh` (85 件)・`tests/git_publish_skill_test.sh` (37 件)。引数の検査・フラグの中身・ウォッチャーの静的な検査・文書。**PowerShell の実機は、未確認** (Windows で `--remote-add` を 1 回通す: 新しい空のフォルダで `git init` のあと)。
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.129.0)。
- **変えないこと:** 強制 push・削除・pull・merge・rebase を持たないこと。push の挙動。

## [2.128.1] 2026-12-08 (`new-solution`: 完了報告の様式を 2 点直した。層の種類の書き方・「次の行動」の TDD の案内)

- **きっかけ:** R18 の実機確認 (WPF 2 回・WinForms 1 回。質問は出ず、合格) で、報告に 2 点の気づきがあった。
- **変えたこと (`skills/new-solution/SKILL.md` の手順 7 の様式。2 行):**
  1. **「層」:** 種類の書き方を足した。.NET は役割 (data / logic / viewmodel)、C++ は `--layer-kind` の値 (dll / lib など)。回によって `dll` と `data`/`logic` に揺れていた。
  2. **「次の行動」:** 「テストを先に書く (Red から) なら「先にテストを書いて」と頼む」を足した。作成直後のベースラインが Green で、Red がないのは仕様 (Red は `cpp-test-first` / `csharp-test-first` の機能追加の手順)。
- **テスト:** `tests/new_solution_test.sh` に 2 件。
- **見送り:** 報告の末尾に出る「git リポジトリではないので…」の一文は、この Skill の外の規則から出るので、直さない。
- **既存のプロジェクトには関係しない** (報告の様式だけ。配布すれば効く)。

## [2.128.0] 2026-12-07 (`new-solution`・`rules/git-wsl.md`・`docs/USAGE.md`: PR の作成を、Windows の `gh` (ユーザー) から、WSL の `gh` (「PR を作って」と頼んだとき、Claude) に変えた)

- **きっかけ:** `docs/USAGE.md` の `gh pr create` (PowerShell) を実機で確かめた。(1) このマシンの Windows には `gh` が入っていなかった。(2) Windows PowerShell 5.1 は、BOM なしの `PR.md` を `Get-Content` で読むと、日本語が化ける (`-Encoding UTF8` を付ければ読める)。(3) 一方、WSL の `gh` は、`allowed_domains` (`github.com` と `api.github.com`) を付ければ、サンドボックスから GitHub に届き、日本語のタイトルと本文が化けずに PR になった (使い捨ての PR で確認。閉じた)。PR の作成は、作業フォルダを書き換えないので、ユーザーの操作にする理由がない。
- **変えたこと:**
  1. **生成する `CLAUDE.md` のひな形 (`BRANCH_RULE`):** 「PR は作らない」を外し、「「PR を作って」と頼まれたら、`git-remote` で push 済みを確かめ、WSL の `gh` で作る (`gh pr create --base main --title "$(head -n1 PR.md)" --body "$(tail -n +2 PR.md)"`)。マージしない」を足した。文字数の上限 (700) に収めるため、ほかの行を少し詰めた (意味は同じ)。
  2. **`rules/git-wsl.md`:** 「pull・merge・rebase・PR・マージは、ユーザー」から PR を外し、「PR の作成は、頼まれたときだけ、WSL の `gh` で行う」の項を足した。
  3. **`docs/USAGE.md`:** 「Windows で PR を作る」の段落を、WSL の `gh` の手順に書き換えた。Windows の `gh` は、使わない旨と、5.1 の文字化けの理由を書いた。
- **テスト:** `tests/git_branch_rule_test.sh` (20 件)。ひな形の新しい行・`rules/git-wsl.md`・`docs/USAGE.md` の文言を検査する。
- **既存のプロジェクトには、入らない** (`CLAUDE.md` は、すでにあれば上書きしない)。`rules/git-wsl.md` は、配布すれば効く。
- **変えないこと:** `PR.md` の書き方・`.gitignore`・`git-remote` の挙動。PR のマージ (ユーザー)。

## [2.127.3] 2026-12-07 (`new-solution`・`rules/mfc-cpp.md`: 「ロジック層・データ層に GUI を置かない」の規則を足した。デモの台本 (場面 3) を、`cpp-test-first` の実際の動きに合わせた)

- **きっかけ:** デモの稽古の場面 4。演者が、ロジック層 (`ShapeListModel`) に `AfxMessageBox` を置く計画を立て、そのまま実装した。無人のテストが、ダイアログで止まった。`mfc-check` の `LAY001` が、実装のあとに検出して、直った (`HANDOFF-2026-12-07.md` の第 3 節の 5)。
- **変えたこと:**
  1. **C++ の `CLAUDE.md` のひな形** (層があるとき。「層と依存の向き」の節): 「UI 層には、業務ルールを書かない。」の次に、1 行を足した (約 170 バイト): ロジック層・データ層に、GUI の型・関数 (`AfxMessageBox`・`CWnd`・ダイアログ) を置かない。エラーの表示は UI 層が行い、ロジック層は結果 (文字列・`bool`) を返す (`mfc-check` の LAY001)。
  2. **`rules/mfc-cpp.md`:** 「層と GUI」の節を足した (MFC のファイルを触るときに読み込まれる)。無人のテストがダイアログで止まること、`LAY001` (error) が検査することも書いた。
  3. **`docs/demo/DEMO-SCRIPT.md` (場面 3):** 「計画が示される。承認するまで、何も作らない」を、`cpp-test-first` の実際の動き (テストケースの表 → スタブとテスト → `Red` → **Red の確定が承認** → 実装) に直した。スキルは変えていない (設計どおりの動きで、台本の期待が合っていなかった)。
- **テスト:** `tests/layer_gui_rule_test.sh` (8 件): ひな形の 1 行・直前の行・既存の規則が残る・層なしでは出ない・`mfc-cpp.md` の節・BOM なし LF・台本の文言。全 62 本のテストが通る。
- **直さないと決めたもの (課題 4・7・13):** 4 (Plan モード + auto mode で `cpp-test-first` が呼ばれない) は、auto mode を選ばない運用 (`DEMO-PREP.md`)。7 (`vcpkg search` が `WebSearch` で代用される) は、`add-package` を呼べば、ウォッチャー経由で動く (`add-package` の `SKILL.md` に、すでに書いてある)。13 (編集の前の `--status` が実行されない) は、台本の順序 (先に「Visual Studio で開いて」) で起きない。
- **既存のプロジェクトには、入らない** (`CLAUDE.md` は、すでにあれば上書きしない)。`rules/mfc-cpp.md` は、配布すれば効く。
- **変えないこと:** `cpp-test-first`・`add-package`・`vs-debug`・`ui-test-first` の `SKILL.md`。

## [2.127.2] 2026-12-07 (`build-test-loop`: `test_guard.py snapshot` が、基準があるとき、先にいまのテストと比べ、error があれば断る (rc 4)。承認のあとに `--approved` を付ける)

- **きっかけ:** デモの稽古の場面 4 (1 回目)。`TEST_GUARD: ERROR` (`TMG001`。移動したテストの名前が変わった) が出たのに、演者は、その 14 秒後に `snapshot` を取り直して、error を通し、完了報告にも書かなかった (`HANDOFF-2026-12-07.md` の第 3 節の 1)。テストの検査は、正しく error を出していた。**問題は、黙って基準を取り直せたこと。**
- **直したこと:**
  1. **`test_guard.py snapshot`:** すでに基準があるとき、基準を作り直す前に、いまのテストと基準を比べる (`check` と同じ)。**error があれば、基準をそのままにして、断る (終了コード 4)。** error の行 (最大 8 件) と、「止まって、ユーザーに確認する。承認されたときだけ `snapshot --approved`」を出す。`check` を先に実行していなくても、断る。
  2. **`--approved`:** ユーザーが改変を承認したあとにだけ付ける。error を含めて基準を作り直し、出力に「承認つき: error N 件を、基準に取り込んだ。報告に書く」と出す。
  3. **変わらないもの:** 基準がないとき (最初の `snapshot`)、error がないとき (テストを足しただけ・warning / review だけ) は、フラグなしで通る。
  4. **文言:** `check` の末尾、`test_guard_note.sh` の `TEST_GUARD: ERROR` の案内 (「承認なしに、snapshot を取り直さない」)、`build-test-loop` の `SKILL.md` (19,566 バイト。上限 21,000)・`references/mutation-check.md`・`references/results.md` の `snapshot` の説明に、`--approved` を足した。`ui-test-first` の `SKILL.md` は、変えていない (21,831 バイトのまま)。
- **テスト:** `tests/test_guard_test.sh` に 11 件を追加 (error があると rc 4 で断り、基準を変えない・`--approved` で通る・error がなければフラグなしで通る・最初の `snapshot` は通る・ファイルごとの削除 (`TMG001`) も断る・note の案内)。既存の 2 件 (承認後のやり直し・案内の文言) を `--approved` に合わせた。124 件が通る。
- **限界:** 演者が、承認なしに `--approved` を付けることは、止められない (検知器であって、鍵ではない)。ただし、黙って通す動きは、なくなり、付けたときの出力に、承認つきと出る。
- **v2.126.6 (PR #400) の回帰を直した:** `ui-test-first` の `SKILL.md` を縮めたとき、「(一部だけ質問して、残りを黙って「別対応」にしない)」を「(黙って「別対応」にしない)」に縮めてしまい、`tests/ui_guideline_check_test.sh` の 1 件 (「ui-test-first: ask about every mandatory finding」) が失敗していた (PR #400 のとき、全テストを、最後まで実行しなかったため、見逃した)。元の文言に戻した (+36 バイト。`SKILL.md` は 21,867 バイト。上限 22,000)。
- **取り下げたもの:** 課題 2 (層をまたぐテストの移動を「消えた」と検出する)。テストの照合は、名前で行うので、移動は検出されない。場面 4 で error になったのは、名前が変わった 2 件で、検査は正しかった。

## [2.127.1] 2026-12-07 (`vs-debug`: `--changes` が、単独の `namespace` 行にブレークポイントを置かない。スタックの所有者の判定が、名前空間つきの関数名でも `ours` になる)

- **きっかけ:** デモの稽古の場面 5 (`MiniCad`)。`--changes` が `AttributeScreenModel.cpp:4` (単独の `namespace`) に置き、止まらない行になった。スタックの 2 段目 `MiniCad::AttributeScreenModel::SetLineWidth` の所有者が `[unknown]` になった (`HANDOFF-2026-12-07.md` の第 3 節の 10・11)。
- **直したこと:**
  1. **`changed_lines.py`:** 単独の `namespace` 行 (波かっこが次の行にある宣言) を、ブレークポイントの対象から外した。次のコードの行が選ばれる。`namespace Foo` (後ろに名前) は、これまでも除外されていた。
  2. **`stack_owner.py` (`defined_in_sources`):** フレームの関数名は名前空間つき (`MiniCad::Cls::Fn`) だが、ソースの定義は `namespace MiniCad { void Cls::Fn() }` と書くことが多く、照合できなかった。**先頭の名前空間を 1 つずつ外した名前も、探す** (`クラス名::関数名` までは残す。関数名だけにはしない)。ヒントであり、断定ではない、という扱いは変えない。
- **テスト:** `tests/vs_once_test.sh` (単独の `namespace` 行は選ばず、次のコードの行を選ぶ。2 件)、`tests/stack_owner_test.sh` (名前空間つきの定義で `ours`、2 重の名前空間、別のクラスは `unknown`、関数だけの名前は `unknown`。4 件)。**どちらも、修正がないと失敗することを確かめた。**
- **変えないこと:** ホスト側 (ウォッチャー・PowerShell)、`vs_once.sh`、`SKILL.md`。

## [2.127.0] 2026-12-07 (`new-solution`: 生成する `CLAUDE.md` に、ブランチと PR の規則を入れた。`.gitignore` に `PR.md`。`docs/USAGE.md` に、Windows の `gh` で PR を作る手順)

- **きっかけ:** デモの稽古のあと。生成プロジェクトには、ブランチ運用の規則がなかった (Claude Code の既定の動きと、ユーザーの指示で回っていた)。
- **変えたこと:**
  1. **4 つの `CLAUDE.md` のひな形 (C++・WPF・WinForms・C# DLL) の末尾に、「ブランチと PR (git のリポジトリのとき)」の節 (約 570 文字。`BRANCH_RULE`) を足した。** 作業のまとまりごとに `git switch -c <種別>/<名前>` で切る・`main` へ直接コミットしない・コミットは頼まれたときに、ブランチ上で、通常の日本語のメッセージ・切り替えたら VS で「すべて再読み込み」するよう、ユーザーに伝える (Claude は、VS の再読み込みをしない。DTE による自動化は見送り)・「PR の説明を書いて」と頼まれたら `git log main..HEAD` と `git diff main...HEAD --stat` を読み、プロジェクト直下の `PR.md` に書く (1 行目がタイトル、以降が本文。**PR は作らない**)・`PR.md` はコミットしない (`.gitignore` にないクローンでは、`.git/info/exclude` に足す)。
  2. **`.gitignore` のひな形 (C++・.NET) に `PR.md` を足した。**
  3. **`docs/USAGE.md` に、Windows の `gh` で PR を作る手順の 1 段落を足した** (`gh auth status` の確認を含む。`gh pr create` のコマンドは、まだ実機で確かめていない)。
  4. **テスト `tests/git_branch_rule_test.sh`** (19 件): 4 つのひな形・生成された `CLAUDE.md`・文字数の上限 (700)・`.gitignore`・既存の `CLAUDE.md` を上書きしない・`USAGE.md`。
- **変えないこと:** `rules/git-wsl.md` (コミットは頼まれたときだけ、push は `git-remote`、pull・merge・PR・マージはユーザー)、`git-remote`、`vs-debug`、デモの台本。
- **既存のプロジェクトには、入らない** (`CLAUDE.md` は、すでにあれば上書きしない)。必要なら、同じ節を手で写す。

## [2.126.6] 2026-12-07 (`ui-test-first`: `SKILL.md` を 23,019 → 21,831 バイトに縮めた。`ui_test_first_skill_test.sh` の「22,000 バイト以下」の失敗を解消)

- **きっかけ:** v2.126.5 で、`SKILL.md` が 23,019 バイトになり、`tests/ui_test_first_skill_test.sh` の「`SKILL.md` は 22,000 バイト以下」(v2.74.0 の分割の検査) が失敗していた (v2.126.5 のあと、他の変更の確認で気づいた)。
- **直したこと (`ui-test-first` の `SKILL.md` と `references/preview.md` のみ。動作は変えない):** 重複する説明を削った (手順 3 の「部品を、名前つきで置くだけ」は、順序の (3) と同じ。`--separate` の説明・画像の扱い・止めどき・プレビュー・後始末などの、言い回しの冗長な部分)。**`--separate` が既定であることと、「WPF は `--visible` より、1 件 約 5〜10 秒遅い」は、`references/preview.md` の「`--separate` と `--visible` の使い分け」の冒頭へ移した** (`SKILL.md` からは、その節を指す)。
- **残したもの (検査が、文言を見ている):** 「先に `references/dialogs.md` を読み」「先に `references/model-switching.md` を読み」「書式と書き方は `references/design-record.md`」「手順・オプション・注意は、**`references/preview.md`**」。
- **余裕:** 22,000 まで 169 バイト。次に `SKILL.md` を足すときは、同じ量だけ、別の場所から削るか、`references/` へ移す。
- **変えないこと:** `cpp-test-first`、`build-test-loop`、ひな形、スクリプト、ウォッチャー。

## [2.126.5] 2026-12-06 (`ui-test-first`: View の本体を先に書いて、UI テストが最初に `PASSED` になったら、止まってユーザーに質問する。計画に段階を示し、報告に Red の記録を書く)

- **きっかけ:** デモの稽古 2 回目の場面 2 (`MiniCad`。要件 A の全文は貼っていない)。画面モデルは、スタブで Red → 本物で Green と、正しく踏んだ。**View は、UI テストより先に、動作込みで書かれ、UI テストは、最初の実行で `PASSED` (Red なし) だった。** 演者は、最終報告で、手順を飛ばしたと書いたが、止まらなかった。報告の `TEST_GUARD:` の行も、「test_guard OK」と、書き換えられた。UI テストの基準 (`snapshot`) も、取られていない。v2.126.3 で書いた順序は、手順 3 の中にあり、画面モデルが Green になったあと、守られなかった。
- **直したこと (`ui-test-first` の `SKILL.md` のみ。23,019 バイト):**
  1. 手順 3: 最小の View には、**ハンドラ・メッセージマップ・画面モデルへの参照を書かない**。**UI テストの最初の実行が `PASSED` なら、基準を作らず、報告で済ませず、止まって、「View を最小に戻して Red を取り直す / このまま続ける」を質問する** (自分で「続ける」を選ばない)。
  2. 手順 1 (計画): **進め方 (5 段階) を、計画の末尾に、そのまま示す** (承認の対象)。③ (UI テスト → 最小の View で Red → 基準) より前に、View の本体を書かない。
  3. 手順 5 (報告): 画面モデルの Red、UI テストの Red (なければ「Red なし」と、その理由)、`TEST_GUARD:` の行 (**そのまま写す**) を、必ず書く。
- **変えないこと:** `cpp-test-first`、ひな形、スクリプト、ウォッチャー。
- **テスト:** `tests/red_first_rule_test.sh` に 2 件 (10 → 12)。文書の検査だけ。**効果は、全文を貼って、場面 2 をやり直す稽古で確かめる (未実施)。**
- **将来の案 (未着手):** 文書の規則が効かなければ、`test_guard.py` に、「UI テストの基準がないのに、View のファイル (`*Dlg.cpp`・`.rc`・`*.Designer.cs`・XAML) が変わった」を検出する検査を足す。

## [2.126.4] 2026-12-05 (`ui-test-first`: モードレスのダイアログは、連続操作のシナリオテストを書く。`UiTestBase` に `Step` を追加)

- **きっかけ:** デモの稽古 1 回目 (`DemoShapeEditor`)。ダイアログの UI テストが、7 件とも 1 操作だけで、テストごとにアプリを起動・終了していた (`UiTestBase` は、テストごとに起動・終了する)。モードレスの価値 (開いたまま、続けて操作できる) を、確かめられない。
- **直したこと:**
  1. **`UiTestBase` に `Step(string name, Action action)` を追加** (`add_ui_tests.py` のひな形。WPF・WinForms・MFC 共通)。ステップ名を `ui-trace.txt` に残し、失敗したら、`step FAILED:` の記録と、そのときの画面 (`<テスト名>-step-<ステップ名>`) を残して、メッセージの先頭にステップ名を付けた `AssertFailedException` を投げる。
  2. **`references/dialogs.md` (モードレス) に規則を追加:** 連続操作のシナリオテストを必ず含める。1 つのテストの中で、アプリを起動したまま、`Step` で操作を順に続ける。1 操作ごとにテストを分けない。1 操作だけの小さなテストは、別に残してよい。失敗しても、アプリは、後始末で閉じられる (ユーザーが手で閉じなくてよい)。`SKILL.md` に、案内を 1 行足した。
- **すでにある `<アプリ名>.UITests` には:** `python3 <Skill群>/new-solution/scripts/add_ui_tests.py "$SLN_DIR" --refresh-support-files --app <アプリ名>` で、`UiTestBase.cs` を新しくする (`Step` が入る)。
- **変えないこと:** テストごとの起動・終了 (`[TestInitialize]` / `[TestCleanup]`)、`--attach`、`--preview`、ウォッチャー。クラスの間でアプリを共有する案は、見送り (テスト間の状態が残り、順序への依存が出るため)。
- **テスト:** `tests/ui_tests_gen_test.sh` に 1 件 (192 → 193)、`tests/red_first_rule_test.sh` に 3 件 (7 → 10)。いずれも文書・生成物の文字列の検査。**生成した C# を、実際にビルドしては、いない** (実機の確認が要る: `--refresh-support-files` のあと、UITests をビルド)。

## [2.126.3] 2026-12-05 (`cpp-test-first`・`ui-test-first`: 実装より先に Red (FAILED) を確認する規則を、強くした。本物の画面モデルを作る流れを明記)

- **きっかけ:** デモの稽古 1 回目 (`DemoShapeEditor`)。演者側の記録の時刻を読むと、画面モデルの**実装**を、その単体テストより先に書き、最初の実行が `PASSED` (13 件。Red なし)。View (ダイアログ) も、UI テストより先に書いた。`test_guard.py snapshot` も、Red の確認なしに実行された。手順は、もともと「スタブ → Red → 実装」と書いてあったが、守られなかった。
- **直したこと (`SKILL.md` のみ):**
  1. `cpp-test-first` の手順 2: 画面モデルも、まず、スタブで Red を確認する。**Fake の画面モデルは作らない** (本物では作りにくい状態の再現にだけ使う)。テストより先に、スタブ以外の実装を書かない。
  2. `cpp-test-first` の手順 4: **最初の実行で `PASSED` なら、Red ではない。** 基準を作らず、実装をスタブに戻して、`FAILED` を見せてから、やり直す。
  3. `ui-test-first` の手順 3: **順序を明記** (画面モデルの単体テスト → スタブで Red → 本物を実装して Green → UI テスト → 最小の View で Red → 本物の画面モデルにつなぐ)。View の本体を UI テストより先に、画面モデルの実装をその単体テストより先に、書かない。
- **デモ:** `docs/demo/DEMO-PREP.md` の要件 A に、miniCad の文脈 (ダイアログの値 = これから描く図形の属性。選択機能はない) と、進め方 (本物の ScreenModel・Red 先行) を足した。
- **変えないこと:** ひな形・スクリプト・ウォッチャー。
- **テスト:** `tests/red_first_rule_test.sh` (7 件。文書の検査)。**テストを先に Red にすることは、していない** (文書の規則の追加で、実装を先に書いた)。実機の確認は、稽古 2 回目で、Red が出るかを見る。

## [2.126.2] 2026-12-04 (`git-publish`: 実機の確認 (v2.126.1) で見つかった 3 点を直した。`SKILL.md` のみ)

- **きっかけ:** 実機の確認 4 つの場合 (`GpStop1`・`GpEmpty1`・`GpNew1`・`GpUrl1`)。結果は 2.126.0 の項。
- **直したこと (`SKILL.md` のみ):**
  1. `.git/config` に書けない (`could not write config file`・`Device or resource busy` を、エラーの例に追加) とき、`gh repo create` や `git remote add` がエラーを返したときは、**先に `git remote -v` (または `git config --get`) を読む。** 目的の `origin` があれば、ユーザーに頼まず、手順 7 (push) に進む (`GpStop1` では、`gh repo create` が `origin` を書いていたのに、依頼してしまった)。
  2. 計画に、最初のコミットに入るファイルを、足すもの (`.gitattributes`・`.gitignore`) も含めて、**すべて名前で挙げる** (件数だけにしない。`GpStop1`・`GpNew1` で、実際より少なく書かれた)。
  3. 計画の最後の行に、毎回、「この計画の承認を、`main` への push の了承とします。」と書く (`GpUrl1` の計画は、書かなかった)。
- **直さないこと:** ウォッチャーが起動していないときの止まり方 (`WATCHER_NOT_RUNNING` で、起動を頼む) は、実機で働いた。確認の準備のメモ (確認用フォルダごとに起動する) は、`docs/HANDOFF-2026-12-04.md` 第 3 節に、すでにある。
- **テスト:** `tests/git_publish_skill_test.sh` に 3 件 (先に Red を確認、32 → 35 件)。

## [2.126.1] 2026-12-04 (`git-publish`: 空のフォルダでも止まらない。`.claude/`・`.remember/` をコミットに入れない)

- **きっかけ:** 実機の確認 (`GpStop1`)。準備のファイルが作られておらず、フォルダの中身が Claude Code の内部ファイルだけだった。セッションは、「実ファイルがほぼゼロ。どうする?」と質問した。`SKILL.md` に、空のフォルダの扱いがなく、手順 3 で足す `.gitattributes` も見落とされた。
- **直したこと (`SKILL.md` のみ):** (1) 実ファイルがなくても、質問しない。最初のコミットは `.gitattributes` だけで成り立つ。計画に「`.gitattributes` だけのコミット」と書く。(2) `.claude/`・`.remember/` は、問題にせず、ステージから外す (手順 5 のコマンドに `grep -zv` を足した)。計画の「入れないもの」に書く。
- **テスト:** `tests/git_publish_skill_test.sh` に、上の 2 点の確認を足した。

## [2.126.0] 2026-12-04 (新しい Skill `git-publish`: フォルダを、新しい GitHub リポジトリにして、push するまでを、1 回の依頼で行う。GitHub 版)

- **決定 (ユーザー):** 作業全体を、1 回の依頼で任せたい。Azure DevOps は、必要になったときに足す (今は作らない)。
- **追加:** `skills/git-publish/SKILL.md` (共通の手順) と `skills/git-publish/references/github.md` (GitHub 固有: `gh auth status`・オーナー・同名の確認・`gh repo create`)。流れ: 確認 (読み取りだけ) → 計画を示して 1 回承認 → `git init -b main` と設定 → `.gitattributes` (最初のコミットより前) → コミット前の確認 (空ファイル・ビルド出力・改行・`user.name`。問題があれば止まって聞く) → 最初のコミット → `gh repo create --private --source=. --remote=origin` (`--push` なし) → `git-remote` で push (`--set-upstream --allow-main`)。入口は、名前を言われた場合 (`gh repo create`) と、URL を渡された場合 (`git remote add origin`)。
- **決まり:** 可視性の既定は非公開 (公開は、はっきり言われたときだけ)。計画に、`gh` のアカウント名を書き、push に使う Windows 側のアカウントと同じか 1 行で確認する。`gh` の認証が要るときは、「WSL のターミナルで `gh auth login`」と伝えて止まる。同名のリポジトリがあれば、別の名前を聞く (上書き・削除しない)。push が失敗しても、リポジトリは削除しない。`main` への push は、計画の承認が、はっきりした了承になる (`docs/DESIGN.md` 4.100)。認証情報は、探さない・作らない。
- **ウォッチャー・`git-remote` は変えない。** `SKILL.md` は、約 11KB (20KB 以下)。
- **文書:** `README.md` (Skill 15 → 16 個、2-1・2-8 に追記、テストの表)、`docs/USAGE.md` (表と節)、`docs/DESIGN.md` 4.100。
- **テスト:** `tests/git_publish_skill_test.sh` (構造と規則の確認)。
- **実機の確認 (2026-12-04 夜、v2.126.1 で 4 つの場合とも合格):** 空ファイル・`bin/` あり (`GpStop1`)・空のフォルダ (`GpEmpty1`)・新しいフォルダ + 名前 (`GpNew1`)・既存のリポジトリ + URL (`GpUrl1`)。どれも、`git log`・`git remote -v`・`gh repo view`・GitHub 側のファイル一覧で裏づけた (非公開、`main`、upstream 設定済み、`.claude/`・`.remember/`・ダミーは入っていない)。
  - **`.git/config` の件:** サンドボックスは、`git remote add` の書き込みを `error: could not write config file .git/config: Device or resource busy` で拒む。`SKILL.md` の案内 (コマンドを示して、ユーザーが WSL のターミナルで実行) は、`GpEmpty1`・`GpNew1`・`GpUrl1` で、そのまま働いた。`git init`・コミット・`git_once.sh --push --set-upstream` (ウォッチャー経由) は通る。
  - **アカウント:** 4 回とも push が通った。Windows 側の Git Credential Manager には、`macsignee` と別のアカウントの 2 つが保存されていたが、`macsignee` で通った。
  - **直したい点 (未修正):** (1) `GpStop1` では、`gh repo create` が `origin` を書いていたのに、セッションは「追加が失敗した」と報告し、ユーザーに `remote add` を頼んだ。`.git/config` の書き込みが失敗したら、先に `git remote -v` を読み、目的の `origin` があれば、そのまま push に進む。(2) 計画の「最初のコミットに入るもの」に、`.gitattributes`・`.gitignore` が書かれないことがある (`GpStop1`・`GpNew1`)。(3) 承認の文に、`main` への push の了承を兼ねることを、毎回書く (`GpUrl1` の計画は書かなかった)。(4) ウォッチャーが起動していないと、push で止まる (案内は働いた。確認用フォルダごとに起動する)。

## [2.125.19] 2026-12-04 (`/new-solution` が、作成後に `MSBUILD_COMMON_DIR` とウォッチャーを質問する件 (R18 の再発) を直した。`SKILL.md` とスクリプトの変更)

- **きっかけ:** `DsWpf1` の作成後に、セッションが、生成された `Directory.Build.props` (環境変数が要ると書いてある) を、自分で読み、「`MSBUILD_COMMON_DIR` は設定済みか・ウォッチャーは起動済みか」を質問した (選択肢の先頭は「設定済み、ウォッチャー起動済み」)。`SKILL.md` の 42 行目 (`MSBUILD_COMMON_DIR` は質問しない) と手順 6 (ウォッチャーは質問しない) に反する。同じ規則で、出る回と出ない回があった (`TfmWf1` では出なかった)。手順 6 には、環境変数のことが書かれていなかった。
- **直したこと:**
  1. `new-solution/SKILL.md` の手順 6: 「質問せずに、そのまま実行する。ウォッチャーも `MSBUILD_COMMON_DIR` も、確認しない。問題は `WATCHER_NOT_RUNNING`・`ENV_ERROR` で分かる」。30,173 → 30,229 バイト。
  2. `new_solution.py` の作成後の出力の**最後の 1 行** (`--dry-run` ではない作成のときだけ): 「次: ベースラインの確認へ、質問せずに進む。ウォッチャーの起動も、MSBUILD_COMMON_DIR も、確認しない (問題は WATCHER_NOT_RUNNING・ENV_ERROR で分かる。そのとき案内する)。」文章の規則だけでは、守られない回があるので、生成の直後に必ず目に入る機械的な合図にした。
- **テスト:** `new_solution_winforms_test.sh` に、出力の最後の行と、dry-run では出ないことの確認。`new_solution_test.sh` に、手順 6 の文言の確認。
- 実機の確認は、新しいセッションで、`/new-solution` を数回打って、質問が出ないことを見る (出る回と出ない回があるので、1 回では足りない)。

## [2.125.18] 2026-12-04 (`/new-solution` の TFM の質問をなくした。`SKILL.md` の変更)

- **決定 (ユーザー、2026-12-04):** TFM を質問しない。`--tfm` も構成案の `TFM:` もなければ、質問せずに、最新の LTS (`DEFAULT_TFM`、いま `net10.0`)。STS (例: .NET 11) は、`--tfm net11.0` か `TFM:` で明示したときだけ。
- **理由:** それまでの規則 (v2.12.0 から) は「最新が STS なら、LTS / STS / 指定を質問する」。**質問が出る回と出ない回があり、ばらついた** (確認用の作成 5 回で、初回の `ScnWf1` だけ出なかった。.NET 11 は 2026-11-10 に GA の STS)。「明示しない限り、最新の LTS」という既定の方針と、質問が矛盾していた。
- **直したこと:** `new-solution/SKILL.md` の `--tfm` の項目 (質問と選択肢を削り、「STS を明示されたら、`dotnet --list-sdks` で SDK を確かめてもらう」と、「`DEFAULT_TFM` が古くなったら、案を示すときに、一行で伝える」は残した)。`references/dotnet.md` の追加の引数に、STS は `--tfm` で明示する、と足した。`docs/DESIGN.md` 4.32 を更新。`SKILL.md` は 30,468 → 30,173 バイト。
- スクリプトとテストの変更なし (スクリプトは、もともと質問しない)。実機の確認は不要 (Skill の手順の変更。次の `/new-solution` で、質問が出ないことを見る)。

## [2.125.17] 2026-12-04 (`ScenarioSelector` を `DebugScenarios` に改名。生成物の変更)

- **きっかけ:** v2.125.16 で、ファイル全体を `#if DEBUG` / `#ifdef _DEBUG` で囲み、Release に残らなくなった。実態は、「選ぶ」ではなく、「Debug のときだけ、環境変数からシナリオを読み、本物の画面モデルに初期状態を当てる」なので、`Selector` が合わなくなった (ユーザーの指摘。案 3 つのうち `DebugScenarios` を選んだ)。
- **直したこと (新しく作るソリューションから):** クラス・名前空間・ファイル名を `ScenarioSelector` → **`DebugScenarios`** (WinForms・WPF: `DebugScenarios.cs`、MFC: `DebugScenarios.h`)。生成スクリプトの内部名 (`scenario_selector_cs` → `debug_scenarios_cs`、`SELECTOR_H` → `DEBUG_SCENARIOS_H`) も揃えた。
- **変えないもの:** メソッド名 (`ReadScenarios`・`ThrowIfUnknown`・`ApplyMainScenario`・`ScenarioFor`・`UnknownScreens`)、環境変数 `APP_FAKE_SCREENS`・`UITEST_FAKE_SCREENS`、`uitest.settings` の `fake_screens=`、`[FakeScreen]`。すでに作ったソリューション (ファイルが `ScenarioSelector.*` / `ScreenModelSelector.*`) は変わらない。
- **`add_ui_tests.py`:** ひな形のシナリオの切り替えのファイルとして、新名 `DebugScenarios.*` を足した (旧名 `ScenarioSelector.*`・`ScreenModelSelector.*` も、これまでどおり)。テストに、`ScenarioSelector.cs` (v2.125.11〜16 に作ったもの) のケースを足した。
- **文書:** `DESIGN.md`・`UI-MODEL-GUIDE.md`・`MIGRATION-SCREEN-MODEL.md`・`rules/winforms-view-model.md`・`rules/mfc-cpp.md`・`model-switching.md` の名前を直した。実機のビルド (Debug・Release) は、未確認。

## [2.125.16] 2026-12-03 (`ScenarioSelector` を、Release に残さない。生成物の変更)

- **きっかけ:** `#if DEBUG` で囲んでいたのは、環境変数 `APP_FAKE_SCREENS` を読む部分だけで、クラス (`ScenarioSelector`) と、シナリオの中身 (`ApplyMainScenario` の "太郎" や 'あ' × 21 など) は、Release にも残っていた。コメントの「Release では、シナリオが、製品に、紛れ込まない」は、半分しか正しくなかった。
- **直したこと (新しく作るソリューションから):** WinForms・WPF は `ScenarioSelector.cs` の全体を `#if DEBUG` ... `#endif` で、MFC (`--type mfc-dialog`) は `ScenarioSelector.h` の中身全体を `#ifdef _DEBUG` ... `#endif` で囲む。呼び出す側も囲む: `Program.cs` / `App.xaml.cs` / `SampleApp.cpp` の `InitInstance` (画面モデルを作る行は、囲みの外)。MFC の `SampleApp.cpp` の `ApplyMainScenario` と `#include "ScenarioSelector.h"` も同様。
- **変えないもの:** 環境変数 `APP_FAKE_SCREENS`・`UITEST_FAKE_SCREENS`、`uitest.settings` の `fake_screens=`、`[FakeScreen]`、名前 (`ScenarioSelector` / `ReadScenarios` / `ApplyMainScenario` / `ScenarioFor`)。UI テストは Debug で動くので、影響しない。すでに作ったソリューションは変わらない。
- **テスト:** `new_solution_winforms_test.sh`・`new_solution_wpf_test.sh`・`new_solution_test.sh` に、ファイル全体と呼び出し側が囲まれていることの確認を足した。実機のビルド (Debug と Release) は、未確認。

## [2.125.15] 2026-12-03 (`new-solution/SKILL.md` の `.NET` の節の合図の文言を直した。文書のみ)

- **直したこと:** `.NET` の節の「手順 3 の dry-run を実行する前に、`references/dotnet.md` を読む」は、手順 0 の dry-run と食い違っていた。「案を示す前に (手順 3 より前に)、`references/dotnet.md` を読む」に直した。動作の変更なし。
- `SKILL.md` は 30,468 バイトのまま。テストの変更なし (new-solution 系 8 本は全て通る)。

## [2.125.14] 2026-12-03 (`/new-solution` の作成後の報告の様式を、順序と文面まで固定した。文書のみ)

- **きっかけ:** v2.125.13 の様式で、WPF・WinForms・MFC を作って比べたところ、先頭の `.slnx` の名前と見出しは揃ったが、(1) 項目の順序 (WPF は「設定」と「ベースライン確認」が逆)、(2) 様式にない行 (WPF の末尾の UI テストの補足)、(3) 「GoogleTest の方式」の行 (WinForms は「該当なし」と残した)、(4) 注意の文面 (`DefaultStartup`。3 つとも違った)、(5) `MSBUILD_COMMON_DIR` の条件 (様式は「.NET のとき」としたが、MFC も `msbuild-common` を使い、3 つとも注意が出ていた) が、揃っていなかった。
- **直したこと:** **項目の順序を変えない・様式にない行を足さない**と明記し、「GoogleTest の方式」は C++ 以外では行ごと書かない、UI テストの補足は欄の中に書く、とした。**注意の文面を固定した** (VS で `.slnx` を開く、`DefaultStartup` の件 (メインが exe のとき)、`MSBUILD_COMMON_DIR` の件)。**`MSBUILD_COMMON_DIR` の条件を、「.NET のとき」から、「`CLAUDE.md` に `- MSBuild 共通:` の行があるとき (.NET も C++ も)」に直した。**
- `SKILL.md` は 30,468 バイト。テストの変更なし。

## [2.125.13] 2026-12-03 (`/new-solution` の作成後の報告の様式を、固定した。文書のみ)

- **きっかけ:** 作成後の報告が、WinForms と MFC で、書き方も項目も、大きく違った (WinForms は 8 項目の詳しい箇条書き、MFC は 5 項目で、`.slnx` の名前もなかった)。手順 7 が「作ったもの、モード、確認の結果、…を、短く示す」としか書いておらず、項目も順序も、Claude の自由になっていた。
- **直したこと:** 手順 7 に、**固定の様式**を明記した (種類によらず、同じ見出し・同じ順序): `作成しました: <名前>.slnx (<パス>)`、メイン、層、テスト、UI テスト、GoogleTest の方式 (C++ のときだけ)、ベースライン確認 (`PASSED` の 2 行目をそのまま)、設定、次の行動、注意 (VS で `.slnx` を開く、`DefaultStartup`、`MSBUILD_COMMON_DIR`)。種類で増減するのは、「GoogleTest の方式」と「注意」だけ。`.slnx` の名前を、先頭と注意の両方に必ず書く。
- `SKILL.md` は 30,156 バイト。テストの変更なし。

## [2.125.12] 2026-12-03 (「ウォッチャーが起動しているか」を、質問ツールで尋ねないことを、各スキルに明記した。R18。文書のみ)

- **きっかけ:** MFC の作成 (`/new-solution --type mfc-dialog ... --tests gtest`) で、ウォッチャーを起動済みなのに、Claude が「ウォッチャーは起動していますか」と質問した (R18。W5 の `console` に続く 2 回目の再発)。原因は、`new-solution/SKILL.md` の GoogleTest の仕上げとベースライン確認の「ウォッチャーが、起動していること (起動していなければ、ここで依頼する)」が、実行前の確認と読めたこと。
- **直したこと:** 9 つのスキル (`new-solution`・`add-project`・`build-test-loop`・`auto-build`・`cpp-test-first`・`csharp-test-first`・`add-package`・`ui-test-first`・`vs-debug`) の、ウォッチャーの前提に、「**起動しているかは、質問しない。実行して、`WATCHER_NOT_RUNNING` (rc 3) が返ったときだけ、起動を依頼する**」を明記した。`new-solution` の 2 か所は、「起動済みとして進める」に書き換えた。
- 動作の変更なし (`WATCHER_NOT_RUNNING` のときの案内は、これまでどおり)。テストの変更なし。

## [2.125.11] 2026-12-03 (シナリオの切り替えの名前を、実態に合わせて直した。**生成物の変更**。環境変数・属性・設定キーは、変えない)

- **きっかけ:** ひな形の `ScreenModelSelector.ReadFakeScreens` が、名前から「テスト用の (Fake の) 画面モデルを選ぶもの」と読めたが、実際は、**UI テストが、起動したアプリの本物の画面モデルに、シナリオの初期状態 (名前が入力ずみ、検査の誤りがある、など) を当てる**ためのものだった (Fake のクラスは、ひな形に置いていない)。
- **改名 (アプリ側。新しく作るソリューションから):** WinForms・WPF: `ScreenModelSelector` → **`ScenarioSelector`** (ファイル `ScenarioSelector.cs`)、`ReadFakeScreens` → **`ReadScenarios`**、`ApplyMain` → **`ApplyMainScenario`** (MFC の `ApplyMainScenario` と同じ名前)。MFC: 名前空間・ヘッダー `ScreenModelSelector.h` → **`ScenarioSelector.h`**、`ReadFakeScreens` → `ReadScenarios`、`FakeScenario` → **`ScenarioFor`**。変数名 `fakes` → `scenarios`。
- **変えないもの (約束):** 環境変数 `APP_FAKE_SCREENS`・`UITEST_FAKE_SCREENS`、`uitest.settings` の `fake_screens=`、属性 `[FakeScreen]`。これらは、**更新できるテスト側のサポートファイル (`UiTestBase.cs`、`--refresh-support-files`) と、更新されないアプリ側 (`Program.cs` など) の約束**なので、変えると、すでに作ったソリューションで、シナリオが当たらなくなる。名前の由来は、`docs/DESIGN.md` に書いた。
- **既存のソリューション:** 変わらない (旧名 `ScreenModelSelector.cs` / `.h` のまま)。`add_ui_tests.py` は、**旧名のファイルも、ひな形として扱い**、シナリオの UI テストを足す。
- テスト: `new_solution_wpf` / `new_solution_winforms` / `new_solution` / `ui_tests_gen` の期待を新しい名前に直し、`ui_tests_gen_test.sh` に、旧名のソリューション (WPF・WinForms) に、シナリオの UI テストが足されるテストを 2 件足した (170 → 172)。
- 文書・規約: `docs/UI-MODEL-GUIDE.md`・`docs/DESIGN.md`・`docs/MIGRATION-SCREEN-MODEL.md`・`rules/mfc-cpp.md`・`rules/winforms-view-model.md`・`skills/ui-test-first/references/model-switching.md` の名前を直した。

## [2.125.10] 2026-12-02 (`vs-debug` の `Get-VsTypeName` から、効かなかった `GetExpression` の補完コードを取り除いた。ホスト側の変更。動作は変わらない)

- **取り除いたもの:** `host-tools/lib/vs-ide.ps1` の `Get-VsTypeName` の、型が空のときに `GetExpression(<名前>)` で型を補う処理。v2.105.1 で足したが、**実機 (2026-11-25、TEST-PLAN 2-69) で、読めない変数 (最適化で消えた変数) の型は取れなかった** (`GetExpression(名前)` は、読めない変数の型を返さない)。効果がなく、変数ごとに VS への問い合わせが 1 回余分に増えるだけだった。
- **変わらないもの:** 型が空のとき、空の `()` を出さない (`Format-VsTypeSuffix`)。読める変数の型 (`e.Type`) の表示。`--eval` と例外の `GetExpression` (別の用途) は、そのまま。
- テスト: `vs_once_test.sh` の v2.105.1 の確認を、「`Get-VsTypeName` に `GetExpression` がない」に変えた。
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.125.10)。
- 引き継ぎの「小さい整理」の 1 件 (`docs/HANDOFF-2026-11-26.md`)。

## [2.125.9] 2026-12-02 (`wpf-check`・`winforms-check` の `SKILL.md` を、小さくした。動作は変えない。文書のみ)

- **`wpf-check` を 17,713 → 11,594 バイト、`winforms-check` を 12,956 → 9,012 バイトにした (それぞれ約 35%・約 30% 減)。** 検査の一覧の表を、`mfc-check` (v2.125.2) と同じ形で、それぞれの `references/checks.md` に移した。`SKILL.md` には、コードの系統の索引と、「出力に出たコードの行だけ読む」(`grep "^| BND001 " .../references/checks.md`) の案内を残した。実行・出力の読み方・ループのルール・編集の注意・誤検出と限界・規則との対応 (`references/rule-map.md`) は、そのまま。
- テストの変更なし (関連テストは、すべて合格)。
- `SKILL.md` のコンパクト化の続き (7・8 本目)。

## [2.125.8] 2026-12-02 (「ウォッチャーは、ソリューションがないと起動できない」という古い記述を直した。文書のみ)

- **誤り:** `new-solution/SKILL.md` (GoogleTest の `source` 方式の手順) と `docs/DESIGN.md` に、「ウォッチャーは、ソリューション (`.slnx`) ができたあとでないと、起動できない」とあった。実際は、**v2.10.0 (2026-10-25) から、ソリューションがなくても起動でき**、トリガーが来るたびに `.sln` / `.slnx` を探し直す (`watch_and_build.ps1`、`run_watcher.cmd` の説明のとおり)。
- **直したこと:** 両方の記述を、実装に合わせた。**例外:** `run_watcher.cmd` に、フォルダの引数を渡さず (このファイルのフォルダを使い)、ソリューションもないときは、指定ミスを防ぐため、終了する。
- テストの変更なし。

## [2.125.7] 2026-12-02 (`new-solution` の `.NET` の合図を強め、守ることを `SKILL.md` に戻した。文書のみ)

- **きっかけ:** 新しいセッションで、`/new-solution --type wpf` を通したところ、`references/dotnet.md` を**読まずに**、`--dry-run` の出力だけで進めた (作成・ビルド・テスト 15 件は、成功した)。合図が、`.NET` の節の中にあるだけで、手順 3 の手前になかったため。
- **直したこと:** (1) 手順 3 (案を示して、了承を得る) の先頭に、「`--type` が `wpf` / `winforms` / `csharp-dll` なら、先に `references/dotnet.md` を読む (`--tests gtest` なら `references/gtest.md`)」を入れた。`.NET` の節の合図も、「手順 3 の dry-run の前に読む。`--dry-run` の出力だけで進めない」にした。(2) 読み飛ばしても守られるよう、**守ること 4 点** (`MSBUILD_COMMON_DIR` は質問しない、NuGet の復元はウォッチャー、ベースラインは `build-test-loop` で `PASSED`、C++ 用の引数はエラー) を、`SKILL.md` に戻した。表は `references/dotnet.md` のまま。
- `SKILL.md` は 28,382 → 29,115 バイト。テストの変更なし。

## [2.125.6] 2026-12-02 (`build-test-loop` の `SKILL.md` を、小さくした。動作は変えない。文書のみ)

- **`SKILL.md` を 31,648 → 19,330 バイトにした (約 39% 減)。** プロジェクトの作成のたびに、必ず回るスキルなので、**1 回で `PASSED` になるときに、読まなくてよい内容**を、新しい `references/results.md` に移した: エラー出力・テスト失敗の要約の読み方、テスト失敗の扱い、`TEST_TIMEOUT` の扱い、警告の件数の詳細、`test_guard.py` の規則 (TMG001〜011)・`TEST_GUARD:` / `RESULT_INFO:` / `NOTE:` の行の読み方、ホスト側の構成・`ENV_ERROR`・`MSB4126`。
- **`SKILL.md` に残したもの (毎回要るもの・安全の規則):** 前提、実行 (スクリプト・待機中は何もしない・結果の表)、UI テストの入口、ループのルール、`test_guard.py` の使い方の要点 (`snapshot` / `check` / `audit`)、**止めどき (回数の上限・停止して報告するもの・やってはいけないこと) の全文**、トークン節約、完了時の確認、報告。失敗したときの合図 (`BUILD_FAILED` / `FAILED` / `TEST_TIMEOUT` は、先に `references/results.md`) と、許可なしにしないことの要点も残した。
- テストの変更なし (関連テストは、すべて合格)。
- 続きの `SKILL.md` のコンパクト化 (5 本目)。

## [2.125.5] 2026-12-02 (`cpp-test-first` の `SKILL.md` を、小さくした。動作は変えない。文書のみ)

- **`SKILL.md` を 27,210 → 21,105 バイトにした (約 22% 減)。** 条件つきの 2 つの節を、`references/` に移し、`SKILL.md` には、読む合図と要点だけを残した: 「exe の種類による判断」(メインの exe をテストするか) → `references/exe-kind.md`、「セットアップ」(層やテストを、あとから足すとき) → `references/setup.md` (`csharp-test-first` の `references/setup.md` と同じ形)。手順 0〜6・ループのルール・完了時の確認・報告は、そのまま。
- テストの変更なし (関連テストは、すべて合格)。
- 続きの `SKILL.md` のコンパクト化 (上位 3 本のあと、4 本目)。

## [2.125.4] 2026-12-02 (`vs-debug` の `SKILL.md` を、小さくした。動作は変えない。文書のみ)

- **`SKILL.md` を 33,957 → 24,961 バイトにした (約 26% 減)。** 条件つきの 2 つの節を、`references/` に移し、`SKILL.md` には、読む合図と要点だけを残した: 「原因は、こちらのコードか、外のライブラリか」(切り分け。`--inspect` の `STACK:` の所有者の印、`OWNER:` / `BOUNDARY:`、`--frame`) → `references/owner-boundary.md`、「UI の操作をきっかけに、デバッグして」(アタッチモード) → `references/ui-trigger.md`。ブレークポイント・出力の取り込み・ステップ実行・編集の競合・しないこと (安全の規則) は、そのまま。
- テストの変更なし (関連テストは、すべて合格)。
- 「`SKILL.md` のコンパクト化」の 3 本中の 3 本目 (1 本目: mfc-check #353、2 本目: new-solution #354)。

## [2.125.3] 2026-12-02 (`new-solution` の `SKILL.md` を、小さくした。動作は変えない。文書のみ)

- **`SKILL.md` を 38,571 → 28,382 バイトにした (約 26% 減)。** 条件つきの 4 つの節を、`references/` に移し、`SKILL.md` には、読む合図と要点だけを残した: `.NET` (`wpf` / `winforms` / `csharp-dll`) → `references/dotnet.md`、GoogleTest の方式 → `references/gtest.md`、B. テストの後付け → `references/add-tests.md`、C. `.gitattributes` の確認 → `references/gitattributes.md`。A. 新規作成、前提、モードの判定、設定の記録、しないことは、そのまま。
- テストの変更なし (関連テストは、すべて合格)。
- 「`SKILL.md` のコンパクト化」の 3 本中の 2 本目 (残りは `vs-debug`)。

## [2.125.2] 2026-12-02 (`mfc-check` の `SKILL.md` を、小さくした。動作は変えない。文書のみ)

- **`SKILL.md` を 25,540 → 11,167 バイトにした (約 56% 減)。** 検査の一覧の表 (約 15 KB) を、新しい `references/checks.md` に移した。`SKILL.md` には、コードの系統の索引と、「出力に出たコードの行だけ読む」(`grep "^| MAP005 " .../references/checks.md`) の案内を残した。実行・出力の読み方・ループのルール・編集の注意・誤検出と限界は、そのまま。
- `mfc_check_test.sh` の、DLL008 の記述の確認を、`references/checks.md` に向けた。ほかのテストは、`SKILL.md` の索引にコードが残るので、変更なし。
- 「ユーザーが求めた、`SKILL.md` のコンパクト化」の 1 本目 (続きは `new-solution`、`vs-debug`)。

## [2.125.1] 2026-12-02 (`ui-test-first` の `SKILL.md` を、小さくした。動作は変えない。文書のみ)

- **`SKILL.md` を 23,841 → 21,109 バイトにした (約 11% 減)。** 毎回は要らない、条件つきの手順を、新しい `references/tips.md` に移し、`SKILL.md` には、読む合図と要点だけを残した: 実行のコツ (制限時間・デスクトップ・フィルターの式・道具が足りないとき・MFC の ID の探し方)、案の比較 (画面が新規で定まらないとき)、失敗の扱い (`TEST_TIMEOUT` / `TIMEOUT` / `WATCHER_NOT_RUNNING` / `ENV_ERROR`)。ほかに、手順の言い回しを、意味を変えずに、短くした。
- 手順 1〜4 の、毎回の流れと、テストが固定している文言は、そのまま。テストの上限を、24,000 → 22,000 バイトに下げた (R17 の書き足しの余裕は、約 900 バイト)。
- `references/tips.md` は、`SKILL.md` と合わせて読む前提の文書。

## [2.125.0] 2026-12-02 (`ui_guideline_check` に `UIG-KEY003`・`UIG-KEY003R` を足した。契約の変更なし。R16)

- **`UIG-KEY003` (warning。UI-KEY-003 の前半):** 装飾・表示専用の要素に、タブ停止を**明示して**設定していると報告する。WPF: `TextBlock`・`Label`・`Image`・`Rectangle`・`Ellipse`・`Path`・`Line`・`Separator` に `Focusable="True"` / `IsTabStop="True"` (`IsTextSelectionEnabled="True"` を除く)。WinForms: `Label`・`PictureBox`・`GroupBox` に `TabStop = true`。MFC: `LTEXT`・`CTEXT`・`RTEXT`・`ICON` に `WS_TABSTOP` (`NOT WS_TABSTOP` を除く)。
- **`UIG-KEY003R` (warning。UI-KEY-003 の後半・UI-CTL-022):** 選択・コピーできる読取専用の値が、タブ停止から外されていると報告する。WPF: `IsReadOnly="True"` の `TextBox` に `Focusable="False"` / `IsTabStop="False"`。WinForms: `ReadOnly = true` の `TextBox`・`MaskedTextBox`・`RichTextBox` に `TabStop = false`。MFC: `ES_READONLY` の `EDITTEXT` に `NOT WS_TABSTOP`。
- **誤検出を避けた作り:** 「誤検出が増えやすい」ので見送っていた件 (R16)。**ソースに明示した設定だけ**を見る (既定の挙動・`Setter`・テンプレート・バインディングの `IsReadOnly`・実行時の切り替えは、判定しない)。操作を持つ独自の要素 (`Border` など) は、対象の型に入れていない。タブ順 (UI-KEY-002) は、見ない。
- テスト: `ui_guideline_check_test.sh` に 19 件 (136 → 155。WPF・WinForms・MFC の検出と、既定の設定・`NOT WS_TABSTOP`・非リテラルの `IsReadOnly` などの誤検出のなさ)。生成した各ひな形に、新しい指摘は出ない。`SKILL.md` の表と、限界の節を更新。`docs/NEXT-STEPS.md` を更新。

## [2.124.0] 2026-12-02 (`mfc-check` に `APP001` を足した。契約の変更なし。R13)

- **`APP001` (warning):** `CWinApp` 派生クラスのあるプロジェクトで、`.rc` のメニュー・ツールバーにある `ID_FILE_NEW`・`ID_FILE_OPEN`・`ID_FILE_PRINT_SETUP`・`ID_APP_ABOUT` が、プロジェクト内のどのメッセージマップにも `ON_COMMAND` / `ON_COMMAND_EX` で結びつけられていないと報告する。`CWinApp` はこれらを割り当てないので、項目がグレーアウトする (v2.100.1 の SDI の「開く」の不具合の再発防止。`RES001` は標準 ID を接頭辞で「見つかった」扱いにするので見逃す)。結びつけはフレーム・ビューでもよい。`ID_APP_EXIT` など `CWinApp`・`CDocument`・`CView` が処理する ID は対象外。`CWinApp` 派生クラスのないプロジェクト (ライブラリ) は検査しない。
- テスト: `mfc_check_test.sh` に 8 件 (疑似プロジェクト 5 種と、生成した SDI・MDI・ダイアログに指摘が出ないこと)。`mfc_check_test.sh` は 118 → 126 件。
- `SKILL.md` の表を更新。`docs/NEXT-STEPS.md` の候補 E(2) を済みにした。

## [2.123.4] 2026-12-02 (DPI 125%・150% での文字切れの目視の結果を、書いた。文書のみ)

- **目視 OK (2026-12-02。ユーザーが実施):** 100%・125%・150% の 3 倍率 (倍率を変えたあと、サインインし直した) で、4 画面 (MFC ひな形 `MfcV6`、注文デモ `ScreenModelMfc3` のメインと注文ダイアログ (誤りが 2 行になる入力を含む)、倍率ダイアログ `ScreenModelMfcZoom`、WinForms ひな形 `WfMain2`) を見て、文字切れ・重なり・はみ出しなし。MFC の DLU による文字幅の見積り (手引き 0 章。`UIG-LAY005T`) は、この範囲で、実機と食い違わなかった。
- 手引きの確認状況の表、引き継ぎ (残作業)、NEXT-STEPS を更新。**手引き・検査の数値は、変えていない。**

## [2.123.3] 2026-12-02 (`ui_guideline_check_test.sh` に、層・テストつきで生成したソリューションのテストを足した。テストのみ)

- **きっかけ:** v2.116.0 の誤検知 (層の MFC 拡張 DLL・テスト exe に、`UIG-CTL100`・`UIG-DPI002`) は、生成ソリューションのテストが、すべて `--layers none` だったため、検出できなかった (v2.117.0 で、疑似プロジェクトのテストを足して固定した)。
- **追加:** `/new-solution` で、層とテストつきで生成した MFC (ダイアログ・MDI・SDI。`--layers logic,data --tests gtest`)・WinForms (`--layers logic,data --tests mstest`)・WPF (`--layers data,logic,viewmodel --tests mstest`) に、検査を当てる。MFC は、`UIG-CTL100`・`UIG-DPI002` が出ず、`error 0 / warning 0` であること。WinForms は警告なし、WPF は `UIG-LOC001` だけ (層なしと同じ)。**v2.116.0 の状態の検査では、この 3 件 (MFC の 3 種類) が失敗することを確かめた。**
- 生成物・スクリプトは、変えていない。

## [2.123.2] 2026-12-02 (v2.123.0 の実機確認の結果を、書いた。文書のみ)

- **実機で確認 (MfcV6。`/new-solution --type mfc-dialog --layers data,logic --tests gtest --ui-tests flaui`):** `vcpkg.json` に、最初から `builtin-baseline` (`ed403b33…`) があり、出力は `GTEST_VCPKG: present`。**`vcpkg baseline` を実行せずに**、ビルド成功 (警告 0)、単体テスト 11 件、UI テスト 5 件が通った。`mfc-check`・`ui_guideline_check.py --all` が 0 件。`vcpkg_installed` に gtest 1.18.0 が取得されており、固定したコミットで解決できる。
- 注意: ビルドは 7 秒 (vcpkg のバイナリキャッシュがあったため)。初回の取得にかかる時間は、この確認では、測っていない。

## [2.123.1] 2026-12-02 (v2.122.0 のひな形を、実機で確認した結果を、手引きと引き継ぎに反映した。文書のみ)

- **実機で確認 (MfcV5。`/new-solution --type mfc-dialog --layers data,logic --tests gtest --ui-tests flaui`):** ビルド警告 0、単体テスト 11 件、UI テスト 5 件、`mfc-check`・`ui_guideline_check.py --all` が 0 件。一時の UI テスト 3 本 (Win32 の `WS_VISIBLE`・`GetWindowText` で確認。確認後に削除): 起動直後は、誤りの欄 (`1004`) が UIA の木に出ず、`WS_VISIBLE` なし、文字列は空。21 文字で、`WS_VISIBLE` あり、文章が「名前は 20 文字以内で入力してください」(UIA の `Find` でも見つかる)。直すと、`WS_VISIBLE` なしに戻る。出入りの前後で、名前の欄・挨拶・クリア・OK・キャンセルの位置 (`BoundingRectangle`) が変わらない。挨拶 (`1002`) の `Name` は、誤りの文章にすり替わらない。`InvalidName` (起動時から誤りがある) では、起動直後から `WS_VISIBLE` (`IsWindowVisible` でなく `WS_VISIBLE` で判定したことの確認)。目視 OK、VS の出力ウィンドウに ASSERT・警告なし。
- **手引き:** 確認状況の表のひな形の行に、v2.122.0 の確認結果を追記。**引き継ぎ:** #343 を追加し、残作業の 1 番 (空の `LTEXT` の `Name` の借用) を済みに。

## [2.123.0] 2026-12-02 (vcpkg の `builtin-baseline` を、生成時に固定する。`vcpkg baseline` の偽の失敗で、調べものをしない。**生成物の変更**)

- **きっかけ:** C++ の gtest (vcpkg 方式) のソリューションを作るたびに、`package_once.sh "vcpkg baseline"` が `FAILED` に見えた (「this vcpkg instance requires a manifest with a specified baseline in order to interact with ports」)。実際は、vcpkg が `builtin-baseline` を `vcpkg.json` に書いたあと、古いマニフェストを読み直してエラーにし、終了コード 1 で終わる偽の失敗で、確認用セッションが、スクリプトや `SKILL.md` を読んで調べ、「baseline は設定済み」と気づくまでに、トークンを使っていた (1 回の復旧で、出力が約 9,500 トークン)。
- **根本対策 (`add_layer.py`・`/new-solution`):** `vcpkg.json` を作る (または gtest を足す) とき、`builtin-baseline` が空なら、`VCPKG_BASELINE` (実機で gtest 1.18.0 の取得・ビルドが通ったコミット) を書く。既存の値は、上書きしない。最初から `GTEST_VCPKG: present` になり、`vcpkg baseline` の往復 (と偽の失敗) が、なくなる。新しい版の gtest が要るときは、`package_once.sh <dir> "vcpkg baseline"` で、更新する。
- **保険 (`package_once.sh`):** `vcpkg baseline` が、そのエラー文で失敗し、かつ `vcpkg.json` に `builtin-baseline` があれば、成功として扱う (1 行目は `OK`、2 行目に `NOTE:`)。続きの操作 (`vcpkg install` など) があれば、自動で実行する。baseline がない場合や、別のエラーは、`FAILED` のまま。すでに作ったソリューションや、`/add-package` の経路の保険。
- **案内:** `new-solutions` の出力と、`new-solution`・`add-package` の `SKILL.md` を、新しい挙動に合わせた。
- **テスト:** 生成直後に `GTEST_VCPKG: present` と `builtin-baseline` (40 桁の 16 進) があること、既存の値を上書きしないこと、`package_once.sh` が、偽の失敗を成功にし、続きの操作を実行し、本当の失敗 (baseline なし・別のエラー) は `FAILED` のままであること。
- **実機は未確認:** 固定したコミットで、新規生成から、ビルド・テストが、`vcpkg baseline` なしで通ること。新しい空のフォルダで `/new-solution --type mfc-dialog --layers data,logic --tests gtest`。
- **影響:** 新規生成と `/add-layer` が作る `vcpkg.json` だけ。すでに作ったものは、変わらない (`package_once.sh` の保険は、効く)。

## [2.122.0] 2026-12-02 (MFC のひな形で、誤りの欄を、誤りがないとき隠す。**生成物の変更**)

- **きっかけ:** 誤りの文章の欄 (空の `LTEXT`) の UIA の `Name` が、誤りがないとき、直前の兄弟 (挨拶・小計) の文字を借りて、画面読み上げが同じ文字を 2 回読む。手引き 4.7 の UI テストでも、実害 (`Name` で、誤りが消えたことを確かめられない) として出た。
- **実機で比べた 3 つの方法 (ScreenModelMfc3 の注文ダイアログ。2026-12-02):** (C) 空のとき `SW_HIDE` → 借用が消える。隠した欄は、UIA の木に出ず、`Find` が例外になる (`GetWindowText` は、隠れていても読める)。(D) `IAccPropServices::SetHwndPropStr` で名前を空に固定 → **効かない**。(A) 空のとき半角スペースを書く → 借用は消えるが、誤りがないのに文字が空でなくなり、「空であること」を確かめるテストが壊れる。**C を採用。**
- **変えたこと (`SampleDlg`・`GreetingDialog`):** `RefreshOutputs` で、誤りの文章を書いた後、空なら欄を隠し、空でなければ表示する (自分のスタイル `WS_VISIBLE` で判定する。`IsWindowVisible` は、親が、まだ表示されていない `OnInitDialog` の間、常に `false` になるため使わない)。ダイアログは固定配置なので、ほかのコントロールは動かない。
- **手引き:** 4.3 の `ShowErrors` に同じ処理を追加。4.7 の `ErrorMessage` を、Win32 の `GetDlgItem` で `HWND` を取る形に直した (隠れた欄は、UIA の `Find` で見つからないため)。試した 3 つの方法と結果、`INITGUID` を `pch.h` で立てると、ATL/MFC の GUID と衝突することを追記。`ui-design-review/SKILL.md` の所見を、「ひな形は隠して避けている」に更新。
- **テスト:** 新規生成の `SampleDlg`・`GreetingDialog` の `RefreshOutputs` が、誤りの欄を、`WS_VISIBLE` で判定して、`SW_HIDE`・`SW_SHOW` で切り替えること (2 件)。
- **生成される UI テストへの影響:** `InvalidName` のテスト (`Find("1004").Name` で誤りの文章を確かめる) は、誤りがあるとき欄が表示されているので、そのまま動くはず (**実機で確認する**)。
- **実機は未確認:** ひな形に入れた後の動き (誤りの出入りの見た目、UI テスト)。新しい空のフォルダで `/new-solution --type mfc-dialog --layers data,logic --ui-tests flaui`。
- **影響:** 新規生成と `/add-ui-host` が作る分だけ。

## [2.121.2] 2026-12-01 (型違いの入力の UI テストを自動化し、手引き 4.7 に反映した。文書のみ)

- **実機で確認 (ScreenModelMfc3 の注文ダイアログ。確認用セッションが、FlaUI のテスト 8 本を書き、実機で通した。既存 15 本と合わせて 23 本が通った):** 表の行のうち、全角数字・空・範囲外 (数量・単価)・桁あふれ・誤りを直す・スピンボタン・`ES_NUMBER` に `abc` (`WM_CHAR`) の 7 項目を、自動化した。メッセージボックスが出ないことは、アプリのトップレベルのダイアログ (`#32770`) が増えないことで確かめた。アプリのコードは、変えていない。
- **手引き 4.7:** 補助メソッド 2 つ (`ErrorMessage`・`CountOtherTopLevelDialogs`) と、代表の 3 本のコード、実際の誤りの文面を追加。書くときの注意を追加: (1) 誤りの文章の `Name` は、空の `LTEXT` が直前の部品の文字を借りるので、使わず、`GetWindowText` で読む (使うと、誤りが消えたことを、確かめられない)。(2) MFC のスピンボタンは `RangeValue` を持たない。`UiDialogs.SetNumeric` を使う。(3) `UiDialogs.SetText` は `WM_SETTEXT` で入れるので `ES_NUMBER` を通らない (全角数字を入れられる)。`ES_NUMBER` が弾くことは、`WM_CHAR` で確かめる。目視のもの (貼り付け、IME のキー操作、カーソルの位置) も明記。
- **確認状況の表:** 型違いの入力の UI テストを、自動化済みに。DPI 125% / 150% の文字切れは、目視のまま (行を分けた)。
- **引き継ぎ:** 残作業の 6 番を更新。
- **リポジトリのひな形・生成コードは、変えていない** (ひな形の名前欄は文字列で、型違いがない)。

## [2.121.1] 2026-12-01 (v2.121.0 のひな形を、実機で確認した結果を、手引きと引き継ぎに反映した。文書のみ)

- **実機で確認 (MfcV4。`/new-solution --type mfc-dialog --layers data,logic --tests gtest --ui-tests flaui`):** ビルド警告 0、単体テスト 11 件、UI テスト 5 件、`mfc-check`・`ui_guideline_check.py --all` が 0 件。一時の UI テストで、起動直後 (名前が空) は OK が有効、21 文字で無効 + 赤い誤りの文章、20 文字以内に直すと有効に戻る。21 文字のまま、名前の欄にフォーカスがある状態で Enter キー (`WM_KEYDOWN` の `VK_RETURN`) を送ると、閉じない。「太郎」・空のままの OK は閉じる。目視 OK。VS の出力ウィンドウに、ASSERT も `CDataExchange::Fail` の警告も出ない。
- **手引き 4.3:** 「OK が無効のとき、Enter キーで `OnOK` が呼ばれるかは未確認」を、「閉じない (確認済み)」に直した (`OnOK` が呼ばれたかは、見ていない。呼ばれても、検査で止まる)。確認状況の表の「v2.121.0 は実機未確認」を、確認済みに直した。
- **引き継ぎ:** #340 を追加。落とし穴に、VS の出力ウィンドウの `wil::ResultException` (IME・UI オートメーション由来の first-chance 例外。アプリの不具合ではない) を追加。

## [2.121.0] 2026-12-01 (MFC のひな形で、誤りがある間は OK ボタンを無効にする。**生成物の変更**)

- **きっかけ:** v2.120.0 のひな形は、誤りがあっても OK が有効で、押すと、閉じず、フォーカスと全選択だけが起きた。誤りの理由が画面内に常に見える (赤文字の欄) 作りでは、押しても反応しないボタンは、無効にするほうが正しい (ユーザーの指摘)。ScreenModelMfc3 の注文ダイアログは、すでに `CanCommit` で OK を切り替えていた。
- **変えたこと (`SampleDlg`・`GreetingDialog`):** `RefreshOutputs` に `GetDlgItem(IDOK)->EnableWindow(m_model.IsValid());` を追加した (ひな形の画面モデルには `CanCommit` がなく、`IsValid` がある。空の名前は、誤りではないので、有効のまま)。`OnOK` の検査 (`DoDataExchange` の `Fail()`) は、Enter キーなどの安全網として残した。
- **手引き 4.3:** OK の有効・無効を、誤りの見せ方で決める表 (画面内に常に見える → 無効、押したときに知らせる (メッセージボックス) → 有効のまま) を追加。UI-CTL-002 に触れた。
- **テスト:** 新規生成の `SampleDlg`・`GreetingDialog` の `RefreshOutputs` が、`IsValid` で `IDOK` を切り替えること (2 件)。
- **実機は未確認:** OK が無効のとき、Enter キーで `OnOK` が呼ばれるか。新しい空のフォルダで `/new-solution --type mfc-dialog --layers data,logic`。
- **影響:** 新規生成と `/add-ui-host` が作る分だけ。

## [2.120.1] 2026-12-01 (v2.120.0 のひな形を、実機で確認した結果を、手引きと引き継ぎに反映した。文書のみ)

- **実機で確認 (MfcV3。`/new-solution --type mfc-dialog --layers data,logic --tests gtest --ui-tests flaui`):** ビルド警告 0、単体テスト 11 件、UI テスト 5 件、`mfc-check`・`ui_guideline_check.py --all` が 0 件。一時の UI テストで、21 文字の名前で OK を押すと、閉じず、名前の欄にフォーカスと全選択、赤い誤りの文章。「太郎」に直す・空のままの OK は閉じる。目視 OK。VS の出力ウィンドウに、ASSERT も `CDataExchange::Fail` の警告も出ない。
- **手引き:** 確認状況の表に、ひな形の行を追加。4.3 の「未確認」(出力ウィンドウ) を、ひな形では確認済みに。4.7 に、フォーカスと全選択を UI テストで確かめるときの注意 (別のデスクトップの MFC の標準コントロールでは、`FocusedElement()` の比較が使えず、`GetGUIThreadInfo` の `hwndFocus` と `TextPattern.GetSelection()` を使う) を追加。4.7 の「検査の追加は、別の変更」を、`DLG011`・`DLG012` (v2.119.0) に直した。
- **引き継ぎ:** #339 を追加。落とし穴に、配布後に配布先を確かめること (`VERSION` と `grep`)、配布のスクリプトは `install/install.sh` であることを追加。

## [2.120.0] 2026-12-01 (MFC のひな形に、`DoDataExchange` で `Validate()` を行う形を入れた。**生成物の変更**)

- **きっかけ:** 手引き 4.3 の「`DoDataExchange` に検査を入れる形」を、MFC のソースと実機で確認した (v2.119.2)。ひな形が、その形を持っていなかった (OK は `CDialog::OnOK` の既定で、誤りがあっても閉じた)。
- **変えたこと (`new_solution.py` の `SampleDlg`、`add_ui_host.py` の `GreetingDialog`。同じ形):**
  - `m_validateOnExchange` (初期値 `false`)、`ExchangeModel(pDX)`、`ControlOf(error)` を追加。`DoDataExchange` の最後で、`pDX->m_bSaveAndValidate` のとき、`ExchangeModel` を呼ぶ。`ExchangeModel` は、`SaveToModel()` のあと、確定のときだけ `Validate()` を行い、誤りの欄に `PrepareEditCtrl`、`Fail()` (対象の欄がない誤りは、`PrepareEditCtrl` を呼ばない)。
  - `OnOK` を追加: 検査を有効にし (`m_validateOnExchange`)、`m_updating` を `true` にして (通知による `UpdateData` の再入を防ぐ)、`UpdateData(TRUE)` を呼ぶ。失敗なら閉じず、成功なら `EndDialog(IDOK)` (`CDialog::OnOK()` は呼ばない)。
  - `OnInputChanged` から `SaveToModel()` を外した (`UpdateData(TRUE)` の中の `ExchangeModel` が行うので、二重実行になるため)。
- **利用者から見た変わり方:** 21 文字以上の名前で OK を押しても、閉じない。名前の欄にフォーカスが移り、全選択され、赤い誤りの文章が出る。誤りがなければ、これまでどおり閉じる。入力のたびの更新・クリアは、変わらない。
- **手引き 4.3:** `OnOK` の例に `m_updating = true` を追加し、再入の注意を書いた (確認用の実機の形には、なかったが、`SaveToModel()` の通知で `OnModelChanged` が `UpdateData(FALSE)` を呼ぶと再入になるため。ふだんは、通知が出ないので、実害は出ない)。`UI-MODEL-GUIDE.md` の「ひな形への反映は、未実装」を、済みに直した。
- **テスト:** 新規生成の `SampleDlg`・`GreetingDialog` が、上の形であること (6 件)。生成物に `mfc-check`・`ui_guideline_check.py --all` が、警告 0 件。
- **実機は未確認:** この環境には、コンパイラがない。新しい空のフォルダで `/new-solution --type mfc-dialog --layers data,logic`。
- **影響:** 新規生成と `/add-ui-host` が作る分だけ。すでに作ったソリューションは、変わらない。

## [2.119.2] 2026-12-01 (`DoDataExchange` に `Validate()` を入れる形を、MFC のソースと実機で確かめて、手引きに反映した。文書のみ)

- **MFC のソースで確認 (VS 2022 の MSVC 14.44 と、VS 18 の 14.52 の `dlgdata.cpp`・`wincore.cpp`):** `CDataExchange::Fail()` は、`UpdateData(TRUE)` のとき、`PrepareEditCtrl` で決めた欄に `SetFocus` し、`EM_SETSEL(0, -1)` で全選択して、`CUserException` を投げる (`PrepareCtrl` だけだと、全選択はしない)。`CWnd::UpdateData` は、それを黙って受けて `FALSE` を返す (`Fail()` 自身は、メッセージボックスを出さない)。`UpdateData` の最中は、そのダイアログへのコントロール通知が配信されず、再入は ASSERT になる。`PrepareEditCtrl(0)`・`(-1)` は ASSERT、存在しない ID は例外。
- **実機で確認 (ScreenModelMfc3 の注文ダイアログ。手引きのコードのとおりに変更し、確認後、元に戻した):** 範囲外 (数量 100)・21 文字 (商品名) で OK を押すと、閉じず、誤りの欄にフォーカスが移り、全選択された。メッセージボックスは出ない。誤りを直して OK を押すと閉じ、確定した注文がメインに出る。未入力の欄があるとき (誤りではない) は、`CanCommit()` が `false` で、`Fail()` は呼ばれず、閉じない。UI テスト 11 件 (既存 7 + 一時 4)・単体テスト 22 件が通った。
- **見つかった点:** 逐次更新のハンドラ (`OnInputChanged`) が `UpdateData(TRUE)` を呼ぶと、`ExchangeModel` の `SaveToModel()` も走るので、ハンドラ側で続けて `SaveToModel()` を呼ぶと、打つたびに 2 回実行される (実害なし)。この形では、ハンドラは `SaveToModel()` を呼ばない。
- **手引き 4.3・`rules/mfc-cpp.md`:** 「未確認」を、確認済みに直した。注意 4 点 (通知の配信停止と再入、`PrepareEditCtrl(0)`、`SaveToModel()` の二重実行、ASSERT・TRACE が未確認) を追加した。
- **未確認 (残す):** VS の出力ウィンドウの ASSERT・TRACE (確認用セッションから見えない。デバッグ版を VS で実行して、目で見る)。**ひな形 (`SampleDlg`) への反映は、していない** (別の PR。ひな形は、いまの形で、実機確認済み)。

## [2.119.1] 2026-12-01 (MFC の検査 (`Validate()`) を行う場所の決定を、`main` に載せ直した。文書のみ)

- **経緯:** 2026-11-30 の決定「検査を行う場所は、2 つある」(確定のときは `DoDataExchange` の中、逐次更新のときは各ハンドラ) のコミットが、`main` に入っていなかった (ブランチ `docs/validate-places` が、マージされないまま残っていた)。HANDOFF-2026-11-30・12-01 は、これを `main` にあるものとして参照していた。最新の `main` に載せ直した。
- **内容:** 手引き 4.3 に「検査を行う場所は、2 つある」の節 (表と、`DoDataExchange` に検査を入れる形のコード。ID は現在の `IDC_ORDER_*`)。確認状況の表に「`DoDataExchange` に検査を入れる形」(**未確認**: `pDX->Fail()` の挙動) の行。`rules/mfc-cpp.md` に、検査を行う場所の規約。`UI-MODEL-GUIDE.md` に決定の文。`mfc-check` への反映は、v2.119.0 で済み (`DLG011`・`DLG012`) と更新した。
- **未確認 (残す):** `pDX->Fail()` が、誤りの欄にフォーカスを移して全選択するか。実機の確認のあと、ひな形に入れる。

## [2.119.0] 2026-12-01 (`mfc-check` に、`DLG011` (DDV) と `DLG012` (型付きの `DDX_Text`) を追加した)

- **きっかけ:** `rules/mfc-cpp.md` の「DDX / DDV」に、「DDV は使わない」「`DDX_Text` は `CString` で受ける」と決めたが、検査がなかった (「検査の追加は、別の変更」と書いてあった)。
- **追加:** どちらも warning。**画面モデルを使うダイアログ** (クラスの宣言、または `DoDataExchange` のあるファイルに、`ScreenModel` を含む名前がある) だけが対象。
  - `DLG011`: `DoDataExchange` に、`DDV_*` (自作の `DDV_` も含む) がある。失敗すると、自分でメッセージボックスを出し、検査が `Validate()` から外れる。
  - `DLG012`: `DDX_Text` が、`CString` ではない型 (`int`・`double` など) のメンバーで受けている。変換に失敗すると、MFC が固定の文章のメッセージボックスを出す。
- **報告しないもの:** 画面モデルを使わない従来のダイアログ。`DDX_Check` / `DDX_Radio` / `DDX_CBIndex` / `DDX_Control`。メンバーの型が、クラスの宣言から分からない場合。
- **確認:** `/new-solution --type mfc-dialog --layers data,logic` の生成物に、新しい警告は出ない。
- **契約の変更:** なし (指摘が増えるだけ)。`SKILL.md` の表、`rules/mfc-cpp.md` を更新。

## [2.118.0] 2026-12-01 (WinForms のひな形の `MainForm` を、`DataBindings` の形にした。**生成物の変更・`IMainScreenModel` の契約の変更**)

- **きっかけ:** 手引き 3.3 の形 (コントロールと画面モデルのプロパティを `DataBindings` で 1 行ずつ結ぶ) に、ひな形の `MainForm` が合っていなかった (`PropertyChanged` のたびに `Render()` で全コントロールを書き直し、入力欄の `TextChanged` も自分で受けていた)。また、WPF・MFC のひな形にある誤りの欄と `InvalidName` の UI テストが、WinForms になかった。
- **変えたこと:**
  - `IMainScreenModel` / `MainScreenModel` (`add_project.py`): `string ErrorText { get; }` を足した (`Validate()` の誤りを、改行でつないだ文章。誤りがなければ空)。`Name` の setter が `ErrorText` も通知する。生成される `MainScreenModelTests` に、`ErrorText` のテスト 2 件を足し、通知のテストに `ErrorText` を加えた (7 → 9 件)。
  - `MainForm.cs`: `Render()` と `TextChanged` のハンドラーをなくし、`Bind` を `DataBindings.Add` の 4 行にした (名前欄は `OnPropertyChanged`、挨拶・誤り・クリアの有効は表示専用)。
  - `MainForm.Designer.cs`: 誤りの `Label` (`NameErrorLabel`。赤文字 `Color.Firebrick`) を、名前欄と挨拶の間に足した (行は 4 つ)。
  - `add_ui_tests.py`: Designer に `NameErrorLabel` があるときだけ、WinForms にも `InvalidName` の UI テストを足す。
- **実機は未確認:** この環境には `dotnet` がなく、生成コードのコンパイルと実行は、実機でしか確かめられない。新しい空のフォルダで `/new-solution --type winforms --ui-tests flaui`。
- **影響:** 新規生成と `/add-project` が作る分だけ。すでに作った WinForms のソリューションは、変わらない (`NameErrorLabel` がない Form には、`InvalidName` のテストを足さない)。

## [2.117.3] 2026-12-01 (スピンボタンの名前付けを、実機で確かめて、手引きに書いた。文書のみ)

- **実機の結果 (ScreenModelMfc3、FlaUI):** スピンボタンに `SetWindowText(_T("数量の増減"))` を `OnInitDialog` で呼ぶと、UIA の `Name` と `LegacyIAccessible.Name` が「数量の増減」になった。見た目・動きに変化なし。`IAccPropServices` は試していない (要らない)。
- **誤りの文章 (空の `LTEXT`) の `Name`:** 誤りのないとき、直前の小計と同じ文字になる (MSAA レベルの挙動。LegacyIAccessible も同じ)。`.rc` の初期文字列を半角スペースにしても、`OnInitDialog` の `RefreshOutputs` が空文字で上書きするため、直らない。コード側の対処は、試していない。操作部品ではないので、不適合にはせず、所見にする。
- `SCREEN-MODEL-HOWTO.md` 4.3: `OnInitDialog` に `SetWindowText` の 1 行を足し、注意の記述を、確認済みに直した。`ui-design-review/SKILL.md`: スピンボタンの対処と、空の `LTEXT` の `Name` の借用を追記。

## [2.117.2] 2026-12-01 (MFC のアクセシブル名の判定を、実機の確認で、手引きと `ui-design-review` に書いた。文書のみ)

- **きっかけ:** ScreenModelMfc3 の付録 F の判定で、UI-ACC-001/002 が「不適合」になった。実機の UI テスト (FlaUI の `Name`) で確かめた。入力欄 3 つ (商品名・単価・数量) は、`.rc` で直前の `LTEXT` の文字が `Name` になり、適合。**不適合は、数量のスピンボタン (`Name` が空) だけ。** 入力欄の「不適合」は、WPF の規則を当てた判定の誤り。
- `ui-design-review/SKILL.md` (誤検出と限界): MFC のアクセシブル名の判定のしかたを追加 (直前のラベルが `Name`。確認するのは、ラベルを持たない操作部品と、離したラベル)。
- `SCREEN-MODEL-HOWTO.md` 4.3: ラベルは入力欄の直前に置くこと、スピンボタンの `Name` が空になること (名前を付ける方法は未確認。候補を記載) を追加。
- **未確認 (残す):** スピンボタンに名前を付ける方法 (`IAccPropServices`) の実機での確認。誤りの文章 (空の `LTEXT`) の `Name` が、直前の部品の文字になる件。

## [2.117.1] 2026-12-01 (手引き `SCREEN-MODEL-HOWTO.md` を、ScreenModelMfc3 の実機の確認に合わせた。文書のみ)

- 注文のダイアログのリソース ID を、実物どおり `IDC_ORDER_*` にそろえた (本文の「画面ごとの接頭辞」の注意と、食い違っていた)。
- 4.2 に、`OrderScreenModel.h` の include の一覧を足した。
- 4.3 に、誤りの赤字の `OnCtlColor` (宣言・メッセージマップ・実装) を足した。4.8 のメッセージマップにも `ON_WM_CTLCOLOR` を足した。
- 4.4 の、メインのダイアログの `.rc` を、実機で確認した配置 (240×111、注文の行 y=60/62、標準ボタン y=90) に直し、確定した注文の表示文 (`FormatOrderResult`) の例を足した。
- 0 章の `md` は、ソリューション名の名前空間の仮の名前であることを明記した。

## [2.117.0] 2026-12-01 (`ui_guideline_check.py`: MFC の層と、テスト exe への誤検知を止めた)

- **きっかけ:** v2.116.0 で、メインが MFC のソリューションの層が拡張 DLL (`UseOfMfc` あり) になった。`ui_guideline_check.py --all` が、層の DLL と GoogleTest の exe にも、マニフェストと DPI の検査を当て、`ScreenModelMfc3` で 8 件 (4 プロジェクト × `UIG-CTL100` + `UIG-DPI002`) の誤検知が出た。
- **変えたこと:** `UIG-CTL100` (マニフェストの記述なし) と `UIG-DPI002` (DPI の宣言なし) を、**GUI の exe (`ConfigurationType` が `Application`。`*Test(s).vcxproj` を除く) だけ**に当てる。`UIG-CTL100U` (Unicode)・`UIG-CTL100V` (版の食い違い)・`UIG-CTL101` (DLL にダイアログ) は、従来どおり。
- **テスト:** 層 (DLL)・テスト exe の誤検知なし、本物の GUI exe は従来どおり警告、を `tests/ui_guideline_check_test.sh` に追加。
- **契約の変更:** なし (指摘が減るだけ)。

## [2.116.0] 2026-12-01 (メインが MFC のとき、層の既定の種類を、MFC 拡張 DLL にした。**生成物の変更**)

- **きっかけ:** `ScreenModelMfc2` で、MFC のダイアログアプリに、ロジック層・データ層を作ったところ、層が**通常の DLL** (`_USRDLL`、`_AFXEXT` なし) になり、`LogicLayerApi.h` のように、`<名前>Api.h` が付いた。設計 (`cpp-test-first` の `DLL-LAYOUT.md` の MFC 三層) は、ロジック DLL・データ DLL を、**MFC 拡張 DLL** としているが、`--layer-kind` の既定が `dll` で、メインが MFC のときも、拡張 DLL は、明示したときだけ作られていた。v2.113.0 で変えた「拡張 DLL の公開ヘッダーは `<名前>.h`」も、拡張 DLL で作られなければ、効かなかった。
- **変えたこと:**
  - `new_solution.py` (`/new-solution`): `--layer-kind` の既定を、**メインが MFC (`mfc`・`mfc-mdi`・`mfc-dialog`) のとき `mfc-ext-dll`**、MFC でないメイン (コンソール・Win32 など) のとき `dll` にした。**標準 DLL (`--layer-kind mfc-std-dll`)・通常の DLL (`--layer-kind dll`) は、明示して指定する。**
  - `add_layer.py` (`/add-project layer` が使う): `--kind` の既定を、**ソリューションのメインが MFC (`UseOfMfc` のある exe。テスト exe は除く) のとき `mfc-ext-dll`**、そうでなければ `dll` にした。既定が拡張 DLL になったときは、`NOTE` を出す。
  - `SKILL.md`・`README.md`・`DLL-LAYOUT.md`・生成される `CLAUDE.md` の説明を、新しい既定に合わせた。
- **変えていないこと:** 標準 DLL・通常の DLL の公開ヘッダー (`<名前>Api.h`) は、そのまま。MFC でないメインの既定 (`dll`) も、そのまま。`add_ui_host.py` の UI DLL の既定 (標準 DLL) も、そのまま。
- **契約の変更:** MFC のメインに、層を作るときの、**既定の層の種類が変わる** (`dll` → `mfc-ext-dll`)。`_AFXEXT`、`UseOfMfc=Dynamic`、`pch.h`、`dllmain.cpp`、`<名前>.h`、テスト exe の `UseOfMfc=Dynamic`。**すでに生成したソリューションは影響しない。** 通常の DLL のままにしたいときは、`--layer-kind dll` を指定する。
- **確認:** `tests/new_solution_test.sh` (3 種類の MFC のメイン (`mfc`・`mfc-mdi`・`mfc-dialog`) の既定が拡張 DLL、`mfc-std-dll`・`dll` の明示、`console` の既定は通常の DLL、`SKILL.md` の記述)、`tests/add_layer_test.sh` (MFC のメインの既定が拡張 DLL、明示の `mfc-std-dll`・`dll`、MFC でないメインは通常の DLL) を、先に書いて落ちることを確かめ、実装して通した。既存のテストの期待 (「MFC の層の既定は通常の DLL」) は、新しい既定に直した。**生成したコードのビルドは、この環境ではできていない。** 実機で、MFC のダイアログアプリに、層を作って、ビルドを確かめる必要がある。
- **配布:** `install.sh --skills-only` (`new-solution`・`cpp-test-first`)。

## [2.115.0] 2026-12-01 (MFC の画面モデルの通知の窓口を、小さなインターフェース `Subscribable` に分けた。**生成物の変更**)

- **きっかけ:** `ScreenModelMfc` の査読の指摘。画面モデル (`SampleScreenModel`) は `Observable` を private 継承して実装を持つのに、画面のインターフェース (`SampleScreenModelInterface`) に `AddHandler` / `RemoveHandler` を純粋仮想で書き、実装側 (Fake を含む) に、`Observable` への転送の 2 メソッドを強いていた。ダイアログは、画面のインターフェースだけを知って購読するので、窓口はインターフェースに必要 (C# の `IMainScreenModel : INotifyPropertyChanged` と同じ) だが、転送は、無駄だった。
- **変えたこと:**
  - `Observable.h` (共通ヘッダー): **`Subscribable`** (純粋仮想の `AddHandler` / `RemoveHandler` だけの、小さなインターフェース。C# の `INotifyPropertyChanged` に当たる。名前は、規約 `cpp-common.md` の「1 つの能力を表す小さなインターフェースは `XXXable`」に従った) を足し、`Observable` が、それを実装する (`Observable : public virtual Subscribable`)。仮想継承の支配による MSVC の警告 C4250 は、このヘッダーが抑止する。
  - 画面のインターフェースのひな形 (`GreetingScreenModelInterface` / `SampleScreenModelInterface`): `AddHandler` / `RemoveHandler` の宣言をやめ、`: public virtual Subscribable` にした。
  - 画面モデルのひな形: `Observable` を **public 継承** (`public XxxScreenModelInterface, public Observable`) にし、転送の 2 メソッドを削除した。public にするのは、具体型の `model.AddHandler` (単体テストなど) を使えるようにするため。
  - 手引き (`docs/SCREEN-MODEL-HOWTO.md` の 4.1・4.2・4.8)・規約 (`rules/mfc-cpp.md`)・設計の記録 (`docs/UI-MODEL-GUIDE.md`)・生成される `CLAUDE.md` の説明を、新しい形に直した。
- **契約の変更:** 新しく生成するダイアログ・画面モデルのひな形と、共通ヘッダー `Observable.h` の中身が変わる。ダイアログのコードは、変わらない (画面のインターフェース経由の `AddHandler` / `RemoveHandler` は、そのまま使える)。**すでに生成したソリューションは影響しない** (手で直さなくてよい)。
- **確認:** `tests/add_ui_host_test.sh` (+3)、`tests/new_solution_test.sh` (+1) を先に書いて落ちることを確かめ、実装して通した。`mfc-check` (error 0 / warning 0) も、生成物に対して通る。**生成したコードのビルドは、この環境ではできていない。仮想継承と支配 (C4250 の抑止、public 継承の具体型での `model.AddHandler`) は、実機のビルドで確かめる必要がある。**
- **配布:** `install.sh --skills-only` (`cpp-test-first`・`new-solution`)。

## [2.114.0] 2026-12-01 (C++ の名前空間の既定を、ソリューション名の PascalCase にした。**生成物の変更**)

- **きっかけ:** 規約 (`rules/cpp-common.md`) は、名前空間を PascalCase と定めているのに、`/new-solution` と `add_layer.py` が、ソリューション名の大文字の頭文字を、小文字にして並べた名前空間 (`ScreenModelTplA` → `smta`) を、既定にしていた。さらに、`new-solution` の SKILL.md の手順が、「短い名前 (例: `tdd`) に変えるか確認する」と書いていたため、構成案の提案も、すべて小文字のものが、優先されていた。
- **変えたこと:**
  - `add_layer.py` の `default_namespace`: ソリューション名の PascalCase にする。記号 (`-`・`_`・`.`・空白など) で区切り、**各語の先頭だけを大文字にし、残りは変えない** (`MFCTDDTest` はそのまま、`my_app` → `MyApp`、`screenModelTplA` → `ScreenModelTplA`)。数字で始まるときは `App` を前に付ける (`3DView` → `App3DView`)。空なら `App`。`--namespace` の説明文も直した。
  - `new-solution` の `SKILL.md` (手順 2): 既定を PascalCase にし、**短い名前の提案も PascalCase にする (例: `Tdd`)。すべて小文字の名前空間 (頭文字だけを並べたものを含む) は、既定にも提案にも使わない**と明記した。
- **変えていないこと:** `--namespace` で明示した名前は、そのまま使う。C# のルート名前空間は、もともとソリューション名のまま (PascalCase) で、変えていない。
- **契約の変更:** 新しく生成する C++ のソリューションの、名前空間が変わる (`smta` → `ScreenModelTplA`)。**すでに生成したソリューションは影響しない** (既存の層の名前空間は、`ModuleInfo.h` から読む。手で直さなくてよい)。
- **確認:** `tests/add_layer_test.sh` (名前空間の既定、`default_namespace` の 9 つの入力)、`tests/new_solution_test.sh` (既定の名前空間、`SKILL.md` に小文字の提案がないこと、後付けのテストが既存の名前空間を使うこと) を、先に書いて落ちることを確かめ、実装して通した。全テストが通る。**生成したコードのビルドは、この環境ではできていない** (実機で、`/new-solution` で C++ の層つきのソリューションを生成して、確かめる必要がある)。
- **配布:** `install.sh --skills-only` (`new-solution`・`cpp-test-first`)。

## [2.113.0] 2026-12-01 (MFC 拡張 DLL の、公開マクロのヘッダーの名前を `<モジュール名>.h` にした。**生成物の変更**)

- **きっかけ:** MFC 拡張 DLL (`--kind mfc-ext-dll`) の、`__declspec(dllexport)` のマクロを持つヘッダーが、`<モジュール名>Api.h` だった。`<モジュール名>.h` にしたい、という要望。
- **変えたこと:** `add_layer.py` の `mfc_ext_files` が、拡張 DLL の公開マクロのヘッダーを、`<Name>Api.h` ではなく `<Name>.h` で生成する (中身 (`<NAME>_API`、`AFX_EXT_CLASS` の注意、`<afxwin.h>` の注意、C4251・C4275 の抑止) は、同じ)。`<Name>ModuleInfo.h` の `#include`、`.vcxproj` と `.filters` の項目も、`<Name>.h` になる。`add_ui_host.py` の、既存の層の検出 (`api`) も、拡張 DLL の `<Name>.h` を見る。`DLL-LAYOUT.md` を更新。
- **変えていないこと:** 標準 DLL (`--kind mfc-std-dll`)・通常の DLL (`--kind dll`) は、`<Name>Api.h` のまま。静的ライブラリには、公開マクロがない。
- **契約の変更:** 拡張 DLL を新しく生成したときの、ファイル名が変わる (`<Name>Api.h` → `<Name>.h`)。**すでに生成したソリューションは、影響しない** (手で直さなくてよい)。
- **確認:** `tests/add_layer_test.sh` に、4 件を先に書いて落ちることを確かめ、実装して通した (`<Name>.h` がある・`<Name>Api.h` がない・マクロと注意が入っている・`ModuleInfo.h` の `#include`・`.vcxproj` と `.filters` の項目)。`add_ui_host_test.sh` (拡張 DLL の UI 層)・`add_project_skill_test.sh`・`new_solution(s)_test.sh`・`mfc_check_test.sh` は、変更なしで通る。**生成したコードのビルドは、この環境ではできていない** (実機で、拡張 DLL を含むソリューションを生成して、確かめる必要がある)。
- **配布:** `install.sh --skills-only` (`cpp-test-first`)。

## [2.112.0] 2026-11-30 (MFC のダイアログと画面モデルのひな形を、手引き (docs/SCREEN-MODEL-HOWTO.md) の形に合わせた。**生成物の変更**)

- **きっかけ:** 手引き (PR #317・#318) で、MFC のダイアログの標準を、「標準の DDX (`DDX_Text`、`CString`) を主軸にし、DDV は使わない。入力欄の `EN_CHANGE` で `UpdateData(TRUE)` → `SaveToModel`、出力のコントロールだけを更新する」と決めた。生成されるひな形は、まだ、全コントロールを書き換える形 (`ApplyControls`) で、入力も `GetDlgItemText` だった。
- **変えたこと (新しく生成するものだけ。画面の見た目・コントロール ID・UI テストの振る舞いは変えない):**
  - **MFC のダイアログ 2 か所** (`new_solution.py` の `SampleDlg` (mfc-dialog のメイン)、`add_ui_host.py` の `GreetingDialog` (UI DLL))。`DoDataExchange` に `DDX_Text` (`CString` の `m_name`)。入力欄の `EN_CHANGE` は `OnInputChanged` (`UpdateData(TRUE)` → `SaveToModel` → `RefreshOutputs`)。`OnModelChanged` は、画面モデルが自分で値を変えたとき (`Clear`) だけ、`LoadFromModel` → `UpdateData(FALSE)`。出力 (挨拶・誤り・クリアの可否) は、`ShowText` で違うときだけ書く。`m_updating` の初期値は `true` (`OnInitDialog` の終わりで `false`)。`ApplyControls` は廃止。
  - **画面モデルのひな形** (`GreetingScreenModel` / `SampleScreenModel`)。`SetName` は、`Update` で、変えた欄 (`Name`) と、そこから決まる値 (`Greeting`・`CanClear`・`IsValid`) を通知する。`Clear` は `All` を 1 回通知する。
  - **単体テストのひな形:** 通知のテストを、「変えた欄と、そこから決まる値」と「`Clear` は `All` を 1 回」に分け、8 件 → 9 件。
  - **生成される `CLAUDE.md`・`docs/DESIGN.md`:** 新しい形の説明を追記。
- **入れなかったこと:** 文字数の上限の `SetLimitText` は、入れない (サンプルの「名前が長すぎる」の誤りを、打って確かめられなくなり、挙動が変わるため。手引きの 4.3 に、書き方がある)。`DoDataExchange` に検査 (`Validate`) を入れる形 (手引きの「検査を行う場所は、2 つある」) は、`pDX->Fail()` の挙動が未確認なので、実機確認のあとの別の変更にする。WinForms の `MainForm` (`DataBindings`) は、次の変更。
- **契約の変更:** 生成されるダイアログ・画面モデル・単体テストの中身が変わる。既存のソリューションは、影響しない (手で直さなくてよい)。
- **確認:** `tests/add_ui_host_test.sh` (40 → 46 件)、`tests/new_solution_test.sh` (+4) を先に書いて落ちることを確かめ、実装して通した。`mfc-check` (error 0 / warning 0)、`ui_guideline_check.py` (新しい 2 つの指摘なし) は、生成物に対して通る。**生成したコードのビルドと実行 (生成される UI テストを含む) は、この環境ではできていない。実機で、確認用のソリューションを生成して確かめる必要がある。**
- **配布:** `install.sh --skills-only` (`new-solution`・`cpp-test-first`)。

## [2.111.0] 2026-11-30 (UI ガイドラインの静的検査に、ボタンの並び・位置 (UI-LAY-006) と、文字切れのおそれ (UI-LAY-005) を足した。**検査の追加 (info)**)

- **きっかけ:** `OrderForm` や、メインのダイアログに足したボタンで、OK とキャンセルの位置がそろわない・機能のボタンが標準ボタンの行に混ざる・文字が切れる、が起きた。ガイドライン (文章) を読んでも守られず、静的検査 (`ui_guideline_check.py`) は、これらを検査していなかった (UI-LAY-005 は、WPF の Canvas だけ)。
- **足したこと:** `ui_guideline_check.py` に、2 つの規則を足した (どちらも info。`--all` で出る)。
  - **`UIG-LAY006` (UI-LAY-006)。** WinForms (`Location` / `Size`、`TableLayoutPanel` の列・行) と MFC (`.rc` の DLU) の、ダイアログの標準ボタンを見る。(1) OK がキャンセルの右側にある (順序が逆)、(2) OK とキャンセルの上下の位置・高さがそろっていない、(3) 標準ボタンが、下端の行末側にない、(4) 機能のボタンが、標準ボタンと同じ行で隣り合っている (MFC は 8 DLU 以下、WinForms は 12 px 以下)。
  - **`UIG-LAY005T` (UI-LAY-005)。** 幅が固定のボタンの、文字列の幅の見積り (全角 8 DLU / 12 px、半角 4 DLU / 6 px、余白 8 DLU / 12 px) が、ボタンの幅を超えるもの。WinForms の `AutoSize = true` と `Dock = Fill` は、除く。
- **重大度:** UI-LAY-006 は [推奨] なので info。UI-LAY-005 は [必須] だが、文字列の幅の見積りが、フォントと DPI に依存するので、info (重大度の方針の例外に、`UIG-LAY005T` を足した。`SKILL.md`)。
- **限界 (`SKILL.md` の「誤検出と限界」):** 座標配置だけを見る (`FlowLayoutPanel`・`Dock`・WPF の `Grid` などは、並びを判定しない)。左から右に書く言語を前提にする。指摘が出ないことは、規則を満たすことを意味しない。
- **契約の変更:** `ui_guideline_check.py --all` の出力に、新しい規則 ID (`UIG-LAY006`・`UIG-LAY005T`) が増えうる。既定の出力 (warning だけ) と、終了コードは、変わらない。
- **確認:** `tests/ui_guideline_check_test.sh` に、25 件を先に書いて落ちることを確かめ、実装して通した (MFC: 順序の逆・上下のずれ・グループへの混入・行末側にない・文字切れ・縦に積んだ配置・`クリア` のような離れた機能のボタン。WinForms: `Location` の逆順・上下のずれ・`TableLayoutPanel` の逆順・文字切れ・`AutoSize`)。生成したソリューション (WinForms・MFC のダイアログ・SDI・MDI) は、新しい 2 つの指摘を出さない。
- **配布:** `install.sh --skills-only` (`ui-design-review`)。

## [2.110.1] 2026-11-29 (v2.110.0 のレビューで出た Minor の対応。**契約の変更 (終了コード・併用の禁止)**)

- **きっかけ:** v2.110.0 のレビューの Minor 7 件のうち 6 件 (残る 1 件、新しい層が `CLAUDE.md` の明示した役割を使わない点は、設計どおりなので対応しない)。
- **変えたこと:** (1) `add_layer.py` / `add_project.py`: 向きの検査を、「すでに存在する」の検査の後ろへ移した。すでにある層への違反の `--uses` は、2 でなく 3 になる。(2) `add_layer.py`: `--tests-only` と `--role` の併用は、黙って無視せず、終了コード 2。(3) `--uses` が空なら、向きの検査を呼ばない。`add-project` がないときは、traceback でなく、「add-project も一緒に配る」と案内して終了コード 2。(4) `solution_state.uses_violations`: 大文字小文字を区別しない `/mnt/c` での綴りの違い (`logiclayer`) も、検査する。(5) `cpp-test-first/DLL-LAYOUT.md` に `--role` の説明を足した。
- **契約の変更:** 終了コードが 3 になる入力が増える。`--tests-only --role` が 2 になる。
- **確認:** `add_layer_test.sh` (+4)、`add_project_test.sh` (+3)、`uses_violations_test.sh` (+1) を先に書いて落ちることを確かめ、直して通した。`add-project` なしの構成は、`cpp-test-first` / `csharp-test-first` だけをコピーして確かめる。
- **配布:** `install.sh --skills-only`。

## [2.110.0] 2026-11-29 (層を足すときの --uses の向きを、スクリプトが止める。**契約の変更**)

- **きっかけ:** `add_layer.py` / `add_project.py` は、`--uses` に上の層を指定しても (例: データ層に `--uses LogicLayer`)、フォルダの存在しか確かめず、そのまま作った。違反は、あとで `solution_state.py` の `REF_ISSUES` で見つかり、直す手間が出た。`add_reference.py` は、参照を足すときに止めるので、作るときだけ、検査が抜けていた。「上の層を指定する依頼は、その場で指摘する」は、Claude への手順で、手順に頼る設計は破れる。
- **変えたこと:** `solution_state.py` に `uses_violations(sln_dir, new_name, new_role, uses)` を足し、`add_layer.py` と `add_project.py` が、ファイルを作る前に呼ぶ (`--dry-run` でも)。違反は、すべて 1 回で報告し、`ERROR:` で終了コード 2、何も書かない。新しい層の役割は、.NET は `--kind` (`data` / `logic` / `viewmodel`。`lib` は名前から)、C++ は名前から、または新しい `--role data|logic|other`。検査しないもの: `--tests-only`、`presenter` / `screenmodel`、役割が `other` の層、ソリューションにない名前、順位のない役割の `--uses` 先、既存の違反。
- **契約の変更:** (1) 終了コード 2 になる入力が増える (下の層が上の層を `--uses`)。(2) `add_layer.py` に `--role` が増える。
- **確認:** 既存のテストは、書き換えずに、すべて通った。`tests/uses_violations_test.sh` (新規)、`add_project_test.sh` と `add_layer_test.sh` に追記 (先に Red を確認)。配布先からの動作も確かめる。
- **配布:** `install.sh --skills-only`。**`cpp-test-first` と `csharp-test-first` が、`add-project` に依存する** (`install.sh` は全部を配るので、全部配れば動く。個別に配るときは、`add-project` も一緒に)。

## [2.109.1] 2026-11-29 (層の規則を layer_rules.py に集めた。**挙動は変えない**)

- **きっかけ:** 「どの層が、どの層を参照してよいか」の定義が、5 か所に散らばっていた (`solution_state.py`、`mfc_check.py`、`wpf_check.py`、`winforms_check.py`、`add_ui_host.py`。後者は、複製を、コメントで手で同期していた)。規則を変えるとき 5 か所を直す必要があり、作成時に向きを検査する案も、この構造では複製か Skill をまたぐ依存になる。
- **変えたこと:** `skills/add-project/scripts/layer_rules.py` を新設。役割の語 (`UI_WORDS`、`split_words`、`is_ui_name`、`role_of_name`)、順位 (`RANK`)、上の層への参照の判定 (`is_upward_ref`) を、ここに 1 つだけ持つ。5 つのスクリプトが、これを読む。`solution_state.py` の公開名 (`RANK` ほか) は同じ。`mfc_check.py` の `lib` が `main` を参照する違反だけ、`mfc_check.py` に残した。`wpf_check.py` / `winforms_check.py` は、自分の層の名前を、`ui` → `main`、`vm` → `viewmodel` に対応づけて呼ぶ。検査の出力 (ID・重大度・文言・行) は、同じ。
- **確認:** 既存のテストは、書き換えずに、すべて通った。`tests/layer_rules_test.sh` (新規 8 件) が、`mfc_check` の旧い行列 (6×6)、WPF (4×4)、WinForms (3×3) の旧い比較と、すべての組み合わせで同じ結果になること、定義が 1 か所だけであること、配布先からも `layer_rules` を読めることを固定する。
- **配布:** `install.sh --skills-only`。**`mfc-check`・`wpf-check`・`winforms-check`・`cpp-test-first`・`new-solution` (`add_ui_host.py` を読むため) が、`add-project` に依存する** (`install.sh` は全部を配るので、全部配れば動く。個別に配るときは、`add-project` も一緒に。ないと、`ModuleNotFoundError` で止まる)。なお、`solution_state.py` を `python3 -I` で実行したときの `import add_common` の失敗 (スクリプトのフォルダが `sys.path` にない) は、`sys.path` の先頭にフォルダを足したので、起きなくなった (通常の実行は、出力が同じ)。

## [2.109.0] 2026-11-28 (仕様書の形式 2 (AC-n) を読めるようにした。**配布の順序: 先にこれを配る**)

- **きっかけ:** 仕様書の具体例・境界値に、通し番号 `AC-n` (形式 2) を振る設計 (claude-spec-workflow 側)。古い読み側が形式 2 を読むと、`.cases.md` が静かに壊れる。
- **変えたこと:** (1) `spec_import.py` が、仕様書の版 (先頭の `- 形式:`。なければ形式 1) を読み、形式 2 では、表の先頭列 `ID` の `AC-n` を、そのままテストケースの種 (`- [ ] AC-n: ...`) にする。形式 1 は、従来どおり (`E1`・`B1`)。(2) 未対応の版、構造の誤り (ID 列なし・ID の重複・`AC 採番` なし、または、最大の ID より小さい) は、**何も作らずに** `BAD_SPEC: <理由>` を出して rc=2。`new_solution.py --spec` と、`new_solutions.py create` / `sync-spec` (dry-run も) の両方。**契約の追加: 新しい出力 `BAD_SPEC:` と、その終了コード 2。** (3) `- 形式` と `- AC 採番` の行は、全角コロン `：` と、コロンの前後の空白も受け付ける。形式の行がないのに、`- AC 採番` の行か、先頭が `ID` の表があれば、静かに形式 1 と読まず、エラー (打ち間違いで、`.cases.md` が静かに壊れるのを防ぐ)。`- 形式:` の値が空もエラー。ID は `AC-<1 以上の数字>` (先頭の 0 と `AC-0` は不正)。
- **確認:** `new_solution_spec_import_test.sh` (形式 2 の取り込み・形式 3 と採番の誤りで何も作らない)、`new_solutions_test.sh` (形式 2 の一括作成・構造の誤り・sync-spec) に追記 (先に Red を確認)。
- **配布:** `install.sh --skills-only`。**この読み側を、先に配る。** 形式 2 を書く側 (spec-writing 系の Skill) を配るのは、その後 (逆にすると、古い読み側が形式 2 を誤って読む)。

## [2.108.5] 2026-11-28 (MFC のビューの左上のアプリ名の文字を消した。ひな形を変えた)

- **きっかけ:** R7 (TEST-PLAN 2-65 の WL8。ウィザードの実物 `MFCSDITemplate` と、生成した `MfcSdiLook` を並べて目視)。想定外の差が 1 点: ひな形のビューの左上に、アプリ名の文字 (`pDC->TextOut(10, 10, _T("<名前>"))`) が出た。ウィザードの SDI のビューは、空白 (`OnDraw` は、コメントだけ)。
- **変えたこと:** `new_solution.py` の MFC のビュー (`SampleView::OnDraw`) から、`TextOut` の 1 行を消した。**SDI と MDI は、同じ `SampleView` のひな形を使うので、両方が変わる。** `OnDraw` の本体 (`GetDocument`・`ASSERT_VALID`・`TODO` のコメント) は、ウィザードと同じ形で残る。
- **変えなかったこと:** アプリのアイコン (青い四角) と、ボタンの絵、印刷ボタンなし。ユーザーの判断で、このまま (WL8 の想定内の差)。
- **確認:** `mfc_sdi_wizard_look_test.sh`・`mfc_mdi_wizard_look_test.sh` の 1 件ずつを、「`TextOut` がなく、`OnDraw` はある」に直した (先に Red を確認)。UI テストは、GDI で描いた文字を読めない (UIA の対象外) ので、この文字には依存しない。
- **配布:** `install.sh --skills-only`。**すでに作ったプロジェクトは、変わらない** (必要なら、`SampleView.cpp` の `TextOut` の行を、手で消す)。

## [2.108.4] 2026-11-28 (`mfc-check` の DLL008 の説明を、実機の確認 (R11) に合わせた)

- **きっかけ:** R11 (DLL008 と `AFX_MANAGE_STATE` の実行時の確認。TEST-PLAN 2-76)。確認用の `MfcState` で、MFC の状態を使う関数を、MFC なしの exe と、MFC を静的リンクしたメインの exe から呼んだ。
- **分かったこと:** (1) 「MFC の状態を使う関数を呼ぶと、実行時に壊れる」は、**再現しなかった**: MFC の型を渡さない関数 (`CString` の連結・リソースの読み込み・`CDialog::Create`) は、どちらでも動いた。(2) MFC の型 (`CString`) を境界で渡す関数は、**リンクで止まった** (`LNK2019`)。(3) `AFX_MANAGE_STATE` を外すと、標準 DLL の `LoadString` と `CDialog::Create` が失敗した (**必要**)。(4) テスト exe を Static にすると、vcpkg の GoogleTest (動的 CRT) と CRT が食い違い、リンクで止まる。
- **変えたこと:** `mfc-check` の `DLL008` の説明 (`SKILL.md`) と、検査のメッセージ (`mfc_check.py`) から、「実行時に壊れる」という断定を外し、確認した事実に直した。**severity は error のまま** (`Dynamic` にそろえるのが安全。`CWnd*` などを渡したときの実行時の挙動は、未確認)。検査の判定は、変えていない。
- **確認:** `mfc_check_test.sh` (107 件) 合格。
- **配布:** `install.sh --skills-only`。

## [2.108.3] 2026-11-28 (`--selection` の軽微な点 4 件。**ホスト側と `vs_once.sh` を変えた**)

- **きっかけ:** 2-74 の実機確認と全体レビューで挙がった、先送りの軽微な点 (HANDOFF-2026-11-27 の 3-4)。
- **8000 文字を超える 1 行だけを選ぶと「first 0 of N lines」と出た** → 1 行を 370 文字で切る (` ...(+N chars)` と付ける)。1 行目が上限に引っかかることがなくなった。
- **400 文字を超える行が、`vs_once.sh` の `show()` で、黙って切られた** → ホスト側で、370 文字で、印つきで切る (`| ` と印を足しても、400 文字に収まる)。切った行があれば、`SELECTION_TRUNCATED: ... ; N line(s) cut at 370 chars`。
- **`--selection --inspect --output` で、出力 150 行の上限により、`--inspect` の行が落ちた** (選択が先に出るため) → `--selection` のときだけ、上限を 110 行増やす (選択の本文 100 行と見出し)。`--selection` なしは、150 行のまま。
- **行全体を選ぶと、末尾の空行が 1 行増えた** (選択が次の行の 1 桁目で終わり、本文が改行で終わるため) → 末尾の空要素を、数えない・出さない。`SELECTION_RANGE:` は、そのまま。
- **確認:** `host_tools_static_test.sh` に 2 件、`vs_once_test.sh` に 2 件 (先に Red を確認)。PowerShell は、WSL で実行できない (静的な確認だけ)。**実機の確認が要る** (下)。
- **実機の確認 (TEST-PLAN 2-75):** 長い行・行全体の選択・`--selection --inspect`。
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.108.3)。

## [2.108.2] 2026-11-27 (`--goto` の `GOTO_NOTE:` を消した。**ホスト側を変えた**)

- **きっかけ:** 2-74 の実機確認で、`vsPaneShowCentered` は、名前では引けず (`GOTO_NOTE:` が毎回出た)、代わりの値 2 で、200 行目が表示範囲 191〜207 の真ん中に出ることを確認した (値 1 は上端)。
- **変えたこと:** 名前での取得 (`Add-Type`) をやめ、値 2 を固定で使う。`GOTO_NOTE:` は出さない。出力の契約は、`GOTO_NOTE:` の行がなくなっただけ。
- **確認:** `host_tools_static_test.sh` の 2 件を直し (先に Red を確認)。**実機の確認は、次の `--goto` で `GOTO_NOTE:` が出ず、中央に見えること。**
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.108.2)。

## [2.108.1] 2026-11-27 (`--goto` の実機確認 (2-74 の前半) で出た不具合 3 件。**ホスト側を変えた**)

- **SL4:** 別のファイル (App.xaml) が前面のとき、`GOTO_FAILED: the file opened, but it is not a text document` になった。`OpenFile` の直後は、`ActiveDocument` が前のドキュメント (XAML はテキストでない) のままだった → パスで `Documents` から探し、見つからなければ 200 ms ごとに 10 回まで再試行。`Activate()` も呼ぶ。
- **SL9:** 49 行目が、画面の中央でなく上端に出た。「中央」の定数を名前で引けず、代わりの値 1 が「上端」だったと推定 → 代わりの値を 2 に、`TryToShow` の第 2 引数を `$null` でなく `[System.Reflection.Missing]::Value` に。名前で引けなかったときは `GOTO_NOTE:` を出す (次の実機確認で、どちらの経路か分かる)。**値 2 は、まだ実機で確かめていない。**
- **SL5:** ブレーク中に `--goto` すると、`STOPPED:` も `STACK: #0` も、移した場所 (`App.xaml.cs:1`) になった (設計の想定 `STACK:` は影響されない、が誤り)。`--step over` で元に戻った。VS が現在のフレームの場所をエディターから取るため → **ブレーク中の `--goto` は、何もしない** (`GOTO_SKIP:`)。
- **確認:** `host_tools_static_test.sh` に 3 件 (先に Red を確認)。**実機の確認が要る** (TEST-PLAN 2-74 の SL4・SL5・SL9 の再確認と、後半の SL6・SL7・SL8・SL10)。
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.108.1)。

## [2.108.0] 2026-11-27 (VS の選択範囲を読む `--selection` と、該当行を開く `--goto`。**ホスト側を変えた**)

- **きっかけ:** NEXT-STEPS の F (VS の選択範囲・カレント行を Claude に渡す)。ユーザーが、VS Code の Claude 拡張の機能から取り入れられそうなものとして挙げ、逆方向 (Claude の回答から VS の該当行を開く) を欲しいと言った。設計: `docs/superpowers/specs/2026-11-27-vs-selection-goto-design.md`。計画: `docs/superpowers/plans/2026-11-27-vs-selection-goto.md`。
- **`vs_once.sh --goto <相対パス>:<行>[:<桁>]` (主目的):** VS を前面に出し、そのファイルを開き、行にカーソルを置き、画面の中央に見せる。`GOTO:` / `GOTO_CLAMPED:` (行がファイルの終わりを超えたとき) / `GOTO_FAILED:`。ファイルは、書き換えない。パスの検査は `--break` と同じ。1 回に 1 か所。
- **`vs_once.sh --selection`:** VS のカレントエディターの、ファイル・選択範囲 (または `CURSOR:`)・`SELECTION_DIRTY:` (保存していない変更)・選択文字列 (1 行ずつ `| ` 付き。100 行・8000 文字まで) を読む。**読み取りだけ**: VS を起動せず、前面にも出さず、エディターを変えない。`--inspect` `--output` `--eval` `--frame` とは併用でき (読むのは、フレームの選択より先)、実行の系統と `--status` とは併用しない。
- **全体レビューの指摘を、直した:** (1) 桁つきの `--goto` (`a.cpp:12:5`) が、ホストの正規表現 (貪欲な `.+`) で、パスと行を取り違えて、必ず失敗した → `[^:]+` に。(2) 桁が行の長さを超えるときの扱いがなかった → 行末に置いて `GOTO_CLAMPED: column …`。(3) WinForms のフォームなどは、既定のビューがデザイナーで、テキストでなく失敗した → コードのビュー (`vsViewKindCode`) で開く。(4) `TryToShow` の戻り値が関数の出力に混ざった → `Out-Null`。「中央」の定数を、名前で引く形にした (数値を記憶に頼らない。実機で SL4・SL10 が確かめる)。(5) `--status --goto` が、`goto` を黙って捨てた → `BAD_ARGS`。
- **取り下げた案:** VS の拡張 (VSIX) による自動送信、ファイルのハッシュによる新旧判定 (保存していない変更の警告で足りる)。
- **確認:** `vs_once_test.sh` に 27 件、`host_tools_static_test.sh` に 10 件 (先に Red を確認)。PowerShell は、WSL で実行できない (静的な確認だけ)。**実機の確認は、TEST-PLAN 2-74 (SL1〜SL8。未実施)。**
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.108.0)。

## [2.107.6] 2026-11-27 (`--step` の `STEP_TIMEOUT` に、診断の情報を足した。**ホスト側を変えた**)

- **きっかけ:** TEST-PLAN 2-71 の末尾 (見つかった点 2)。ステップ実行で、ソースのないフレームワークのコード (`Button.OnClick` など) に出ると、`STEP_TIMEOUT` と出るが、あとの `--status` は `break` だった。**原因は、まだ分からない。** `Invoke-VsStepOnce` の待ちの条件を読む限り、`break` のまま 15 秒たって `STEP_TIMEOUT` になる経路はない (残るのは、`CurrentMode` が、`run` か、不明な値を返し続けた場合)。推測で待ちの条件を変えると、本物のモーダルダイアログの検出が弱くなりうるので、**動作は変えない。**
- **変えたこと:** `STEP_TIMEOUT:` の行に、読んだモード名と `CurrentMode` の生の数値 (`mode=… raw=…`) を足し、「あとの `status` が `break` なら、遅れて止まったのだ。この行を残す」と添えた。次に起きたとき、その 1 行で、原因 (モードの読み違い・本当に遅い歩) を絞れる。
- **次の手:** 再現したら、`STEP_TIMEOUT:` の行 (`mode=` と `raw=`) と、直後の `--status` の出力を、取る。それで、待ちの条件を見直す。
- **確認:** `vs_once_test.sh` に 1 件 (先に Red を確認)。PowerShell は、WSL で実行できない (静的な確認だけ)。
- **配布:** `install.sh --host-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.107.6)。

## [2.107.5] 2026-11-27 (UI テストのアタッチモードの軽微な点 5 件。**ホスト側とひな形を変えた**)

- **直したこと** (PR #275 の本文の「先送り 9 件」のうち):
  1. `Invoke-AttachBuild` (`build.ps1`): `--project` の誤り (`Scope.Error`) を無視して、全 UI テストのビルドにすり替えていた。`ERROR: project scope: …` (終了コード 2) で止める。
  2. `uitest_once.sh --attach`: 先頭が `-` の名前は、`BAD_ARGS` (オプションに見えるため)。`.exe` 付きの名前 (`PS5.exe`) は、`.exe` を外して `attach=PS5` にする。
  3. `tests.ps1`: どのプロジェクトにも `DebugTrigger` のテストがないとき、「`--filter` の式を確かめて」ではなく、`Test failed: no DebugTrigger test found in any UI test project. …` と出す (`--filter` を自分で渡したときは、従来の文言)。
  4. `UiTestBase.Trigger` (ひな形、`add_ui_tests.py`): `throw e.InnerException ?? e` が元のスタックトレースを失っていた。`ExceptionDispatchInfo.Capture(...).Throw()` に変えた。
  5. 同じひな形の XML コメントの `<プロセス名>` (CS1570。文書生成を有効にしたときだけ出る警告) を `&lt;プロセス名&gt;` にした。
- **直さなかったもの (理由つき):** 待ち時間 (最小 180 秒) をプロジェクト数・NuGet 復元に比例させる件 (実機で困った例がない)。`slowmo` / `hold` の扱い (仕様の判断が要る)。`--debug --no-wait --inspect` の `inspect` の待ち (最大 40 秒。`--no-wait` の意図との兼ね合い)。`poc/attach-debug` が追跡されない件 (`poc/` は、意図して追跡しない。CHANGELOG と設計書の参照は、試作の記録として残す)。
- **既存のプロジェクトへ:** ひな形の変更 (4・5) は、`add_ui_tests.py <dir> --refresh-support-files --app <名前>` で反映する (テストの本体は触らない)。
- **確認:** `uitest_once_test.sh` に 2 件、`ui_tests_gen_test.sh` に 2 件 × 各ひな形、`host_tools_static_test.sh` に 1 件 (先に Red を確認)。PowerShell は、WSL で実行できない (静的な確認だけ)。
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.107.5)。

## [2.107.4] 2026-11-27 (フレームの所有者の判定の軽微な点 4 件。**ホスト側を変えた**)

- **直したこと** (HANDOFF-2026-11-26 の 3-3 の先送り分):
  1. `vs_once.sh --frame` に巨大な数 (`18446744073709551616` など) を渡すと、bash の算術が桁あふれして 0〜99 の検査をすり抜けた。先頭の 0 を除いた桁数 (2 桁まで) を、算術の前に検査する (`--frame 007` は 7 のまま)。
  2. ホスト (`vs-ide.ps1`): `frame` の選択に失敗したとき、`FRAME_FAILED: #<N> could not be selected: …` を返す (環境エラー扱いにしない)。`unknown operation` のエラー文に `frame` を足した。
  3. `stack_owner.py`: ソースの走査に**時間の上限** (10 秒。`transform` 1 回あたり) を足した。上限か、ファイル数の上限で打ち切ったときは、`OWNER:` / `BOUNDARY:` の後に `NOTE: source scan truncated (time or file limit); frames may show unknown instead of ours` を出す。打ち切りで起きるのは、`ours` が `unknown` に見えることだけ (誤った `ours` にはならない)。
- **直さなかったもの (理由つき):** `\ucrt\` `\onecore\` `\minkernel\` の正規表現の絞り込み (実際の MS のビルド機のパスの形を、実機で確かめていないので、`unknown` より悪い誤判定を作らないよう、そのまま)。`--frame` が 99 まで、`STACK:` が 10 フレームまで、は仕様 (`STACK_TRUNCATED:` が示す)。
- **確認:** `stack_owner_test.sh` に 3 件、`vs_once_test.sh` に 3 件、`host_tools_static_test.sh` に 1 件 (先に Red を確認)。PowerShell は、WSL で実行できない (静的な確認だけ)。
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.107.4)。

## [2.107.3] 2026-11-27 (ネイティブの例外で `EXCEPTION:` を出す。**ホスト側を変えた**)

- **きっかけ:** TEST-PLAN 2-72 の実機 (OW1)。アクセス違反 (SEH) で止まっているのに、`--inspect` に `EXCEPTION:` が出なかった。`--eval '$exception'` は `識別子 "$exception" が定義されていません`。ネイティブの SEH では、`$exception` が使えない。一方、VS は、止まったとき、**デバッグ出力ペインの最後に、例外の 1 行**を書く (`0x… (ExtDll.dll) で例外がスローされました (App.exe 内): 0xC0000005: 場所 0x… の読み取り中にアクセス違反が発生しました`)。
- **直したこと:** (1) ホスト (`vs-ide.ps1`): `$exception` が使えなかったとき、デバッグ出力ペインの**最後の空でない行**を `LAST_OUTPUT:` として出す。(2) WSL 側 (`stack_owner.py`): `LAST_OUTPUT:` が、**例外のコード (`0xC…` / `0xE…` / `0x8…`) をコロンで挟んだ形**のときだけ `EXCEPTION:` にする (言語に依存しない。日本語・英語・ハンドルされない例外・C++ 例外で確認)。そうでなければ、`LAST_OUTPUT:` を消す。既存の `EXCEPTION:` (マネージド) は、そのまま。
- **全体レビューの指摘への対応:** (1) 出力ペインから作った `EXCEPTION:` は、**`EXCEPTION: (debug output; may be stale) …` と出所を明示**する (`$exception` の確かな値と、見分けられるように)。(2) 行が名前を挙げるモジュール (`(X.dll)`) が、`STACK: #0` のモジュールと違うときは捨てる (処理済みの C++ 例外のあと、別の場所のブレークポイントで止まった場合)。(3) 形を、**アドレスが先にあり、そのあとに例外のコードをコロンで挟む**ものに絞る (アプリ自身の `CreateFile failed: 0x80070005: …` のようなログを、例外にしない)。(4) ホストは、ペイン全体を行ごとにパイプで処理せず、`LastIndexOf` で最後の行を取る (大きなペインでも速い)。(5) `stack_owner.py` が失敗しても、`LAST_OUTPUT:` を見せない。
- **限界:** 同じモジュールの、古い例外の行が最後に残ったまま、ブレークポイントで止まると、古い行を出しうる (ヒント)。`LastBreakReason` で絞る案は、値の確認が実機で要るので、見送った (先送り)。
- **確認:** `tests/stack_owner_test.sh` に 9 件、`vs_once_test.sh` に 1 件、`host_tools_static_test.sh` に 1 件 (先に Red を確認)。PowerShell は、WSL で実行できない (静的な確認だけ)。実機の確認は、TEST-PLAN の 2-73: **EX1・EX2・EX3 は、2026-11-27 に、すべて合格** (EX4〜EX6 は、任意で、未実施)。
- **配布:** `install.sh --host-only` と `--skills-only`、**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.107.3)。

## [2.107.2] 2026-11-27 (`stack_owner.py`: ネイティブ C++ のフレームの判定。ホスト側は変えない)

- **きっかけ:** TEST-PLAN 2-72 の実機の確認 (`OwnerCheck`: ExtDll・ExtStatic・App)。**ネイティブ C++ のフレームには、`STACK:` の行に、ソースのパスが取れない** (.NET は出る)。ソースのパスで判定する設計 (v2.107.0) が効かず、外の関数 (`#0`) も、こちらの関数 (`#1`) も `[unknown]` になった (OW1・OW3・OW5)。誤って `ours` / `ext` とは言わなかったが、目的の「こちらか、外か」が出ない。
- **直したこと:** (1) `STOPPED:` のファイル (止まったフレームのソース) を、**同じ関数名で、ファイルのない最初のフレーム**に割り当てる (PDB がなく `#0` にソースがないときは、`#1` に付く)。(2) ファイルがないフレームは、モジュールがこちらのプロジェクトの出力で、かつ、関数 (`クラス名::関数名(`) がこちらのソースに定義されているときだけ `ours`。それ以外は `unknown`。`vs_once.sh` が、`--solution-root "$DIR"` を渡す。外のコードの置き場とビルドの出力は、走査しない。
- **全体レビューの指摘への対応:** (a) **定義と呼び出しの区別**: こちらのソースの `Lib::Fn(1);` (呼び出し)・`return Lib::Fn(x);`・宣言・コメントを「定義」に数えない (数えると、静的ライブラリの内部関数が `ours` になり、`BOUNDARY:` がずれる)。(b) `STOPPED:` のファイルは、ソリューションの中のファイルなら、モジュールがこちらのプロジェクトの出力で、こちらの出力フォルダにあるフレームにだけ割り当てる。(c) 名前だけのモジュール・`SOLUTION:` なしは `unknown`。(d) 外のコードの置き場に `3rdparty` / `deps` / `extern` / `submodules` を足した。
- **確認:** `tests/stack_owner_test.sh` に 28 件 (OW1・OW3・OW4・OW5 の出力を写した形と、レビューの再現。先に Red を確認)、`vs_once_test.sh` に 1 件。**実機の再確認 (OW1・OW3・OW5): 2026-11-27 に、すべて合格** (`#0 [ext]`・`#1 [ours]`・`OWNER: top=ext`・`BOUNDARY: #1 ours -> ext #0`。OW5 は `#0 [ours]`・`OWNER: top=ours`)。
- **実機の結果 (2-72、v2.107.1):** OW0 (モジュールは、フルパス)・OW2 (`--frame`)・OW4 (PDB なしは `unknown`)・OW6 は合格。OW1・OW3 は不合格 (上記)。OW5 は、動作は合格だが、こちらのフレームが `unknown`。別件: ネイティブの例外 (アクセス違反) で、`EXCEPTION:` が出ない (未対応)。
- **配布:** `install.sh --skills-only` だけが要る (ウォッチャーの再起動は、要らない)。

## [2.107.1] 2026-11-26 (`stack_owner.py`: ソースがないモジュールは、こちらの出力フォルダでも `unknown`。ホスト側は変えない)

- **きっかけ:** TEST-PLAN 2-72 の実機確認の準備で、OW4 (PDB のない外の DLL) が失敗する見込みと分かった。配布された外の DLL を、こちらの出力フォルダ (`x64\Debug`) にコピーして使う形で、PDB が欠けると、「ソースがなく、モジュールがソリューションの下」で `ours` になり、**外の DLL を「こちら」と誤判定する** (目的に反する)。
- **直したこと:** ソースがないとき、モジュールがソリューションの下でも `unknown` にする (`ours` は、こちらのソースが見えるときだけ)。`vcpkg_installed` などの置き場の下は `ext`。`tests/stack_owner_test.sh` に 3 件 (先に Red を確認)。設計書の 5-3 と、`SKILL.md` を直した。
- **配布:** `install.sh --skills-only` だけが要る (ウォッチャーの再起動は、要らない)。

## [2.107.0] 2026-11-26 (`vs-debug`: 原因が、こちらか、外のライブラリかの切り分け。**ホスト側を変えた**)

- **きっかけ:** 別のソリューションでビルドしたライブラリ (静的ライブラリ・DLL・アセンブリ。日次でビルド、共有フォルダに配布) を使うソリューションで、不具合の原因が、外か、こちらかを、切り分けたい。**外のソースに対する静的チェックは、しない。モジュールをまたぐ切り分けは、デバッグ (`vs-debug`) 経由** (ユーザーの決定)。境界の静的な検査は、将来の話。
- **作ったもの:** (1) `STACK:` の各フレームに、所有者の印 (`[ours]` / `[ext]` / `[sys]` / `[unknown]`) と、要約 (`OWNER:` / `BOUNDARY:`)。**判定は、WSL 側の Python (`skills/vs-debug/scripts/stack_owner.py`)**。ソースファイルのパスを先に見る (静的ライブラリは、モジュールが、こちらの exe になるため)。ソースがないときだけ、モジュールで判定。名前だけでパスが分からないモジュールは `unknown`。(2) `vs_once.sh --frame <N>`: N 番目のフレームを選んで、`LOCALS:` と `--eval` を読む (`--inspect` か `--eval` が必要。`--debug` / `--status` / `--step` / `--continue` / `--pause` とは併用不可。読んだら元のフレームに戻る)。(3) ホスト (`vs-ide.ps1`): `STACK:` の行の末尾に `[module=…]`、操作 `frame <N>` (`FRAME:` / `FRAME_SKIP:` / `FRAME_OUT_OF_RANGE:`。元のフレームへの復元は、`Invoke-VsFlag` の `finally`)。(4) `vs-debug/SKILL.md` に、切り分けの手順と、日次の配布の運用 (PDB・ソースの世代を揃える、`EmbedAllSources`、`/Z7`、デバッグ ソース ファイル) を書いた。
- **全体レビューの指摘への対応:** `status` の前に、選んだフレームを元に戻す (`STOPPED:` が呼ぶ側を指さない)。ソリューション直下の `vcpkg_installed` / `packages` / `ThirdParty` / `third_party` / `external` / `vendor` の下は `ext` (外のコードを、`ours` と誤らない)。.NET のフレームワークの、Source Link の `/_/src/…` のパスは、モジュールがシステムなら `sys`。モジュール名の判定を、既知の名前に絞った (`MfcHelper`・`PresentationLogic`・`System.Data.SQLite` などを `sys` にしない)。`STACK_TRUNCATED:` のとき、`BOUNDARY: none` に「深いフレームは見ていない」と付く。`stack_owner.py` が失敗しても、元の出力を出す。
- **限界:** 印と要約は、ヒント (こちらが誤った引数を渡して、外の中で落ちるときも `OWNER: top=ext`)。
- **確認:** `tests/stack_owner_test.sh` (新規。判定の単体テスト)、`vs_once_test.sh`、`host_tools_static_test.sh`。**PowerShell は、WSL では実行できない** (静的な確認だけ)。実機の確認は、TEST-PLAN の 2-72。
- **配布:** `install.sh --host-only` と `--skills-only` が要る。**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.107.0)。
- 設計: `docs/superpowers/specs/2026-11-26-vs-debug-stack-owner-design.md`。計画: `docs/superpowers/plans/2026-11-26-vs-debug-stack-owner.md`。

## [2.106.1] 2026-11-26 (`ATTACH_UNSUPPORTED` の案内に `--app` を足した。実機の確認 (TEST-PLAN 2-71) の記録。ホスト側は変えない)

- **きっかけ:** 2-71 の実機確認 (AT4)。`MfcScope` (アプリが複数) で、案内どおりに `add_ui_tests.py "$PWD" --refresh-support-files` を打つと、失敗した (`--app UiLayerHost` が要る)。
- **直したこと:** `uitest_once.sh --attach` の `ATTACH_UNSUPPORTED` の案内に、`--app <プロセス名>` を足した (`tests/uitest_once_test.sh` に 1 件。先に Red を確認)。`vs-debug` の SKILL と `ui-tests.md` の案内にも、`[--app <アプリ名>]` を足した。
- **実機の結果:** 2-71 の AT1〜AT7 は合格 (WPF の `PS5`、MFC の `UiLayerHost`)。AT8 は、失敗の文言が未確認。見つかった別件 2 つ (ステップ実行の `STEP_TIMEOUT` の誤検知、別のソリューションがデバッグ中のとき `vs_once.sh` の `open` が失敗) は、TEST-PLAN 2-71 の末尾に記録した (未対応)。
- **配布:** `install.sh --skills-only` が要る (ウォッチャーの再起動は、要らない)。

## [2.106.0] 2026-11-26 (UI テストのアタッチモード: UI 操作をきっかけに、デバッグする。**ホスト側を変えた**)

- **きっかけ:** 「UI のバグを追うのではなく、デバッグのトリガーとして必要な UI 操作を、UI テストの仕組みから実行したい」。HANDOFF-2026-11-25 の第 4-3 節 (案 A)。試作 (`poc/attach-debug/`) で、WPF・MFC とも、アタッチでき、きっかけの操作 (WPF の Invoke・MFC の BM_CLICK の Post) は、ブレークで止まっても、すぐ返ることを、実機で確かめた (止まった後の UIA の読み取りは、待たされる)。
- **作ったもの:** (1) `vs_once.sh --debug --no-wait` (ブレークを待たずに返す。`vs-ide.ps1` の `debug nowait`)。(2) `trigger_uitest.flag` の `attach=<プロセス名>`: ウォッチャーは、ビルド全体と、アプリの強制終了 (`Stop-SolutionProcesses`。タイムアウトの経路も) をしない。UI テストのプロジェクトだけをビルドする (`Invoke-AttachBuild`)。ユーザーのデスクトップ、制限時間 60 秒、既定の絞り込みは `TestCategory=DebugTrigger`。アタッチでない通常の UI テストの実行は、`DebugTrigger` を除く。(3) UI テストのひな形 (`UiTestBase`): `UITEST_ATTACH_PROCESS` で `Application.Attach` (exe がソリューションの下の、同名のプロセス)。アタッチ時の `StopApp` は、閉じない・殺さない・UIA を使わない。`Trigger(Action)` の後の `Find` は、すぐ失敗する (コードで縛る)。(4) `uitest_once.sh --attach <プロセス名>`: `ATTACHED:` / `TRIGGERED:` を出す。ひな形が古ければ `ATTACH_UNSUPPORTED` (rc=8。`add_ui_tests.py --refresh-support-files` を案内)。
- **確認:** `tests/vs_once_test.sh`・`host_tools_static_test.sh`・`ui_tests_gen_test.sh`・`uitest_once_test.sh` に追加。**PowerShell と C# は、WSL では実行できない** (静的な確認だけ)。実機の確認は、TEST-PLAN の 2-71。
- **配布:** `install.sh --host-only` と `--skills-only` が要る。**ウォッチャーの再起動が要る** (`HOST_VERSION` 2.106.0)。UI テストのひな形は、既存のソリューションでは `add_ui_tests.py --refresh-support-files`。
- 設計: `docs/superpowers/specs/2026-11-26-ui-test-attach-debug-design.md`。計画: `docs/superpowers/plans/2026-11-26-ui-test-attach-debug.md`。

## [2.105.6] 2026-11-25 (`/add-project layer`: もう片方の言語の層を足す道を、ADDABLE と SKILL に作った。ホスト側は変えない)

- **きっかけ:** 再々確認 (TEST-PLAN 2-70 の MX4c)。WPF のソリューションで `/add-project layer` を打つと、言語を聞かれず、名前、役割、テスト (MSTest) と、**.NET の層**の流れに進み、C++ の層を足せなかった。`solution_state.py` の `ADDABLE` が、今の言語の層しか出さなかった。MX3 で C++ の層が足せたのは、チャットで「C++ の層」と書いて頼み、Claude が `add_layer.py` を手で選んだため。
- **誤りの訂正:** v2.105.2 の、「`/add-project` は、すでに混在に対応している」は、`KIND: mixed` の判定だけを見た誤りだった。混在の最初の 1 歩 (片方の言語だけのソリューションに、もう片方の層を足す) が、通るかを、確かめていなかった。
- **直したこと:** (1) `solution_state.py`: `ADDABLE` に、もう片方の言語の層を足した (WPF だけなら `layer:cpp`、C++ だけ・混在なら `layer:dotnet`)。(2) `add-project` の SKILL: 層を足すとき、**名前の次に、言語を質問する** (今と同じ言語が既定。もう片方は、混在になる)。質問の順は、名前 → 言語 → 役割 → 種類 → 参照する層 → テスト → 使う側。
- **確認:** `tests/add_project_skill_test.sh` に 4 件 (先に Red を確認)。質問の順のテストを更新。実機の確認は、TEST-PLAN 2-70 の MX4d・MX4e。
- **配布:** `install.sh --skills-only` が要る (ウォッチャーの再起動は、要らない)。

## [2.105.5] 2026-11-25 (言語が混ざる指定を止める文の順序と、SKILL の手順 0。ホスト側は変えない)

- **きっかけ:** v2.105.4 の再々確認 (TEST-PLAN 2-70 の MX1c)。手順 0 は効き、Claude は、質問の前にスクリプトを実行して、混在エラーを受けた。しかし、エラー文が「`--tests gtest` は C++ 用。WPF は `--tests mstest` (または none)。」で始まっていたため、Claude は、その選択肢を出し、文末の案内 (「`/add-project` で足す」) は、伝えなかった。
- **直したこと:** (1) `new_solution.py` の、混在を止める 5 つの文を、**案内を先頭**にした (`MIX_HINT。(--tests gtest は C++ 用。…)`)。詳細は、後ろに残した (既存のテストが、`mstest` / `gtest` の語を見る)。(2) SKILL の手順 0 に、「選択肢も出さない。出力の最初の 1 文を、そのまま伝えて終わる」を足した。
- **限界:** Claude の動きは、文だけでは、縛りきれない。実害は小さい (混在は、作られない。`mstest` を選んでも、C++ の層は、あとから `/add-project` で足せる)。MX1d で再確認し、結果にかかわらず、区切る。
- **確認:** `tests/new_solution_mixed_test.sh` に 6 件 (計 32 件。先に Red を確認)。
- **配布:** `install.sh --skills-only` が要る (ウォッチャーの再起動は、要らない)。

## [2.105.4] 2026-11-25 (`new-solution` の SKILL: 言語が混ざる指定を、確実に止める。ホスト側は変えない)

- **きっかけ:** v2.105.3 の再確認 (TEST-PLAN 2-70 の MX1b) で、文言を足しても、Claude は、「mstest か none か」を質問し続けた。追加した文が、手順 1 の長い箇条書きの末尾にあり、Claude は、先に、自分で矛盾を見つけて、質問に進んだ。
- **直したこと:** 手順 0 を足した。引数が指定されているとき、質問の前に、まず、`--dry-run` でスクリプトに検査させる。**終了コード 2 の文を、そのまま伝えて止まる** (質問で直さない)。スクリプトは、混ざる指定を、案内 (「片方で作り、`/add-project` で、もう片方の層を足す」) つきで止めるので、Claude の判断に、頼らない。「矛盾する組み合わせは、どちらかを変えてもらう」は、言語が混ざる指定を含まないと書いた。
- **確認:** `tests/new_solution_mixed_test.sh` に 3 件 (計 26 件。先に Red を確認)。実機の確認は、TEST-PLAN 2-70 の MX1c・MX4b。
- **配布:** `install.sh --skills-only` が要る (ウォッチャーの再起動は、要らない)。

## [2.105.3] 2026-11-25 (混在ソリューションの実機確認 (TEST-PLAN 2-70) で見つけた 4 点の修正。ホスト側は変えない)

- **実機の確認:** MX2〜MX5・MX7 は合格。MX1・MX3・MX4・MX6 で、直す点が見つかった。
- **(1) `new-solution` の SKILL (MX1):** 言語が混ざる指定は、質問で直さず、「混在は `/add-project` で足す」と伝えて止める。以前は、Claude が「`mstest` か `none` か」と質問し、`mstest` を選ぶと、C++ の層が、黙って消えた。
- **(2) `add-project` の SKILL (MX4):** 混在でも、層の表に 1 行足す (種類は `C++ DLL` など。表の下の箇条書きにしない。`- 層:` の行は変えない)。
- **(3) `solution_state.py` (MX3):** 言語が違う組 (WPF → C++ の層) には、`SUGGEST_REF` を出さない。以前は、参照を作らないと決めたのに、毎回、`MixCheck -> NativeLayer` を提案した。同じ言語の中の提案は、変わらない。
- **(4) 文書 (MX6):** 「WPF から C++ を呼ぶ参照は、扱わない」を、「`ProjectReference` は足さない。P/Invoke は、禁止ではなく、ひな形・自動の参照・検査がないだけで、自分で書く」に直した (README・USAGE・`add-project` の SKILL)。
- **確認:** `tests/new_solution_mixed_test.sh` に 7 件 (計 23 件)。先に Red を確認した。
- **配布:** `install.sh --skills-only` が要る (ウォッチャーの再起動は、要らない)。

## [2.105.2] 2026-11-25 (混在ソリューション (.NET + C++) の作り方を、`/add-project` に決めた。R2。ホスト側は変えない)

- **決定 (ユーザー、2026-11-25):** 混在は、まれ。`/new-solution` で作れるようにはしない。**`/add-project` で、片方の言語のソリューションに、もう片方の層を足すのが、正式な手順** (「即席」ではない)。
- **`/new-solution`:** 言語が混ざる指定 (WPF・WinForms に `--tests gtest` / `--layer-kind` / `--gtest` / `--toolset`、C++ に `--tests mstest`、すでにあるソリューションへの逆向きのテストの後付け) は、**もともと、エラー (終了コード 2) で止まる**。止まるときの文に、「片方で作り、`/add-project` で、もう片方の層を足す」を足した (`MIX_HINT`)。C++ のメインに .NET の UI テストを足す `--ui-tests flaui` は、混在だが、作れる (変えない)。
- **文書:** README (2-3)、USAGE (Q2)、`add-project` の SKILL に、正式な手順と、扱わないこと (**C++ と C# の間の参照は、`add_reference.py` が断る。WPF から C++ を呼ぶ形は、扱わない**) を明記した。
- **確認:** `tests/new_solution_mixed_test.sh` (新規。16 件)。実機の確認 (WPF に `/add-project` で C++ の層を足し、`CLAUDE.md` が合うこと) は、TEST-PLAN 2-70。
- **配布:** `install.sh --skills-only` が要る (ウォッチャーの再起動は、要らない)。

## [2.105.1] 2026-11-25 (`vs-debug` の `--inspect` の、読めない変数の型名。ホスト側 (`vs-ide.ps1`) を変えた)

- **きっかけ:** 最適化された C++ の Release での確認 (TEST-PLAN 2-67 の IM4、2026-11-25) で、読めない変数が `NAME = (unavailable)  ()` と、型名が空の括弧で出た。VS は、読めない値の `Type` を空で返す。
- **直したこと:** `Get-VsTypeName` を足した。`Type` が空のときは、変数の名前を式として `GetExpression` に渡し、型を取り直す (値が読めなくても、型は、シンボルから分かる見込み)。それでも空なら、空の括弧を出さず、`NAME = (unavailable)` だけにする。`LOCALS:` の行の形 (`NAME = 値  (型)`) と、型が分かる変数の出力は、変わらない。
- **確認:** `tests/vs_once_test.sh` に 1 件 (静的)。PowerShell は WSL で動かせないので、実機の確認は、TEST-PLAN 2-69。**`GetExpression` で型が取れるかは、実機で確かめる (取れなければ、括弧なしで出る)。**
- **配布:** `install.sh` の再配布と、ウォッチャーの再起動が要る。`HOST_VERSION` は 2.105.1。

## [2.105.0] 2026-11-24 (`/new-solution` が作る `CLAUDE.md` を、短くした。Token の削減。生成する内容だけが変わる。ホスト側は変えない)

- **きっかけ:** ウォッチャーとの連携で、Token が、想定より多い。確認用フォルダの `/context` と、セッションのログ (`.jsonl`) を測った。新しいセッションの直後の、約 5 万トークンのうち、**プロジェクトの `CLAUDE.md` が約 5k トークン**で、毎ターン、読み直される。Red までの作業 (14 ターン) では、増えた量の約 77% が、Skill の本文 (`csharp-test-first`、+11.6k) と規約 (`csharp-common.md`、+5.9k) の、固定の読み込みだった (実際の作業は約 5k)。
- **短くしたもの (3 か所):** (1) 「UI テスト (FlaUI)」の節: 2,951 → 約 1,200 文字。コントロール別の使い方 (`ListItems` ほか)・プレビュー・View 側の注意は、`build-test-loop` の `references/ui-tests.md` (すべて載っている) を、読ませる。「流れに含めない」「`uitest_once.sh`」「`UiDialogs` を使う」「煙テスト」「アサーションを弱めない」などの、知らないと間違う規則は残した。 (2) 「MSBuild の共通設定」の節: 1,100 → 約 700 文字 (参照型。`MSBUILD_COMMON_DIR`、未設定のエラー、コピーしない、`Dotnet.props`、検査と `ClaudeCheck` は残した)。 (3) WPF の「規約」の行で、同じ文が 2 回続いていたのを直した。
- **効果:** WPF + ロジック層 + UI テストの `CLAUDE.md` は、7,034 → 4,498 文字 (約 36% 減。約 1.8k トークン/ターン)。
- **既存のソリューション:** 変わらない (古い長い版のまま)。UI テストの節だけ、`add_ui_tests.py --refresh-claude-md` で、新しい版に直せる。
- **確認:** `tests/claude_md_size_test.sh` (新規。長さの上限と、残すべき文言の検査 10 件)。既存の全テストが通る。
- **次 (進行中):** Skill の本文を、短い本体 + `references/` に分ける (Red までの増加の約 51%)。規約の分割 (約 26%)。測定の方法は、セッションのログの集計 (`token_report.py`、一時的な場所。リポジトリへ入れるかは未定)。

## [2.104.3] 2026-11-24 (`vs-debug` の `--debug --inspect` の追加の待ちが、`unknown` で終わる不具合。ホスト側が変わるので、再配布とウォッチャーの再起動が要る)

- **実機で見つけた (v2.104.2 の確認、IM7):** 追加の待ちに入ったが、ブレークの直前に、モードが一瞬 `unknown` になり、そこで待ちを終えて、`INSPECT_SKIP: the mode is unknown` になった (直後の状態は `break`)。
- **直し方:** 追加の待ちは、`run` と `unknown` のあいだ、待つ。抜けたあとに 0.5 秒おいてから、モードを読む (`--debug` の待ちと同じ扱い)。
- **確認:** `vs_once_test.sh` の静的な検査 1 件。実機は、TEST-PLAN 2-67 の IM7 (再確認)。

## [2.104.2] 2026-11-24 (`vs-debug` の `--debug --inspect`: 起動が遅いとき、`INSPECT_SKIP` にならず、ブレークを待つ。ホスト側 (`vs-ide.ps1`) が変わるので、`install.sh` の再配布とウォッチャーの再起動が要る。契約は変えない)

- **実機で再現した (TEST-PLAN 2-67 の IM6、2026-11-24):** 1 回目の `--debug --inspect` が、`DEBUG_STARTED` のあと、20 秒以内にブレークせず、`DEBUG_MODE: run` と `INSPECT_SKIP: the mode is run` になった。約 30 秒後の `--inspect` 単独では、ブレークで止まっていて、正常に読めた。初回の起動が遅かっただけ (v2.101.0 から未解決だった (a))。
- **直し方:** 同じ実行で `--debug` を始めて、`--inspect` の時点でも、まだ `run` のとき、`$VsInspectExtraWaitSec` (40 秒) まで、ブレークを待つ。`NOTE: the app was still starting; ...` を付ける。`--inspect` だけの実行は、待たない (今までどおり)。`--debug` だけの待ち (20 秒) も、変えない。
- **確認:** `vs_once_test.sh` の静的な検査 2 件。実機の確認は、TEST-PLAN 2-67 の IM7 (未確認)。

## [2.104.1] 2026-11-24 (`vs-debug` のステップ実行の小さな改善 3 件。ホスト側 (`vs-ide.ps1`) が変わるので、`install.sh` の再配布とウォッチャーの再起動が要る。契約は変えない)

- **(b) 読めない値を短く:** `LOCALS:` と `CHANGED:` で、VS が値を読めないとき (`IsValidValue` が false。最適化された Release のモジュールの変数など) は、VS の長い文面ではなく、`(unavailable)` と出す。
- **(c) `int` を 10 進で:** 値を読むあいだ、VS の「16 進表示」(`Debugger.HexDisplayMode`) を一時的にオフにし、読み終わったら、ユーザーの設定に戻す (`--inspect`・`--eval`・ステップ後の変数)。
- **(d) `STOPPED:` に場所:** 場所は、スタック フレームの `FileName` / `LineNumber` から取る (取れなければ、今までどおり、アクティブなドキュメント)。続行の直後で、まだ取れないときは、最大 3 秒 (`$VsLocationWaitSec`)、待って、取り直す。
- **(a) は、直さなかった:** `INSPECT_SKIP: the mode is run` は、再現しておらず、生の出力もない。次に出たときに、生の出力を残してから直す。
- **確認:** `vs_once_test.sh` の静的な検査 4 件。PowerShell は WSL で動かせないので、実機の確認は TEST-PLAN 2-67 (IM1〜IM6、未確認)。

## [2.104.0] 2026-11-24 (`/new-solution --type mfc-mdi` (MDI) の初期状態を、Visual Studio のウィザードの見た目と操作に寄せる。SDI (v2.103.0) の続き。ダイアログは変えない)

- **基準:** ウィザードの MDI (`ClaudePlayground\MFCMdiTemplate`。MFC アプリケーション、MDI、メニュー バーとツール バー、ステータス バー、タブ付き MDI)。文書・ビュー・`framework.h`・`pch`・`Resource.h` は、SDI のウィザードと同一だった。
- **寄せたもの:** SDI と同じもの (`CWinAppEx`、MRU、各マネージャー、`AboutDlg`、メニュー バー・ツール バー・ステータス バー、アクセラレータ、ビットマップ、文字列、`Serialize`、右クリック メニュー) に加えて、MDI 固有のもの: `CMDIFrameWndEx` (タブ付き MDI = `CMDITabInfo` と `EnableMDITabbedGroups`、`EnableWindowsDialog` と `OnWindowManager`、`FWS_PREFIXTITLE`)、`CMDIChildWndEx` (ウィザードの `PreCreateWindow` のスタイル)、2 つのメニュー (`IDR_MAINFRAME` = 子ウィンドウがないとき。ファイル・表示・ヘルプ / `IDR_SAMPLETYPE` = 子ウィンドウがあるとき。ファイル・編集・表示・ウィンドウ・ヘルプ)、ウィンドウの文字列 (`ID_WINDOW_*`・`AFX_IDS_MDICHILD`・`ID_WINDOW_MANAGER`)。`CMultiDocTemplate(IDR_SAMPLETYPE, ...)` と `LoadFrame(IDR_MAINFRAME)` と `ParseCommandLine`。
- **`MainFrame` の `OnCreateClient` の上書きをやめた (重要):** v2.60.1 の上書き (`CreateClient(lpcs, nullptr)`) は、素の `CMDIFrameWnd` のためのものだった。`CMDIFrameWndEx::OnCreateClient` は、MDI のクライアント領域をサブクラス化する (`m_wndClientArea.SubclassWindow`。MFC のソース `afxmdiframewndex.cpp`) ので、上書きすると、それを飛ばし、タブ付き MDI が壊れる。代わりに、`IDR_MAINFRAME` のメニューを 3 項目 (ウィザードと同じ) にして、既定の実装の「右から 2 番目」の推測を満たす (`mfc-check` の MDI001 も出ない)。
- **`ID_FILE_OPEN` の結びつけ:** MDI にも足した (NEXT-STEPS の E(1) 「MDI の `ID_FILE_OPEN`」を、これで済ませた)。
- **寄せなかったもの (SDI と同じ決定):** `C` 接頭辞、x64 のみ、印刷・プレビュー (ツール バーの印刷ボタンも省略)、OLE、`SHARED_HANDLERS`、`l.JPN` の `afxres.rc`、ウィザードの未使用の `CSplitterWndEx` のメンバー。ファイル名は `ChildFrame.cpp` (ウィザードは、綴りの誤りの `ChildFreme.cpp`)。
- **実装:** `new_solution.py` の `MFC_MDI_FILES` と `MFC_MDI_RC` を、SDI の定義から導く形にした (共通部分は SDI のものを使い、違う部分だけ書く)。`MFC_PLAIN_DOCVIEW` は、使わなくなったので、消した。
- **テスト:** `tests/mfc_mdi_wizard_look_test.sh` を足した (先に Red を確認。33 件)。`mfc_wizard_layout_test.sh` (MDI は `OnCreateClient` を上書きしない、メニューは 2 項目以上)・`mfc_app_commands_test.sh`・`mfc_class_names_test.sh`・`mfc_sdi_wizard_look_test.sh` を合わせた。
- **未確認 (実機。TEST-PLAN 2-66):** 生成した MDI のビルドと、起動した画面 (タブ付き MDI、2 つのメニュー、「ウィンドウ」ダイアログ)。WSL には C++ のコンパイラがない。

## [2.103.0] 2026-11-24 (`/new-solution --type mfc` (SDI) の初期状態を、Visual Studio のウィザードの見た目と操作に寄せる。MDI・ダイアログは変えない)

- **決定 (ユーザー、2026-11-24):** 方針 A「見た目を寄せる」。基準は、ウィザードの SDI (`ClaudePlayground\MFCSDITemplate`。MFC アプリケーション、SDI、メニュー バーとツール バー、ステータス バー)。
- **寄せたもの:** `CWinAppEx` (`m_bHiColorIcons`、`PreLoadState` 系、MRU = `LoadStdProfileSettings(4)`、コンテキスト メニュー・キーボード・ツールヒントの各マネージャー、`ParseCommandLine`)、`CFrameWndEx` (`CMFCMenuBar`・`CMFCToolBar`・`CMFCStatusBar`、ドッキング、`CMFCVisualManagerVS2008`、カスタマイズ)、メニュー (ファイル・編集・表示・ヘルプ、右クリックの編集メニュー)、アクセラレータ、バージョン情報 (`AboutDlg`)、バージョン リソース、文字列リソース (日本語)、`Resource.h` の ID、`res\Toolbar.bmp`・`Toolbar256.bmp`・`userimages.bmp` (置き場所の確保用の絵)、文書の `Serialize`、ビューの右クリック メニューと `GetDocument()`。`framework.h` に `afxcontrolbars.h`。
- **寄せなかったもの (決定済み):** `C` 接頭辞 (バージョン情報も `AboutDlg`)、x64 のみ (Win32 の構成なし)、印刷・印刷プレビュー (ツール バーの印刷ボタンも省いた。ボタンは 7 個)、OLE (`AfxOleInit`・`afxdisp.h`)、`SHARED_HANDLERS`、ローカライズされた `afxres.rc` の取り込み (`l.JPN`。言語パックがない環境で、ビルドが失敗しないように)。
- **変えなかったもの:** DPI 認識 (`.vcxproj`)、`ID_FILE_NEW` / `ID_FILE_OPEN` の結びつけ (TN022 のコメントごと)、`.rc` は UTF-8 (BOM 付き)、`DECLARE_DYNAMIC` (`mfc-check` DEC001)。
- **MDI・ダイアログ:** 変えない。MDI は、素の文書とビュー (`MFC_PLAIN_DOCVIEW`) を使う。
- **テスト:** `tests/mfc_sdi_wizard_look_test.sh` を足した (先に Red を確認。47 件)。`mfc_app_commands_test.sh` (`CWinAppEx`、メッセージマップの位置)・`mfc_class_names_test.sh` (標準クラスの許可リスト)・`mfc_wizard_layout_test.sh` (`.rc` の空白) を、新しい SDI に合わせた。
- **未確認 (実機。TEST-PLAN 2-65):** 生成した SDI のビルドと、起動した画面 (メニュー・ツール バー・ステータス バー・バージョン情報・「開く」「保存」)。WSL に C++ のコンパイラがないため、WSL では確認していない。

## [2.102.7] 2026-11-24 (引き継ぎ文書 `docs/HANDOFF-2026-11-24.md` を足す。文書だけ)

- 2026-11-23〜24 の作業 (v2.100.0〜v2.102.6、PR #237〜#247) の引き継ぎ。約束事の追加分 (ブランチの確認、Red 先行、PowerShell は WSL で実行できない、確認の進め方、Skill を名前で呼ぶ)、現在の状態 (実機の確認)、決定事項、残り、技術メモ (サンドボックスの `config.lock` と空ファイル、ステップ実行の動き、`git-remote`)、次のセッションの最初の依頼文。
- 旧版 `HANDOFF-2026-11-18.md` に、旧版の旨を足した (第 1 節の約束事は、今も有効)。README・NEXT-STEPS の案内を直した。

## [2.102.6] 2026-11-24 (規約と Skill の文言だけ。`git-remote` に pull は持たせない (見送り)。取り込みの運用を、`rules/git-wsl.md` に盛り込む。ホスト側の変更なし)

- **決定 (ユーザー、2026-11-24):** pull の実装を、いったん、見送る。運用でカバーできるものは、規約に盛り込む。(検討の材料: pull は、作業フォルダを書き換えるため、VS の未保存の編集との衝突、マージの衝突、サンドボックスの空ファイルとの衝突、デバッグ・ビルド中の変更、取り込んだコードのビルド、改行コード、`index.lock` の危険がある。`--ff-only` と実行前の条件で減らせるが、VS の編集との衝突と、取り込んだコードの実行は、残る。)
- **`rules/git-wsl.md` に、「取り込み (pull・merge・rebase) は、ユーザーが VS で行う。運用」を足した。** Claude: pull・merge・rebase を実行しない (WSL でも)、`BEHIND:` を伝える、「pull した」と言われたら読み直す、衝突の最中は触らない。ユーザーの手順: コミットと保存、デバッグ・ビルドの停止、フェッチして内容を見る、fast-forward ならプル、分岐していれば決める、衝突は VS で解決、終わったら伝える。
- **`git-remote/SKILL.md`:** pull の項目に、見送りと、規約への参照を足した。
- 再検討の目安 (必要になったとき): 「取り込む前の確認」(取り込まれるコミットとファイルの一覧、`git merge-tree` による衝突の予測。作業フォルダに触れない) を足す案 (B)。または、`pull --ff-only` を、実行前の条件つきで足す案 (C)。
- テスト: `tests/git_once_test.sh` に、3 件足した (先に Red を確認)。

## [2.102.5] 2026-11-24 (`vs-debug` のステップ実行・式の評価の実機の確認 (TEST-PLAN 2-63) の結果の記録。ホスト側の変更なし。`SKILL.md` に、実機で分かった動きを足す)

- **実機で合格 (`ClaudePlayground\PS5`、WPF + C++、VS 2026):** SP1〜SP12 (SP11 は観察)。`--step over / into / out`、`--eval` (読み取りだけ。代入・`++` は `BAD_ARGS`)、`--continue` (次のブレークポイント・なし・終了 = `CONTINUE_END`)、`--pause`、モーダルダイアログ (`STEP_TIMEOUT`、ウォッチャーは固まらない)、プログラムの終了 (`STEP_END`)、通しのバグ探し (SP12: 意図したバグを、ファイル・行・値まで特定。ソースを直さず、停止もしなかった)。
- **`vs-debug/SKILL.md`:** 実機で分かった動き (`--step out` は代入の前に戻る、1 行の `for` は同じ行に止まる、`--pause` は任意のスレッドで止まる、`--reload` は git 管理外でスキップ、外部コードの場所) を、1 項目で足した。
- **改善の候補 (NEXT-STEPS。ユーザーの判断待ち):** `--debug --inspect` の `INSPECT_SKIP` (起動が遅いとき)、最適化されたモジュールの変数の長い文面、`int` の 16 進表示、続行直後の `STOPPED:` の場所。
- **文書:** TEST-PLAN 2-63、DESIGN 4.96、REMAINING-CHECKS、NEXT-STEPS、HANDOFF (#244・#245 の行)。

## [2.102.4] 2026-11-23 (規約と Skill の変更だけ。`rules/git-wsl.md` に、サンドボックスの空ファイルの注意書きを足す。`git-remote` の、push の前の `--status` を、省いてよい場合を決める。ホスト側の変更なし)

- **決定 (ユーザー、2026-11-23):** (1) 規約に、「VS の『すべてコミット』で、Claude Code のサンドボックスの空ファイルが、コミットに入る」注意書きを足す。(2) push の前の `--status` を、省いてよいことにする。
- **`rules/git-wsl.md` (「コミットの前に、必ず確認する」の 4):** サンドボックスの空ファイル (`.bashrc`・`.gitconfig`・`.mcp.json`・`.vscode`・`.idea`・`.claude/*` など) は、Claude Code のコマンドが動いている間、作業フォルダに、空のファイルとして見える。ステージは、名前を指定して (`git add -A` を使わない)。`git status` に出ていたら、ユーザーに伝える。すでにコミットされて `D` になっているときは、「元に戻す」を押さず、削除をコミットし、`.git/info/exclude` に名前を足す。中身のあるファイルを、本当に管理しているプロジェクトは、対象外。
- **`git-remote` の `SKILL.md`:** 手順 1 (push の前の `--status`) は、ユーザーが、ブランチとリモート、または内容を指定して頼んだときは、省いてよい (`--push` の結果の `BRANCH:` / `TO_PUSH:` を見て、違えば、すぐに伝える)。初めての push・`main` / `master`・リモートが複数・あいまいなときは、省かない。
- テスト: `tests/git_once_test.sh` に、3 件足した。

## [2.102.3] 2026-11-23 (文書だけ。`git-remote` の実機の確認 (TEST-PLAN 2-64) の結果の記録。ホスト側の変更なし)

- **実機で合格 (`ImageSampleApp`、GitHub、ウォッチャー 2.102.2):** GR1〜GR5、GR8、GR9 (前半)、GR10、GR11、GR12 (強制終了を除く)、GR13、GR14。
- **未確認のまま:** GR6・GR7 (GitHub 以外のリモート、未サインイン。リモートがない。ユーザーの判断)、GR9 の後半 (`--allow-main`)、GR12 の 120 秒の強制終了。
- **付随して見つけた問題 (`git-remote` とは別):** Claude Code のサンドボックスの空ファイル (`.bashrc`・`.gitconfig`・`.mcp.json`・`.vscode`・`.idea`・`.claude/*`) が、VS の「すべてコミット」で、コミットに入る (実機: 23 件。DESIGN 4.97 の末尾)。規約への追記は、ユーザーの判断待ち。
- **文書:** TEST-PLAN 2-64、REMAINING-CHECKS、NEXT-STEPS、DESIGN 4.97、HANDOFF (PR #240〜#243 の行と、main の版)。

## [2.102.2] 2026-11-23 (`git-remote`: 上流の設定が、Claude Code のサンドボックスの `config.lock` で失敗するのを、結果を返したあとの設定で防ぐ。ホスト側と Skill の変更。`HOST_VERSION` 2.102.2)

- **実機 (GR4 のやり直し、`ImageSampleApp`) で見つけた原因 (確定):** push は成功するのに、上流 (`.git/config` への書き込み) が、`could not lock config file .git/config: File exists` で失敗した。**Claude Code のサンドボックス (bubblewrap) が、`.git/config` (と `config.lock`) への書き込みを禁じるため、`/dev/null` を `.git/config.lock` に重ねている** (`/proc/self/mountinfo` で確認)。`git_once.sh` が結果を待つ間だけ、Windows の `git` にも、`config.lock` が、見える。Windows のターミナルからは、成功し、ロックのファイルも、あとには、残っていなかった。**v2.102.0 の `push -u` の失敗も、同じ原因** (`push -u` は、上流の書き込みに失敗しても、push が成功するため、結果に出なかった)。
- **修正 (`lib\git-remote.ps1`):** (1) `push` から `-u` を外し、上流は `git branch --set-upstream-to` で設定する。(2) 実行中に設定できなければ、`UPSTREAM_PENDING:` を返し、**結果のマーカーを書いたあと** (`git_once.sh` が終わり、重ね合わせが消えたあと) に、ウォッチャーが、1 秒おきに、最大 30 秒、再試行する (`Complete-GitUpstream`)。(3) 上流がなくても、同じ名前のリモート追跡ブランチ (`origin/<ブランチ>`) があれば、それと比べて `AHEAD` / `BEHIND` / `TO_PUSH` を出し、`--set-upstream` なしでも push できる。
- **Skill (`SKILL.md`):** `UPSTREAM_PENDING:` のときは、数秒待って `--status` で確かめる。`.git/config.lock` を、消さない (本物のファイルではない)。
- テスト: `tests/git_once_test.sh` に、検査を足した。実機での再確認が要る (TEST-PLAN 2-64 の GR4・GR13)。

## [2.102.1] 2026-11-23 (`git-remote`: `--set-upstream` で、上流が設定されない不具合を直す。ホスト側の変更。`HOST_VERSION` 2.102.1)

- **実機 (GR4、`ImageSampleApp`) で見つけた不具合:** `--push --set-upstream` が `PUSHED: origin gr-test (upstream set)` で成功しても、`.git/config` に `branch.gr-test.*` がなく、続く状態が `UPSTREAM: (none)` だった (push 自体は、成功し、`origin/gr-test` はできた)。
- **修正 (`lib\git-remote.ps1`):** push のあと、`git branch --set-upstream-to=<リモート>/<ブランチ>` で、上流を明示して設定し、`@{u}` で確かめる。設定できなければ、`WARN:` を出す (push は成功しているので、失敗にはしない)。表示は `PUSHED: ... (upstream set: origin/gr-test)`。
- テスト: `tests/git_once_test.sh` に、1 件足した。実機での再確認が要る (TEST-PLAN 2-64 の GR4)。

## [2.102.0] 2026-11-23 (`git-remote` Skill: Windows の `git.exe` で、push・fetch・状態の確認を、ウォッチャーに頼む。ホスト側と Skill の変更。`HOST_VERSION` 2.102.0)

- **ユーザーの要望:** `.slnx` のソリューションの Git のリモート操作 (push) を、VS だけでなく、Claude からも、できるようにしたい。リモートは GitHub とは限らない。
- **決定 (ユーザー、2026-11-23):** (1) **方法 A: ウォッチャーが、Windows の `git.exe` を実行する** (VS の Git を、DTE で操作する案 B は、成否が読めないため、採らない)。(2) **範囲は、push と fetch (と状態)。pull は、含めない** (ユーザーが、引き続き検討する)。
- **ホスト側 (`lib\git-remote.ps1` (新規)、`watch_and_build.ps1`):** `trigger_git.flag` (1 行 1 操作: `status` / `fetch [<リモート名>]` / `push [remote=<名前>] [set-upstream] [allow-main]`)。結果は `git_result.txt` (`OK` / `AUTH_REQUIRED` / `REJECTED` / `FAILED`。最後に書く)・`git_output.txt`・`git_error.log`。入力待ちをしない (`GIT_TERMINAL_PROMPT=0`・`GCM_INTERACTIVE=never`。認証が要るときは、`AUTH_REQUIRED`)。1 コマンド 120 秒で強制終了。強制 push・削除・`--tags`・`--mirror`・pull・merge・rebase は、持たない (書かれても断る)。`main` / `master` への push は、`allow-main` がなければ断る。push は `refs/heads/<ブランチ>:refs/heads/<ブランチ>` だけ。リモートは、設定済みの名前だけ (URL は不可)。リモートの URL の認証情報は、伏せる。
- **Skill 側 (`git-remote`、`scripts/git_once.sh`):** `--status` / `--fetch [<リモート名>]` / `--push [--remote <名前>] [--set-upstream] [--allow-main]`。強制 push などの引数は、フラグを置く前に断る (`BAD_ARGS`)。終了コード: 0 `OK`・1 `FAILED`・2 `BAD_ARGS`・3 `WATCHER_NOT_RUNNING`・4 `ENV_ERROR`・5 `TIMEOUT`・**6 `AUTH_REQUIRED`**・**7 `REJECTED`**。
- **規約 (`rules/git-wsl.md`):** 「プッシュ・取得・PR・マージは、ユーザー (VS)」を改め、push・fetch・状態は `git-remote`、pull・merge・rebase・PR・マージは、ユーザー (VS)、とした。
- **`.gitignore`:** `/new-solution` (C++) と `/add-project` (.NET) が作る `.gitignore` に、`git_result.txt`・`git_error.log`・`git_output.txt` を足した (既存のものは、変えない)。
- **文書:** DESIGN 4.97、README (Skill 15 個)・USAGE・`host-tools/README.md`、TEST-PLAN 2-64 (GR1〜GR12。すべて未)。テスト: `tests/git_once_test.sh`。
- **未確認 (実機):** PowerShell (`git-remote.ps1`) は、WSL から実行できない。`git.exe` の起動・認証・分類は、実機で確認する (TEST-PLAN 2-64)。

## [2.101.1] 2026-11-23 (文書だけ。MFC の生成物の実機の確認 (TEST-PLAN 2-61・2-62) の結果の記録。ホスト側の変更なし)

- **実機で合格 (`ClaudePlayground`、VS 2026、ウォッチャー 2.101.0):** v2.100.0 (自作クラスに `C` 接頭辞を付けない) の CP1〜CP5 と、v2.100.1 (SDI の `ID_FILE_OPEN`) の MO3・MO4。SDI・MDI・ダイアログ、標準 DLL の層 + gtest、ダイアログの UI テスト (FlaUI、`--separate`、5 件)、既存の `C` 付き `MfcScope` に層を足す。不具合は、見つからなかった。MO1・MO2 は、報告元で確認済み。
- **未確認のまま:** `vs-debug` のステップ実行・式の評価 (v2.101.0、TEST-PLAN 2-63 の SP1〜SP12)。`ExtLayerApi.h` の注意書き (任意)。
- **文書:** TEST-PLAN 2-61・2-62、REMAINING-CHECKS、NEXT-STEPS、HANDOFF (PR #236〜#239 の行と、main の版)。

## [2.101.0] 2026-11-23 (`vs-debug` に、ステップ実行 (F5・F10・F11) と式の評価を足す。`--step` / `--continue` / `--pause` / `--eval`。ホスト側と Skill の変更。`HOST_VERSION` 2.101.0)

- **ユーザーの要望:** VS のデバッグ支援で、Claude が、F5・F10・F11 の操作 (ステップ実行) をして、バグを検出できるようにしたい。
- **ホスト側 (`lib\vs-ide.ps1`):** 操作 `step <over|into|out> <歩数>`・`continue`・`pause`・`eval <式>`。1 歩ごとに `STEP i: <ファイル>:<行>  <ソースの行>` と、変わった変数 (`CHANGED:`。関数が変わったときは `FRAME:` と `LOCALS:`)。`STEP_DONE:` / `STEP_END:` (アプリの終了) / `STEP_TIMEOUT:` (15 秒たっても止まらない)。**ブロックしない呼び出し (`WaitForBreakOrEnd = false`) + モードの確認**で、モーダルダイアログでも、ウォッチャーが固まらない。ステップ直後にモードが `break` のままに見える一瞬を、避ける。
- **Skill 側 (`vs_once.sh`):** `--step over|into|out [歩数 1〜30]`・`--continue`・`--pause`・`--eval "<式>"`。実行系は、指定した順に実行し、単独で指定したときは、VS を起動せず、前面にも出さない。**1 回の実行の合計は 30 歩まで。** `--eval` は、200 文字まで、1 回に 10 個まで。表示の上限を 80 行から 150 行に広げた (30 歩のトレースが、切れないように)。
- **決定 (ユーザー、2026-11-23):** (1) **停止の操作は、持たない** (Shift+F5 は、ユーザーの操作)。(2) **`--eval` は、読み取りだけ** (代入・`++`・`--`・`;` を断る)。関数の呼び出しは、断らないが、ユーザーの了承なしに使わない (SKILL)。(3) **1 回の依頼で、ステップは、合計 30 歩まで。**
- **`SKILL.md`:** 「ステップ実行して」「バグを探して」の手順 (仮説 → ブレークポイント → まとめて進める (トレース) → `--eval` → 報告)。守ること: ユーザーが求めたときだけ、合計 30 歩、同じ場所に 3 回戻ったら止まる、`--eval` は読み取りだけ、副作用のある処理の手前では確認、`STEP_TIMEOUT:` は再試行しない、デバッグ中は編集しない。
- **文書:** DESIGN 4.96、README の 2-8、USAGE、`host-tools/README.md`、TEST-PLAN 2-63 (SP1〜SP12。すべて未)。
- **テスト:** `tests/vs_once_test.sh` に 34 件 (引数の検査、フラグの内容と順序、トレースの表示、ホスト側の静的な検査 (非ブロック・上限・読み取りだけ・停止の操作がないこと)、文書)。先に Red (23 件) を確認してから実装した。**PowerShell は WSL で実行できないので、DTE の動作は、実機で確かめる (TEST-PLAN 2-63)。**
- **配布が要る:** `./install/install.sh` (全体。ホスト側と Skill)。**ウォッチャーのフォルダを入れ替えて、再起動する。**

## [2.100.1] 2026-11-23 (MFC の SDI のひな形: 「開く」「新規作成」のメニュー項目が、常にグレーアウトする不具合の修正。Skill の変更)

- **不具合 (別の作業 (`AlphaStampSample`、MFC SDI) の実機で見つかり、引き継ぎ文書で報告された):** SDI のひな形 (`--type mfc`) に、`ID_FILE_OPEN` (「開く」) のメニュー項目を足すと、何をしても、常にグレーアウトする。`ID_FILE_SAVE` / `ID_FILE_SAVE_AS` は、`CDocument` が処理するので、正常。
- **原因:** `ID_FILE_NEW` / `ID_FILE_OPEN` は、`CWinApp::OnFileNew` / `OnFileOpen` という実体を持つが、**`CWinApp` は、この 2 つの ID を割り当てない** (TN022)。派生クラス (`SampleApp`) のメッセージマップに `ON_COMMAND(ID_FILE_OPEN, &CWinApp::OnFileOpen)` がないと、コマンドが App まで届いても、ハンドラーが見つからない。生成直後の `.rc` には、「開く」がなく (メニューは「終了」だけ)、ユーザーが、メニューを足して、初めて症状が出る。MDI のひな形には、`ID_FILE_NEW` の同じ修正が、すでにあった (SDI に、横展開されていなかった)。
- **修正 (`new_solution.py`):** SDI の `SampleApp.h` に `DECLARE_MESSAGE_MAP()`、`SampleApp.cpp` に `BEGIN_MESSAGE_MAP(SampleApp, CWinApp)` と `ON_COMMAND(ID_FILE_NEW, &CWinApp::OnFileNew)`・`ON_COMMAND(ID_FILE_OPEN, &CWinApp::OnFileOpen)` を足した (理由のコメントつき)。
- **ダイアログ ベースへの影響を防いだ:** ダイアログ ベース (`mfc-dialog`) は、SDI の `SampleApp.h` を共有していた (`MFC_FILES['SampleApp.h']` を参照)。そのまま `DECLARE_MESSAGE_MAP()` を足すと、ダイアログ側に `BEGIN_MESSAGE_MAP` がなく、リンクエラー (`mfc-check` の `MAP004`) になる。**ダイアログ ベースが、元の `SampleApp.h` (メッセージマップなし) を、直接持つようにした。** ダイアログ ベースは、ドキュメントを持たないので、File メニューの「新規作成」「開く」は、要らない。
- **テスト:** `tests/mfc_app_commands_test.sh` (新規 14 件。SDI のメッセージマップ、理由のコメント、並び、MDI が変わらないこと、ダイアログ ベースにメッセージマップがないこと、3 種類とも `DECLARE` と `BEGIN` が対応すること、`mfc-check` が `MAP004` を出さないこと)。先に Red (6 件) を確認してから実装した。
- **実機の確認 (TEST-PLAN 2-62):** SDI (MO1・MO2) は、報告元の `AlphaStampSample` で、同じ差分を適用し、実機で確認済みなので、一覧から除外した (ユーザーの判断)。**未確認:** ダイアログ ベースが、ビルドできること (MO3。リンクエラー `MAP004` が出ないこと)、MDI が変わらないこと (MO4)。**WSL には C++ のコンパイラがない。**
- **今回は、やらなかったもの (引き継ぎ文書の「任意の改善」。別の作業):** (1) MDI のメッセージマップにも、`ID_FILE_OPEN` を、予防的に足す。(2) `mfc-check` に、`CWinApp` 派生クラスのメッセージマップが、`.rc` のメニューの標準 ID (`ID_FILE_NEW` / `ID_FILE_OPEN` ほか) を、結びつけているかを見る検査 (`APP001`) を足す。NEXT-STEPS に、候補として記録した。
- **配布が要る:** `./install/install.sh --skills-only` (Skill 側だけ。ウォッチャーの入れ替えは要らない)。

## [2.100.0] 2026-11-21 (MFC の生成物の、自作クラスから、C 接頭辞を外す。生成物の名前の変更。Skill・規約の変更)

- **ユーザーの指摘:** `rules/cpp-common.md` の「自分で作るクラスには、`C` 接頭辞を付けない。クラスウィザードで作るクラスも同じ」と、`/new-solution` が作る MFC のひな形が、食い違っていた。
- **変更 (生成物のクラス名):** `new_solution.py` の SDI・MDI・ダイアログのメイン: `CSampleApp` → `SampleApp`、`CSampleDoc` → `SampleDoc`、`CSampleView` → `SampleView`、`CMainFrame` → `MainFrame`、`CChildFrame` → `ChildFrame`、`CSampleDlg` → `SampleDlg`。`add_layer.py` の MFC 標準 DLL の層: `C<層の名前>App` → `<層の名前>App`。**MFC の標準クラス (`CWinApp`・`CDocument`・`CView`・`CDialog` など) は、そのまま。ファイル名は、変えない。**
- **既存のソリューションは、変わらない** (すでに作ったものは、`C` 付きのまま。`mfc-check` などは、`C` の有無に依存しない)。
- **規約:** `cpp-common.md` に、「`/new-solution` のひな形も、この規約に合わせてある」の一文を足した (規約そのものは、変えない)。`mfc-cpp.md` と `UI-MODEL-GUIDE.md` の例の名前を直した。
- **テスト:** `tests/mfc_class_names_test.sh` (新規 14 件。SDI・MDI・ダイアログを生成し、自作クラスに `C` が残らないこと、マクロが新しい名前で書かれること、`mfc-check` が指摘を出さないこと)。`tests/mfc_cobject_rules_test.sh`・`tests/add_layer_test.sh` の期待を直した。先に Red (10 件) を確認してから実装した。
- **文書:** DESIGN 4.94、TEST-PLAN 2-61 (CP1〜CP5。すべて未)、README。
- **未確認 (実機):** 生成した MFC のソリューションが、実際にビルドでき、起動すること (TEST-PLAN 2-61)。**WSL には C++ のコンパイラがない。**
- **配布が要る:** `./install/install.sh` (Skill と規約。`--skills-only` と `--rules-only`)。ウォッチャーの入れ替えは要らない。

## [2.99.6] 2026-11-19 (`rules/git-wsl.md` の実機の確認 (GW1〜GW3) の結果を記録する。文書だけ)

- **TEST-PLAN 2-54:** GW1〜GW3 が、すべて合格 (`ClaudePlayground\MfcScope`。VS 2026 の「Git リポジトリの作成」で作ったリポジトリ)。GW1 = 規約が読み込まれ、設定を確認し、勝手に変更せず、ユーザーに確認を求めた。GW2 = コミットの前に確認し、変更したファイルを名前で指定してコミットした (新しいファイルは BOM 付き・CRLF)。GW3 = VS と WSL の往復で、履歴が互いに見え、`git status` は空、`index.lock` は残らず、VS で保存しても BOM と CRLF が保たれた。**規約の修正は、不要。**
- **気づき:** VS が作るリポジトリの `.git/config` には、`core.filemode false` が入る (`core.autocrlf` は未設定で、`.gitattributes` の `eol=crlf` が決める)。同じ Claude Code のセッションを使い続けると、リポジトリ作成前の観察を再利用して、`git init` を提案した (規約の問題ではなく、実行し直せば、直る)。
- **REMAINING-CHECKS・NEXT-STEPS・HANDOFF:** GW1〜GW3 を「未」から「確認済み」に直した。
- 契約の変更なし。配布は要らない。

## [2.99.5] 2026-11-19 (NEXT-STEPS・REMAINING-CHECKS を、現状に合わせる。文書だけ)

- **`docs/NEXT-STEPS.md`:** 冒頭を 2026-11-19 (v2.99.4) に直し、現状の引き継ぎ (`HANDOFF-2026-11-18.md`) を案内した。消えている `HANDOFF-2026-11-17.md` の参照を直した。**実機で未確認の小さなもの** (GW1〜GW3、`ExtLayerApi.h` の注意書き、ST5・UJ5・`--project` の大きいソリューションでの時間) を、「1」の先頭に足した。**判断待ち**に、混在のソリューションの正式な作成、`--project` の MSBuild の 1 回化、アプリのログのファイル規約を足した。**決定**を足した (`ScreenModel` のまま、規約の `paths` から Presenter を外した、`brainstormF` に観点を足さない、VO2 は確認しない)。完了したものに v2.97.0〜v2.99.3 を足した。
- **`docs/REMAINING-CHECKS.md`:** 確認済みの表に、2-46 (`SetText`)・2-55 (`CObject` 派生)・2-56 (`vs-debug`)・2-58 (`--project`)・2-59 (ui-host の日本語)・2-60 (`vs-debug` の取り込み) を足した。未了に、**GW1〜GW3 (`git-wsl.md` の実機の確認。未)**、`ExtLayerApi.h` の注意書き、ST5・UJ5 を足した。
- **`docs/TEST-PLAN.md`:** ST2〜ST4 の状況欄に残っていた「未」の表記を、消した (内容は、2026-11-10 に合格)。
- 契約の変更なし。配布は要らない。

## [2.99.4] 2026-11-19 (引き継ぎ文書 `docs/HANDOFF-2026-11-18.md` の更新。文書だけ)

- 経緯の表に、#229〜#233 (v2.98.14・v2.99.0〜v2.99.3) を足した。
- **新しい節:** 「VS のデバッグ出力とブレーク時の状態の取り込み (`vs-debug` の `--output` / `--inspect`)」。使い方、いつ読めるか、実機で分かったこと (`ToolWindows` が見えない、列挙で取る、GUID で探す、`STACK:` にファイルと行は付かない、`--debug` 直後の `unknown`)、うまくいかない COM の調べ方 (診断の PowerShell を、ユーザーが `powershell.exe` で実行する)。
- **決定済み (蒸し返さない) に追加:** 画面モデルの名前は `ScreenModel` のまま (`FormModel` への変更案を見送った理由と、費用)。VO2 (英語の VS) は確認しない。
- **約束事に追加:** `git pull` が通信の許可なしで失敗すると、ローカルの `main` が古いままになる (今回、起きた)。
- 契約の変更なし。配布は要らない。

## [2.99.3] 2026-11-19 (`vs-debug` の `--output` を、いつ読めるか、を記録する。Skill の文書だけ)

- **実機の確認 (TEST-PLAN 2-60 の VO12。`MfcScope`):** アプリが終了したあと (デザインモード) でも、`--output` で、前回のセッションのログと、終了コードの行 (`プログラム '[...] MfcScope.exe' はコード 0 (0x0) で終了しました。`) まで、読める。次のデバッグを始めると、ペインがクリアされるので、**始める前に読む**。
- **`vs-debug/SKILL.md` (「デバッグのログを見て」の手順):** `--output` は、走っている間も、止まっているときも、終了したあとも読めること、`--inspect` は、止まっているときだけであること、落ちたときは、終了したあとに `--output` で、最後のログと終了コードを解析できること、取り込みは、その時点の写しで、追いかけ読みはできないことを足した。手順の番号を直した。
- テスト: `tests/vs_once_test.sh` に 1 件 (SKILL に、いつ読めるかが書いてある)。
- コードの変更なし。**配布が要る:** `./install/install.sh --skills-only` (Skill 側だけ。ウォッチャーの入れ替えは要らない)。

## [2.99.2] 2026-11-19 (`vs-debug` の `--output` / `--inspect` の、実機の確認の結果の記録と、小さな直し 2 件。ホスト側の変更。`HOST_VERSION` 2.99.2)

- **実機の確認 (TEST-PLAN 2-60。`ClaudePlayground\PS5`・`MfcScope`、VS 2026):** VO1・VO3〜VO11 は合格 (VO2 は、日本語の VS だけで確認し、英語の VS は、確認しないことにした (ユーザーの判断))。`--output` (出力ペイン) と `--inspect` (例外・呼び出し履歴・ローカル変数) が、.NET (`Debug.WriteLine`) と C++ (`OutputDebugString`・`TRACE`) で、動くことを確かめた。
- **わかったこと:** 新しいデバッグの開始で、「デバッグ」ペインは、クリアされる (積み重ならない)。止まったあとに、その場で読めば、今回のセッションのログだけが取れる。`TRACE` は、ファイルと行つきで出る。ブレークポイントがなくても (走行中 (run) でも)、ログは読める。
- **直した 1 (`lib\vs-ide.ps1`):** 例外で止まった直後に、`debug` の `DEBUG_MODE:` が `unknown` と出た (そのあとの `status` では `break`)。ブレークポイントを待ったあと、モードが `unknown` の間は、最大 5 秒、待つようにした。
- **直した 2:** `EXCEPTION:` に、例外の型も出す (`EXCEPTION: System.InvalidOperationException {"VO-4 test"}`)。
- テスト: `tests/vs_once_test.sh` に 2 件。**配布が要る:** `./install/install.sh --host-only` (または全体)。ウォッチャーのフォルダを入れ替えて、再起動する。

## [2.99.1] 2026-11-19 (`--output` の不具合の修正。実機の確認 (TEST-PLAN 2-60) で見つかった。ホスト側の変更。`HOST_VERSION` 2.99.1)

- **不具合 1 (`--output`):** v2.99.0 の `--output` は、デバッグのログが、出力ウィンドウに出ているのに、常に `OUTPUT_UNAVAILABLE:` だった。**原因: `$dte.ToolWindows` (`DTE2` の項目) が、PowerShell から見えない** (型情報に出ず、IDispatch の名前引きでも `DISP_E_UNKNOWNNAME`)。診断 (読み取りだけの PowerShell を、実機で、4 回) で、`Windows.Item(出力ウィンドウの種別).Object` → `OutputWindowPanes` が、名前引き (`InvokeMember`) で届くこと、ペインは **列挙** で取り出すこと (`Item(<番号>)` をプロパティとして呼ぶと `DISP_E_MEMBERNOTFOUND`)、「デバッグ」ペインの GUID が `{FC076020-078A-11D1-A7DF-00A0C9110051}` で合っていること (日本語の VS。27354 文字、末尾 `VO-7 line 1199` が読めた) を確かめた。
- **修正 (`lib\vs-ide.ps1`):** C# の `VsNative.ReadOutputPane` を足し、`Windows.Item(種別).Object` → `OutputWindowPanes` を列挙して、GUID で選び、`TextDocument` を読む。`ToolWindows` は、使わない。ペインが見つからないときの `OUTPUT_UNAVAILABLE:` に、**見つかったペインの `名前=GUID` の一覧**を付けた (GUID が違っても、実機の値で直せる)。
- **不具合 2 (`--debug` との併用):** `--debug --inspect --output` を 1 回で指定すると、`debug` の直後に、モードが `unknown` になり、続く `inspect` が `found 0` で失敗した (別々に実行すれば、正常)。**修正:** `debug` が、モードが `design` または `unknown` の間、待つ (そのあと、ブレークポイントに着くのを待つ)。`reload` / `clear` / `break` / `debug` / `inspect` / `output` は、VS が 0 件のとき、2 秒おきに 3 回まで、照会し直す。
- **わかったこと (直していない):** ブレーク時の `STACK:` に、ファイルと行は付かない (`StackFrame` の `FileName` は `DTE2` 側)。`STOPPED:` に最上位の場所が出る。`EXCEPTION:` は、まだ実機で未確認。
- **実機の確認 (2026-11-19、`ClaudePlayground\PS5`):** VO3 (ペインなし)・VO5 (走行中の `INSPECT_SKIP`)・VO6 (VS が閉じていると `FAILED`) は合格。VO4 は一部合格 (`STOPPED:`・`STACK:`・`LOCALS:`)。VO1・VO10 は、この修正の再確認待ち。
- テスト: `tests/vs_once_test.sh` に 4 件 (列挙と GUID、一覧つきの診断、`unknown` の待ち、照会の再試行)。**PowerShell は WSL で実行できないので、実機で確かめる。**
- **配布が要る:** `./install/install.sh --host-only` (または全体)。**ウォッチャーのフォルダを入れ替えて、再起動する。**

## [2.99.0] 2026-11-19 (`vs-debug` に、VS のデバッグ出力と、ブレーク時の状態の取り込み `--output` / `--inspect` を足す。ホスト側と Skill の変更。`HOST_VERSION` 2.99.0)

- **ユーザーの要望:** VS でデバッグ実行しているときのデバッグのログを、Claude に取り込んで解析させたい。**案 A + C を採用** (DESIGN 4.93。案 B (アプリがログのファイルに書く) は、使い勝手を見てから。案 D (DebugView 型) は、VS のデバッガーが受け取るので、採らない)。ログの出し方は、`Debug.WriteLine` / `Trace` と `OutputDebugString` / `TRACE`。
- **ホスト側 (`lib\vs-ide.ps1`、`watch_and_build.ps1`):** `trigger_vs.flag` に、操作 `inspect` (EXCEPTION: / STACK: 最大 10 / LOCALS: 最大 30) と `output <行数>` (出力ウィンドウの「デバッグ」ペインの最後の行。GUID で探す。全文は `vs_debug_output.txt`) を足した。読み取りだけ (ペインを消さない)。ペインがなければ `OUTPUT_UNAVAILABLE:`、ブレークでなければ `INSPECT_SKIP:`。VS を起動しない。
- **Skill 側 (`vs_once.sh`):** `--inspect` と `--output [行数]` (既定 200、1〜500)。単独で指定したときは、`--status` と同じに、VS を起動せず、前面にも出さない。`--debug` と併用すると、止まる (または走る) のを待ったあとに、取り込む。標準出力には、取り込みの最後の 60 行だけを出す。
- **文書:** `vs-debug/SKILL.md` (使い方と、「デバッグのログを見て」の手順、`Console.WriteLine` は取れないこと、ログの個人情報の注意)、`host-tools/README.md`、README の 2-8、USAGE、DESIGN 4.93、TEST-PLAN 2-60 (VO1〜VO11。すべて未)。生成する `.gitignore` に `vs_debug_output.txt` を足した。
- **テスト:** `tests/vs_once_test.sh` に 21 件 (引数の検査、フラグの内容と順序、取り込みの表示、ホスト側の静的な検査、文書)。**PowerShell は、WSL で実行できないので、DTE の動作は、実機で確かめる (TEST-PLAN 2-60)。**
- **配布が要る:** `./install/install.sh` (全体。ホスト側と Skill)。**ウォッチャーのフォルダを入れ替えて、再起動する。**

## [2.98.14] 2026-11-19 (規約の `paths` から、Presenter を外す。規約・Skill の変更)

- **ユーザーの決定 (2026-11-19):** 画面モデルが中心になったので、規約の読み込み条件から、Presenter を外す。Presenter は、画面モデルのあとの、小さな補助の層 (任意) で、前面に出さない。
- **`rules/winforms-csharp.md`:** `paths` を `**/*.Designer.cs` と `**/Forms/**/*.cs` だけにした (`Presenters/`・`*Presenter*.cs`・`I*View.cs` を外した)。本文の読み込み条件の説明も直した。
- **`rules/winforms-view-model.md`:** `paths` を `**/ScreenModels/**/*.cs` と `**/*ScreenModel*.cs` だけにした (同上)。
- **影響:** Presenter のファイルを編集するときは、`csharp-common.md` だけが、自動で読み込まれる。WinForms の型を使う Presenter を書くときは、`winforms-csharp.md` と `winforms-view-model.md` を、自分で読む (規約の本文に明記した)。画面モデルと Form の読み込みは、変わらない。
- **文書とスクリプト:** README の「3-1」、`new-solution/SKILL.md` と、生成する `CLAUDE.md` (`new_solution.py`)、`csharp-test-first/SKILL.md` の、読み込み条件の説明を合わせた。
- テスト: `tests/rules_split_test.sh` の 2 件を、新しい `paths` に合わせた (Presenter が `paths` に入っていないことを検査する。古い `paths` で失敗することを確認)。
- **配布が要る:** `./install/install.sh` (規約と Skill の両方。`--rules-only` と `--skills-only`)。ウォッチャーの入れ替えは要らない。

## [2.98.13] 2026-11-19 (引き継ぎ文書 `docs/HANDOFF-2026-11-18.md` の更新。文書だけ)

- 経緯の表に、#226・#227 (v2.98.11・v2.98.12) を足した。vcpkg の baseline の案内は、費用対効果を調べて、案 B (`fix-policy.md` に 2 行) にとどめた、と記録した。
- **決定の記録:** `claude-spec-workflow` の `brainstormF` に、入力の検査・失敗の観点は、足さない (ユーザーの決定、2026-11-19)。「判断待ち」から外し、「決定済み (蒸し返さない)」に移した。
- 判断待ちに、規約の `paths` から Presenter を外すか、を足した。
- 契約の変更なし。配布は要らない。

## [2.98.12] 2026-11-19 (ビルドで vcpkg の baseline のエラーを見たときの案内を、`fix-policy.md` に足す。Skill 側の変更)

- **背景:** GoogleTest (vcpkg) の準備 (`builtin-baseline` の固定) は、作成の Skill (`new-solution`・`new-solutions`・`add-project`・`cpp-test-first`) の手順に、すでにある。Skill を通さずに、スクリプトを直接実行したときなど、準備をせずにビルドすると、`requires a manifest with a specified baseline` で止まる。`build-test-loop` と `auto-build` には、このときの案内がなかった (実機の混在の確認 (2026-11-18) で迷った)。
- **対応 (`build-test-loop/references/fix-policy.md`):** 「ビルドエラー」の「直さずに、停止して報告する」の vcpkg の項に、このエラーの扱いを足した。ソースも `vcpkg.json` も、手で直さず (baseline はハッシュで、推測で書けない)、`package_once.sh "$SLN_DIR" --timeout 1800 "vcpkg baseline" "vcpkg install"` を実行する。
- **費用に見合う範囲にとどめた:** 発生は、Skill を通さない使い方に、ほぼ限られる (実機の確認の少なくとも 7 件は、Skill 経由で問題なし)。結果の要約への `HINT:` (`summarize_build_log.py` の 2 コピー)、ウォッチャーでの `ENV_ERROR` 化 (ホスト側の変更) は、費用に見合わないので、しなかった。`SKILL.md` は、触っていない (サイズの余裕が小さい)。
- テスト: `tests/fix_policy_test.sh` に 1 件。
- **配布が要る:** `./install/install.sh --skills-only` (Skill 側だけ。ウォッチャーの入れ替えは要らない)。

## [2.98.11] 2026-11-19 (引き継ぎ文書 `docs/HANDOFF-2026-11-18.md` の更新。文書だけ)

- 経緯の表に、#220〜#225 (v2.98.5〜v2.98.10) を足した (README と USAGE の更新を含む)。閉じた PR (#158・#164・#179) の記録を足した。
- 作業の約束事に、文書の書き方 (Presenter を前面に出さない。規約の読み込み条件は、実際の `paths` に合わせる) を足した。
- 残りと推奨を、現状に直した (実機で確認していない変更は、ない)。
- 契約の変更なし。配布は要らない。

## [2.98.10] 2026-11-18 (docs/USAGE.md (利用ガイド) を、現状の仕様に合わせる。文書だけ)

- **判断フロー (Q1・Q2):** C++ の GoogleTest (vcpkg) の準備 (baseline の固定) の注記、`/add-project` の対象 (プラットフォーム・共通の MSBuild 設定)、画像 (スケッチ・画面の写真) から画面を作る流れ、**1 つの層だけ回す `--project`**、旧 Presenter 構成の移行の案内を足した。ウォッチャーの版の要件 (`--project` は 2.98.0 以降、`vs-debug` は 2.90.0 以降) を足した。
- **困ったとき:** `--project` の古いウォッチャーの `NOTE`、`ENV_ERROR` (ない名前・テストのない層)、`MSB4126` (Platform の食い違いと、`.slnx` の `x64` の不足)、vcpkg の baseline のエラー、`MSBUILD_COMMON_DIR` が未設定のエラーを足した。
- **Visual Studio の操作 (`vs-debug`) の節 (新設):** ブレークポイントだけでは実行しない、デバッグ中は編集しない、未保存の編集があるファイルは編集しない、VS が 2 つのとき。
- 契約の変更なし。配布は要らない。

## [2.98.9] 2026-11-18 (README.md を、現状の仕様に合わせる。文書だけ)

- **`--project`:** 2-6 に、使い方・テストの名前の推測・動き・`scope=` と古いウォッチャーの `NOTE`・効果 (小さいソリューションでは速さは変わらない) を足した。スクリプトの書式に `[--project <名前>]` を足した。
- **Visual Studio との統合:** 2-8 に書き直した (VS の MSBuild でのビルド、`vs-debug` の詳細、`msbuild-common` による同じ設定、Git を VS と WSL の両方で扱う決まり)。節の番号を直した (パッケージの追加は 2-9)。
- **画面モデル:** WPF・WinForms・MFC の構成と、`UI-MODEL-GUIDE.md`・`MIGRATION-SCREEN-MODEL.md` への案内を足した。
- **ソリューションの作成と追加:** `--common` / `--common-dir` / `--check-git` / `--add-gitattributes` / `--layer-kind mfc-lib`、`/add-project common`、vcpkg の baseline の手順、C++ の層を足したときの `.slnx` の `x64` を足した。古い「Win32 は未対応」の記述を直した。
- **数字と一覧:** Skill 14 個、規約 7 つ (`git-wsl.md` を足した)、`lib\` 9 ファイル。静的検査の項目、テストの一覧、文書の一覧 (`UI-MODEL-GUIDE`・`MIGRATION-SCREEN-MODEL`・`HANDOFF`)、対応範囲を直した。
- 契約の変更なし。配布は要らない。

## [2.98.8] 2026-11-18 (`/add-project ui-host` の日本語の `.rc` (v2.97.0) の、実機の結果を記録する。文書だけ)

- **TEST-PLAN 2-59 (新設) UJ1〜UJ4:** 合格。`ClaudePlayground\MfcScope` に `ui-host` を足し、全体のビルドとテストが `PASSED` (10 件、`.rc` の警告 0 件)、`UiLayerHost.UITests` が `PASSED` (5 件)、スクリーンショットで、「あいさつ」「名前(&N):」「クリア(&C)」「キャンセル」が、文字化けなく表示された。UJ5 (Visual Studio のリソース ビュー) は、任意で未実施。
- これで、確認していない変更は、なくなった。
- NEXT-STEPS、HANDOFF に反映した。
- 契約の変更なし。配布は要らない。

## [2.98.7] 2026-11-18 (`--project` の、MFC のソリューションでの実機の結果を記録する。文書だけ)

- **TEST-PLAN 2-58 PS1・PS2:** MFC (SDI) のソリューション (`ClaudePlayground\MfcScope`) でも合格。全体 `PASSED` (2 件)、`--project LogicLayer` で `LogicLayerTest` の 1 件だけ実行、`x64\Debug` に DLL とテスト exe が一緒、メインだけ `--project MfcScope` で `SUCCESS`。
- これで、`--project` の実機の確認は、すべて終わった。未確認は、大きいソリューションでの時間だけ。
- DESIGN 4.92、`project-scope.md`、NEXT-STEPS、HANDOFF に反映した。
- 契約の変更なし。配布は要らない。

## [2.98.6] 2026-11-18 (`--project` の UI テスト (PS6) の実機の結果を記録する。文書だけ)

- **TEST-PLAN 2-58 PS6:** 合格。`ClaudePlayground\PS5` に `/add-project ui-tests:PS5` で `PS5.UITests` を足し、`uitest_once.sh --project PS5` が `PASSED` (5 件、`scope=project=PS5`、`NOTE` なし)。
- これで、実機の確認は、MFC のソリューションを除いて、すべて終わった (PS1〜PS9。PS10 は省略、PS11 は差なし)。
- DESIGN 4.92、`project-scope.md`、NEXT-STEPS、HANDOFF に反映した。
- 契約の変更なし。配布は要らない。

## [2.98.5] 2026-11-18 (引き継ぎ文書 `docs/HANDOFF-2026-11-18.md` の更新。文書だけ)

- `--project` (v2.98.0〜v2.98.4) の経緯 (マージした PR #213〜#219、要点、実機の結果、混在の作り方、vcpkg の baseline、改善の余地) を足した。
- 作業の約束事に、Windows 側の確認用フォルダでの進め方 (そのフォルダで Claude Code を起動し、依頼文を渡す。fork に任せない) を足した。
- 残り (PS6 の UI テスト、MFC での確認) と、運用 (ローカルのブランチは `main` だけ) を、現状に直した。
- 契約の変更なし。配布は要らない。

## [2.98.4] 2026-11-18 (`--project` の実機の確認の結果を、記録する。文書だけ)

- **TEST-PLAN 2-58:** PS1〜PS5・PS7〜PS9 は合格 (`ClaudePlayground\PS5`: WPF + `LogicLayer` + C++ の `NativeLayer`)。PS10 は省略、PS11 は差なし、PS6 は未。
- **見つかった不具合 3 件は、すでに修正済み:** 2.98.1 (単独の .NET の `Platform`)、2.98.2 (`.slnx` の `x64`)、2.98.3 (ない名前の `scope=`)。
- **速さ (PS11):** `NativeLayer` だけ 約 25 秒、全体 約 24 秒。小さいソリューションでは、短くならない。
- DESIGN 4.92、`project-scope.md`、NEXT-STEPS に、結果を反映した。
- 契約の変更なし。配布は要らない (文書だけ)。

## [2.98.3] 2026-11-18 (`--project` の修正: ない名前のとき、結果に `scope=solution` と記録され、誤って「古いウォッチャー」の `NOTE` が出る。ホスト側の変更。`HOST_VERSION` 2.98.3)

- **実機の確認 (TEST-PLAN 2-58 PS7) で見つかった不具合:** `--project NoSuch` は、環境エラー (`ENV_ERROR`、プロジェクトの名前の一覧つき) で、正しく止まった。しかし、`run_id.txt` の `scope=` が、スコープのエラーのとき `solution` になり、`harness_note.sh` が「ウォッチャーは、プロジェクト単位で処理していない (古いウォッチャー)」という `NOTE` を、誤って出した (`watcher=2.98.1` なのに)。
- **修正 (`lib/common.ps1`):** スコープがエラーでも、指定した名前を `scope=project=<名前>` と記録する。
- **TEST-PLAN の期待を直した:** ない名前の結果は、`BUILD_FAILED` ではなく、環境エラー (`ENV_ERROR`、終了コード 4)。ソースの問題ではないので、止まって報告する、という扱いに合う。
- **配布が要る:** ホスト側 (`lib\common.ps1`)。ウォッチャーのフォルダを入れ替える。

## [2.98.2] 2026-11-18 (混在のソリューション: .NET だけの `.slnx` に C++ の層を足すと、`.slnx` に `x64` がなく、全体のビルドが `MSB4126` になる問題の修正。Skill 側の変更)

- **実機の確認 (TEST-PLAN 2-58 PS3) で見つかった不具合:** WPF のソリューションに、`add_layer.py` で C++ の DLL を足し、全体をビルドすると `MSB4126` (`Debug|x64` が無効) で止まった。.NET だけの `.slnx` は構成を書かず、`add_layer.py` の `edit_slnx` は、プロジェクトを足すだけだった。`--project` は `.slnx` を通さないので、影響されなかった。
- **修正 (`cpp-test-first/scripts/add_layer.py`):** `ensure_slnx_platforms` を足した。`.slnx` に C++ のプラットフォーム (`x64` / `x86`) の宣言がなければ、`<Configurations>` (`Debug` / `Release` と `Platform`) を足す。すでにあれば、何もしない。.NET のプロジェクトへの構成の対応は、足さない (`Any CPU` のまま。2.98.1 の出力先 `bin\Debug` を保つ)。
- **診断 (`add-project/scripts/solution_state.py`):** `.slnx` に C++ のプラットフォームの宣言がないとき、`MISMATCH` で知らせる (これまで `PLATFORMS: x64` だけを出し、`.vcxproj` の側だけを見て、見逃していた)。`auto-build/SKILL.md` の `MSB4126` の項に、この原因を足した。
- テスト: `tests/add_layer_test.sh` (構成なし / x64 なし / すでにあり の 3 形)、`tests/add_project_skill_test.sh` (WPF + C++ の混在を作り、`.slnx` に `x64` が入る / 消すと `MISMATCH`)。
- 契約の変更なし。**配布が要る:** `./install/install.sh` (Skill 側だけ。ウォッチャーの入れ替えは要らない)。

## [2.98.1] 2026-11-18 (`--project` の修正: 混在のソリューションで、.NET のプロジェクトを単独で渡すと、出力先がずれる。ホスト側の変更。`HOST_VERSION` 2.98.1)

- **実機の確認 (TEST-PLAN 2-58 PS5) で見つかった不具合:** 混在のソリューションでは、ウォッチャーの Platform が `x64` になる。単独の .NET プロジェクトに `Platform=x64` を渡すと、出力が `bin\x64\Debug` になり、`dotnet test --no-build` (`bin\Debug` を見る) が DLL を見つけられず、`LogicLayer.Tests.dll が見つかりませんでした` で失敗した。ソリューションのビルドでは、.NET のプロジェクトは `AnyCPU` (`bin\Debug`) に出る。
- **修正 (`build-windows.cmd`):** 単独の .NET プロジェクト (`.csproj` / `.vbproj` / `.fsproj`) には、`<Platforms>` を宣言していなければ、Platform を常に `AnyCPU` と渡す。
- **配布が要る:** ホスト側 (`build-windows.cmd`)。ウォッチャーのフォルダを入れ替える。

## [2.98.0] 2026-11-18 (プロジェクト単位のビルド・テスト `--project <名前>`。ホスト側の変更。配布が要る)

- **ユーザーの要望:** ビルド・テストが、ソリューション単位で行われる。**プロジェクトと、その `<名前>Test` だけで、ビルド・テスト・ループを回したい** (DESIGN 4.92)。
- **使い方:** `build_once.sh` / `build_test_once.sh` / `uitest_once.sh` に **`--project <名前>`**。フラグの中身に `project=<名前>` が書かれ、ウォッチャーが、その 1 回だけ、`<名前>` と、そのテストのプロジェクト (C++: `<名前>Test`、.NET: `<名前>.Tests`、UI テスト: `<名前>.UITests`) だけを、ビルド・実行する。付けなければ、これまでどおり、全体。**ウォッチャーの再起動は、要らない (ただし、新しい版 (2.98.0) に、入れ替える)。**
- **ホスト側 (`HOST_VERSION` 2.98.0。配布が要る):** `lib\build.ps1` に `Get-FlagProjectName` / `Resolve-ProjectScope` / `Invoke-ScopedBuild`。`<名前>`、続けて、テストのプロジェクトを、1 つずつ MSBuild に渡す。**環境変数 `SolutionDir` を、ソリューションのフォルダにして渡す** (単独のプロジェクトでも、C++ の出力先が、全体のときと同じ)。テストは、そのテストのプロジェクトだけを実行 (`lib\tests.ps1` の `Find-TestExes` が、絞る)。`build-windows.cmd` は、単独の .NET のプロジェクトに、Platform を `AnyCPU` と渡す。`run_id.txt` に `scope=project=<名前>` / `scope=solution`。`watch_and_build.ps1` の、ヘッダーとバナーに説明。
- **古いウォッチャーの防止:** 古いウォッチャーは、`project=` を読まず、全体を処理する。`harness_note.sh` が、`--project` を指定したのに `scope=` が違うとき、`NOTE: --project ... を指定したが、ウォッチャーは、プロジェクト単位で処理していない` を出す。`RESULT_INFO` に `scope=` が出る。
- **文書:** `build-test-loop/references/project-scope.md` (新規。使い方、名前の規則、仕組み、未確認)。`auto-build`・`build-test-loop` の `SKILL.md` に 1 段落、`references/ui-tests.md` に節。
- **範囲外:** 名前の規則の設定による変更 (拡張・命名規約の変更が要るときに、直す)、複数の `project=`、依存の下流のビルド。
- テスト: **`tests/project_scope_test.sh` (新規。40 件)**。疑似ウォッチャーで、Skill 側 (フラグの `project=`、引数の検査、古いウォッチャーの NOTE) を、WSL だけで確かめた。ホスト側は、PowerShell が WSL にないので、ソースを、静的に確かめた。`harness_note` の既存のテスト (フィールドの並び) は、変えていない。**実機の確認は、未 (TEST-PLAN 2-58 の PS1〜PS11)。**
- **配布が要る:** `./install/install.sh` (全体。Skill とホスト側)。ホスト側は、ウォッチャーのフォルダに、`host-tools\` の、全ファイル (`lib\` と `build-windows.cmd` を含む) を、入れ替える。

## [2.97.7] 2026-11-18 (テストの修正: SKILL.md のサイズ上限が、効いていなかった。テストと文書だけ)

- **不具合:** `tests/ui_test_first_skill_test.sh` の「SKILL.md split (v2.74.0)」の検査が、`[ サイズ -le 24000 ] && for ...; done; grep ... && echo 1 || echo 0` と書かれ、`done` のあとの `;` のせいで、**サイズの比較は for の部分にしか効かず、あとの grep は、サイズに関係なく走っていた**。上限 (24000 バイト) は、検査されていなかった (実際は 24014 バイトで、超えていた)。
- **修正:** サイズの比較のあとを `{ ...; }` で囲み、サイズ超過なら、必ず失敗する形にした。24001 バイトに水増しして落ちること、戻して通ることを確かめた。同じ形 (`&& for ...; done; grep`) は、ほかのテストにはない。
- **SKILL.md を縮めた (24014 → 23841 バイト):** `ui-test-first/SKILL.md` の `--separate` / `--visible` の段落のうち、WPF の既定とメニューのポップアップの詳細を、`references/preview.md` の新しい節「`--separate` と `--visible` の使い分け (WPF のメニュー)」へ移した。SKILL.md には、要点 (メニューを開くテストは `<画面>MenuUiTests` に分け、`--visible`) と、参照を残した。ほかの手がかりの行は、変えていない。
- 契約の変更なし。

## [2.97.6] 2026-11-18 (引き継ぎ文書 `docs/HANDOFF-2026-11-18.md` を足す。文書だけ)

- 画面モデルの作業と、その残りの整理が完了した時点の引き継ぎ (作業の約束事、設計の要約、今回マージした PR の一覧、残り、推奨)。古い `HANDOFF-2026-11-17.md` (手元の未追跡) に代わる、現在の正。
- 契約の変更なし。

## [2.97.5] 2026-11-18 (古い引き継ぎ文書の削除。文書だけ)

- `docs/HANDOFF-2026-10-28.md` と `docs/HANDOFF-DIGEST-2026-10-31.md` を削除した。10 月下旬 (v2.24〜v2.25) の引き継ぎで、内容は `docs/DESIGN.md`・`CHANGELOG.md`・`docs/NEXT-STEPS.md`・`docs/TEST-PLAN.md` に引き継がれている。git の履歴で読める。`docs/DESIGN.md` の 1 か所の引用は、履歴の案内に直した。
- 引き継ぎ文書は、セッションをまたぐための一時的なメモで、設計の正本ではない。最新の 1 つだけを、手元 (未追跡) に置く運用にする。
- 契約の変更なし。

## [2.97.4] 2026-11-18 (NSP001 / DEC001 の実機の確認 (2026-11-11) を、記録する。規約に、確認した事実を足す)

- **PR #179 (`nsp-realmachine`、v2.89.1) の内容を、現在の `main` に、入れ直した** (`main` が先に進み、`CHANGELOG.md`・`VERSION`・`docs/TEST-PLAN.md` が競合したため)。実機の確認の日付は、2026-11-11 のまま。

- **実機の確認 (TEST-PLAN 2-55、`nsMfc`):** 名前空間つきの `IMPLEMENT_DYNAMIC(app::CSampleDlg, CDialog)` は、**`C3083 'classapp'` でビルドできない** (ヘッダーの定義から予想したとおり)。マクロだけを名前空間の中に移しても、`.cpp` の残りの定義が名前空間の外のままだと、通らない (私の実験の指示が、不十分で、「通る」と予想して、外れた)。NSP001 は、(2)(3) の両方で出て、DEC001 は、`DECLARE_DYNAMIC` を消すと出た。生成直後の `nsMfc` は、ビルド `SUCCESS`、`mfc-check` 0 件。
- `rules/mfc-cpp.md` に、「実機で確認」の 1 文を足した (名前空間の中にマクロを書く方法は、`.cpp` の全定義を、同じ名前空間に入れないと、通らない。実用的でない)。
- テスト: 変更なし (文書のみ)。
- `docs/NEXT-STEPS.md` の、PR #179 の判断待ちの項目を「済み」にした。

## [2.97.3] 2026-11-17 (NEXT-STEPS の更新。文書だけ)

- `docs/NEXT-STEPS.md` を、現状 (v2.97.2) に合わせた。確認用フォルダの後片付けと、マージ済みのローカルブランチの削除を「済み」にした。`HANDOFF-2026-11-17.md` の残作業 A は、すべて済み、と案内を直した。
- 判断待ちとして、**PR #179 (`nsp-realmachine`)** を記録した (`main` が進んでいて、そのままマージできない)。
- 契約の変更なし。

## [2.97.2] 2026-11-17 (UI ガイドラインの残り。D)

- **UIG-CTL024 (warning。UI-CTL-024: パスワードなどの機密値は、画面上で伏せ字にする):** 名前 (`password` / `passwd` / `pwd` / `passcode` / `パスワード` / `暗証`) で、機密値の入力欄と推測し、伏せ字になっていないものを指摘する。WPF: `TextBox` (→ `PasswordBox`)。WinForms: `TextBox` / `MaskedTextBox` に `UseSystemPasswordChar = true` か `PasswordChar` がない。MFC: `EDITTEXT` に `ES_PASSWORD` がない。**名前だけで推測するので、名前が違う機密値は検出できない** (`SKILL.md` に明記)。
- **`/new-solution` が作る `CLAUDE.md` に、`/ui-design-review` の案内を 1 行足した** (MFC・WPF・WinForms)。
- **足さなかったもの:** UI-KEY-003 (タブ停止) の検出 (誤検出が増えやすい)、「既知の指摘」の質問を指摘ごとにする (運用で不都合が出てから)、ガイドラインの新版への置き換え (新版がない)。
- テスト: `ui_guideline_check_test.sh` に 8 件 (WPF 2、WinForms 3、MFC 2、SKILL.md)、`new_solution*_test.sh` に各 1 件。
- 契約の変更なし (新しい検査 ID の追加と、`CLAUDE.md` の案内の追記)。

## [2.97.1] 2026-11-17 (mfc-check に MDI001 を足す。D の残り)

- **MDI001 (warning):** `CMDIFrameWnd` 派生のフレームが、`OnCreateClient` を上書きしておらず、`.rc` の `IDR_MAINFRAME` のメニューが 2 項目未満のとき。MFC の既定の `OnCreateClient` は、メニューバーの右から 2 番目を Window メニューと推測して、項目が 2 つ未満だと、起動時に `ASSERT` (`winmdi.cpp`) で止まる。**v2.60.1 の不具合 (ビルドと `mfc-check` が通るのに、起動しない) を、起動せずに見つける。** プロジェクトの中の基底クラスの上書きもたどる。SDI (`CFrameWnd` 派生) は対象外。メニューをコードで差し替えているときは誤検出になりうるので、warning。
- `parse_rc` が、メニューごとに、メニューバーの項目の種類 (`menus`) を持つようになった。
- テスト: `tests/mfc_check_test.sh` に 8 件 (検出、クラス名と項目数、上書きあり、メニュー 4 項目、基底の上書き、SDI、終了コード 0、生成した `--type mfc-mdi` は指摘なし)。
- 契約の変更なし (新しい検査 ID の追加。既存の出力は変えない)。

## [2.97.0] 2026-11-17 (D の小さな改善 3 件)

- **`ExtLayerApi.h` (MFC 拡張 DLL の公開ヘッダーのひな形) の注意書き:** 「公開ヘッダー (`CObject`・`CString` などを使うもの) は、自分で `<afxwin.h>` を include する」を足した (プリコンパイル済みヘッダーのないテスト exe で `BUILD_FAILED` になるのを防ぐ。TEST-PLAN 2-25 の MX の確認で発見)。`add_layer.py` と `add_layer_test.sh`。
- **`/add-project ui-host` の `.rc` を日本語にした:** ダイアログの見出し「あいさつ」、「名前(&N):」「クリア(&C)」「キャンセル」。メインの `.rc` と同じく、UTF-8 (BOM 付き)・`#pragma code_page(65001)`・`LANGUAGE LANG_JAPANESE`。UI テストは、コントロールの ID で探すので、影響しない。`add_ui_host.py` と `add_ui_host_test.sh`。**実機 (ビルドと表示) は未確認。**
- **`auto-build` / `build-test-loop` の SKILL:** `MSB4126` (無効な構成) は、ウォッチャーの Platform 引数と、ソリューションの Platform の食い違いを疑う、の注記を足した (TEST-PLAN 2-38 の W7 の診断を、明記)。
- 契約の変更なし (ひな形の文言と注意書き、SKILL の文章)。

## [2.96.9] 2026-11-17 (未確認の挙動の整理。残作業 A8。文書だけ)

- **SM11 を ✔ にした:** SM10 (v2.96.0 の生成物) の `framework.h` に `#ifdef UNICODE` がなく、ビルドが `SUCCESS` だった (TEST-PLAN 2-57)。
- **MFC の言語切り替え (`SetThreadUILanguage`)** は、国際化の一部で、実装がないので、確認する対象がない。**ダイアログでの `ON_UPDATE_COMMAND_UI`** は、設計が使わない経路 (`EnableWindow`) で、ダイアログのひな形にメニューがない。どちらも、**条件つき** (国際化を実装するとき / メニューを持つダイアログを作るとき) に整理した (`docs/NEXT-STEPS.md`、`docs/DESIGN.md`)。
- 契約の変更なし。

## [2.96.8] 2026-11-17 (規約・Skill のサイズの余裕を広げる。残作業 A10)

- **規約の付録 (規則とツールの対応表) を、検査の Skill の `references/rule-map.md` に移した:** `winforms-csharp.md` → `skills/winforms-check/references/rule-map.md`、`wpf-csharp.md` → `skills/wpf-check/references/rule-map.md`。規約には、案内 1 文と「編集したら、`*-check` を実行する」の行だけを残した。`csharp-common.md` の案内、2 つの検査 Skill の `SKILL.md` に、移動先の案内を足した。
- **`csharp-test-first/SKILL.md`:** 「テストできない構造」(View に書かれている / ViewModel 層がない / ViewModel が WPF の型を使う) の 3 つの箇条書きを、1 つにまとめ、詳細を `references/setup.md` の同名の節へ移した (止まって案を示す、という要点は、`SKILL.md` に残した)。
- **サイズ:** `csharp-test-first/SKILL.md` 31963 → 31298 (上限 32000)、WinForms の規約 + 共通 39903 → 38230 (40000)、WPF の規約 + 共通 43843 → 42250 (44000)。
- 契約の変更なし。規約の内容は、変えていない (場所を移しただけ)。全テスト合格。

## [2.96.7] 2026-11-17 (MFC の SDI・MDI の扱いを、画面モデルの規約に明記する。文書だけ)

- 残作業 A7 の結果。「画面モデルは、すべての画面で必須 (例外なし)」と、「Document/View は対象外」が、食い違っていた。**唯一の例外を、SDI・MDI のメインのビュー (`CView`) と明記した** (`docs/UI-MODEL-GUIDE.md`、`rules/mfc-cpp.md`)。SDI・MDI のアプリでも、ダイアログ・`CFormView`・画面 DLL は、画面モデルで作る。ひな形 (空の `CSampleDoc` / `CSampleView`) は、変えない。Document/View への適用は、実アプリで必要になったときに設計する。
- 契約の変更なし (規約の文章の追加。検査は変えていない)。

## [2.96.6] 2026-11-17 (claude-spec-workflow の追随の記録。文書だけ)

- 残作業 A11 の結果を記録した。`claude-spec-workflow` は、画面モデルの採用に追随していなかった (`add-feature` が Presenter + `IView` の Fake、`update-from-ideas` が「WinForms (MVP)」のまま) ので、v1.8.0 (macsignee/claude-spec-workflow#13) で直した。`docs/NEXT-STEPS.md` を更新した。
- 残り: `brainstormF` (仕様の段階で、入力の検査・失敗の観点を聞く) は、足していない。
- 契約の変更なし。

## [2.96.5] 2026-11-17 (UI-CTL-100 と MBCS の整合の記録。文書だけ)

- 確認 (残作業 A9): `UI-Design-Guidelines.md` の UI-CTL-100 (Unicode でビルドする。コード例は `#ifdef UNICODE` で囲む) と、v2.95.0 の変更 (`framework.h` の `#ifdef UNICODE` を外した) は、矛盾しない。Unicode (既定) の生成物は、どちらでもガイドラインを満たす。差は、MBCS のときだけ (実機で、指令を外すとビジュアルスタイルが効く)。
- `skills/ui-design-review/SKILL.md` の「既知の制限」に、その差を記録した。参照文書 (`UI-Design-Guidelines.md`) と、検査 (UIG-CTL100U) は、変えない。
- 契約の変更なし。

## [2.96.4] 2026-11-17 (旧 Presenter 構成の移行手順。文書だけ)

- `docs/MIGRATION-SCREEN-MODEL.md` を新設: WinForms の旧 Presenter 構成 (`IMainView` + `MainPresenter`) から画面モデルへ移す手順 (対応表、テスト先行の 9 手順、Presenter に残すもの、検査)。WPF・MFC は、生成物の差分から書いた短い節 (旧構成の実際のソリューションでは未確認)。自動の移行は、ない。
- `docs/UI-MODEL-GUIDE.md` から案内し、`docs/NEXT-STEPS.md` の未整備の一覧から外した。
- 契約の変更なし。

## [2.96.3] 2026-11-17 (契約テストの生成は、ひな形に入れない。文書だけ)

- **決定:** 画面モデルの契約テストとリポジトリの契約テストは、生成しない。ひな形の画面モデルの実装は 1 つだけで、リポジトリもないため。書き方は、`csharp-test-first` / `cpp-test-first` の `CONTRACT-TESTS.md`。`docs/DESIGN.md` に記録し、`docs/NEXT-STEPS.md` の未実装の一覧から外した。
- 契約の変更なし。

## [2.96.2] 2026-11-17 (Fake リポジトリの失敗の再現の書き方。文書だけ)

- **決定:** `FailNext` / `FailWhen` と `APP_MODEL=fake:<シナリオ>` は、ひな形に入れない (サンプルにリポジトリがなく、インターフェースはアプリごとに違うため)。
- `skills/csharp-test-first/CONTRACT-TESTS.md` に「Fake リポジトリの失敗の再現」を足した (Fake の実装例、単体テストと UI テストでの使い方)。`cpp-test-first` の同名の文書から、そこへ案内した。`docs/DESIGN.md` と `docs/NEXT-STEPS.md` を、決定に合わせた。
- 契約の変更なし。

## [2.96.1] 2026-11-17 (画面モデルの仕上げ。文書だけ)

- `docs/TEST-PLAN.md` に 2-57 (画面モデルの実機確認 SM1〜SM10。SM11 は未) を、`docs/REMAINING-CHECKS.md` の確認済みの表に 1 行を足した。`docs/NEXT-STEPS.md` を、2026-11-17 の現状に直し、「0. 画面モデルの仕上げ」を足した。
- `rules/winforms-csharp.md` の旧名 (`ViewModels/`、`<画面名>ViewModel`) を、`ScreenModels/`、`<画面名>ScreenModel` にそろえた。
- `docs/UI-MODEL-GUIDE.md` の「Fake のクラス自体は、バイナリに残りうる」を、PR C の決定 (Fake のクラスは、ひな形に置かない) に合わせて訂正した。
- 契約の変更なし。

## [2.96.0] 2026-11-17 (画面のシナリオの切り替え。実装の PR C)

- **方針:** Fake の画面モデルのクラスは、ひな形に置かない。**状態の再現は、本物の画面モデルに、シナリオの初期状態を当てる** (Debug のときだけ。`IMainViewModel` などのインターフェースの導入は、不要)。本物がまだない画面のつなぎだけ、別に Fake を書いて、同じ仕組みで選ぶ。
- **`UiTestBase`:** `FakeScreens` (環境変数 `UITEST_FAKE_SCREENS` > `uitest.settings` の `fake_screens=` > 空) を、起動の前に `APP_FAKE_SCREENS` としてアプリへ渡す。テストメソッドの属性 **`[FakeScreen("画面名", "シナリオ名")]`** が、その画面だけを上書きする (仕様の案の `UseFakeScreen(...)` から変更。アプリは `[TestInitialize]` で起動するため)。`ui-trace.txt` の開始の行に `fake_screens: ...` を出す。
- **WinForms・WPF のひな形:** `ScreenModelSelector.cs` (`APP_FAKE_SCREENS` を Debug のときだけ読む。`ApplyMain` がシナリオ `NameEntered` / `InvalidName` を当てる。知らない画面・シナリオは例外で止める)。`Program.cs` / `App.xaml.cs` が呼ぶ。UI テストを足した (WinForms は `NameEntered`、WPF は `InvalidName` で `NameErrorText`)。
- **MFC のメインのひな形 (`mfc-dialog`):** `ScreenModelSelector.h` (Debug のときだけ読む)。`InitInstance` が、シナリオを本物の画面モデルに当てる (知らない画面・シナリオは、メッセージボックスで止める)。UI テスト `FakeScreen_InvalidName_ShowsTheErrorText` (IDC_ERROR_TEXT) を足した。
- **この版では、まだ:** Fake リポジトリの `FailNext` / `FailWhen` と `APP_MODEL=fake:<シナリオ>` (サンプルにリポジトリがない)。
- テスト: `ui_tests_gen_test.sh` に 4 件、`new_solution_test.sh` に 3 件、`new_solution_winforms_test.sh` に 3 件、`new_solution_wpf_test.sh` に 1 件。**生成物のビルドとシナリオの UI テストの実行は、実機で未確認。**

## [2.95.0] 2026-11-17 (MFC のダイアログ ベースのメインを画面モデルにする。実装の PR B-4b)

- **`new_solution.py --type mfc-dialog`:** サンプル `CSampleDlg` を画面モデル中心に変えた。`SampleScreenModel` / `SampleScreenModelInterface.h` / `SampleMessages.h` (ヘッダーだけ) と、共通部品 `Observable.h` / `ScreenModelSupport.h`、メインの `ScreenModelUi.h` (`ToCString` / `ToWString`) を生成する。ロジック層があればそこに置き、`--tests gtest` なら、ロジック層のテストに `TestSampleScreenModel.cpp` (8 件) を足す。ロジック層がなければ、メインに置く。
- **ダイアログ:** `CSampleDlg(SampleScreenModelInterface&)` (引数が増えた)。`AddHandler` / `RemoveHandler`。誤りの表示用に `IDC_ERROR_TEXT` (1004) を足し、赤字にする (`OnCtlColor`。UI DLL の `GreetingDialog` も同じ)。既存のコントロール ID (1001〜1003) と UI テストの内容は、変えていない。`Refresh()` は、なくなった。
- `framework.h` の Common Controls 6.0 の指令から `#ifdef UNICODE` を外した (MBCS でも、ビジュアルスタイルが効く。実機で確認)。
- 生成する `CLAUDE.md` に、画面モデルの節を足した。SDI・MDI (Document/View) は、対象外で、変更なし。
- テスト: `tests/new_solution_test.sh` に 6 件 (配置・登録・include のパス・ダイアログ・層なしの配置・MFC の型の不使用)。**WSL には C++ のコンパイラがなく、まだコンパイルしていない。実機の確認は、これから。**
- **この版では、まだ:** `APP_FAKE_SCREENS` ほか (PR C)。

## [2.94.0] 2026-11-17 (MFC の UI DLL のサンプルを画面モデルにする。実装の PR B-4)

- **`add_ui_host.py`:** サンプル `GreetingDialog` を、**画面モデル中心**に変えた。`Greeting.h` / `Greeting.cpp` (`MakeGreeting`) と `TestGreeting.cpp` をやめ、**ヘッダーだけの画面モデル** (`GreetingScreenModelInterface.h`・`GreetingScreenModel.h`・`GreetingMessages.h`) と、`TestGreetingScreenModel.cpp` (8 件) を生成する。ロジック層があればそこに、なければ UI DLL に置く。
- **共通部品:** `Observable.h` と `ScreenModelSupport.h` (`ValidationError`・`ValidationResult`・`RepositoryException`。文章は `GetText()`) を、Skill の `assets/` の**実物のコピー**として生成する (すでにあれば、足さない)。UI DLL に `ScreenModelUi.h` (`ToCString` / `ToWString`) を足す。
- **ダイアログ:** `GreetingScreenModelInterface&` を受け取る (`explicit` でないコンストラクター。`ShowGreetingDialog` と拡張 DLL のホストが、画面モデルを作って渡す)。`OnInitDialog` で `AddHandler`、`OnDestroy` で `RemoveHandler`。誤りの表示用に `IDC_GREETING_ERROR_TEXT` (3005) を足した。**既存のコントロール ID (3001〜3004) と、UI テストの内容は、変えていない。**
- **契約を変えた点:** (1) ロジック層に `Greeting.h` / `Greeting.cpp` を足さなくなった (ヘッダー 5 つに変わった)。(2) `GreetingDialog` のコンストラクターに、画面モデルの引数が増えた。(3) 拡張 DLL のホストの include に、ロジック層のフォルダが入る。(4) `CLAUDE.md` の「画面を持つ DLL」の節を、画面モデルの説明に変えた。
- 規約 (`mfc-cpp.md`)・`DLL-LAYOUT.md`・手引き・`DESIGN.md` (4.89) の記述を、実装に合わせた。
- テスト: `tests/add_ui_host_test.sh` を新構成に更新 (+4 件。共通ヘッダーが Skill の実物と同じ内容であることを含む)。`mfc-check` は、生成物に指摘を出さない。**WSL には、C++ のコンパイラがなく、生成した C++ を、まだ一度もコンパイルしていない。実機の確認は、これから** (MSVC でのビルド、GoogleTest、UI テスト、MBCS)。
- **この版では、まだ:** MFC のメイン (`mfc-dialog` の `CSampleDlg`・SDI・MDI。B-4b)、`APP_FAKE_SCREENS` ほか (PR C)。

## [2.93.0] 2026-11-17 (WPF の ViewModel の基底 `ViewModelBase`。実装の PR B-3)

- **`add_project.py` (WPF):** `ViewModels` に、**`ViewModelBase`** (`Validate()` の結果 = .NET 標準の `ValidationResult` を、`ErrorTexts[欄名]` と `ScreenErrorTexts` にする)、**`ErrorTextMap`** (`Item[]` の変更を通知するインデクサー)、**`MainMessages`** (文章を 1 か所) を生成する。`MainViewModel` は `ViewModelBase` を継承し、`Validate()` / `IsValid` を持つ (名前は 20 文字以内)。
- **XAML:** メイン画面に、`NameErrorText` (`{Binding ErrorTexts[Name], Mode=OneWay}`。普通のバインディングだけ) を足した。`Styles.xaml` に `ErrorTextStyle` を足した。既存のコントロールと `AutomationId` は、変えていない。
- **契約を変えた点:** `viewmodel` の層に、ファイルが 3 つ増える (`ViewModelBase.cs`・`ErrorTextMap.cs`・`MainMessages.cs`)。`MainViewModelTests` が 5 件から 10 件になる。`MainViewModel` の `PropertyChanged` は、`Name` / `Greeting` に加えて、`IsValid` / `ScreenErrorTexts` も通知する。
- 規約・手引き・`SKILL.md`・`DESIGN.md` (4.88) の記述を、実装に合わせた。
- テスト: `tests/new_solution_wpf_test.sh` に +3 件 (`wpf-check` が、`ErrorTexts[Name]` を、指摘なしで通すことを含む)、`tests/add_project_test.sh` を更新。**実機の確認 (2026-11-17。SM4): 済み。** ビルド成功 (警告 0)、単体テスト 15 件、UI テスト 4 件が合格。目視で、誤りの文章が出る・消える・クリアで戻る、を確認した。
- **この版では、まだ:** MFC (B-4)、`APP_FAKE_SCREENS` ほか (PR C)。

## [2.92.0] 2026-11-17 (WinForms のひな形を画面モデルにする。C# の共通部品 `RepositoryException`。実装の PR B-1・B-2)

- **`new_solution.py` / `add_project.py` (WinForms):** 生成するサンプルを、**画面モデル中心**に変えた。`IMainView` / `MainPresenter` / `MainPresenterTests` をやめ、**`IMainScreenModel` / `MainScreenModel` / `MainMessages` / `MainScreenModelTests` (7 件)** を生成する (ロジック層の `ScreenModels/`、なければアプリの `ScreenModels/`。後者の名前空間は `<ルート>.ScreenModels`)。`MainForm` は、`Bind(IMainScreenModel)` で画面モデルを結び、状態の表示と操作の呼び出しだけをする (コンストラクターは引数なし)。`Program.cs` が、画面モデルと Form を組み立てる。画面の文言と、コントロールの `Name` は、変えていない (既存の UI テストは、そのまま)。
- **契約を変えた点:** (1) 生成物のファイル名・フォルダ: `Presenters/` → `ScreenModels/`、`MainPresenter.cs` / `IMainView.cs` → `ScreenModels/MainScreenModel.cs` ほか。(2) `CLAUDE.md` の `- メイン:` の表記: `WinForms (MVP)` → **`WinForms (ScreenModel)`** (古いソリューションは、そのまま通用する)。(3) `add_project.py --kind` に `screenmodel` を追加 (`presenter` は、別名として、残す)。
- **B-1: `RepositoryException`:** データ層に、ユーザー向けの文章を持つ例外 `RepositoryException` と、`RepositoryExceptionTests` (2 件) を生成する (**WPF のソリューションの、データ層にも付く**)。画面モデルは、この例外だけを `Failure` にする (規約 `winforms-view-model.md`)。
- **`winforms-check`:** WFL005 の対象から、画面モデルを外した (画面モデルは、リポジトリを呼んでよい)。
- 規約・`SKILL.md`・README・手引き・`DESIGN.md` (4.87) の、生成物の記述を、実装に合わせた。
- テスト: `tests/new_solution_winforms_test.sh` を新しい構成に更新 (+3 件)、`tests/winforms_check_test.sh` の壊した複製を、画面モデルに合わせた (+1 件)。**実機の確認は、これから** (生成した WinForms ソリューションのビルド・単体テスト・UI テスト)。
- **この版では、まだ:** WPF の `ViewModel` の基底 (B-3)、MFC (B-4)、`APP_FAKE_SCREENS` ほか (PR C)。

## [2.91.0] 2026-11-16 (`*-check`: 画面モデル (ScreenModel / ViewModel) の検査を足す。実装の PR A)

- 仕様 (PR #190。`docs/UI-MODEL-GUIDE.md`、`docs/DESIGN.md` 4.84) の「検査 (`*-check`)」の実装。**すべて warning で、終了コードの意味は変えない** (error の新設なし)。
- **`winforms-check`:** **WFL002 を拡張** (Presenter に加えて、画面モデル (`Presenters/`・`ScreenModels/` フォルダ、または名前が `Presenter` / `ScreenModel` で終わる型) が、WinForms の型を使っている)。**WFL005 を新設** (Form / Presenter が、リポジトリ (型名が `Repository` で終わる) を直接参照している。`new` は WFL004。`Program.cs` は対象外)。
- **`wpf-check`:** **LAY004 を新設** (View の code-behind (`*.xaml.cs`。`App.xaml.cs` は対象外) が、リポジトリを直接参照している)。
- **`mfc-check`:** **SCM001 を新設** (画面モデル (ファイル名・クラス名に `ScreenModel` を含む) が、ウィンドウのラッパー・`HWND`・Document/View・`AfxMessageBox` を使っている。`CString`・コレクション・データやモデルの CObject 派生は、許す)、**SCM002** (画面モデルが、リソース ID を使っている)、**LAY004** (ダイアログ・FormView が、リポジトリを直接参照している。`InitInstance` は対象外)。
- **検出は、名前による推定** (`Repository` で終わる型名、`ScreenModel` を含む名前)。データ層の型を、名前によらず参照する検査は、していない。
- 規約 (`winforms-csharp.md`・`winforms-view-model.md`・`wpf-csharp.md`・`mfc-cpp.md`) の、検査の記述を、実装に合わせた。
- テスト: `tests/winforms_check_test.sh` に 6 件 (m19〜m23)、`tests/wpf_check_test.sh` に 2 件、`tests/mfc_screen_model_test.sh` を新設 (9 件。WSL だけで動く)。**実機の確認は、不要** (静的検査)。
- **この版では、まだ:** ひな形・生成スクリプト・共通部品・`APP_FAKE_SCREENS` の実装 (実装の PR B・C)。現状のひな形は、旧構成 (Presenter 中心)。

## [2.90.3] 2026-11-15 (`.gitignore` の雛形に、VS の操作の結果ファイルを足す)

- 実機 (nsMfc) で、`git add -A` に、`vs_output.txt` / `vs_result.txt` が入った (`.gitignore` に、なかった)。**`new_solution.py` (C++) と `add_project.py` (.NET) の `.gitignore` の雛形に、`vs_result.txt` / `vs_error.log` / `vs_output.txt` を足した。** C++ の雛形に、なかった `package_result.txt` / `package_error.log` / `package_output.txt` も、あわせて足した (.NET の雛形には、あった)。
- **既存のソリューションの `.gitignore` は、変えない** (新規作成のときだけ作る)。すでにあるものには、手で足す: `vs_result.txt` / `vs_error.log` / `vs_output.txt`。
- テスト: `tests/new_solution_test.sh` に 1 件、`tests/new_solution_wpf_test.sh` の既存の 1 件に条件を足した。

## [2.90.2] 2026-11-15 (vs-debug: モードの番号の取り違えを直す。v2.90.1 の原因の説明も訂正)

- **v2.90.1 の「原因」は、誤りだった。** 実機 (nsMfc、VS 2026) で、v2.90.1 でも `DEBUG_MODE: run` + 「20 秒、着かなかった」と出た。VS は、20 行目で止まっていた。**本当の原因は、`Debugger.CurrentMode` の値の取り違え:** `EnvDTE.dbgDebugMode` は、`dbgDesignMode = 1` / **`dbgBreakMode = 2`** / **`dbgRunMode = 3`** だが、`lib/vs-ide.ps1` は、2 を `run`、3 を `break` と読んでいた (`HOST_VERSION` 2.90.2)。止まっているのに `run` と報告し、`STOPPED:` も出なかった。静的テストは、この取り違えを、見つけられなかった (番号の対応を、確かめるテストがなかった)。**今回、対応を確かめる静的テストを足した。**
- v2.90.1 の「`break` まで最大 20 秒待つ」は、そのまま残す (正しい番号で働くので、実際に着くまでの時間の差を、吸収する)。

## [2.90.1] 2026-11-15 (vs-debug: `debug` が、ブレークポイントに着くのを待つ)

- **実機 (nsMfc、VS 2026) で、VS1・VS2・VS5・VS6 は ✔。VS8 で、不具合が出た:** 「デバッグを実行して」で、VS は 20 行目で止まったのに、結果は `DEBUG_MODE: run` で、`STOPPED:` がなかった。原因は、`Debugger.Go` のあと、モードが `design` から変わるのを待ち、さらに 1.5 秒だけ待って、モードを読んでいたこと。`run` は、アプリの起動を始めた時点で成り、`OnInitDialog` のブレークポイントに着く前だった。
- **直した (`lib/vs-ide.ps1`、`HOST_VERSION` 2.90.1):** `debug` は、起動後、`break` になる (または、アプリが終わって `design` に戻る) まで、最大 20 秒待つ。20 秒でも `run` なら、`NOTE:` で、「ブレークポイントに着いていない。`status` で、もう一度確かめる」と返す。**`status` は、`break` のとき、`STOPPED:` の場所も返す** (あとから止まった場合に、場所を知れる)。
- 契約の変更: `status` の出力に、`STOPPED:` の行が足された (break のときだけ)。既存の行は、変わらない。

## [2.90.0] 2026-11-11 (Visual Studio の操作 `vs-debug`: 開く・前面・ブレークポイント・デバッグ実行)

- **ユーザーの依頼:** WSL の Claude Code から、操作しているソリューションを、Windows の Visual Studio で操作したい。(1) 開いていなければ、引数に渡して起動 (2) 開いていれば、前面に (3) 追記・変更した部分に、ブレークポイント (4) 「デバッグを実行して」と言われたら、デバッグ実行。**あわせて、「編集の競合は、どう調停するか」** → 提案した調停の規則を、ユーザーが、すべて了承した。
- **契約 (新規): `trigger_vs.flag` → `vs_output.txt` / `vs_error.log` / `vs_result.txt` (`OK` / `FAILED`。最後に書く)。** 各行が 1 つの操作: `open` / `status` / `reload <パス>` / `clear` / `break <パス>:<行>` / `debug`。ホスト側は `host-tools/lib/vs-ide.ps1` (新規)、ウォッチャーが、フラグを検知。**`HOST_VERSION` 2.52.0 → 2.90.0** (ホスト側が変わった。`install.sh` で、配り直して、ウォッチャーを再起動する)。
- **VS の見つけ方:** 実行中のプロセスの表 (ROT) の `!VisualStudio.DTE.<版>:<pid>` を、すべて調べ、**`Solution.FullName` が、対象のソリューションのもの**を選ぶ (「最初の VS」でも、`17.0` の固定でもない。VS 2026 でも動く)。同じソリューションを開いた VS が 2 つ以上なら、`MULTIPLE_INSTANCES` で止まる。開いていなければ、`vswhere.exe` の `productPath` (`devenv.exe`) に、ソリューションを引数にして起動し、読み込みを待つ。前面化は、`DTE.MainWindow.Activate()` と Win32 の `SetForegroundWindow` (最小化は戻す。前面のロックは、Alt キーの押下で回避)。COM の拒否 (VS が忙しい) は、再試行する。
- **ブレークポイント:** `DTE.Debugger.Breakpoints.Add` で置き、**`Tag` = `claude-vs-debug` を付ける**。`clear` は、Tag つきだけを消す (ユーザーが手で置いたものは、残る)。同じ場所には、重ねて置かない。最大 20 件。パスは、ソリューションのフォルダの下の相対パスだけ (`..`・絶対パスは、断る)。
- **置く場所 (`changed_lines.py` 新規):** `git diff -U0 --relative HEAD` の、追記・変更した**コードの行**。変更のかたまり (hunk) ごとに 1 つ、最大 10。空行・コメント・波かっこだけ・`using` / `namespace` / 宣言だけの行は、飛ばす。削除だけの hunk と、ソース以外のファイルも、飛ばす。**追跡されていない新規ファイルは、行を選ばず、`NEW_FILE:` で知らせ、Claude が `--break` で指定する。** 10 件を超えると、`TRUNCATED:`。
- **デバッグ実行:** `debug` は、ユーザーが求めたときだけ (Skill の規則。ブレークポイントを置くだけでは、実行しない)。デザインモードのときだけ `DTE.Debugger.Go` で始め、モード (`design` / `run` / `break`) と、break で止まったときの場所 (`STOPPED:`) を返す。すでに実行中なら、断る。
- **編集の競合の調停 (Skill `vs-debug` の規則):** VS が、そのソリューションを開いているときは、**編集の前に、`vs_once.sh --status`**。`DIRTY:` (未保存) に、これから編集するファイルがあれば、**編集せず、聞く** (VS の編集を、上書きしない。ユーザーの了承なしに、VS を保存しない)。`DEBUG_MODE` が `run` / `break` なら、編集もビルドもしない。`INSTANCES` が 2 以上なら、止まって聞く。編集のあとは、VS の自動の再読み込み (設定は、推奨だけ。勝手に変えない) か、`--reload` (未保存のないドキュメントだけ)。ブレークポイントは、編集の最後に置く。
- **Skill `vs-debug` (新規):** 依頼文から起動する (「Visual Studio で開いて」「ブレークポイントを置いて」「デバッグを実行して」)。スクリプト `vs_once.sh <solution_dir> [--status] [--changes] [--break パス:行] [--clear] [--reload] [--debug]`。終了コードは、`package_once.sh` と同じ形 (`OK` 0 / `FAILED` 1 / `BAD_ARGS` 2 / `WATCHER_NOT_RUNNING` 3 / `ENV_ERROR` 4 / `TIMEOUT` 5)。`host-tools/README.md` と `README.md` に、契約を足した。
- **実機の確認は、まだ** (TEST-PLAN 2-56 VS1〜VS16)。**Windows の VS の動き (ROT・Activate・Breakpoints・Debugger.Go) は、静的には確かめられていない。** 実機で、COM の呼び出しの癖 (VS 2026 の DTE の版、前面化の成否、ダイアログで止まったときの挙動) が、出る可能性がある。
- テスト: `tests/vs_once_test.sh` (新規、52 件。差分からの行の選び方、フラグの中身、結果の分岐、引数の検査、ホスト側と文書の整合)。

## [2.89.0] 2026-11-11 (MFC: CObject 派生のクラスは、名前空間に入れない。`DECLARE_...` を書く)

- **ユーザーの質問:** 「CObject 派生クラスは、名前空間に入れない」というルールは、あるか。→ なかった。ユーザーの指示: **CObject 派生のすべてに適用する。`DECLARE_...` が、ないのは、正しい宣言ではない。検査は warning。**
- **根拠 (インストール済みの MFC のヘッダー、VS 2022 / MSVC 14.44 で確認):** `_RUNTIME_CLASS` は `class_name::class##class_name`、`IMPLEMENT_RUNTIMECLASS` は `class##class_name` と `#class_name`、`IMPLEMENT_SERIAL` は `_init_##class_name`。**名前空間つきの名前 (`ns::Foo`) を渡すと、`classns::Foo` になり、コンパイルできない。** 共有 MFC (`_AFXDLL`) の `RUNTIME_CLASS` は `class_name::GetThisClass()` なので通るが、静的 MFC では通らない。実行時のクラス名には、名前空間が入らず、別の名前空間の、同名のクラスと、衝突する。
- **`rules/mfc-cpp.md` に、節「名前空間と、CObject 派生のクラス」を足した:** (1) CObject 派生は、名前空間に入れない (CObject 派生でないクラス・関数は、入れてよい)。(2) CObject 派生には、`DECLARE_DYNAMIC` / `DECLARE_DYNCREATE` / `DECLARE_SERIAL` を書く (例外: `CWinApp` / `CWinThread` 派生。ウィザードも、書かない)。`cpp-test-first/DLL-LAYOUT.md` にも、1 行。
- **`mfc-check` に、NSP001 (warning: CObject 派生のクラスが、名前空間の中にある) と、DEC001 (warning: CObject 派生のクラスに、`DECLARE_...` がない) を足した。** プロジェクト内の基底クラスを、たどる (`CDerivedView : CBaseView : CView`)。MFC のクラスの一覧は、主なもの (一部)。CObject 派生のクラスがあれば、リソース・メッセージマップがなくても、検査する。
- **生成されるコードを、ウィザードに合わせた:** `CSampleDlg` (`new_solution.py` のダイアログのメイン) と、`GreetingDialog` (`add_ui_host.py` の画面ホスト) に、`DECLARE_DYNAMIC` / `IMPLEMENT_DYNAMIC` を足した (これまでは、なかった)。SDI・MDI の `CMainFrame` / `CSampleDoc` / `CSampleView` / `CChildFrame` は、すでにあった。生成した 3 種類のメイン + 画面ホストで、NSP001 / DEC001 は、0 件。
- **既存のテストの見本を、正しい宣言に直した:** `tests/mfc_check_test.sh` の「正常なプロジェクト」の、CObject 派生のクラス (`AboutDlg` `MainView` `BaseView` `DerivedView` `InnerEdit`) に、`DECLARE_DYNAMIC` / `DECLARE_DYNCREATE` を足した (新しい規則では、なければ、正しくない宣言)。
- **v2.88.0 の見落としを直した:** `rules/git-wsl.md` に、`~/.claude/skills/new-solution/...` の固定のパスが、あった (`tests/skill_paths_test.sh` が、規約に固定のパスを書かないことを、検査していて、v2.88.0 の時点で失敗していた。実行を、忘れていた)。「`/new-solution` Skill の `scripts/new_solution.py`」に直した。
- **実機の確認は、まだ** (TEST-PLAN 2-55: 名前空間つきのクラスが、実際に、エラーになるか)。
- テスト: `tests/mfc_cobject_rules_test.sh` (新規、13 件)。

## [2.88.0] 2026-11-11 (Visual Studio と WSL の、両方で、Git を操作するときの規約 `rules/git-wsl.md`)

- **ユーザーの質問:** 作業用の Claude (WSL) で、Visual Studio (Windows の Git) で操作しているリポジトリを、Git で操作したい。文字コードと改行が、Ubuntu と違うが、どう操作するか。
- **`rules/git-wsl.md` を足した** (`paths`: `.gitattributes` / `.sln` / `.slnx`。`install.sh` が `~/.claude/rules/` に配る): (1) **改行・文字コードは、`.gitattributes` が決める** (`* text=auto eol=crlf`。リポジトリの中は LF、作業フォルダは CRLF。どちらの Git でも、同じ結果。`.gitattributes` がなければ、`new_solution.py --add-gitattributes` で足す)。既存のファイルの、BOM と改行は、変えない。(2) **WSL の `git` の設定:** `core.autocrlf false`・`core.fileMode false`・`user.name` / `user.email`・`safe.directory`。(3) **コミットの前の確認:** `git status --short`・`git diff --stat`、全ファイルが変更に見えるときは、`git ls-files --eol`・`git diff --ignore-cr-at-eol --stat` で確かめ、まとめて直さない (`--renormalize` も)。新しく作ったファイルは、規約 (UTF-8 BOM 付き・CRLF) に合わせる。(4) **同時に、触らない:** VS が Git を操作している間は、WSL の `git` を動かさない (`index.lock`)。WSL でブランチを切り替えたら、VS で再読み込み。コミットは、ユーザーが頼んだときだけ。プッシュ・取得・PR・マージは、ユーザー (VS)。
- **`new_solution.py` が作る `CLAUDE.md` (4 種類) に、案内を 1 行足した** (「Git を、VS と WSL の両方で操作するときは、`.claude/rules/git-wsl.md` を読む」)。既存のプロジェクトの `CLAUDE.md` は、変えていない (規約は、`.sln` などを読むときに、自動で読み込まれる)。
- **`docs/USAGE.md` の「3. 困ったとき」に、節「Visual Studio と WSL の、両方で、Git を操作するとき」を足した。**
- **実機の確認は、まだ** (TEST-PLAN 2-54 GW1〜GW3)。
- テスト: `tests/git_wsl_rule_test.sh` (新規、9 件)。`rules_split_test`・`usage_guide_test`・`new_solution_test`・`new_solution_wpf_test`・`new_solution_winforms_test`・`new_solution_csharp_dll_test`・`new_solutions_test`・`new_solution_common_test`・`win32_platform_test` は、変更なしで通る。

## [2.87.0] 2026-11-11 (MFC の静的ライブラリ `mfc-lib`。MFC の exe と MFC 標準 DLL から、リンクできる)

- **ユーザーの依頼:** (1) MFC の静的ライブラリを、作れるようにする。(2) MFC の exe (SDI・MDI・ダイアログ) だけでなく、MFC 標準 DLL からも、その静的ライブラリを、リンクできるようにする。(最初は、「exe を静的リンクにする (`UseOfMfc=Static`)」と、取り違えた。実際の依頼は、「MFC を使う静的ライブラリ (.lib) を作り、使う側からリンクする」。)
- **層の種類 `mfc-lib` を足した** (`add_layer.py --kind mfc-lib` / `new_solution.py --layer-kind mfc-lib` / `/add-project`): `ConfigurationType=StaticLibrary`、**`UseOfMfc=Dynamic`** (共有 MFC。MSBuild が `_AFXDLL` を定義)、`_LIB`、`pch.h` (Use) / `pch.cpp` (Create)、`framework.h`、`targetver.h`。公開マクロ・`dllmain.cpp`・`_AFXEXT`・`_USRDLL` は、ない。**テスト exe も `UseOfMfc=Dynamic`** (`--tests-only` で後から足すときも、既存のライブラリから読む)。`new_solution.py` では、**メインが MFC のときだけ**指定できる。
- **リンク:** `add_reference.py --from <MFC の exe か MFC 標準 DLL> --to <静的ライブラリ>` (プロジェクト参照 + インクルード)。**MFC なしの exe からは、断る** (終了コード 2、LIB001 の理由つき)。`solution_state.py` は、`StaticLibrary` + `UseOfMfc` を、`mfc-lib` と判定する。
- **`mfc-check` に LIB001 (error) を足した:** MFC の静的ライブラリを参照する exe / DLL / 静的ライブラリの `UseOfMfc` が、ライブラリと違う (MFC なしの exe も)。MFC のランタイムが 2 つになる、または `LNK2005` / `LNK2038`。名前が `Test` / `Tests` で終わるプロジェクトは、検査しない。`LAY002` (GUI のヘッダーの include) は、MFC の静的ライブラリでは、info にとどめる (`pch.h` / `framework.h` と同じ)。
- **書いた場所:** `cpp-test-first/DLL-LAYOUT.md` (「MFC の静的ライブラリを作るとき」)、`new-solution/SKILL.md`、`add-project/SKILL.md`、`mfc-check/SKILL.md`、生成される `CLAUDE.md`。
- **実機の確認は、まだ** (TEST-PLAN 2-53 ML-1〜ML-5)。
- テスト: `tests/mfc_lib_test.sh` (新規、13 件)。`add_layer_test`・`add_project_skill_test`・`add_project_test`・`add_reference_test`・`mfc_check_test`・`new_solution_test`・`new_solutions_test`・`new_solution_common_test`・`win32_platform_test`・`skill_paths_test` は、変更なしで通る。

## [2.86.1] 2026-11-11 (`host-tools/README.md` の整理)

- **文書だけの変更** (ホスト側の動作は、変えていない。`HOST_VERSION` は、上げない)。
- **見つけた問題を直した:** (1) 見出しがなく、`run_watchers.cmd` の節の末尾に続いていた「ファイルの形式」の段落と文字コードの表を、「1. 構成」の中の、「ファイルの形式」に戻した (`lib\*.ps1` の BOM 付き UTF-8 と、4 つの `.cmd` を、表に入れた)。(2) 古い記述: 「.NET (WPF + MSTest)・混在は、Windows 側で、まだ確認していません」を、実機の結果に合わせた。「3 ファイル」を、実際の構成 (`run_watcher_visible.cmd`・`run_watchers.cmd` を含む) に合わせた。(3) UI テストの節の、1 つの箇条書きに詰め込まれていた説明 (デスクトップの選び方、フラグの書き方、優先順、ソフトウェアレンダリング、可視のウォッチャー、制限時間) を、項目に分けた。壊れた書式 (`****`) も、直した。(4) 書かれていなかった、`trigger_uitest.flag` の中身 (`desktop=` / `slowmo=` / `timeout=` / `filter=` / `hold=` / `present=1`) と、Skill 側の入口 (`uitest_once.sh` のオプション) を、表にした。(5) 「ファイルの取り決め」の表に、`trigger_uitest.flag`・`trigger_gtest.flag`・`gtest_result.txt`・`ui-timing.txt`・`ui-screenshots\`・`run_id.txt`・`watcher_busy.txt` を、足した。(6) ps1 の引数の表に、`-UiTestTimeoutSec`・`-UiTestDesktop`・`-UiTestSlowMoMs` を、足した。(7) `.gitignore` の例を、新しいフラグと結果のファイルに合わせた。(8) 更新手順を、「3 ファイル」から、「一式 (`lib\` を含む)」に直した。
- **章立て:** 「3. 使い方」を、3.1 起動 / 3.2 候補をまとめて起動 / 3.3 フラグごとの使い方 (ビルド・テスト、UI テスト、GoogleTest の取得、パッケージ、実行 ID) / 3.4 ps1 の詳細オプション / 3.5 ビルドだけの実行、に分けた。冒頭に、目次を足した。**番号は、1〜8 のまま、「7. トラブルシューティング」の番号も、変えていない** (`docs/USAGE.md` の参照のため)。トラブルシューティングに、UI テストが途中で止まるとき、を足した。
- **`HOST_VERSION` の規則に、1 行足した:** `*.cmd` / `*.ps1` / `lib\` を変えたら上げる。この `README.md` のような、説明だけの変更では、上げない。
- テスト: `tests/usage_guide_test.sh`・`host_tools_static_test.sh`・`harness_note_test.sh` は、変更なしで通る。

## [2.86.0] 2026-11-11 (スケッチからの計画: スケッチと違う点を、明記する)

- **実機の確認 (SG1〜SG3、`sgWpf`) で分かったこと:** 読み取りの表は、「入力欄は、ラベルの下」と正しかったが、**計画の文字の図は、「名前: [____]」(ラベルが左) で、スケッチと違い、実装も、図のとおり**だった。ユーザーは、承認のときに、気づかなかった。横並びにした理由 (メイン画面の「名前:」欄と、配置をそろえる。UI-LAY-002) は、計画では、言っていなかった。さらに、見比べを頼まれていない、プレビューの報告で、「スケッチ・設計のとおりで、問題は見当たりません」と、確かめずに書いた (誤り)。「スケッチと見比べて」と頼むと、ずれの一覧が出て、違いを検出した。
- **`ui-test-first/references/sketch.md` の手順 4:** 計画の文字の図は、**スケッチの配置を、そのまま写す** (標準的な配置に、勝手に直して描かない)。標準の部品・ガイドライン・既存の画面との統一に合わせて変える点は、**「スケッチと違う点」の表 (点 / スケッチ / 計画 / 理由)** に書く (なければ「なし」)。ユーザーが、承認のときに、確かめられる。
- **見比べ:** **頼まれていない報告 (プレビューの実行結果など) では、「スケッチのとおり」「スケッチに沿っている」と、書かない** (見比べていないため。画面の事実だけを書く)。
- **実機の確認は、まだ** (TEST-PLAN SG4)。
- テスト: `tests/ui_test_first_skill_test.sh` (41 件)。

## [2.85.0] 2026-11-11 (`ui-test-first`: 手書きのスケッチ・画像から、計画に流す)

- **ユーザーの依頼:** 手書きのスケッチや、ドローツールで描いたダイアログ・フォームの画像から、`ui-test-first` に流し、UI の構築へ進める手順が、ほしい。それまでの `ui-test-first` は、文章の依頼だけを入力にしていた (画像は、結果の確認に使うだけ)。
- **`ui-test-first/references/sketch.md` を足した:** (1) 画像を `Read` で読む。(2) **読み取りの結果を、表にして見せる** (部品 / 種類 (推定) / 画像上の文言 / 位置 / 確信)。読み取れない箇所は、確信を「低」にして、推測で埋めない。(3) **画像から決まらないこと** (識別の名前、動作、画面の種類・フレームワーク、データ、曖昧な箇所) **を、一覧にして、確認する**。(4) 確認した内容を、手順 1 の書式の計画にして、承認を得る (並びは、「選んだ案」に、文字の図で書く)。(5) **画像を `docs/design/images/<画面>-sketch.<拡張子>` に、コピーして保存**し、設計の記録に、1 行書く (元のファイルは、動かさない。上書きしない)。(6) 実装は、既存の流れ (UI テストは、構造と動作。見た目は、対象外)。
- **見比べは、ユーザーが頼んだときだけ** (ユーザーの指定): プレビューの PNG と、スケッチを、`Read` で並べて、ずれ (並び・グループ・文言・欠けた部品・余分な部品) を一覧にして、報告する。直すかどうかは、ユーザーが決める。
- **限界を、先に伝える:** ピクセルの一致は、目的でない (標準の部品、ガイドラインに沿う配置)。手書きの文字は、誤読がある。画像に個人情報や社外秘が写っていないかを、保存の前に確かめる。
- `SKILL.md` の手順 1 に、1 項目 (「画像が渡されたら、`references/sketch.md` を先に読む」)、`design-record.md` に、スケッチの 1 行を足した。
- **実機の確認は、まだ** (TEST-PLAN 2-52 SG1〜SG3)。
- テスト: `tests/ui_test_first_skill_test.sh` (40 件)。

## [2.84.0] 2026-11-11 (MFC のモードレスの落とし穴を、規定に書く)

- **実機の確認 (ML3 `mlMfc`) で分かったこと:** 計画の段階では、MFC のモードレス (`CDialog::Create`) の落とし穴 (`OnOK` / `OnCancel` の扱い、`PostNcDestroy` の寿命管理) が、書かれておらず、承認のあとで、追加指示した。実装は、指示のとおりになり、**変異の確認** (`OnOK` を既定に戻す → Enter のテストが失敗、`PostNcDestroy` の `m_onClosed()` を外す → 再オープンのテストが失敗) で、テストが、落とし穴を検出することを確かめた。
- **`cpp-test-first/DLL-LAYOUT.md` と `ui-test-first/references/dialogs.md` に、MFC のモードレスの 3 点を書いた:** (1) `OnOK` は何もしない、`OnCancel` は `DestroyWindow()` (既定は `EndDialog` で、モードレスでは不正。Enter で閉じる)。(2) `PostNcDestroy` で、共有データへの登録を解除し、メインが持つポインタを `nullptr` に戻し、`delete this` (登録を解除しないと、閉じたあとの通知で壊れたポインタを呼ぶ。戻さないと、押し直しで、新しく開かない)。(3) 単一インスタンスは、ポインタが `nullptr` でなければ `SetForegroundWindow`。**計画に、この 3 点を書く**、UI テストに、「入力欄で Enter を押しても、閉じない (キーを送ったあと、1 秒待ってから確認)」と「閉じたあとに『編集』を押すと、新しく開く」を入れる、とも書いた。
- テスト: `tests/ui_test_first_skill_test.sh` (39 件)。

## [2.83.0] 2026-11-11 (仕様: モードレスなウィンドウは、OK がないので、データをすぐ更新する)

- **ユーザーの指摘:** これまでの実機確認 (DG・DR) は、モーダルだけだった。モードレスは、OK がないので、持っているデータが、そのまま、すぐ変更されなければならない。v2.82.0 の「ダイアログは、確定 (OK) するまで、渡されたデータを変更しない」は、モードレスに、読めてしまい、逆になる。
- **直したこと:** v2.82.0 の一文を、**「モーダルな」ダイアログに限った** (`rules/winforms-csharp.md`・`rules/wpf-csharp.md`・`cpp-test-first/DLL-LAYOUT.md`・`ui-test-first/references/dialogs.md`)。
- **足した規定 (モードレス):** (1) 持っているデータ (コピーでなく、共有するデータそのもの) を、入力のたびに、**すぐ更新**する。(2) **変更を通知する** (WPF `INotifyPropertyChanged`、WinForms イベント、MFC `UpdateAllViews` かメッセージ)。メインなどが、すぐ追従する (逆向きも)。(3) 入力の途中の検査は、不正な値を、**反映せず、エラーを示す** (勝手に元に戻さない)。(4) 閉じても、変更は、取り消さない。(5) 「開く」を押し直したら、すでにあるウィンドウを前面に出す (単一インスタンス)。メインを閉じると、閉じる。(6) データと規則は、ロジック層 (共有するデータは、変更通知を持つクラス)。
- **`ui-test-first/references/dialogs.md` に、新しい節「モードレスなサブウィンドウ (OK がない)」:** 計画に書くこと (データ・通知、閉じ方、操作と期待の 4 点)、UI テストの書き方 (`WaitWindow(title)` で見つけ、**開いたまま、メインの値を読んで**、すぐ反映を確かめる。`CloseWindow` のあと `WaitWindowClosed`。WPF のメニューで開くときは `--visible`)。
- **実機の確認は、まだ** (TEST-PLAN 2-51 ML1〜ML4)。
- テスト: `tests/ui_test_first_skill_test.sh` (38 件)。

## [2.82.0] 2026-11-11 (C++ の BOM なしの新規ファイルを、ビルド前に自動で直す。ダイアログは、確定するまで、渡されたデータを変えない)

- **実機の確認 (TC5 `tcCpp`、DR2 `drMfc`) で分かったこと:** `/cpp-test-first` と `/ui-test-first` が作った新しい C++ のファイルが、BOM なし・LF になり、**ビルドが 1 回止まった** (exit 6、`C2447` など。2 回)。MSVC は、BOM なしのファイルを、ANSI (CP932) として読むため、日本語を含む、BOM なしの UTF-8 が、文字化けする。そのたびに、操作用の Claude が、BOM 付き・CRLF に直して、やり直した。
- **`skills/build-test-loop/scripts/fix_cpp_encoding.py` を足した:** 日本語を含む、BOM なしの UTF-8 の C++ ソース (`.cpp .cxx .c .h .hpp .hxx .inl .rc`) を、**UTF-8 BOM 付き**にする (改行が LF だけのファイルは、CRLF にそろえる。CRLF が 1 つでもあれば、改行は変えない)。ASCII だけ、すでに BOM 付き、C# (`.cs`)、CP932 (UTF-8 として読めない)、`bin` / `obj` / `x64` / `Debug` / `Release` / `vcpkg_installed` / `.git` / `.claude-logs` の下は、触らない。**プロジェクトに `/utf-8` (または `/source-charset:utf-8`) があれば、何もしない。** 直したときは、標準エラーに `ENCODING_FIX: ...` を 1 行出す (標準出力の 1 行目 = 結果、は変えない)。
- **`build_test_once.sh` と `auto-build/scripts/build_once.sh` が、フラグを送る前に、これを呼ぶ** (`uitest_once.sh` は、`build_test_once.sh` を通る)。
- **規約: ダイアログは、確定 (OK) するまで、渡されたデータを変更しない** (ユーザーの指摘)。入力中の検査は、一時的なデータ (または生の文字列) で行い、OK のときに、書き戻す。`rules/winforms-csharp.md`・`rules/wpf-csharp.md`・`cpp-test-first/DLL-LAYOUT.md`・`ui-test-first/references/dialogs.md` に書いた。DR1 の WinForms の実装 (`TextChanged` ごとに `_data.Name` を書き換える) は、この原則と、ずれている (実害はない。渡す側が、新しいデータを渡し、キャンセルでは、捨てるため)。DR2 の MFC の実装は、原則どおり (`OnOK` で初めて `SetName`)。
- テスト: `tests/fix_cpp_encoding_test.sh` (新規、10 件)、`tests/ui_test_first_skill_test.sh` (37 件)。

## [2.81.0] 2026-11-10 (仕様: ダイアログのデータのクラスが、純粋な規則を持つ。専用の Presenter / ViewModel は、増やさない)

- **決めたこと (v2.78.0 の続き):** ダイアログ・サブウィンドウが扱うデータは、**ロジック層のデータのクラス**に置き、**純粋な規則** (入力の検査 `IsValid()` / `Validate()`、表示用の派生値。UI の型は使わない) を持たせてよい。**ダイアログ専用の Presenter / ViewModel は、増やさない** (規則が複雑になったとき、状態が多い・非同期などのときに、足す)。データのクラスは、Presenter / ViewModel の内側に入れ子にせず、**同じ層に、別のファイルで置く。**
- **WinForms:** Presenter (またはダイアログのサービス `IXxxDialogService`) が、データのクラスを渡して、結果を受け取る。Form は、画面とデータの出し入れだけ。ロジック層がなければ、Presenter と同じ `Presenters/` に置く。**MFC:** ダイアログは、コンストラクターの引数 (参照またはポインタ) で、データのクラスを受け取り、`DoDataExchange` で出し入れする (`CString` と `std::wstring` の変換は、UI 側)。規則は、データのクラスに置き、GoogleTest で確かめる。`CDialog` 派生クラスには、業務の規則を書かない。**WPF:** 変更なし (ViewModel が持ってもよい)。
- 書いた場所: `rules/winforms-csharp.md` (2.2)、`rules/wpf-csharp.md` (7.4)、`cpp-test-first/DLL-LAYOUT.md`、`ui-test-first/references/dialogs.md` (新しい節。計画に、データのクラス名・置き場所・規則を 1 行足す)。
- コードの形 (ひな形・生成物) は、変えていない。**実機の確認は、まだ** (TEST-PLAN 2-49 DR1〜DR3)。
- テスト: `tests/ui_test_first_skill_test.sh` (36 件)。

## [2.80.0] 2026-11-10 (C++: 層の `Api.h` が、警告 C4275 を抑止する)

- **実機の確認 (TC5、`tcCpp`) で分かったこと:** インターフェース (純粋仮想クラス。ヘッダだけ) と Fake (`LOGICLAYER_API` 付き) を、同じ DLL に置くと、警告 C4275 (「DLL インターフェイスではない基底クラスを、DLL インターフェイスのクラスが継承している」) が、必ず出る。データを持たない基底なので、実害はない。
- **`add_layer.py` が作る `<Name>Api.h` (3 種類) に、`#pragma warning(disable : 4275)` を足した** (C4251 の抑止と同じ場所・同じ考え方)。**`DLL-LAYOUT.md`** に、「インターフェースには `<NAME>_API` を付けない」「C4275 は `Api.h` で抑止する」「既存のプロジェクトで出たら、`Api.h` に 1 行足す」と書いた。
- 既存のプロジェクトには、適用していない (ユーザーの了承なしに、既存に適用しない決まり)。`tcCpp` で試すなら、`LogicLayer/LogicLayerApi.h` に 1 行足す。
- テスト: `tests/add_layer_test.sh` (1 件追加)。

## [2.79.0] 2026-11-10 (`ui-test-first`: 計画に、結合の手順を、必ず入れる)

- **実機の確認 (MD8・TC6、`tcWpf`) で分かったこと:** `/ui-test-first` が作った計画の「実行の指定」に、結合の手順がなかった (`--filter` と `--ui-timeout` だけ)。承認の返答で、ユーザーが追加を指示して、結合まで進んだ。また、計画の表の状態が、結合の前に「本物あり (結合もUIテストで確認)」と、確認済みに読める書き方だった。
- **`SKILL.md` の手順 1 (計画):** 依存する Model が、本物でないときは、**計画に、結合の手順を、必ず、1 行入れる**と決めた (Green のあと、契約テストが Fake と本物の両方で `PASSED` → `uitest.settings` を `model=real` にして同じ UI テスト → 表の状態を「結合済み」にして `docs/design` に書く → `model=fake` に戻す)。**表の状態は、結合するまで「Fake あり / 本物あり」とし、「結合済み」と、先に書かない。**
- テスト: `tests/ui_test_first_skill_test.sh` (35 件)。

## [2.78.0] 2026-11-10 (仕様: 「Model」はリポジトリ的なものだけ。ダイアログのデータクラスの、置き場所)

- **決めたこと:** **Model = リポジトリ的なもの** (データベース・API の違いを隠す。MVVM の Model と同じ意味)。Fake と本物、契約テスト、計画の「依存する Model」の表は、これだけが対象。**ダイアログ・画面が使うデータのクラス** (入力値のまとめ、ダイアログが返す結果など) は、Model ではない。**基本は、ロジック層に置く。ダイアログの動作と、べったり結びつくとき (UI の型・部品の状態に強く依存するとき) だけ、View 層。データ層には、置かない。** 迷ったら、ロジック層。View 層に置いたときは、設計の記録に、理由を 1 行書く。
- 書いた場所: `ui-test-first` の `references/model-switching.md` (冒頭に節を足した) と `SKILL.md`、`rules/winforms-csharp.md` (2.2)、`rules/wpf-csharp.md` (7.4)、`cpp-test-first/DLL-LAYOUT.md` (ロジック DLL / UI の置き場所)。
- コードの形 (Presenter・ViewModel・ひな形) は、変えていない。
- テスト: `tests/ui_test_first_skill_test.sh` (34 件)。

## [2.77.0] 2026-11-10 (UI テスト: `UiDialogs.CloseWindow`。`ui-test-first` が、`SetText` と `CloseWindow` を、案内する)

- **実機の確認 (DG7、WinForms `dg7aWf`、別のデスクトップ) で分かったこと:** `/ui-test-first` が書いた `EditGreetingUiTests` は、`.AsTextBox().Text = ...` と `dlg.Close()` だった。入力 1 回に 約 2 秒、`dlg.Close()` (FlaUI `Window.Close()`) に 約 4 秒かかった。原因は、`ui-test-first` が、`SetText` を案内しておらず (`build-test-loop/references/ui-tests.md` にだけあった)、既存の古いサンプルを、まねたこと。
- **`UiDialogs.CloseWindow(window)` を足した:** `WM_CLOSE` を `PostMessage` して、「× で閉じる」操作にする。ハンドルがない要素は、`Window.Close()` に戻る。呼んだあとは、`WaitModalClosed()` で、閉じたことを確かめる。**実機の計測は、まだ** (TEST-PLAN 2-48 CW1・CW2)。
- **`ui-test-first` (`SKILL.md`・`references/dialogs.md`) と `build-test-loop/references/ui-tests.md`:** 入力欄は `UiDialogs.SetText`、ダイアログの × は `UiDialogs.CloseWindow(dlg)`、と案内した (`.Text =` / `ValuePattern.SetValue` / `.Invoke()` / `dlg.Close()` は、別のデスクトップで遅い)。
- **気づいた点 (今回は、変えていない):** UI-LAY-006 (ボタンの並び。OK が行頭側) は、`ui_guideline_check.py` の検査に、ない (レビューの手順の領分)。DG7 の `EditGreetingForm` は、「キャンセル」「OK」の順だった。
- テスト: `tests/ui_tests_gen_test.sh` (74 件)、`tests/ui_test_first_skill_test.sh` (33 件)。

## [2.76.0] 2026-11-10 (UI テスト: WPF のボタンの `UiDialogs.Click` を、`DoDefaultAction` で、速くする)

- **`UiDialogs.Click` (WPF のボタン):** UIA の `Invoke` (別のデスクトップで約 2 秒) の前に、`LegacyIAccessible.DoDefaultAction` (数 ms) を、**別スレッドで呼び、1 秒だけ待つ** (ダイアログを開くボタンが、`ShowDialog` の中から戻らなくても、先へ進む)。例外が出たら、従来の `Invoke` (別スレッド) に戻る。戻り値は `"LegacyIAccessible.DoDefaultAction"`。
- WinForms / MFC (`BM_CLICK`)、WPF のメニュー項目は、変えていない。
- ひな形のサンプルと `ui-test-first` の、操作の書き方の説明を、合わせた。
- **実機の確認が、まだ:** TEST-PLAN 2-47 (CL1〜CL3)。`DoDefaultAction` が、WPF のボタンで、本当に `Click` として動くか、ダイアログを開くボタンでも、先へ進むか。
- テスト: `tests/ui_tests_gen_test.sh` (73 件)。

## [2.75.0] 2026-11-10 (UI テスト: `UiDialogs.SetText` で、別のデスクトップの、約 2 秒の固定費を避ける)

- **調査 (DG10、2026-11-10。`dg1Wpf`・`dg7aWf`・`dg11Mfc`、別のデスクトップ):** UIA のネイティブのパターンの「操作」 (`ValuePattern.SetValue`・`InvokePattern.Invoke`) だけが、**毎回 約 2.0 秒**かかる (WPF・WinForms・MFC で同じ)。FlaUI でも、UIA の `ConnectionTimeout` (200 ms にしても同じ) でも、アプリの UI スレッド (`WM_NULL` の往復は 0 ms) でも、入力待ち (`WaitForInputIdle` は 0 ms) でもない。**`LegacyIAccessible` (MSAA 経由) は、同じ条件で、`SetValue` が WPF 13 ms・WinForms 11 ms・MFC 5 ms、`DoDefaultAction` (ボタン) が 3 / 11 / 2 ms。** `WM_SETTEXT` (Win32 のメッセージ) も 3 ms。なぜ 2 秒かは、特定していない。
- **`UiDialogs.SetText(element, text)` を足した:** `LegacyIAccessible.SetValue` を先に試し、**設定した値を、読み戻して、一致すれば**、それで済ませる (約 10 ms)。使えない・値が合わないときは、`ValuePattern.SetValue` に戻る (従来どおり)。操作の直前に、赤い枠 (`Target`) も出す。戻り値は、使った方法。
- **ひな形のサンプルのテスト (WPF・WinForms・MFC) を、`UiDialogs.SetText(name, "太郎")` に切り替えた** (これまでは、`.AsTextBox().Text = "太郎"`)。**WPF・WinForms のサンプルの `ClearButton` も、`UiDialogs.Click(...)` に** (これまでは `.AsButton().Invoke()`。WinForms は `BM_CLICK` で速い。WPF は `Invoke` (別スレッド) で、約 1 秒の待ちは、残る)。ユーザーが、サンプルを真似して、テストを書くため。
- `build-test-loop/references/ui-tests.md` の、操作の書き方を直した (`SetText` / `Click`。UIA の `ValuePattern` / `InvokePattern` を直接使うと、別のデスクトップで約 2 秒)。
- **今回は、変えていないもの:** WPF のボタン (`UiDialogs.Click` の経路)。ダイアログを開くボタンで、`DoDefaultAction` が、`ShowDialog` の中で、ブロックするかの確認が要る (別)。
- テスト: `tests/ui_tests_gen_test.sh` (72 件)。
- **既存のソリューション (UI テストあり) は、`--refresh-support-files` で `UiTestBase.cs` / `UiDialogs.cs` を更新する。サンプルのテスト (`MainWindowUiTests.cs`) は、更新されない** (ユーザーのテストなので)。必要なら、手で `SetText` に直す。**配布が要る。**
- **未確認 (実機):** `SetText` を使うサンプルが、3 つのフレームワークで、別のデスクトップで、速く通ること (TEST-PLAN 2-46)。

## [2.74.2] 2026-11-10 (`--present` の赤い枠: 枠が、開いたダイアログの上に、残らないようにする)

- **実機の DG8 (v2.72.0) で見つかった不具合:** `--present` で、**ダイアログを開く「編集」ボタンの赤い枠が、ダイアログが開いたあとも、その上に、描かれ続けた。**
- **原因 (2 つ):** (1) 枠を、`DrawHighlight(false, ...)` (**非同期**) で出していたため、枠が、操作のあとも残った。(2) `OpenModal` が、枠を出し (800 ms)、`slowmo` の 800 ms 待ってから、`UiDialogs.Click` を呼ぶと、フック (`OnTarget`) が、**もう一度**、同じボタンを囲んだ。重複の省略の判定が「0.8 秒以内」で、待ちが、ちょうど 0.8 秒だったため、省かれず、2 つ目の枠が、**クリックの瞬間 (ダイアログが開く直前)** に出た。(2 は v2.72.0 の、重複の省略の、境界の不具合。)
- **直し:** (1) **`DrawHighlight(true, ...)` (ブロッキング)**: 枠を出して、時間が来たら、**消してから**、戻る。操作は、枠が消えたあとに、始まる。(2) 重複の省略の基準を、枠を**消した**時刻にした (すぐ続く、同じ要素の操作 (`Find` のあとの `Click` など) では、枠を、もう一度、出さない)。`OpenModal` の、余分な `Thread.Sleep(SlowMoMs)` を、なくした (ブロッキングの枠が、その待ちを、兼ねる)。**`--present` でないときは、何も変わらない。**
- テスト: `tests/ui_tests_gen_test.sh` (69 件)。
- **既存のソリューション (UI テストあり) は、`--refresh-support-files` で `UiTestBase.cs` を更新する。** **配布が要る。**
- **実機の確認 (DG8、2026-11-10):** `--present` で、「編集」ボタンの枠は、**ダイアログが開く前に消え**、**ダイアログの名前欄と OK ボタンに、枠が出た** (目視)。

## [2.74.1] 2026-11-10 (UI テスト: アプリの終了の 5 秒を、本当に短くする。v2.73.0 の診断の誤りの訂正)

- **誤り (v2.73.0):** 別のデスクトップの WPF で、終了に 5 秒かかる原因を、「`WaitExit(5000)` が、毎回タイムアウトする」と診断し、`WaitExit(ExitWaitMs)` (1.5 秒) に変えた。**実機の DG9 で、直っていなかった** (`exit: closed (5045 ms)`。`killed` ではなく `closed`)。**5 秒は、FlaUI の `Application.Close()` の中の待ち** (FlaUI が、アプリの終了を、自分で、約 5 秒待ち、終了しなければ、自分で強制終了する) で、そのあとの `WaitExit` は、すでに終了していて、すぐ戻っていた。待ちを短くしたのは、効かない場所だった。`exit:` の trace を足してあったので、誤りに気づけた。
- **直し:** `StopApp` は、**FlaUI の `App.Close()` を使わず**、`Process.GetProcessById(App.ProcessId).CloseMainWindow()` で、メインウィンドウを閉じる要求だけを、自分で送る。`ExitWaitMs` (1.5 秒) だけ待ち、終了しなければ `App.Kill()`。ユーザーのデスクトップは、0.2 秒で終了するので、変わらない。
- `build-test-loop/references/ui-tests.md` の、固定費の記述を、訂正した。
- テスト: `tests/ui_tests_gen_test.sh` (`CloseMainWindow` の送信があり、`App.Close();` がないことの確認に直した)。
- **既存のソリューション (UI テストあり) は、`--refresh-support-files` で `UiTestBase.cs` を更新する。** **配布が要る。**
- **実機の確認 (DG9、2026-11-10):** 別のデスクトップで、**終了が `exit: killed after 1551〜1579 ms`** になった (5.05 秒 → 約 1.6 秒)。`MainWindowUiTests` 3 件の合計が、**23.6 秒 → 14.2 秒**。残りの時間は、アプリの起動 (約 1 秒) と、UIA のパターン操作 (`Text` の設定・`Invoke`。各 約 2 秒。DG10 の対象)。別のデスクトップの WPF は、閉じる要求に、1.5 秒では応えない (毎回 `killed`)。

## [2.74.0] 2026-11-10 (`ui-test-first` の SKILL.md を、`references/` に分ける)

- **背景:** `ui-test-first/SKILL.md` が、31,978 バイトになり、32,000 の目安に達した (v2.69.0〜v2.73.0 で、ダイアログ・Model の切り替え・契約テストなどを足したため)。**これ以上、足せない状態を、先に解消した。**
- **分けた:** SKILL.md は、**手順 (計画 → テストを先に書く → 最小の View → Green のループ → 報告) と、実行のコツ**だけにし (**31,978 → 21,215 バイト**)、次の 4 つを `skills/ui-test-first/references/` に移した。SKILL.md の、該当する場所には、**「先に `references/<名前>.md` を読み」という指示と、要点を、短く残した。**
  - `design-record.md`: 設計の記録 (`docs/design/<画面>.md`) の書式と書き方 (手順 1 の、承認のあと)
  - `dialogs.md`: ダイアログ・サブウィンドウの設計とテスト (計画に足す 4 つ、`Find(window, "Id")`)。メインウィンドウではない画面を頼まれたときに、先に読む
  - `model-switching.md`: Model (リポジトリ) の Fake ↔ 本物 (`APP_MODEL`) と、結合。Model がまだ本物でないときに、先に読む
  - `preview.md`: 目視確認 (プレビュー) と、デモ (`--present`)
- **内容は、一行も、失っていない** (元の SKILL.md の、すべての行が、新しい SKILL.md か、references のどれかに、そのまま、ある。スクリプトで確認した)。
- テスト: `tests/ui_test_first_skill_test.sh` (32 件。内容の確認は、SKILL.md + references をまとめて読む。**SKILL.md が 24,000 バイト以下であること、4 つの references への「先に読む」の指示が、SKILL.md にあること**を足した)、`tests/loop_hardening_test.sh` (同じく、まとめて読む)。
- **配布が要る** (`install.sh --skills-only` は、`references/` も、コピーする)。動きは変わらない (文書の分割だけ)。

## [2.73.0] 2026-11-10 (UI テスト: アプリの終了待ちを短くする。別のデスクトップの固定費を、記録する)

- **実測 (`dg1Wpf`、WPF、2026-11-10):** 同じ 5 件のダイアログのテストが、ユーザーのデスクトップ (`--visible`) では約 15 秒、別のデスクトップ (`--separate`) では約 66 秒。メインウィンドウだけのテストでも、別のデスクトップは、**終了に 5.05 秒、`Text` の設定に約 2 秒**かかった (ユーザーのデスクトップは、0.2 秒と 0.06 秒)。**ダイアログのコードが、原因ではない。**
- **`UiTestBase.StopApp` の、アプリの終了待ちを、5 秒 → 1.5 秒にした** (`protected virtual int ExitWaitMs => 1500`)。`App.Close()` のあと、1.5 秒で終了しなければ、`App.Kill()`。別のデスクトップの WPF は、`Close()` が終わらず、毎回、待ち切って強制終了していたため、**1 件 約 3.5 秒短縮**。ユーザーのデスクトップは、0.2 秒で終了するので、影響しない。終了に時間がかかるアプリ (終了時の確認など) は、テストのクラスで `ExitWaitMs` を override する。**終了の結果を、`ui-trace.txt` に出す** (`exit: closed (N ms)` / `exit: killed after N ms`)。
- **`build-test-loop/references/ui-tests.md` に、実測の固定費と、使い分けの目安を足した** (ユーザーの PC を使い続けたいとき・件数が多いときは `--separate`。数件の確認・目視確認・`--present` は `--visible`)。`ui-test-first` の SKILL.md から、そこを案内した。
- **未調査:** 別のデスクトップで、`Text` の設定に約 2 秒かかる原因 (TEST-PLAN 2-43 の DG10)。
- テスト: `tests/ui_tests_gen_test.sh` (68 件)、`tests/ui_test_first_skill_test.sh` (30 件)。
- **既存のソリューション (UI テストあり) は、`--refresh-support-files` で `UiTestBase.cs` を更新する。** **配布が要る。**
- **未確認 (実機):** 別のデスクトップで、1 件の終了が、5 秒 → 1.5 秒以内になること (TEST-PLAN 2-43 の DG9)。

## [2.72.0] 2026-11-10 (`--present` の赤い枠: ダイアログ・サブウィンドウの中の操作にも出す)

- **原因:** 赤い枠 (`Highlight`) は、`UiTestBase` の `protected` メソッドで、`Find` と `OpenModal` の 2 か所だけが呼んでいた。`UiDialogs` (別の `static` クラス) は、これを呼べず、**`PressDialogButton`・`AnswerMessageBox`・`PickFile`・`Click`・`SelectComboItem` などの操作は、枠を通らなかった** (ダイアログの中を `dlg.FindFirstDescendant` で直接探した場合も)。ダイアログに、出せない仕組みがあったわけではない。
- **直し:** `UiDialogs` に、**フック `OnTarget`** (`Action<AutomationElement>?`) を足した。`UiTestBase.StartApp` が `Highlight` を設定し、`StopApp` が外す。`UiDialogs` の、要素を操作する各メソッド (`Click`・`SelectComboItem`・`SelectListItem`・`SetSlider`・`SelectTab` ×2・`SetNumeric`・`PressDialogButton` (押すボタン)・`PickFile` (入力欄) と、`PressDialogButton` を通る `AnswerMessageBox`) が、操作の直前に `Target(...)` を呼ぶ。**プレゼンのモードでないときは、何もしない** (既存のテストの動きは、変わらない)。
- **`Highlight` に、重複の省略を足した:** 同じ位置の要素を、0.8 秒以内に続けて囲むときは、2 回目を省く (`Find` のあとの `Click`、`OpenModal` のあとの `Click` など)。
- メニュー (`ExpandMenu` など) は、対象外 (今回は、ダイアログ・サブウィンドウ)。
- テスト: `tests/ui_tests_gen_test.sh` (67 件)。`build-test-loop/references/ui-tests.md` に、赤い枠の出る範囲を足した。
- **既存のソリューション (UI テストあり) は、`--refresh-support-files` で `UiTestBase.cs` と `UiDialogs.cs` を更新する。** **配布が要る。**
- **未確認 (実機):** `--present` で、ダイアログの中の操作 (ボタン・入力欄) に、赤い枠が出ること (TEST-PLAN 2-43 の DG8)。`DrawHighlight` が、ダイアログの上に、実際に見えるかは、実機で確かめる必要がある。

## [2.71.0] 2026-11-09 (契約テスト: Model の Fake と本物を、同じテストで確かめる)

- **契約テスト = Model のインターフェースの、決めた意味を、Fake と本物の両方に、同じテストで通すもの。** Fake が本物とずれないようにする。**契約テストは、本物の Model の仕様書でもある** (本物は、契約テストを Red → Green にして作る)。
- **`skills/csharp-test-first/CONTRACT-TESTS.md` を追加した (C# / MSTest):** インターフェースと Fake がある層のテストのプロジェクトに、**抽象クラス `<インターフェース名>ContractTests`** (テスト本体。`protected abstract ... Create()`) と、**実装ごとの具体クラス `<実装名>ContractTests`** を置く。MSTest は、抽象クラスの `[TestMethod]` を、具体クラスごとに実行する。何を書くか (インターフェースの決めた意味だけ。実装の内部に触れない)、流れ (契約を決める → 契約テスト + Fake を Green → 本物の具体クラスを足して Red → 実装 → Green → ずれたら契約が正しい)、本物が外部を要するとき (開発用の接続先。本番で実行しない。**`[Ignore]` / `Inconclusive` で飛ばさない**。接続先が整うまで、本物の具体クラスを足さない)、`test_guard` との関係 (具体クラスの追加は問題ない。契約テストを削る・弱める・飛ばすのは検査の対象)。
- **`skills/cpp-test-first/CONTRACT-TESTS.md` を追加した (C++ / GoogleTest):** `TYPED_TEST` (既定のコンストラクターで作れる実装) と `TEST_P` + `INSTANTIATE_TEST_SUITE_P` (作り方に引数が要るとき)。`GTEST_SKIP()` / `DISABLED_` で飛ばさない。
- `csharp-test-first/PROJECT-LAYOUT.md`・`cpp-test-first/DLL-LAYOUT.md` に、契約テストへの案内の節を足した (`csharp-test-first/SKILL.md` は、サイズの上限に近いので、変えていない)。
- **`ui-test-first` の SKILL.md:** 「Model の差し替え」の、「契約テストは保留」を、「契約テストで合わせる」に直した。計画・設計の記録の「依存する Model」の表に、**列「契約テスト (クラス名)」** を足した。**結合の関門に、「契約テスト (Fake と本物の両方) が `PASSED`」を足した。**
- テスト: `tests/ui_test_first_skill_test.sh` (29 件。契約テストの手順書の中身と、`test_guard.py` の TMG002 が、手順書の禁止事項 (Ignore / Inconclusive / GTEST_SKIP / DISABLED_) を、実際に検出することの確認)。
- **配布 (`install.sh --skills-only`) が要る。**
- **未確認 (実機):** 抽象クラスの契約テストが、具体クラスごとに実行されること、本物の具体クラスを足して Red → Green になること、`test_guard` が契約テストの改変を検出すること、C++ の `TYPED_TEST` (TEST-PLAN 2-45)。

## [2.70.0] 2026-11-09 (`ui-test-first`: Model の Fake ↔ 本物の切り替えと、結合の手順)

- **背景:** 画面が使う Model (データベース・API の違いを隠す、リポジトリのようなもの) は、UI テストの段階では、まだ、本物がないことが多い。UI テストは **Fake (メモリ上の実装)** で回し、本物ができてから、**結合** する。その流れを、`ui-test-first` に入れた。
- **起動の切り替え (環境変数 `APP_MODEL` = `fake` / `real`):** `UiTestBase` (`add_ui_tests.py` のひな形) が、アプリの起動の前に、`APP_MODEL` を設定する (`ModelMode`)。**値は、環境変数 `UITEST_MODEL` > `uitest.settings` の `model=` > `fake` (既定)。** アプリの、組み立てる場所 (`App.xaml.cs` / `Program.cs` / `InitInstance`) が読む。読まないアプリには、影響しない。`ui-trace.txt` の先頭に `model: fake` と出る。`uitest.settings` のひな形に `model=fake` を足した。`AppLocator.SolutionDir()` を足した。**ウォッチャー (`host-tools`) の変更は、要らない** (`uitest.settings` の未知の行は、無視される)。
- **`ui-test-first` の SKILL.md:** 計画に **「依存する Model」の表** (Model (インターフェース) / 実装 (Fake / 本物) / 状態 (Fake のみ / 本物あり / 結合済み))、設計の記録に同じ節を足した。**新しい節「Model の差し替え (Fake ↔ 本物)」:** インターフェースに依存する、切り替えは組み立てる場所で `APP_MODEL` を読む (C# と C++ の書き方)、**Release のビルドでは読まない** (`#if DEBUG`)、Fake はアプリ (またはデータ層) に置く (`InMemory<名前>Repository`)。**新しい節「結合 (Fake → 本物)」:** (1) 関門 = 本物の単体テストが `PASSED`、(2) `model=real` に切り替える (UI テストのコードは変えない。本番の接続先で実行しない)、(3) 同じ UI テストを再実行、(4) Red の原因を分ける (Fake が違う / 本物の不具合 / データ・時間の違い。アサーションを弱めない)、(5) 結合後も Fake を捨てない (普段は `model=fake`、結合の確認のときだけ `real`)。
- (契約テストは、この版では保留にした。次の v2.71.0 で追加した。)
- `build-test-loop/references/ui-tests.md` に `APP_MODEL` を足した。
- テスト: `tests/ui_tests_gen_test.sh` (66 件)、`tests/ui_test_first_skill_test.sh` (27 件)。
- **既存のソリューション (UI テストあり) は、`--refresh-support-files` で `UiTestBase.cs` を更新し、`uitest.settings` に `model=fake` の行を足す** (足さなくても、既定は `fake`)。**配布 (`install.sh --skills-only`) が要る。**
- **未確認 (実機):** Fake でアプリが動き、`model=real` で本物に切り替わること (TEST-PLAN 2-44)。

## [2.69.0] 2026-11-09 (`ui-test-first`: メインウィンドウ以外 (ダイアログ・サブウィンドウ) の画面を、設計・テストできるようにする)

- **`UiTestBase` に `Find(AutomationElement root, string automationId)` を足した** (`add_ui_tests.py` のひな形)。ダイアログ・サブウィンドウの中の部品を、`var dlg = OpenModal(Find("EditButton")); var ok = Find(dlg, "OkButton");` の形で探せる。**`Find("Id")` と同じに、5 秒まで探し直し、操作の記録 (trace) を残し、プレゼンのモードでは赤い枠で囲む** (`Find("Id")` は、`Find(MainWindow, "Id")` の形に、まとめ直した。動きは、同じ。trace は、メインのときは、これまでと同じ文言で、ダイアログのときは、`(in <ウィンドウ名>)` が付く)。
- **`ui-test-first` の SKILL.md:** 計画に、**「画面の種類 (メインウィンドウか、ダイアログ・サブウィンドウか)」** を足した。メインウィンドウではない画面は、**種類 (モーダル / モードレス)・開き方 (メインの、どのボタン・メニューか。開くボタンも、部品として計画に含め、メイン側の View に足す)・閉じ方と結果・開くときの前提** を、表にして示す。**ダイアログだけを、直接、開く道具は、WPF / WinForms にはない** (MFC の DLL は、`add_ui_host.py` の画面ホストが、ダイアログを、そのまま開く) ことを、明記した。設計の記録 (`docs/design/<画面>.md`) に、「種類」と「開き方と閉じ方」の節を足した。手順 2 に、`Find(window, "Id")` の使い方を足した。
- `build-test-loop/references/ui-tests.md` に、`Find(window, "Id")` を足した。
- テスト: `tests/ui_tests_gen_test.sh` (65 件)、`tests/ui_test_first_skill_test.sh` (25 件)。
- **既存のソリューション (UI テストあり) は、`--refresh-support-files` で、`UiTestBase.cs` を更新する。** **配布 (`install.sh --skills-only`) が要る。**
- **未確認 (実機):** WPF / WinForms で、ダイアログを開いて、`Find(dlg, "Id")` で操作し、閉じて、Green になること (TEST-PLAN 2-43)。

## [2.68.0] 2026-11-09 (`msbuild-common` を、別のリポジトリ `macsignee/msbuild-common` に分離する)

- **`msbuild-common/` (正本) を、このリポジトリから外した。** 正本は、別のリポジトリ **`macsignee/msbuild-common`** (履歴は、`git subtree split --prefix=msbuild-common` で引き継ぐ。取り出し元は、v2.67.2 = msbuild-common 0.2.2)。**運用は、`host-tools` と同じ:** 編集・コミット・push は、WSL の clone (`~/src/msbuild-common`) で行い、リポジトリの `install.sh` が、Windows 側の配布先 (`/mnt/c/tools/msbuild-common` = `C:\tools\msbuild-common`。環境変数 `MSBUILD_COMMON_DIR` が指す) へ、**コピー**する (`cmp` で確認)。**配布先は、git のリポジトリにしない (clone しない)** — Windows 側の所有者・アクセス権の問題を、避けるため。
- **同梱コピー `skills/new-solution/msbuild-common/` は、残した。** 環境変数も `CLAUDE.md` の「- MSBuild 共通:」の行もないとき、`/new-solution` と `/add-project common` が使う (コピー型)。`install.sh` は `skills/` だけを配るため、必要。**このコピーは、外の正本の、取り込んだ版。直接、編集しない** (`SOURCE.md` に書いた)。
- **取り込みのスクリプト `bash tools/sync-msbuild-common.sh <正本の clone (~/src/msbuild-common)> [--dry-run]` を追加した。** 正本の必要な 8 ファイルを、同梱コピーに、取り込む (何が変わったかを一覧にする。コミットはしない)。正本に、必要なファイルがないときは、何もコピーせず、終了コード 2。
- **テストの参照先を、同梱コピーに直した** (`tests/msbuild_common_test.sh`・`new_solution_common_test.sh`・`add_common_test.sh`)。「同梱コピーが、正本と同じ」の確認 2 件は、正本が外にあるので、外した (`msbuild_common_test.sh` 20 件、`new_solution_common_test.sh` 76 件、`add_common_test.sh` 28 件)。`msbuild-common/README.md` は、新しいリポジトリへ移る。
- 配布の動きは、変わらない (同梱コピーは、msbuild-common 0.2.2 のまま)。**配布は、要らない** (中身が変わっていない。`install.sh --skills-only` を実行しても、同じ)。
- **ライセンス:** このリポジトリと、`macsignee/msbuild-common` に、MIT License (`LICENSE.md`。著作権表示は `Copyright (c) 2026 macsignee`) を追加した。README に「ライセンス」の節を足した。
- 以降の運用: 共通ファイルを直すときは、**`macsignee/msbuild-common` を直して**、版を上げ、`bash tools/sync-msbuild-common.sh` で、同梱コピーに取り込む。

## [2.67.2] 2026-11-09 (`msbuild-common` 0.2.2: 検査を、コンパイルより前に実行する)

- **誤り (0.2.0・0.2.1):** `ClaudeCheckProject` を `BeforeTargets="Build"` にしていた。MSBuild は、ターゲットを実行する前に、まず `DependsOnTargets` (`Build` なら `CoreBuild` = コンパイル・リンク) を実行し、**そのあとで** `BeforeTargets` のターゲットを実行する。そのため、検査は、コンパイル・リンクの**後**に動き、**コンパイルやリンクが失敗すると、検査まで届かなかった** (実機の CK4 段階 A・B・D: `UseOfMfc` を `false` にすると `C1189`、`_USRDLL` と `_AFXEXT` の両方で `LNK2005` が先に止め、`DLL002`・`DLL001` が出なかった)。「ビルドの前」という説明も、実際とは違っていた。
- **直し (0.2.2):** `BeforeTargets="PrepareForBuild"` にした (C++ も .NET も、コンパイル・リンクより前に実行される。`PrepareForBuild` は、どちらの `Build` にもある)。`ClaudeCheck=error` のときは、コンパイルの前に、ビルドが止まる。静的テストの確認も、`PrepareForBuild` に合わせた。
- **実機で確かめたこと (CK4、0.2.1):** 段階 C (`_AFXEXT` を外して、`UseOfMfc` は `Dynamic` のまま) で、`warning DLL003` が出た (C++ の式が、`_USRDLL` / `_AFXEXT` と `UseOfMfc` を、正しく読めている)。**0.2.2 で、`DLL001`・`DLL002` と `ClaudeCheck=error` を、あらためて確かめる必要がある** (TEST-PLAN 2-42 の CK4)。

## [2.67.1] 2026-11-09 (`msbuild-common` 0.2.1: 実機の CK1 で見つかった、`LAY003` の誤報を直す)

- **誤り (0.2.0):** `ClaudeCheckProject` の `LAY003` の `Warning` / `Error` タスクは、メタデータ (`%(_CcViolation.Identity)`) だけで繰り返す。**MSBuild は、アイテムが空でも、このタスクを 1 回、空の値で実行する** (「空なら実行されない」と考えたのは、誤り)。そのため、違反がなくても、すべてのプロジェクトに、`warning LAY003: ... が、上の層 () を参照している` が出た (実機の CK1-a: 生成直後の WPF の 5 プロジェクトに、各 1 件)。**ビルドとテストは `PASSED` で、役割の判定 (`DataLayer (data)`、`wpfDB (main)`、`DataLayer.Tests (test)`) は、正しく動いていた。**
- **直し (0.2.1):** `Warning` / `Error` の `Condition` に `'%(_CcViolation.Identity)' != ''` を足し、違反があるときだけ実行する。静的テストに、「`%(_CcViolation.…)` を使うタスクは、この条件を持つ」を足した (`tests/msbuild_common_test.sh` 21 件)。
- **教訓:** MSBuild の式は、WSL で実行できないため、静的テストでは、この種の誤りを見つけられない。実機の CK1 (回帰) が、必要だった。
- 0.2.0 を入れたソリューションは、`build\common\` を 0.2.1 に差し替える (コピー型は `/add-project common`、参照型は外の正本)。
- **実機の確認 (2026-11-09、`wpfDB`):** 0.2.1 で、`PASSED`・警告 0 件 (CK1-a)。参照の向きを入れ替えると、`LAY003` が 1 件 (`warning`)、`<ClaudeCheck>error</ClaudeCheck>` でビルドが止まる (CK2)、`off` で出ない (CK5)、`<ClaudeLayerRole>other</ClaudeLayerRole>` で出ない (CK6)、`warnings.log` / `errors.log` に残る (CK7)。**気づき:** 逆向きの参照を足しただけだと、MSBuild の循環参照 (`MSB4006`) が先に止める (検査の前。想定どおり)。CK3 (`LAY001`): `LogicLayer` と、それを参照する側の TFM を `net10.0-windows` にすると、`TargetFramework` が原因で、`UseWPF` を足すと `UseWPF` が原因で、1 件出る (`UseWPF` だけ・TFM だけでは、SDK の `NETSDK1136` / `NU1201` が、先に止める)。CK1-b (MFC)・CK1-c (拡張 DLL): `PASSED`、警告なし。**実機の確認 (0.2.2、`ck1Ext`):** `UseOfMfc=false` で `DLL002`、`_USRDLL` と `_AFXEXT` で `DLL001`、どちらも外すと `DLL003` が、コンパイル・リンクが失敗しても `warnings.log` に出る。`ClaudeCheck=error` では、`ClCompile` に入る前に、`error DLL002` で止まる (CK4 ✔)。

## [2.67.0] 2026-11-09 (`msbuild-common` 0.2.0: ビルドの前の検査 `ClaudeCheckProject`)

- **`mfc-check` / `wpf-check` / `winforms-check` の検査のうち、プロジェクトの設定だけで判定できるものを、`Common.targets` の `ClaudeCheckProject` に書き出した。** ビルドの前 (`BeforeTargets="Build"`) に確かめる。コードと意味は、各 check と同じ: `LAY003` (参照の向き。wpf-check の LAY003・winforms-check の WFL003・mfc-check の LAY003)、`LAY001` (ロジック層・データ層の WPF / WinForms 依存。`UseWPF`・`UseWindowsForms`・`-windows` の TFM)、`DLL001`・`DLL002` (MFC の DLL の設定)、`DLL003` (警告のみ)。**ソースの中身を読む検査 (バインディング・メッセージマップ・リソース ID など) は、MSBuild ではできないので、含めない** (各 check が、これまでどおり行う)。
- **層の役割は、プロジェクトの名前から決める** (`solution_state.py` の `role_of_name` と同じ規則。語の切り出しは、同じ正規表現)。名前で決まらないときは、`<ClaudeLayerRole>` を書く。exe は main。名前が `Test` / `Tests` で終わるものは、検査しない。
- **`ClaudeCheck` (`Common.props` の既定は `warning`):** `off` / `warning` / `error`。**既定で、違反は警告になる** (これまでの `Directory.Build.*` の動きは、警告が増えるだけ。ビルドは、止まらない)。`error` にすると、`LAY001`・`LAY003`・`DLL001`・`DLL002` が、エラーになる。
- 限界: C++ は、ビルドしている構成だけを見る。参照先の役割は、名前だけで決める。`DLL008` (参照先の MFC の設定) は、参照先を評価しないと分からないので、含めない。
- `msbuild-common` を 0.2.0 にした (配布用のコピーも同期)。生成される `CLAUDE.md` の「MSBuild の共通設定」の節に、検査の説明を足した。**すでにあるソリューションは、`/add-project common` で、新しい版に差し替えられる** (`build\common\` がコピー型のとき)。**参照型は、外の正本を 0.2.0 にすれば、効く。**
- テスト: `tests/msbuild_common_test.sh` (20 件。既定の `warning`、`Warning` / `Error` が `Target` の中だけにあること、コードが各 check と揃うこと、役割の判定と参照の向きの組が、`solution_state.py` と同じこと)。
- **未確認 (実機):** MSBuild で、実際に動くこと。**この式 (プロパティ関数・アイテムのメタデータ・バッチ処理) は、WSL に MSBuild がないため、まだ、一度も実行していない** (TEST-PLAN 2-42)。**`install.sh --skills-only` での配布と、`/add-project common` による更新が要る。**

## [2.66.0] 2026-11-09 (共通の `Directory.Build.*` は、外の正本を読んで置く。参照型と、`/add-project common`)

- **方針:** Claude は、共通の `Directory.Build.props` / `.targets` の中身を決めない。**外の正本 (`msbuild-common`) を読んで、ソリューションに合わせて置く。**
- **参照型を追加した (`msbuild-common/templates/reference/`)。** ソリューション直下に、外の正本を参照する薄いファイルだけを置く (コピーしない)。MSBuild は、Windows 側の環境変数 `MSBUILD_COMMON_DIR` で、正本を探す。未設定のときは、`__MSBUILD_COMMON_DIR_NOT_SET__\Common.props was not found` で止まる (黙って飛ばさない)。コピー型 (v2.65.0 の形) は、ソリューションだけで完結させたいときのために、残した。
- **正本の場所:** ソリューションの `CLAUDE.md` の「- MSBuild 共通: <パス>」 → 環境変数 `MSBUILD_COMMON_DIR` (WSL 側のパス。`C:\...` も、`/mnt/c/...` に直す) → 配布用のコピー (`skills/new-solution/msbuild-common/`)。**型 (`auto`):** 場所が、`CLAUDE.md` か環境変数なら参照型、配布用のコピーならコピー型。`--common copy|reference`、`--common-dir <パス>` で指定できる。参照型で場所がなければ、何も書かずに止まる (配布用のコピーは、Windows のビルドから見えない)。
- **共通の処理:** `skills/new-solution/scripts/msbuild_source.py` (場所の決定、型の決定、ファイルの読み込み、`CLAUDE.md` の節、Windows 側の環境変数の NOTE (`wslpath -w`))。`new_solution.py` は、これを使う。参照型では、`CLAUDE.md` に「- MSBuild 共通: <パス>」の行と、コピーしない旨の節を書き、案に、Windows 側の環境変数の設定の NOTE を出す。
- **`/add-project common` (`skills/add-project/scripts/add_common.py`) を追加した。** すでにあるソリューションに、同じものを足す。出力は `add_platform.py` と同じ形 (`+` 足す / `~` 書き換える / `=` すでに同じ / `!` 止まる)。`auto` は、すでにある薄いファイルの型を保つ。書き換えてよいのは、以前の `/new-solution` が作った `Directory.Build.props` (`Nullable` などを直接書くもの。効果は同じ)、型を切り替えるときの薄いファイル、古い版の `build\common\`、`CLAUDE.md` の自動生成の節だけ。**手で書いた `Directory.Build.props` / `.targets` は、書き換えず、止まる** (手で足す `Import` の行を示す)。`solution_state.py` の `ADDABLE` に `common` が出る。
- テスト: `tests/add_common_test.sh` (新規。28 件)、`tests/new_solution_common_test.sh` (77 件。参照型・`--common`・`--common-dir`・環境変数が不正、を足した)、`tests/msbuild_common_test.sh` (14 件。参照型の薄いファイル)。
- **未確認 (実機):** 参照型で `PASSED` になること、環境変数がないと止まること、Windows 側の環境変数が、ウォッチャーに届くこと、WSL と Windows のパスが同じフォルダを指すこと (TEST-PLAN 2-41)。**`install.sh --skills-only` での配布が要る。**

## [2.65.0] 2026-11-09 (`/new-solution` が、薄い `Directory.Build.props` / `.targets` と `build\common\` を作る)

- **`/new-solution` が、新規のソリューション (すべての種類) に、`msbuild-common` (v0.1.1) を置く。** ソリューション直下に、薄い `Directory.Build.props` / `Directory.Build.targets` (親のフォルダのファイルも読む)、`build\common\` に `Common.props`・`Dotnet.props`・`Common.targets`・`VERSION`。承認の案 (`+` の一覧) にも出る。
- **.NET (`wpf` / `winforms` / `csharp-dll`):** 以前の `Directory.Build.props` (`Nullable` / `ImplicitUsings` / `LangVersion` を直接書く) は、作らない。同じ設定は、`build\common\Dotnet.props` に移った (**効果は同じ**。MB1 で実機確認済み)。C++ は、設定を持たず、`ClaudeBuildInfo` (`/p:ClaudeBuildInfo=true` のときだけ) だけが使える (MB3 で確認済み)。
- **すでに `Directory.Build.props` / `.targets` があるフォルダでは、上書きしない** (`NOTE:` を出す。`build\common\` は作る)。`CLAUDE.md` に、「`build\common\` はコピー。手で編集しない」の節 (.NET は `Dotnet.props` の説明つき) を足す。
- **配布:** `install.sh` は `skills/` だけを配るため、正本 `msbuild-common/` のコピーを `skills/new-solution/msbuild-common/` に置いた。`tests/msbuild_common_test.sh` が、同じであることを確かめる (正本を変えたら、同期する)。**`install.sh --skills-only` での配布が要る。**
- `/add-project` (既存のソリューションへの追加) と `csharp-test-first/add_project.py` の `DIRECTORY_BUILD_PROPS` は、変えていない。
- テスト: `tests/new_solution_common_test.sh` (新規。10 種類すべて。正本と同じ、案への表示、`CLAUDE.md`、dry-run、既存の上書きなし)、`tests/msbuild_common_test.sh` (13 件)。`new_solution_wpf_test.sh` / `new_solution_csharp_dll_test.sh` は、`Directory.Build.props` の期待を更新。
- **実機の確認 (2026-11-09):** 10 種類のうち、`wpf`・`winforms`・`csharp-dll`・`mfc`・`win32`・`dll`・`lib`・`console` (既存の `Directory.Build.props` ありの場合) で、作成直後のベースラインが `PASSED` (TEST-PLAN 2-40 の CM1〜CM6)。`Nullable` の効きも確認。**未確認:** `mfc-mdi`・`mfc-dialog` (生成物は、`mfc` と同じ共通ファイルで、静的テストは通っている)。

## [2.64.1] 2026-11-09 (`msbuild-common` v0.1.1: ClaudeBuildInfo の出力先を直す)

- **実機の確認 MB1 で、`ClaudeBuildInfo` の出力先が、想定と違った。** WPF (.NET 10、SDK 形式) のソリューションに、薄いファイルと `build\common\` を置いて、ビルドとテストは `PASSED` (共通ファイルは、エラーなく読まれ、`common_version=0.1.0` が書かれた)。ただし、`claude-build-info.txt` が、`obj\` ではなく、**各プロジェクトのフォルダ直下**にできた。SDK 形式の `.csproj` では、`$(IntDir)` が空だったため。
- `Common.targets`: 出力先を、`$(IntDir)` → `$(IntermediateOutputPath)` → `$(MSBuildProjectDirectory)\obj\` の順に探す。C++ は、いままでどおり `$(IntDir)`。`VERSION` と `MsbuildCommonVersion` を 0.1.1 にした。
- テスト: `tests/msbuild_common_test.sh` に 1 件 (12 件)。
- **実機の確認 (2026-11-09):** 直したあと、3 つとも `obj\Debug\<TFM>\` にできた (MB1)。無効のときは、できない (MB2)。`Nullable` が効き、`CS8600` が出る (MB1)。C++ (MB3。`DPop3`) でも、薄いファイルでビルドとテストが `PASSED`、`obj\<プロジェクト>\x64\Debug\` に、`common_version=0.1.1` つきで、できた。**未確認:** MB3 の `platform=x64` の行そのもの (報告に含まれない)。MB1 の `.csproj` の `Dotnet.props` を、C++ が読まないことの直接の確認。

## [2.64.0] 2026-11-08 (`msbuild-common/`: Directory.Build.props / targets の共通設定のたたき台)

- **`msbuild-common/` を追加した (v0.1.0)。** MSBuild の標準の仕組み (`Directory.Build.props` / `Directory.Build.targets`) で、共通の設定を 1 か所に置くためのたたき台。将来、別のリポジトリに分けて、共通のベースにする。**スキルは、まだ、使っていない** (動きは、何も変わらない。配布も、要らない)。
  - `Common.props` (入口。版 `MsbuildCommonVersion`。`.csproj` のときだけ `Dotnet.props` を読む)、`Dotnet.props` (`Nullable`・`ImplicitUsings`・`LangVersion`。**いま `/new-solution` が作る `Directory.Build.props` と同じ内容**。`TargetFramework` は、置かない)、`Common.targets` (`ClaudeBuildInfo`: `/p:ClaudeBuildInfo=true` のときだけ、プロジェクト名・構成・Platform・出力ファイル・版を `$(IntDir)claude-build-info.txt` に書く。**既定では何もしない**)、`templates/` (ソリューション直下の薄い `Directory.Build.props` / `.targets`。親のフォルダのファイルも読む)、`VERSION`、`README.md`。
  - **置き方 (予定):** ソリューションに `build\common\` としてコピーして、コミットする (WSL の `~/.claude` は、Windows のビルドから見えない)。分けるときは、スキルのパスに触れていないので、そのまま移せる。
- テスト: `tests/msbuild_common_test.sh` (11 件。XML、版の一致、`Dotnet.props` が既存の `DIRECTORY_BUILD_PROPS` と同じ、既定では何もしない、薄いファイルの参照、スキルのパスに触れない)。
- **未確認:** MSBuild での実際の読み込みとビルド (WSL に MSBuild がないため、静的検査だけ)。実機 (ウォッチャーのある Windows) で、薄いファイルを置いて、ビルドが通ることと、`ClaudeBuildInfo` が書くことを、確かめる必要がある。
- **次の版の候補:** `/new-solution` が薄いファイルと `build\common\` を作る。`/add-project` で既存のソリューションに足す。C++ の `Cpp.props` (`OutDir`・`IntDir` など)。

## [2.63.2] 2026-11-08 (`/new-solution`: 了承の質問に、UI テストの選択肢を足さない)

- **`/new-solution` の SKILL (手順 3): `--ui-tests` が `none` のとき、案には「UI テスト: なし」の 1 行だけを書き、了承の質問の選択肢に、「FlaUI も一緒に作る」のような選択肢を足さない。** v2.63.0 で、UI テストの質問をやめたが、実機 (`uitest2`) で、Claude が、作成の了承の選択肢に「UIテスト (FlaUI) も一緒に作る」を足して、実質、もう一度尋ねていた。`flaui` と明示されたときは、案に書く (いままでどおり)。足したいときは、「その他」で書くか、あとから `/add-project ui-tests`。
- テスト: `tests/ui_test_first_skill_test.sh` に 1 件。スクリプトは、変えていない。**配布が要る** (`new-solution`)。

## [2.63.1] 2026-11-08 (`/new-solution`: .NET で、名前が Test / Tests で終わるフォルダを、エラーにする)

- **`new_solution.py`: `--type wpf` / `winforms` / `csharp-dll` で、フォルダ名 (= メインの名前) の末尾が `test` / `tests` (大文字小文字を問わない。例: `uitest`、`MyTests`) のとき、何も書かずに、終了コード 2 で止める** (別の名前を案内)。すでにソリューションがあるフォルダ (後付け) は、対象外。`--spec` の取り込みのあとで検査する。
- **原因:** ウォッチャーは、`.NET` のプロジェクトの名前が `(Test|Tests)$` に合うと、大文字小文字を区別せずに (`host-tools/lib/tests.ps1:76`)、テストのプロジェクトと見なす。`uitest` のアプリに `dotnet test` が走り、テストが 0 件で `ENV_ERROR` (終了コード 4) になった (v2.63.0 の実機の確認で発見。`uitest2` では起きない)。Python の検査 (`mfc_check.py`・`wpf_check.py` など) は、大文字小文字を区別するので、判定がずれていた。ウォッチャーは、変えていない。
- **C++ は、対象外。** C++ には、名前が `Test` で終わるメインを、`TargetName` で扱う仕組みがある (`MFCTDDTest`)。
- テスト: `tests/new_solution_test.sh` に 9 件 (`uitest`・`MyTests`・`apptest` で rc 2 と何も書かない、`uitest2` と C++ の `CppTest` は通る)。`SKILL.md` の「フォルダ名」に追記した。**配布が要る** (`new-solution`)。

## [2.63.0] 2026-11-08 (`/new-solution`: UI テストの質問をやめる。既定は `none`)

- **`/new-solution` の SKILL: `--ui-tests` を質問しない。** 引数にも構成案 (`UIテスト`) にも指定がなければ、wpf / winforms / mfc 系を含む、どの種類でも、既定の `none`。**`flaui` と明示されたときだけ作る。** あとから足すには、`/add-project ui-tests` か `--ui-tests flaui` (どちらも、いままでどおり)。v2.33.0 の「GUI の種類では必ず質問する」(TEST-PLAN 2-15 の UQ1〜UQ3) を、取り下げた。
- `/new-solutions` (複数候補) の質問の順から、`UIテスト` を外した (構成案の表の `UIテスト` 列は、そのまま。省略すると `none`)。README の `--ui-tests` の説明を合わせた。
- テスト: `tests/ui_test_first_skill_test.sh` の該当の 1 件を、新しい動きに書き換えた。
- スクリプト (`new_solution.py`) は変えていない (もともと既定は `none`)。**配布が要る** (`new-solution`・`new-solutions`)。UQ1〜UQ3 の期待 (質問が出る) は、古くなった。

## [2.62.4] 2026-11-10 (文書: Win32 の実機の確認 (W3・W5・W7) の記録。NEXT-STEPS の更新)

- **v2.62.0 の実機の確認 (TEST-PLAN 2-38) の W3・W5・W7 が ✔。これで W1〜W8 は、すべて済んだ。**
  - **W3:** MFC 拡張 DLL (`plW3`) と標準 DLL (`plW3b`) の層を、`x64,Win32` で作り、Win32 でビルド。拡張 DLL を参照するメインも、Win32 でリンクできた。PE はすべて 0x14c、`mfc-check` は 0 / 0。テストの実行 (`PASSED`) は、確認していない (ビルドだけ)。
  - **W5:** `win32`・`console`・`dll`・`lib` を、`x64,Win32` で作り、Win32 でビルド。PE はすべて 0x14c、`mfc-check` は 0 / 0。
  - **W7:** `--platforms Win32` で作り、層とテストを足した。ウォッチャーが x64 のままだと `MSB4126` で止まり、Claude は、Platform の食い違いと診断して、再起動を案内した。Win32 で `PASSED`。足した層・テストの `.vcxproj` は、Win32 だけ。
- **気づき:** ウォッチャーが起動済みなのに、Claude が質問ツールで起動を確認することがあった (1 回。結果には影響なし。SKILL に指示はない)。
- `docs/NEXT-STEPS.md` を、今の状態 (v2.62.4) に書き直した。
- 動作は変えていない (記録だけ)。配布は要らない。

## [2.62.3] 2026-11-10 (`add_platform.py`: x64 固有の記述が写るとき、注意を出す。W8 の実機の確認)

- **`add_platform.py` が、複製で、元のプラットフォームの名前 (x64 など) を含む行 (例: `..\lib\x64`) を、そのまま、新しいプラットフォームに写したとき、案の中に `【注意】x64 を含む記述が、そのまま Win32 に写った (確認すること)` を出す** ようにした。止めはしない。W8 の往復の確認で、本物のウィザードの `.vcxproj` 26 個には、該当がなかったが、手で設定したプロジェクトでは、起こりえるため。
- **W8 が ✔** (TEST-PLAN 2-38)。(a) 本物のウィザードの `.vcxproj` 26 個の往復の確認: エラー 0。差が出た 12 個は、元の Win32 の構成が、x64 と違っていた (x64 にだけ設定を足していた) ため。(b) 実機: ウィザードで作った `MFCFirstApp` の x64 だけのコピーに、あとから Win32 を足し、足した結果が、元のウィザードの `.vcxproj` と、行の集合まで一致、x64 と Win32 の両方で `SUCCESS` (Win32 は x86 の exe)。
- テスト: `tests/win32_platform_test.sh` に 4 件 (注意が出る・止めない・固有の記述がなければ出ない)。
- **配布が要る** (`add-project`)。残りの未実施: W3・W5・W7。

## [2.62.2] 2026-11-10 (文書: Win32 のあとからの追加 (W6) の実機の確認の記録)

- **W6 が ✔。** 既定 (x64 だけ) で作った `plLater` (MFC SDI + 層 2 つ + GoogleTest) に、`/add-project platform Win32` で、あとから Win32 を足し、x64 と Win32 の両方で、ビルドとテストが通った。続けて、`/add-project layer` で足した `ReportLayer` (とテスト) は、**Win32 と x64 の 4 構成で作られ**、Win32 で `PASSED` (3 件)、`mfc-check` は 0 / 0。**既定の実機の回帰 (W1 の既定側) も、同時に確認した。**
- **気づき (候補):** `auto-build` / `build-test-loop` の SKILL に、「結果を報告するときは、ビルドのログのソリューション構成の行 (`Debug|x86` / `Debug|x64`) から、Platform を書く」を足す (ウォッチャーは変えない)。Claude が、`SUCCESS` が x64 か Win32 か、判断できなかった。
- **未実施:** W3・W5・W7・W8。
- 動作は変えていない (記録だけ)。

## [2.62.1] 2026-11-10 (文書: Win32 の実機の確認 (W1・W2・W4) の記録)

- **v2.62.0 の実機の確認 (TEST-PLAN 2-38) のうち、W1・W2・W4 が ✔。** `--platforms x64,Win32` で作った MFC のソリューション (`plBoth`、層 2 つ + GoogleTest) を、x64 でビルド・テスト (`PASSED`)、ウォッチャーを Win32 で起動し直して、Win32 でビルド・テスト (`PASSED`。`Debug|x86`、vcpkg の `x86-windows-static-md`、`Win32\Debug\*Test.exe` は x86 (PE 0x14c))。Visual Studio で、ソリューション プラットフォームが x64 と x86 の 2 つ。
- **未実施:** W3 (MFC 拡張・標準 DLL の層を Win32 で)、W5 (MFC 以外)、W6 (あとから `/add-project platform Win32`)、W7 (Win32 のみ)、W8 (ウィザードで作ったプロジェクト)。
- 動作は変えていない (記録だけ)。

## [2.62.0] 2026-11-10 (C++ のプラットフォーム (Win32 / x64) の指定と、あとからの追加)

- **`/new-solution --platforms` を追加した** (`docs/DESIGN.md` 4.83)。C++ のとき、`x64` (**既定**) / `x64,Win32` (ウィザードと同じ 4 構成。`.slnx` は x64 と x86) / `Win32`。**質問はしない。** .NET と、すでにあるソリューションに指定すると、エラー。仕様書の構成案に `プラットフォーム:` のキー。
- **`/add-project platform <Win32 | x64>` を追加した** (`scripts/add_platform.py`)。すでにあるソリューションに、あとから、Win32 (または x64) を足す。全部の C++ の `.vcxproj` の構成を複製し、`.slnx` に `<Platform Name="x86" />`、`.sln` に構成の対応づけを足す。**結果は、最初から両方で作ったものと、同じ。** すでにあれば何もしない。**想定と違う形の `.vcxproj` が 1 つでもあれば、何も書かずに止まる。** `solution_state.py` に `PLATFORMS` と `ADDABLE` の `platform:...`。
- **層・テスト・画面ホストを、あとから足すとき、既存のソリューションのプラットフォームに、そろえる** (`add_layer.py`・`add_ui_host.py`・`new_solution.py --tests gtest`)。`.sln` の編集は、ソリューションの x86 を、プロジェクトの Win32 に対応づける。
- **既定 (x64 だけ) の `.vcxproj` の出力は、v2.60.4 と同じ** (バイト単位。192 通りで確認)。生成する `CLAUDE.md` に、プラットフォームの案内 (x64 だけ / 両方 / Win32 のみ、ウォッチャーの起動の仕方) を足した。`.gitignore` に `Win32/`。
- **ウォッチャーは、変えていない** (`Platform` 引数は、すでに Win32 に対応。引数なしは x64)。選択中のプラットフォームに従う案は、取り下げた。
- テスト: `tests/win32_platform_test.sh` を新設 (種類ごとの 4 構成、Win32 のみ、あとから追加と、最初から両方との一致、冪等、dry-run、想定外の形式、`.sln`、層・テストが、ソリューションにそろう、`solution_state`・SKILL・README)。
- **配布が要る** (`new-solution`、`cpp-test-first`、`add-project`)。**実機の確認は、未実施** (TEST-PLAN 2-38 の W1〜W7。vcpkg の x86 の gtest の取得を含む)。

## [2.60.4] 2026-11-10 (MFC の生成物のメニューとダイアログの文言を、日本語にした)

- **`--type mfc` / `mfc-mdi` / `mfc-dialog` の `.rc` を、日本語にした** (`docs/DESIGN.md` 4.82)。v2.60.1 の MDI の実機の確認で、「メニューが英語」という指摘があり、利用者が、日本語にすると決めた。ウィザードの日本語版の言い回しに合わせた。
  - メニュー: 「ファイル(&F)」「アプリケーションの終了(&X)」、MDI は「新規作成(&N)」「閉じる(&C)」「ウィンドウ(&W)」(「新しいウィンドウ」「重ねて表示」「上下に並べて表示」「アイコンの整列」)。ダイアログ: 「名前(&N):」「クリア(&C)」「OK」「キャンセル」。
  - **符号化:** `.rc` は、UTF-8 (BOM 付き)・CRLF、先頭近くに `#pragma code_page(65001)`、`LANGUAGE LANG_JAPANESE, SUBLANG_DEFAULT` (`ResourceCompile` の `Culture` 0x0411 と、そろった)。`res\<名前>.rc2` は、ASCII (BOM なし) のまま。
  - UI テストの生成は、AutomationId (ID の数値) で探すので、影響しない。
- **変えていないもの:** `/add-project ui-host` が作る画面ホストの `.rc` (英語)。**別に直す候補。**
- テスト: `tests/mfc_wizard_layout_test.sh` を、日本語・UTF-8 (BOM 付き)・`code_page`・`LANG_JAPANESE` を確かめるように直した。`tests/new_solution_test.sh`・`tests/ui_tests_gen_test.sh` の `.rc` の期待も、直した。
- **配布が要る** (`new-solution`)。**実機の確認 (TEST-PLAN 2-37 の JA1〜JA5) は、すべて ✔** (2026-11-10。SDI・MDI・ダイアログ。`rc.exe` が、UTF-8 (BOM 付き) + `code_page(65001)` の `.rc` を、警告なしでビルドし、メニューとダイアログの文字が、文字化けなしで表示され、MDI の「新規作成」「重ねて表示」「上下に並べて表示」とアクセスキーが動き、Visual Studio で、メニューとダイアログのリソースが、正しく表示された)。

## [2.60.3] 2026-11-10 (文書: v2.60.0〜v2.60.2 の実機の確認の完了を記録した)

- **MFC のメインの構成合わせ (v2.60.0〜v2.60.2) の実機の確認が、SDI・MDI・ダイアログの 3 種類とも、完了した** (TEST-PLAN 2-36 の WZ1〜WZ4)。ダイアログは、v2.60.2 の配布後に、新しいフォルダ (`mfcwDlg3`) で、手直しなしで、タイトルバーのアイコンと、ほかの動作が、すべて OK だった。
- 動作は変えていない (記録だけ)。

## [2.60.2] 2026-11-09 (不具合修正: `--type mfc-dialog` のアプリに、アプリのアイコンが付かない)

- **ダイアログベースのアプリに、`res\<名前>.ico` のアイコンが付かない不具合を直した。** v2.60.0 の実機の確認 (`mfcwDlg`) で見つかった。アイコンは、`.rc` に `IDR_MAINFRAME ICON` として入っていたが、**`CDialog` は、アイコンを、自動では読み込まない**ので、タイトルバーにも、タスクバーにも、出なかった (ウィザードのダイアログベースのアプリは、`OnInitDialog` で、`SetIcon` している)。生成する `CSampleDlg::OnInitDialog` に、`LoadIcon(IDR_MAINFRAME)` と、大・小の両方の `SetIcon` を足した。SDI と MDI は、`IDR_MAINFRAME` を、フレームが自動で読み込むので、変えていない (実機で、アイコンが付くことを確認済み)。
- **切り分けと確認 (実機):** タスクバーには、`SetIcon` なしでも、exe に埋め込んだアイコンが出る。出なかったのは、**タイトルバーの左端だけ**。`MfcwDlg2` (v2.60.1 で作成) の `OnInitDialog` に、同じ 3 行を手で足して、Visual Studio でビルドし、タイトルバーに、アイコンが表示されることを確認した。
- テスト: `tests/mfc_wizard_layout_test.sh` に 1 件。
- **配布が要る** (`new-solution`)。作成済みのダイアログのソリューションは、`OnInitDialog` に、同じ 3 行を、手で足す。
- 実機の確認 (TEST-PLAN 2-36): v2.60.0 の SDI・MDI・ダイアログは、ビルド・起動・見え方まで、確認した。MDI は 2 件、ダイアログは 1 件の不具合を、実機で見つけて、v2.60.1・v2.60.2 で直した。

## [2.60.1] 2026-11-09 (不具合修正: `--type mfc-mdi` のアプリが、起動時に ASSERT で止まる。「ファイル」→「新規」が、押せない)

- **`--type mfc-mdi` のアプリが、起動した直後に、`Debug Assertion Failed! ... winmdi.cpp, Line: 128` で止まる不具合を直した。** v2.60.0 の実機の確認 (`mfcwMdi`) で見つかった。ビルドと `mfc-check` は通っていた。**MDI は、これまで、実機で起動したことがなかった** (ビルドだけ確認していた)。つまり、v2.60.0 で入った不具合ではなく、**以前の版から、あった不具合**。
- **原因:** MFC の `CMDIFrameWnd::OnCreateClient` (既定の実装) は、メニューバーの「右から 2 番目」を Window メニューと推測する (`winmdi.cpp` 128 行目の `ASSERT(iMenu >= 0)`)。生成していた `IDR_MAINFRAME` のメニューは `File` だけなので、`iMenu` が -1 になり、`ASSERT` で止まる。
- **直し方:** 生成する `MainFrame` (MDI) が、`OnCreateClient` を上書きし、`CreateClient(lpcs, nullptr)` で、Window メニューを指定せずに、MDI のクライアント領域を作る。子ウィンドウが開いたあとの Window メニューは、`IDR_SAMPLETYPE` のメニューから、MFC が見つける。SDI とダイアログは、変えていない。
- **「ファイル」→「新規」が、押せない (disable) 不具合も直した** (同じ実機の確認で見つかった)。`CWinApp` のメッセージマップは、`ID_APP_EXIT` などだけで、**`ID_FILE_NEW` を割り当てない** (MFC の `appcore.cpp` で確認)。ウィザードのアプリは、アプリのクラスで割り当てている。生成する MDI の `CSampleApp` に、`DECLARE_MESSAGE_MAP` と `ON_COMMAND(ID_FILE_NEW, &CWinApp::OnFileNew)` を足した。起動時の最初の子ウィンドウは、`ProcessShellCommand` が `OnFileNew` を直接呼ぶので、割り当てがなくても、開いていた。「閉じる」は `CDocument`、「ウィンドウ」のコマンドは `CMDIFrameWnd` が持つので、直す必要はない。
- テスト: `tests/mfc_wizard_layout_test.sh` に 3 件 (MDI が `OnCreateClient` を上書きする / MDI が `ID_FILE_NEW` を割り当てる / SDI は `OnCreateClient` を上書きしない)。**実機で、起動して、子ウィンドウを開けることの確認は、未実施。**
- **配布が要る** (`new-solution`)。作成済みの MDI のソリューションは、`MainFrame` と `SampleApp` を、手で直す (上のとおり)。

## [2.60.0] 2026-11-09 (MFC のメイン (`mfc` / `mfc-mdi` / `mfc-dialog`) の構成を、Visual Studio のウィザードに合わせた)

- **メインの構成をウィザードに合わせた** (`docs/DESIGN.md` 4.81)。参照は、ウィザードで作った `MFCSDISample` と `MFCFirstApp`。
  - **補助ファイルと PCH:** `framework.h`・`targetver.h`・`pch.h`・`pch.cpp` を作り、PCH を `Use` / `Create` にした。Common Controls 6.0 の指令は、ウィザードと同じく `framework.h` に移した (`pch.h` は `framework.h` を読むだけ)。
  - **`res\` フォルダ:** `res\<名前>.rc2`、アプリのアイコン `res\<名前>.ico`、SDI・MDI は文書のアイコン `res\<名前>Doc.ico` (16x16 の置き場所。あとで差し替える)。`.rc` が、アイコンと rc2 を読む。
  - **`.vcxproj` の設定:** `Keyword` を `MFCProj` に。`Midl`、`ResourceCompile` (`Culture` 0x0411、`$(IntDir)`)、`LinkIncremental`、`EnableSegmentHeap`、Release の `WholeProgramOptimization`、`ExtensionTargets` を足した。
  - **フィルター:** `res\` の `.ico` は `Image`、`.rc2` は `None` で、「リソース ファイル」の下に出す (フィルターの 3 つの構成は、もともと同じ)。
  - **残したもの:** `OutDir` / `IntDir` (ウォッチャーが探す場所)、`stdcpp20`、`EnableDpiAwareness`。
  - **合わせないもの (利用者の決定):** ファイル名・クラス名 (`SampleApp` などのまま)、ドッキングウィンドウ。**Win32 の構成と、層・テスト・画面ホストの `.vcxproj` は、v2.61.0 で行う** (x64 のみ)。MDI とダイアログは、SDI の規則から推定した。
- `tests/mfc_wizard_layout_test.sh` を新設 (3 種類 x 2 項目 + 層・テスト付き 3 項目)。`tests/ui_guideline_check_test.sh` は、Common Controls の指令を `framework.h` で確かめるように直した。
- **配布が要る** (`new-solution`、`cpp-test-first` の `add_layer.py`)。実機の確認 (3 種類を作って、ビルドして、起動して見る) は、未実施。

## [2.59.8] 2026-11-08 (文書: MX の `AFX_EXT_CLASS` の確認の記録)

- **MFC 拡張 DLL の生成 (v2.45.0) の `AFX_EXT_CLASS` を、実機で確認した** (`dllchk`。TEST-PLAN 2-25 の MX4、REMAINING-CHECKS)。`ExtLayer` に `class AFX_EXT_CLASS ExtGreeting : public CObject` (`CString`、`DECLARE_DYNAMIC`) を足し、別の exe (`ExtLayerTest`) から、ビルド・リンク・実行できた (`PASSED`、3 件。`mfc-check` は error 0 / warning 0)。**`AFX_EXT_CLASS` を外すと、`ExtLayerTest` のリンクで LNK2019 / LNK2001 になる** (`GetThisClass`・`GetRuntimeClass`・`Make`)。`ExtLayerApi.h` の注意書きは、正しい。
- **発見 (候補として記録):** 公開ヘッダーが `<afxwin.h>` を include していないと、プリコンパイル済みヘッダーのないテスト exe で、`BUILD_FAILED` になる。`ExtLayerApi.h` の注意書きに足す候補 (未着手。NEXT-STEPS)。
- `docs/NEXT-STEPS.md` を更新した (DC4 の実行時と MX の `AFX_EXT_CLASS` は、済み。残る任意の確認を整理)。
- 動作は変えていない (文書と記録だけ)。

## [2.59.7] 2026-11-08 (文書: DLL008 の「テスト exe も、同じ」の誤りを直した。DC4 の実行時の確認の記録)

- **`mfc-check` の SKILL の DLL008 の行を、実装に合わせて直した。** 以前は、「テスト exe も、同じ」と書いていたが、`mfc_check.py` の `check_mfc_dlls` は、名前が `Test` / `Tests` で終わるプロジェクトを、DLL の検査ごと、読み飛ばす。実機 (`dllchk`) で、`UseOfMfc` を `false` にした `ExtLayerTest` に、指摘が出ないことで、食い違いが分かった。「テストは、検査しない」と明記し、「実行時に壊れる」は、**MFC の状態 (`CString`・ダイアログ・リソースなど) を使う関数を呼ぶとき**の話だと、書き足した。
- **DC4 の実行時の確認が済んだ** (TEST-PLAN 2-28、REMAINING-CHECKS): (1) MFC のメインの `UseOfMfc` を外すと、`mfc-check` が DLL008 を出し、**ビルドが `C1189` で止まる**。(2) MFC なしのテスト exe (`ExtLayerTest`) は、`UseOfMfc` が `false` でも、MFC の状態を使わない関数だけを呼ぶなら、**ビルドも実行も通る**。MFC の状態を使う関数を呼んだときの実行時の挙動は、未確認。
- テスト: `tests/mfc_check_test.sh` に 2 件 (99 件)。名前が `Test` で終わる、`UseOfMfc=false` のプロジェクトに、DLL008 が出ないことと、SKILL の記述。
- 動作は変えていない (検査の動きは、そのまま。文書と記録だけ)。

## [2.59.6] 2026-11-08 (文書: SD の静的な確認の記録、NEXT-STEPS の訂正)

- **MFC 標準 DLL の生成 (v2.46.0) の `AFX_MANAGE_STATE` を、静的に確認した** (一時フォルダに生成して、ソースを読んだ)。エクスポート関数の最初の文が `AFX_MANAGE_STATE(AfxGetStaticModuleState());`、`CWinApp` 派生と `theApp`、`UseOfMfc` = `Dynamic`、`_USRDLL`、利用側への注意 (`LogicLayerApi.h`)。TEST-PLAN 2-26 の SD4 と、REMAINING-CHECKS の SD の行に記録した。実行時の確認と、Visual Studio の目視は、未実施のまま。
- **`docs/NEXT-STEPS.md` の誤りを直した。** 「任意の確認」に、すでに完了した WS1〜WS4・CS1・CS2・SK2・SK3 と、確認しないと決めた SK1 を、含めていた。実際に残る任意の確認 (DC4 の実行時、MX の `AFX_EXT_CLASS`、SD の実行時、Visual Studio での目視) に、書き直した。
- 動作は変えていない。

## [2.59.5] 2026-11-08 (文書: `docs/NEXT-STEPS.md` を、今の状態に書き換えた)

- **`docs/NEXT-STEPS.md` を書き換えた** (2026-10-31 の内容は、完了した作業が、残っているように読めた)。冒頭に、**必須の残りは、ない**と書き、次の 3 つに分けた: (1) 任意の確認 (REMAINING-CHECKS の 2-2・2-3、確認用フォルダの後片付け)、(2) 判断待ち・任意の機能 (A: 既存コードからの仕様の逆生成、UI ガイドラインの残り)、(3) 完了したものの要約 (v2.4.x〜v2.59.x、spec v1.0.0〜v1.7.2)。運用メモ (コミット・push・マージ、配置、新しいセッションでの確認、配布先を直接編集しない) を更新した。
- README の「7. 文書」の `NEXT-STEPS.md` の説明を直した。
- 動作は変えていない。

## [2.59.4] 2026-11-08 (文書: README の「2-1」「2-2」「3-1」「3-2」「4」を、「2-6」「2-7」と同じ書き方にそろえた)

- **README の書き方をそろえた。** 「太字の名前の箇条書き + 文章の説明 + サブ項目」(表は使わない) の形に。
  - 「2-1 早見」: 表を、「太字の名前 (起動の種類): ひとこと」の箇条書きに。
  - 「2-2 起動のしかた」: 各項目を、「太字の名前: 文 + サブ項目」に。
  - 「3-1 規約」: 表と、`paths` の別の箇条書きが、同じ内容を二重に書いていたので、規約ごとに 1 つの項目にまとめた。
  - 「3-2 ひな形」「4 ホスト側ツール」: 太字の名前の箇条書きに。冒頭に、1 文の説明を足した。
- 事実 (ファイル名、大きさ、引数、環境変数、既定値、注意) は、変えていない。動作も、変えていない。

## [2.59.3] 2026-11-08 (文書・SKILL: 「移す」の注意、REMAINING-CHECKS の見出し)

- **`/add-project` の切り出し:** 「編集のあるファイルを、新しい層へ移す」を選んだあと、層の側に生成されたサンプルのテスト (`MainViewModelTests` など) が、**失敗することがある** (編集した ViewModel が、サンプルの動きと違うため)。**テストを、黙って直さず、弱めず**、どのテストが、なぜ失敗したかを伝えて、直し方 (移した ViewModel の仕様に合わせて書き換える / 移すのをやめる) を確認する、と明記した。実機の確認 (CUT-B) で気づいた点の、積み残し。
- `docs/REMAINING-CHECKS.md` の見出しを、「2026-11-02 時点」から、「2026-11-02 に作成。以降は、随時更新。最新は、TEST-PLAN と CHANGELOG を優先」に直した (中身は、その後も更新してきたため)。
- テスト: `tests/add_project_skill_test.sh` に 1 件。

## [2.59.2] 2026-11-07 (文書: プロジェクトの `.claude/skills` への配布の、実機の確認 PL1・PL2)

- **v2.58.0 の実機の確認が済んだ** (TEST-PLAN 2-35)。プロジェクトだけに Skill があるときは、プロジェクトの `.claude/skills` のものが使われ、`new-solution` → `csharp-test-first` / `build-test-loop` の通しが動く (`PASSED`)。**ホームとプロジェクトの両方にあるときは、ホームが優先される。**
- README の「5-2」を、「どちらが使われるかは、Claude Code の規則による」から、確かめた規則 (ホームが優先。チームで共有するとき、メンバーのホームの古い Skill が優先される注意) に書き換えた。
- 動作は変えていない (文書と記録だけ)。

## [2.59.1] 2026-11-07 (文書: Prism の表現を、手で直した README にそろえた)

- ユーザーが `README.md` の `/new-solution` の項目 (WPF の MVVM の基底) を、手で直した。**直したあとの表現:** 「**Prism は、使うのは自由だが、推奨しない** (商用利用の有償化と、ライブラリの更新の停滞のため)」(以前は、「積極的には採用しないが、使うのは自由」と、「更新が遅く、有償のライセンスが求められる場合がある」)。
- 手で直した文に、**言葉の抜けがあった** (「使うのは自由推奨しない」と、つながっていた。「推奨しない」が、括弧の中にも重なっていた) ため、整えた。
- **ほかの場所も、同じ表現にそろえた:** `rules/wpf-csharp.md`、`skills/new-solution/SKILL.md`、生成する `CLAUDE.md` (`new_solution.py`)、`docs/DESIGN.md` 4.80 (見出しと、理由の記録。利用者の判断を、そのまま記録し、私は確認していない、と明記)、テスト (`new_solution_wpf_test.sh`、`wpf_check_test.sh` のコメント)。
- **README の構造の誤りを直した:** v2.59.0 で、私が、`--tests` と `--ui-tests` の間 (引数の 4 スペースのリストの途中) に、2 スペースのインデントの項目を入れていたため、`--ui-tests` 以降の引数が、その項目の下に入っていた。**引数のリストの後ろ (「すでにソリューションがあるフォルダでは」の前) に、移した。**
- 配布が要る (`--skills-only` と `--rules-only`。規約・SKILL・生成する `CLAUDE.md` の文言が変わったため)。

## [2.59.0] 2026-11-07 (WPF の MVVM の基底の明示。推奨は CommunityToolkit.Mvvm、Prism は積極的には採用しない)

- **MVVM の基底が、利用者に明示されていなかった** (自前の最小実装と、決まっていたが、`SKILL.md`・規約・DESIGN だけ) ため、**`/new-solution --dry-run` の出力に、「MVVM の基底」の行を足し**、README の `/new-solution`、生成する `CLAUDE.md`、`SKILL.md` の表にも書いた。
- **推奨のライブラリは、`CommunityToolkit.Mvvm`** (生成は、これまでどおり、自前の最小実装。`add-package` で、あとから、置き換える。ほかのライブラリを使うのは、自由)。**Prism は、積極的には採用しないが、使うのは自由** (利用者の判断: ライブラリの更新が遅く、有償のライセンスが求められる場合があるため)。規約 (`rules/wpf-csharp.md`) にも、その方針を書いた。
- **`wpf-check`:** `add-package` で Prism が入っても、引っかからない程度の、直しだけ。**DI コンテナへの登録を書いたファイル** (`IContainerRegistry` / `IServiceCollection` / `RegisterTypes` / `ConfigureServices` / `PrismApplication` など) は、**`DI001` の誤検出を、出さない** (名前に `ViewModel` を含むファイルでも)。`rules/csharp-common.md` の 11 に、「コンテナは、組み立てる場所だけで使う」。
- (一度、実装した `DI002` (サービスロケーターの検査) と、規約の Prism のレシピは、「積極的には採用しない」という方針に合わせて、削除した。)
- テスト: `tests/wpf_check_test.sh` に 2 件 (80 件。Prism 型が指摘 0 件、`ViewModel*.cs` の登録ファイルは `DI001` の対象外)。登録ファイルの対象外を外すと失敗することを確認 (変異テスト)。`tests/new_solution_wpf_test.sh` に 4 件 (65 件。`--dry-run` の「MVVM の基底」と Prism を載せないこと、WinForms にはないこと、生成する `CLAUDE.md`、規約の記述)。
- 契約の変更なし。ホスト側の変更なし。**配布が要る** (`--skills-only` と `--rules-only`)。DESIGN 4.80。

## [2.58.3] 2026-11-07 (文書: README の「2-3」「2-4」「2-5」「2-8」を、「2-6」「2-7」と同じ書き方にそろえた)

- 「2-6」「2-7」は、**太字の名前の箇条書きに、説明を文章で書き、サブ項目 (頼み方、結果、スクリプトなど) を付ける**書き方だった。「2-3」(`/new-solution`、`/new-solutions`、`/add-project`)、「2-4」(`claude-spec-workflow` の 3 つのコマンド)、「2-5」(TDD の範囲、`cpp-test-first`、`csharp-test-first`、`/ui-test-first`)、「2-8」(`add-package`) が、小見出し (`####`) + 段落の書き方で、違いが目立っていたため、そろえた。
- 内容の削除はしていない (4 つの節の、`` ` `` で囲んだ語を、書き換えの前後で比べて、抜けがないことを確認した)。
- 追記: 「2-3」の冒頭に、「この 3 つは、スラッシュコマンドだけで起動する」。「2-4」に、`/brainstorm` などの、1 文の説明。「2-5」の `/ui-test-first` に、「スラッシュコマンドだけで起動する」。「2-8」の `add-package` に、頼み方の例。
- 文書だけ。Skill・スクリプト・ホスト側の変更なし (配布は、要らない)。

## [2.58.2] 2026-11-07 (文書: README の「2-6. ビルドとテストの実行」を、「2-7」と同じ書き方で、分かりやすくした)

- **`auto-build` と `build-test-loop` の説明が、短すぎて、違いと、何が返るかが、分かりにくかった** (「ビルドだけ」「失敗の要約は、同じ形」「(Green)」など)ため、書き直した。
- **書き方は、「2-7」(静的検査) と、そろえた:** Skill ごとに、太字の名前の箇条書きに、説明を、**文章**で書き、そのあとに、サブ項目 (頼み方、結果、出力の末尾に付く行、スクリプト) を付ける。表は、使わない。
  - `auto-build`: ビルドだけ。結果は `SUCCESS` / `FAILED`。
  - `build-test-loop`: ビルドとテスト。結果は `PASSED` / `FAILED` / `BUILD_FAILED` / `TEST_TIMEOUT`。出力の末尾に付く行 (`RESULT_INFO`、`NOTE`、`TEST_GUARD`)。
  - 2 つに共通の、直さず止まる結果 (`ENV_ERROR` / `WATCHER_NOT_RUNNING` / `TIMEOUT`) と、止まる条件 (最大 5 回など)。
  - `references/fix-policy.md`、`test_guard.py`、UI テストの実行。
- 文書だけ。Skill・スクリプト・ホスト側の変更なし (配布は、要らない)。

## [2.58.1] 2026-11-07 (文書: README の TDD の説明)

- README の冒頭の「TDD の流れにも使える」を、**「テスト先行 (TDD) の流れを支える」に直した** (経緯: ビルド・テストの自動修正が、もとの目的で、テスト先行は、あとから足されたため、控えめな書き方が、残っていた。TDD に使えない、という意味ではない)。
- 「2-5」の先頭に、**TDD の範囲**を足した: できること (ロジック層・データ層・ViewModel / Presenter のテスト先行、`test_guard.py`、`audit` と変異の確認)、画面は、対象外 (UI テストを先に書く `/ui-test-first`)、サイクルの粒度 (1 タスクごとに、テスト 3〜8 件をまとめて)、整理は、必要なときだけ、`テスト: なし` のときは、TDD ではない。
- 文書だけ。Skill・スクリプト・ホスト側の変更なし (配布は、要らない)。

## [2.58.0] 2026-11-06 (Skill のパスを、配布先に固定せず、Skill のフォルダを基準にする。プロジェクトのリポジトリへの配布)

- **きっかけ:** 「配布先を、プロジェクトのリポジトリにできないか」。`install.sh` は、配布先を変えられたが、Skill の中のコマンドが、`~/.claude/skills/...` に固定されていた。
- **Skill のコマンドを、`<Skill群>` (= その Skill のフォルダの 1 つ上。Base directory) を基準に書き直した** (`skills/` の `SKILL.md` と `references/`。8 つの `SKILL.md` の冒頭に、「パスの書き方」を追加)。ホームの `~/.claude/skills/` でも、プロジェクトの `.claude/skills/` でも、同じに動く。
- 規約・ひな形・道具への言及を、`~/.claude/rules/...` から `.claude/rules/...` に (`rules/`、`templates/dotnet/.editorconfig` と `add_project.py` の同じ文、生成する `CLAUDE.md` の文)。生成する `CLAUDE.md` の中の Skill のパスは、Skill の名前で書く (`<Skill群>` が使えないため)。
- スクリプト: `solution_state.py` の `SCRIPTS` を、`__file__` から求める。`test_guard_note.sh` が、`test_guard.py` の実際のパスを出す。
- **README:** 配布先の表に「またはプロジェクトの `.claude/`」、「2-2」に `<Skill群>` の説明、「5. 配布」を、「5-1 ホームへ」「5-2 プロジェクトのリポジトリへ (チームで共有)」「5-3 版と警告」に分けた。`docs/USAGE.md` に一言。
- テスト: `tests/skill_paths_test.sh` (新規、8 件)。`convert_utf8_bom_test.sh`・`new_solution_winforms_test.sh` の期待のパスを `.claude/...` に更新。固定のパスを入れ直すと、4 件が失敗することを確認 (変異テスト)。
- 契約の変更なし。ホスト側の変更なし。`claude-spec-workflow` v1.5.0 も、同じ書き方に直した (同じ `skills/` フォルダに配ることが、前提)。DESIGN 4.79。**配布が要る** (`install/install.sh`)。
- **取り下げた案:** `install.sh` が、コピーのときに、パスを置換する (「バイトを変えずにコピー」を、やめる必要があるため)。

## [2.57.1] 2026-11-06 (文書: README.md の整理)

- **README.md を、読みやすく整理し直した (記録の変更。ユーザーの指示。内容の削除はしていない):**
  - 1 行が長い箇条書き (最長 545 → 216 文字、150 文字超の行 32 → 11) を、サブ項目に分けた。
  - 冒頭に、「まず読む」(`docs/USAGE.md`) と、目次を足した。
  - 「1. フォルダの構成」を、表 (フォルダ / 内容 / 配布先) にした。
  - 「2. Skill」に、**13 の Skill の早見表** (Skill / 起動 / ひとこと。短いセルだけ) を足し、各 Skill を、見出し + サブ項目 (用途・引数・スクリプト) にした。`静的検査` の節にあった、静的検査でないもの (`fix-policy.md`、`add_ui_host.py`) を、それぞれ、ビルドとテストの節、`/add-project` の節へ移した。
  - 旧「3. 規約」「4. ひな形」「5. 道具」を、「3. 規約・ひな形・道具」にまとめた (規約は、表)。節の番号を、12 から 10 に減らした。
  - **古かった記述を直した:** 規約の数 (4 → 5)、版の不一致の警告 (v2.56.0 の `HOST_VERSION` に合わせて、「ウォッチャーが、ホスト側が最後に変わった版より古いときだけ」)、`tests/` の一覧 (抜けていた `add_project_skill`・`add_reference`・`add_ui_host`・`usage_guide`・`fix_policy` を足し、分類の表にした)、`/add-project` の流れ (番号つき)、`audit` と `mutation-check.md`。
- テストは変更なし。`usage_guide_test.sh` と `rules_split_test.sh` (README を参照するもの) が通ることを確認した。Skill・スクリプト・ホスト側の変更なし (配布は、要らない)。

## [2.57.0] 2026-11-06 (テストの中身の点検 `test_guard.py audit` と、変異の確認)

- 他チームの運用ドラフトの、「テストが、形だけでなく、不具合を捕まえる中身を持つか」の点検から。
- **`test_guard.py audit <dir>` (新規のモード):** 基準を使わず、空洞なテストを、静的に探す。TQ001 error (アサーションがない。例外を期待するものを除く)、TQ002 error (常に成功する)、TQ003 warning (すべて「等しくない」「null でない」だけ)、TQ004 review (強いアサーションが、すべて、リテラルなしで、呼び出しが 2 つ以上)、TQ011 review (ヘルパーだけ)。`[TestCategory("Preview")]` の目視確認のテストは、対象外。終了コードは、`check` と同じ (error = 1)。
- **`skills/build-test-loop/references/mutation-check.md` (新規):** 形の検査と、**変異の確認** (中心の項目 1〜3 件について、実装をわざと 1 か所壊し、テストが落ちることを確かめる。ユーザーの了承、バックアップ、必ず元に戻す、`cmp`、上限 3 件、中断のときも先に戻す、生き残ったときは、テストの穴として報告)。
- `build-test-loop` / `cpp-test-first` / `csharp-test-first` の SKILL.md: Green のあと、報告の前に、`audit` を実行し、中心の項目は、変異の確認、を案内。確認していないときは、「変異の確認は、していない」と報告する。README に追記。
- テスト: `tests/test_guard_test.sh` に、audit の 13 件 (113 件。健全なテストで誤検出がない、TQ001〜TQ011 を C++ と C# で検出、例外を期待するテストと Preview は対象外、何も書かない、終了コード、文書の整合)。`Preview` の対象外を外すと、2 件が失敗することを確認 (変異テスト)。
- 変異の確認は、**自動化しない** (戻し忘れの危険。DESIGN 4.78)。契約の変更なし。ホスト側の変更なし (Skill とスクリプトの配布でよい)。DESIGN 4.78。

## [2.56.1] 2026-11-06 (文書: 利用ガイド `docs/USAGE.md`)

- 他チームの運用ドラフト (`spec-dev-template` 利用ガイド) との比較から、**使う人向けの案内**を足した。
- **`docs/USAGE.md` (新規):** (1) **どのコマンドを打つか** (判断フロー: ソリューションがあるか → 何をしたいか)。(2) **承認と差し戻しの言い方** (承認は、はっきりした肯定の返事だけ。ほかの質問への答えや、案への修正は、承認にならない。直す点は具体的に。確認の依頼に「進めてよい」を混ぜない。v2.55.1 の SKILL と同じ規則)。(3) **困ったとき** (使うときに迷う点の表。ウォッチャーの細かい症状は、`host-tools/README.md` の「7. トラブルシューティング」へ)。
- `README.md`: 冒頭と、文書の一覧 (9.) から `docs/USAGE.md` へ案内。
- テスト: `tests/usage_guide_test.sh` (10 件。USAGE.md が、すべての Skill に触れている、スラッシュ専用の Skill が載っている、3 つの節、承認の規則、README の導線、形式)。Skill の名前を消すと失敗することを確認。
- Skill・スクリプト・ホスト側の変更なし (配布は、要らない)。

## [2.56.0] 2026-11-05 (版の不一致の警告を、ホスト側が古いときだけにする。`HOST_VERSION`)

- **きっかけ:** Skill だけを配布すると、ホスト側のファイルが変わっていなくても、ウォッチャーの版が Skill の版より古いので、「版の不一致」の警告 (NOTE) が、毎回、出た。
- **追加:** `host-tools/HOST_VERSION` (1 行。ホスト側を最後に変えたときの版。いま 2.51.2)。`install.sh` が、各 Skill に `HOST_VERSION` を置く (リポジトリには置かない)。`skills/build-test-loop/scripts/harness_note.sh`: ウォッチャーの版が `HOST_VERSION` より**古いときだけ**、警告を出す (「ホスト側は、<版> 以上が必要」)。`HOST_VERSION` がない配布は、これまでと同じ (Skill の版と比べる)。
- **ホスト側を変えたら、`HOST_VERSION` をその版に上げる** (`host-tools/README.md` に追記)。
- テスト: `tests/harness_note_test.sh` に 6 件 (30 件。版の形式、各 Skill への配置、等しい・新しいときは警告なし、古いときは警告、`HOST_VERSION` なしの配布は従来どおり)。`harness_note.sh` の直しを外すと 3 件が失敗することを確認 (変異テスト)。
- 契約の変更なし (警告だけ。終了コードは 0 のまま)。ホスト側の変更なし (ウォッチャーの再配布は要らない)。DESIGN 4.77。

## [2.55.1] 2026-11-05 (`/add-project` の SKILL: 承認の取り違え、一部だけ同一の切り出し、質問のツールの失敗。実機の確認 CUT-A・CUT-B で発見)

- **`skills/add-project/SKILL.md`:** (1) **承認は、はっきりした肯定の返事だけ。** 案への質問・修正や、ほかの質問への答え (例: 「参照する層: LogicLayer」) は、承認ではない。案を直して、もう一度、承認を求める (別の質問への答えを承認として、削除まで進めた)。(2) **切り出しで、同一でないファイルが 1 つでもあれば、どのファイルも削除せず**、止まって聞く (一部だけ削除しない)。選択肢は、層へ移す / 名前を変える / 残して中止する。**利用者の編集を捨てて上書きする選択肢は、出さない。** (3) 質問のツールが失敗したときも、既定の名前で黙って進まず、チャットで名前を聞く。(4) ViewModel の層を作ったとき、`CLAUDE.md` の「アプリの構成」の行と「ViewModel 層を作っていない」の行も直す。
- テスト: `tests/add_project_skill_test.sh` に 4 件 (60 件)。記述を外すと失敗することを確認 (変異テスト)。
- 実機の確認 CUT-A ✔・CUT-B ✔ (中心) を、`TEST-PLAN` 2-31 に記録 (別のブランチ)。
- 契約の変更なし。スクリプトの変更なし。ホスト側の変更なし (Skill の配布でよい)。DESIGN 4.76。

## [2.55.0] 2026-11-05 (`/add-project`: 切り出し、「その他」の層の使う側、質問の順。実機の確認 AP4・AR4 で発見)

- **`skills/add-project/SKILL.md`:** (1) **切り出し** (アプリの中に、新しい層と同じ名前のフォルダがあるとき。例: WPF の `ViewModels/`): 名前空間の衝突を検出し、削除するファイルと書き換えるファイルを、範囲外の変更として案に書く。削除の前に、`diff` で同一かを確かめ、同一でなければ、削除せず止まる。手順 3 の「変わるのは…だけ」の例外に追加。(2) 「その他」の層の使う側の既定は、メイン。(3) 層を足すときの質問の順 (名前 → 役割 → 種類 → `--uses` → テスト → 使う側)。名前を聞かずに既定の名前で案を出さない。(4) 「追加した層」の行の名前は、`` ` `` で囲まない。
- **`skills/add-project/scripts/solution_state.py`:** 役割が `other` の層も、参照されていなければ、`SUGGEST_REF` (メイン -> その層) を出す。「追加した層」の行の検出が、名前を `` ` `` で囲んだ行にも効く。
- テスト: `tests/add_project_skill_test.sh` に 7 件 (56 件。`other` の層の `SUGGEST_REF`・参照後に消える、`` ` `` で囲んだ行の検出、SKILL の記述 4 件)。`solution_state.py` の直しを外すと 2 件が失敗することを確認 (変異テスト)。
- `tests/add_reference_test.sh` の 1 件の期待を更新 (役割が `other` の `ReportLib` は、足す前に、`SUGGEST_REF: Wpf -> ReportLib` を出す。これまでは出なかった)。
- 実機の確認 AP4 (`ViewModels` の層、切り出し)・AR4 (`ReportLib` の参照、.NET) ✔ を、`TEST-PLAN` 2-31・2-32 に記録 (別のブランチ)。
- 契約の変更なし。ホスト側の変更なし (Skill の配布でよい)。DESIGN 4.75。

## [2.54.0] 2026-11-05 (`- 層:` の「役割:名前」で、名前に役割の語がない層の役割を決める。実機の確認 AR3 で発見)

- **不具合:** 層のないソリューションに、ロジックとして `ExtLayer` を足すと、`CLAUDE.md` の `- 層:` は `なし` のまま、`solution_state.py` の役割は `other` になった (名前の語からしか判定せず、手順 6 が「その他」の層を `- 層:` に書かないため、選んだ役割が残らなかった)。`add_reference.py` の向きの検査と `mfc-check` の層の検査が、効かなかった。
- **修正:** `solution_state.py`: `- 層:` の `data|logic|viewmodel|ui` の `役割:名前` を、名前の判定より優先する (`explicit_roles`)。`add_reference.py` も、同じ関数を通す。`mfc_check.py`: `CLAUDE.md` の同じ行を読み、`--logic` / `--data` / `--ui` と同じ働きにする (`claude_layer_roles`)。`skills/add-project/SKILL.md` の手順 6: 名前に役割の語がない層も、選ばれた役割で `logic:ExtLayer` の形で書く。行が `なし` なら、置き換える。`skills/mfc-check/SKILL.md` に、自動で読むことを追記。
- テスト: `tests/add_project_skill_test.sh` に 5 件 (49 件。名前に語のない層は `other`、明示すると `logic`、向きの検査が従う、`mfc_check.py` が読む、SKILL の記述)。修正を外すと 3 件が失敗することを確認 (変異テスト)。
- 契約の変更なし (`CLAUDE.md` の `役割:名前` の形は、`new_solution.py` が、すでに使う)。ホスト側の変更なし (Skill の配布でよい)。DESIGN 4.74。

## [2.53.4] 2026-11-05 (修正: `ViewModel` を含む名前を、画面を持つ層としない。実機の確認 AR5 で発見)

- **不具合:** `mfc_check.py` と `add_ui_host.py` は、名前に `View` を含む層 (例: `ReportViewModel`) を、画面を持つ層 (UI DLL) とした。`solution_state.py` は `viewmodel` を先に判定して ViewModel の役割とする。そのため、`ViewModel` を含む名前の C++ の層は、`mfc-check` の LAY001 (ライブラリへの GUI の混入) の検査から外れていた。
- **修正:** `mfc_check.py` の `is_ui_name` と、`add_ui_host.py` の名前の NOTE の判定で、名前に `viewmodel` を含むものは、画面の層としない (`solution_state.py` と同じ規則)。
- テスト: `tests/mfc_check_test.sh` に 1 件 (97 件)、`tests/add_ui_host_test.sh` に 1 件 (36 件)。修正を外すと失敗することを確認 (変異テスト)。
- 契約の変更なし。ホスト側の変更なし (Skill のスクリプトだけの配布でよい)。DESIGN 4.73。

## [2.53.3] 2026-11-05 (`/add-project` の SKILL: 質問と `ui-host` の書き方。実機の確認 AP5・AR5 ✔)

- 実機の確認 AP5 (データ層が `--uses LogicLayer`)・AR5 (ロジック層への逆向きの参照) は ✔。向きの違反を案の前に指摘して止まり、何も書かない。`add_reference.py` も `rc=2` で断る。
- **`skills/add-project/SKILL.md`:** (1) 質問のツールは、選択肢が 2 つ以上のときだけ使う。自由入力は、チャットの文章で聞く (質問のツールの失敗が 3 回)。(2) C++ の層の役割の選択肢は、データ / ロジック / 画面 (UI) / その他。画面 (UI) は `ui-host` の流れへ。ViewModel の役割は .NET だけ。(3) 「やめる」と「進める」を、1 つの選択肢に混ぜない。(4) 手順 3 の「変わるのは…だけ」に、`ui-host` の例外 (ロジック層の `Greeting.h/.cpp` と、そのテストの `TestGreeting.cpp`、その `.vcxproj` / `.filters`) を追加。
- 契約の変更なし。ホスト側の変更なし (Skill だけの配布でよい)。

## [2.53.2] 2026-11-05 (`/add-project`: 選択肢が 1 つのときの質問)

- 実機の確認 AP2・AP3b で、`/add-project` が、選択肢が 1 つだけの質問 (例: テストを後付けできる層が `DataLayer3` だけ) を、質問のツールで出して、`Invalid tool parameters` で失敗した (そのあと、案の提示に進めたので、支障はなかった)。
- **修正 (`skills/add-project/SKILL.md` の手順 2):** 選択肢が 1 つしかないときは、質問のツールを呼ばず、その 1 つで進める案を、手順 3 の案の中で示して、承認を得る。
- 実機の確認 AP3b ✔ (v2.53.1 の修正が効いた。`TEST-PLAN` 2-31)。
- 契約の変更なし。ホスト側の変更なし (Skill だけの配布でよい)。

## [2.53.1] 2026-11-05 (修正: テストを後付けしたとき、`CLAUDE.md` の「追加した層」の行の「テストなし」が残る)

- **不具合 (実機の確認 AP3 で発見):** 層を足したとき、層の表がない `CLAUDE.md` には、「- 追加した層: DataLayer2 (dll)。データ役割。テストなし。…」の行を足す。のちに `/add-project tests` でテストを後付けしても、この行は「テストなし」のまま残った (手順 6 は、`- テスト:` の行しか直さず、`solution_state.py` も、この行の中身を検出できなかった)。
- **修正 (`skills/add-project/SKILL.md` の手順 6):** 「追加した層」の行 (層の表があれば、その行の「テスト」の列) に、**テストの有無を必ず書く**。**テストを後付けしたときは、その層の行の「テストなし」を、`テストあり (<名前>Test)` に直す。**
- **検出 (`skills/add-project/scripts/solution_state.py`):** 「- 追加した層: <名前> ...」の行が「テストなし」なのに、その層にテストがある (または逆) とき、`MISMATCH` を出す。存在しない層の行は、無視する。実物 (`CSharpTF/mfcdlg`) に実行して、`DataLayer2` の古い行が検出されることを確認した。
- テスト: `tests/add_project_skill_test.sh` に 5 件 (テストのない層は食い違いでない、後付け後の「テストなし」は `MISMATCH`、直すと消える、存在しない層の行は無視、SKILL.md の記述) を追加 (40 件)。変異テスト (検出を外す) で、失敗することを確認。
- 契約 (ミューテックス名・フラグ・結果ファイル・終了コード) の変更なし。ホスト側の変更なし (Skill だけの配布でよい)。

## [2.53.0] 2026-11-04 (機能追加: 使う側から新しい層への参照の追加 `add_reference.py`。`/add-project` の第 2 段)

- **`skills/add-project/scripts/add_reference.py` (新規):** `--from <使う側> --to <使われる側>` で、使う側のプロジェクトに参照を足す。**C++:** `ProjectReference` (`<Project>{GUID}</Project>` つき) と、全構成のインクルードパス (使われる側と、それが推移的に参照している層。テスト exe と同じ形)。**.NET:** `ProjectReference` を 1 行 (既存の並びの字下げに合わせる。なければ ItemGroup ごと)。`--include-only` (C++ だけ): パスだけ (ヘッダだけを使う層)。`--dry-run`。
- **断る (何も書かない。終了コード 2):** 自分自身、存在しない、言語が違う (C++ と C#)、UI テストのプロジェクト、テストのプロジェクトを参照、**層の向きの違反** (下の層から上の層)、**循環**、**MFC 拡張 DLL を、`UseOfMfc` のない使う側から参照する** (`mfc-check` の DLL008 を、書く前に検査)。すでにある参照は、終了コード 3 (冪等)。
- BOM と改行コードを保ち、対象のプロジェクトファイル 1 つだけを書き換える。
- **`/add-project` の手順 3・5:** 手順 3 の案に、参照の案 (使う側 → 新しい層。規則は `SUGGEST_REF` と同じ: 新しい層の役割のすぐ上の層、なければメイン) を含め、1 回の承認で、手順 5 で `add_reference.py` により足す (「案内だけ」を廃止)。足したあと、`solution_state.py` で `SUGGEST_REF` / `REF_ISSUES` が残らないことを確認する。
- テスト: `tests/add_reference_test.sh` (32 件。生成した C++ / MFC 拡張 DLL / WPF のソリューションで、XML・BOM・CRLF・GUID・全構成のインクルードパス・変わるファイルが 1 つだけ・冪等・各種の断り・`mfc-check` の error 0)。`tests/add_project_skill_test.sh` (35 件) に、SKILL.md の参照の記述を追加。変異テスト (循環の検査を外す、向きの検査を外す) で、失敗することを確認。
- 契約 (ミューテックス名・フラグ・結果ファイル・終了コード) の変更なし。ホスト側の変更なし (Skill だけの配布でよい)。
- **実機は未確認:** コンパイル・リンク・起動 (TEST-PLAN 2-32 の AR1〜AR5)。

## [2.52.0] 2026-11-04 (機能追加: プロジェクトを足す入口 `/add-project`、ソリューションの現状を読む `solution_state.py`)

- **`skills/add-project/SKILL.md` (新規。スラッシュコマンドだけで起動):** すでにあるソリューション (C++ / .NET) に、プロジェクトを足していく流れ。**現状を読む → 何を足すか質問 → 案 (`--dry-run`) を示して承認 (必ず止まる) → 既存のスクリプトで作る → 足りない参照の案内 → `CLAUDE.md` を合わせる → ビルド・テスト・静的検査で確かめる → 報告。** 足せるもの: 層 (C++ は DLL / 静的ライブラリ / MFC 拡張・標準 DLL、.NET は lib / data / logic / viewmodel) とそのテスト、画面を持つ DLL + 画面ホスト (C++)、テストの後付け、UI テストの後付け。作るのは、既存の `add_layer.py` / `add_project.py` / `add_ui_host.py` / `new_solution.py` (プロジェクトファイルの手書きはしない)。
- **`skills/add-project/scripts/solution_state.py` (新規。読み取りだけ):** 種類 (cpp / dotnet / mixed)、メイン、各プロジェクトの種類・役割・テスト・参照、`CLAUDE.md` との食い違い (`MISMATCH`)、層の参照の向きの違反 (`REF_ISSUES`)、参照されていない層と、参照するのが自然な使う側 (`SUGGEST_REF`)、足せるもの (`ADDABLE`、dry-run の例つき) を出す。`ViewModels` を、画面の層と取り違えない。
- **`CLAUDE.md` の更新:** `- 層:`、層の表、`- テスト:` の 3 か所だけ (書いてある層は、消さない)。`add_layer.py` / `add_project.py` が更新しなかった部分。
- **参照 (使う側 → 新しい層):** この版は、**案内だけ** (報告に `SUGGEST_REF`)。生成は、v2.53.0 (`add_reference.py`) の予定。
- `cpp-test-first` の `DLL-LAYOUT.md`、`csharp-test-first` の `PROJECT-LAYOUT.md`、`new-solution` の SKILL.md から、`/add-project` を案内。
- テスト: `tests/add_project_skill_test.sh` (32 件)。生成したソリューション 10 種 (MFC ダイアログ、テストなし、MFC 拡張・標準 DLL、画面ホスト、向きの違反、CLAUDE.md の食い違い、WPF、WinForms、C# クラスライブラリ、エラーの終了コード) で、出力を検証。変異テスト (`ViewModels` の役割の判定順を入れ替える) で、失敗することを確認。
- 契約 (ミューテックス名・フラグ・結果ファイル・終了コード) の変更なし。ホスト側の変更なし (Skill だけの配布でよい)。

## [2.51.2] 2026-11-04 (修正: `TargetPath` の問い合わせに `SolutionDir` を渡す)

- **不具合 (実機の確認 OD2b で発見):** v2.51.1 でも、`OutDir` を変えたテスト (`LogicLayerTest`) は、見つからなかった (`1 passed (DataLayerTest 1)`)。`out\bin\Debug\LogicLayerTest.exe` は、できていた。**原因 (実機の MSBuild の出力で確認):** `.vcxproj` を単体で MSBuild に渡すと、`SolutionDir` が空になり、`OutDir` が `$(SolutionDir)out\bin\...` のプロジェクトの `TargetPath` が、プロジェクトの下の別の場所 (`LogicLayerTest\out\bin\Debug\LogicLayerTest.exe`) を指す。`-p:SolutionDir=<ソリューション>\` を渡すと、exe がある `UiHostCheck\out\bin\Debug\LogicLayerTest.exe` になる。
- **修正 (`host-tools/lib/tests.ps1`):** `MSBuild -getProperty:TargetPath` に、`-p:SolutionDir=<ソリューションフォルダ>\` を渡す。
- 確認: OD2b は不合格 → 修正。OD2c は未実施。

## [2.51.1] 2026-11-04 (修正: 一部のテストだけ `OutDir` を変えたとき、そのテストを黙って飛ばしていた (v2.50.0 の `TargetPath` の探し直し))

- **不具合 (実機の確認 OD2 で発見):** `Find-TestExes` は、既定の出力先 (`<ソリューション>\<プラットフォーム>\<構成>\`) で、テスト exe が 1 つでも見つかると、そこで終わり、`TargetPath` の探し直しを呼ばなかった。`LogicLayerTest` だけ `OutDir` を変え、`DataLayerTest` が既定の場所に残る構成で、`DataLayerTest` の 1 件だけが実行され、**`LogicLayerTest` (3 件) が、黙って飛ばされた (結果は `PASSED`)。**
- **修正 (`host-tools/lib/tests.ps1`):** 既定の出力先で見つかった exe は、そのまま使い、**名前が `Test` / `Tests` で終わる `.vcxproj` のうち、`<プロジェクト名>.exe` が見つからなかったものだけ**、`MSBuild -getProperty:TargetPath` で探す (`Find-TestExesByTargetPath` に、見つかった exe 名を渡す)。結果は、重複なしで合わせる。**全部が既定の出力先に見つかるときは、MSBuild を呼ばない** (OD1 の構成は、v2.50.0 と同じ動作・同じ速さ)。
- 契約 (ミューテックス名・フラグ・結果ファイル・終了コード) の変更なし。ホスト側の変更なので、`install/install.sh` (引数なし) で配り、ウォッチャーを再起動する。
- 確認: OD1 ✔ (2026-11-04)。OD2 は不合格 → 修正。OD2b は未実施。

## [2.51.0] 2026-11-04 (機能追加: 画面の設計の記録 `docs/design/<画面>.md`、案の比較 (任意)。実際に使われている Skill 一式の `/design` の検討による)

- `/ui-test-first` の手順 1: **既存の設計 (`docs/design/<画面>.md`) を、先に読む** (あれば、変更する行だけを示す)。**新規で、構成が定まらないときだけ、2〜3 案を、部品の一覧と文字の配置図で比べる** (任意。画像・外部のツールは使わない)。
- **承認のあとに、設計を `docs/design/<画面>.md` に保存する** (選んだ案、部品、操作と期待、守る規則 ID、選ばなかった案と理由、変更履歴)。承認のゲートは、1 回のまま。
- `ui-design-review` の「画面を作る前」に、設計の記録の置き場所を 1 行追加。
- **取り入れなかったもの:** `/design` という Skill の新設 (Claude Design / frontend-design / Figma は Web 向けで、WinForms / WPF / MFC に合わない。点検は `ui-design-review` が持つ)、design-reviewer。
- 契約 (ファイル名・結果の値・終了コード) の変更なし。`claude-spec-workflow` v1.1.0 の `/add-feature` が、この記録を読む。

## [2.50.0] 2026-11-04 (機能追加: テスト exe を TargetPath で探す (ホスト側)、修正の方針 (`fix-policy.md`)。他部署の引き継ぎ資料 (`CLAUDE_HANDOFF.md`) の検討による。ホスト側と Skill 側。ホスト側は実機で未確認)

- **ホスト側 (`host-tools/lib/tests.ps1`): テスト exe を、MSBuild の `TargetPath` で、探し直す。** 既定の出力先 (`<ソリューション>\<プラットフォーム>\<構成>\`) に、`*Test.exe` が**見つからなかったときだけ**、名前が `Test` / `Tests` で終わる `.vcxproj` ごとに、`MSBuild -getProperty:TargetPath` で、実際の出力先を取る (`OutDir` を変えた既存のプロジェクトのため)。MSBuild は、vswhere で探す (`Get-MSBuildExe`)。`-getProperty` が使えない古い MSBuild や、失敗したときは、空を返す (従来どおり、「見つからない」)。**既定の出力先に見つかったときの動作は、変えない。**
- **`skills/build-test-loop/references/fix-policy.md` を追加 (`auto-build` / `build-test-loop` 共通):**
  1. **修正の前の確認:** 最初の修正の前に、1 回、`git status --short` と `git diff --stat` (読み取りだけ)。自分が編集していないファイルの未コミットの変更は、ユーザーの変更なので触らない。**修正の対象と重なるなら、修正せずに停止して報告する** (質問はしない)。
  2. **ビルドエラー:** 直してよいものと、停止して報告するもの (ツールの不足、パッケージの不足、署名・権限、プロジェクトファイルの大幅な変更、ABI・公開 API への影響、要件が曖昧、同じエラーが 2 回、未コミットの変更との競合)。
  3. **警告の方針:** `ignore` / `report` (既定) / `fix` (依頼で指定)。`fix` でも直してよいのは、安全なものだけ (未使用のローカル変数、明白な型変換、代替が明白な非推奨 API)。ABI・外部ライブラリ・生成コード・意図が不明なものは報告のみ。抑制で通すのは禁止 (従来のルール 8)。
  4. **テスト失敗:** 直してよいものと、停止して報告するもの (仕様が不明、フォーカス・DPI・ロケール・タイムゾーン・OS の状態に依存、フレーク、外部依存、非同期の競合、クラッシュ、修正後も 2 回続けて失敗)。削除・無効化・アサーションを弱めるのは、従来どおり禁止 (`test_guard.py`)。
  5. **完了報告の項目:** 環境・実行・修正・警告・ログ・停止したとき。成功だけなら 1〜2 行のまま。
- `auto-build` の SKILL.md (ループのルール 10、報告) と、`build-test-loop` の SKILL.md (止めどき 6) から、`fix-policy.md` を参照する。
- **検討して、採用しなかったもの (資料 `CLAUDE_HANDOFF.md`):** WSL から `cmd.exe` を直接呼ぶ方式 (サンドボックスが実行できない。ウォッチャー方式のまま)、Python の排除 (このリポジトリの生成・検査は Python)、`devenv.com`、Preview 版の VS (`VC_INCLUDE_PRERELEASE`。必要になったら)、環境変数による設定、ソリューションの順位付け、ZIP。**すでに満たしていたもの:** vswhere による VS の検出、リビルド・クリーン、`build.log` / `errors.log` / `warnings.log`、修正の上限 (5 回)、テストの改変の禁止 (`test_guard.py`)。
- テスト: `host_tools_static_test.sh` (+3 件: フォールバックの位置・内容、`Get-MSBuildExe`)、`fix_policy_test.sh` (12 件)。壊すと失敗することも確認した。DESIGN 4.66、TEST-PLAN 2-30。
- **実機で未確認 (TEST-PLAN 2-30 の OD1・OD2):** `-getProperty:TargetPath` が、実機の MSBuild (VS 18) で、期待どおりの値を返すこと。**Linux では、PowerShell を実行できない (静的テストのみ)。**

## [2.49.0] 2026-11-04 (機能追加: 画面を持つ DLL の、画面ホストと UI テスト (`add_ui_host.py`)。既存の動作・契約の変更なし。Skill の再配置が必要)

- **`cpp-test-first/scripts/add_ui_host.py` を追加:** 既存の C++ のソリューションに、**画面を持つ MFC の DLL (UI DLL)** と、**その画面を開くだけの exe (画面ホスト)** と、UI テスト (FlaUI) を足す。DLL は単体で起動できないので、UI テストは、ホストの exe を起動する (呼び出す exe がない構成や、画面を DLL が提供する構成のため)。
  - **UI DLL:** 標準 DLL (既定。`--kind mfc-std-dll`) か拡張 DLL (`mfc-ext-dll`)。サンプルのダイアログ `GreetingDialog` (名前 → 挨拶 → クリア)、`.rc`、`Resource.h` (ID は 3000 台)。標準 DLL の公開関数 `ShowGreetingDialog(HWND)` は、先頭で `AFX_MANAGE_STATE`。拡張 DLL は `AFX_EXT_CLASS`。**DLL に `.rc` を作るのは、初めて** (これまで、DLL の `.rc` は、作らない方針だった。画面を持つ DLL だけ、作る)。
  - **画面ホスト:** ダイアログが、そのまま、メインウィンドウになる。**標準 DLL のホストは、MFC なしの Win32 exe** (標準 DLL が、どの exe からも使えることの確認)。**拡張 DLL のホストは、MFC の exe (`UseOfMfc=Dynamic`)**。
  - **ViewModel 相当 (ロジック層の `Greeting`):** 画面に依存しない `MakeGreeting` を、ロジック層に足し、ダイアログが呼ぶ。ロジック層のテストに、単体テスト (`TestGreeting.cpp`) も足す。ロジック層は、名前に `Logic` を含む DLL を探す (`--logic` で指定、`none` で足さない)。ロジック層が MFC 標準 DLL のときは、`MakeGreeting` の先頭に `AFX_MANAGE_STATE` を入れる。ロジック層がなければ、ダイアログの中に書く (NOTE)。
  - **UI テスト:** `add_ui_tests.py --app <ホスト>` で `<ホスト>.UITests` を作り、`GreetingDialogUiTests.cs` (開いたとき・名前を入れたとき・クリアしたとき) を足す。部品は、コントロール ID の数値 (`"3002"` など) で探す。`CLAUDE.md` にも、節を足す。
- **`mfc-check`:** **名前に `Ui` / `View` / `Dialog` の語を含む DLL (または `--ui <名前>`) を、「画面を持つ層」として扱う。** ライブラリの GUI の使用 (LAY001 / LAY002) を指摘しない。層の向き (LAY003) は、メイン → 画面を持つ DLL → ロジック → データ (ロジック・データから画面、画面からメインへの参照は、error)。
- **既存の動作は、変えない:** `/new-solution` の層 (ロジック・データ)、`add_layer.py` の出力は、変更なし。
- テスト: `add_ui_host_test.sh` (35 件。標準 DLL・拡張 DLL・ロジックなし・`--logic none`・ロジックが標準 DLL・名前の NOTE・不正な引数・2 回目の rc=3。生成した一式が、`mfc-check` で、error 0 / warning 0)、`mfc_check_test.sh` (+5 件: 画面を持つ層)。生成側と検査を壊すと、テストが失敗することも確認した。DESIGN 4.65、TEST-PLAN 2-29。
- **実機で確認 (2026-11-04、TEST-PLAN 2-29。`UiHostCheck` (標準 DLL)・`UiHostExt` (拡張 DLL)):** 生成 ✔、ビルド `SUCCESS` ✔、単体テスト `PASSED` (4 件。`GreetingTest` を含む) ✔、**UI テスト `PASSED` (3 件。標準 DLL・拡張 DLL の両方)** ✔。ダイアログが DLL のリソースから開き、MFC の静的テキストの UIA の `Name` を読めた。**未確認 (任意):** UH4 (目視)。

## [2.48.0] 2026-11-04 (機能追加: `mfc-check` に、MFC の DLL の設定の検査 (DLL001〜DLL008)。既存の検査の出力・終了コードは変えない。Skill の再配置が必要)

- **`mfc-check` が、MFC の拡張 DLL・標準 DLL の、「コンパイルは通るが、実行時に壊れる」設定の食い違いを検出する** (v2.45.0 / v2.46.0 で、見送っていた件)。`.vcxproj` の `UseOfMfc` と `PreprocessorDefinitions` (構成ごと) と、ソースから判定する。
  - **error:** DLL001 (`_USRDLL` と `_AFXEXT` の併用)、DLL002 (拡張 DLL で `UseOfMfc` が `Dynamic` でない)、DLL005 (拡張 DLL に `AfxInitExtensionModule` がない)、DLL008 (拡張 DLL を参照する exe / DLL の `UseOfMfc` が `Dynamic` でない。MFC なしの exe も)。
  - **warning:** DLL003 (`UseOfMfc` が有効だが `_USRDLL` も `_AFXEXT` もない)、DLL004 (標準 DLL に `CWinApp` 派生・`theApp` がない)、DLL006 (拡張 DLL に `CDynLinkLibrary` / `AfxTermExtensionModule` がない)、DLL007 (**標準 DLL (共有 MFC) の公開関数が、先頭で `AFX_MANAGE_STATE` を呼んでいない**)。
- **既存の誤検出の修正:** MFC の DLL (拡張 DLL・標準 DLL) の層で、`afxwin.h` の include が、LAY002 の warning になっていた (拡張 DLL の `dllmain.cpp`。意図した include)。MFC の DLL では、info にした。
- **誤検出がないことの確認:** 生成した拡張 DLL・標準 DLL (`--layer-kind mfc-ext-dll` / `mfc-std-dll`) と、実物のウィザードの DLL (`MFCLibrary1`・`MFCLibrary2`) が、error 0 / warning 0。
- テスト: `mfc_check_test.sh` (+16 件: 正常な拡張 DLL・標準 DLL (共有/静的)・MFC なしの DLL が、指摘なし。各コードの検出。検査を壊すと、テストが失敗することも確認した)。`SKILL.md` に、表と限界を追記。DESIGN 4.64、TEST-PLAN 2-28。
- **限界:** プロパティシート (`.props`) で定義した `_AFXEXT` などは、読まない。DLL007 は、自由関数だけ (クラスのメンバー関数、`.def` でのエクスポートは、対象外)。

## [2.47.0] 2026-11-04 (規約の分割: C++ の共通と MFC 固有。生成物の `CLAUDE.md` が変わる。`install.sh --rules-only` と Skill の再配置が必要)

- **`rules/mfc-cpp.md` (163 行) を、`rules/cpp-common.md` (C++ の共通) と、`rules/mfc-cpp.md` (MFC 固有) に分けた** (v2.41.0 で「最初の MFC 以外の C++ プロジェクトが来たら」と見送っていた件。`--type win32` / `console` / `dll` / `lib` が、MFC の規約を読み込んでいた)。
  - **`cpp-common.md`:** 言語・ビルド、ファイルの形式、書式、コメント、命名、`override`、`::` を付ける Win32 API の呼び出し、ポインタ、COM (`CComPtr`)、`std::ranges`、テンプレート、関数の大きさ、既存コードの扱い。`paths` は、従来どおり、全部の C++ のファイル。MFC の名前が出る例は、MFC なしの例に直した。
  - **`mfc-cpp.md`:** MFC の動的リンクと `CString`、MFC のクラスの内側での `::` (同名メンバーとの衝突)、MFC が寿命を決めるオブジェクトの扱い、MFC のメンバーへのアクセス (`GetSafeHwnd` など)、MFC のコレクション (`CArchive`、イテレータの推奨)。**`paths` は、MFC のウィザードが作る名前 (`*Dlg` `*View` `*Doc` `MainFrm` `*Frame`) だけに絞った。** 規則の中身は、変えていない (移動と、MFC の名前の例の置き換えのみ)。
- **`/new-solution` が書く `CLAUDE.md` の「規約」の節:** `cpp-common.md` を指す。MFC のメインと、MFC の層 (`mfc-ext-dll` / `mfc-std-dll`) では、「`mfc-cpp.md` も読んでから書く」と指示する (`paths` が、ウィザードのファイル名だけなので、層の `.cpp` では自動で読み込まれないため)。それ以外 (`win32` / `console` / `dll` / `lib`) は、「MFC を使わない」「`mfc-cpp.md` は適用しない」と書く (`win32` は「Win32 API と C++」と明記)。
- **生成されるコードは、変えていない** (`--type win32` は、これまでも MFC なし。`UseOfMfc`・`afx` がないことを、テストで固定した)。
- **注意 (動作の変化):** 既存のプロジェクトの `CLAUDE.md` は、変わらない。MFC のプロジェクトで、ウィザード以外のファイル名の `.cpp` を、MFC の規約なしで編集する場合は、`CLAUDE.md` に、「`~/.claude/rules/mfc-cpp.md` も読む」の 1 行を足すとよい。
- テスト: `rules_split_test.sh` (共通と MFC 固有の分離、`paths`、MFC 固有の規則が共通に混ざらないこと、配布)、`new_solution_test.sh` (+6 件: win32 の MFC なし、`CLAUDE.md` の案内 4 種類)、`convert_utf8_bom_test.sh` (参照先を `cpp-common.md` に)。DESIGN 4.63、TEST-PLAN 2-27。

## [2.46.0] 2026-11-04 (機能追加: MFC 標準 DLL の生成。既定の動作・契約の変更なし。Skill の再配置が必要)

- **`add_layer.py --kind mfc-std-dll` と `new_solution.py --layer-kind mfc-std-dll` (仕様書の「層の種類: mfc-std-dll」も) で、MFC 標準 DLL (Regular DLL。共有 MFC) を生成できるようにした (ユーザーの決定。名前は `mfc-std-dll`、リンク方式は共有 MFC のみ)。**
  - **実物 (`MFCLibrary2`。Visual Studio の「MFC DLL」ウィザードの標準 DLL) を読んで、設定を合わせた:** `UseOfMfc=Dynamic`、`_USRDLL` (`_AFXEXT` なし)、`pch.h` (Use) / `pch.cpp` (Create)、`C<Name>App : public CWinApp` とグローバルな `theApp` (`<Name>.h` / `.cpp`。`dllmain.cpp` は作らない)、`framework.h` / `targetver.h`。全ファイル BOM 付き UTF-8 + CRLF。
  - **エクスポート関数の先頭に `AFX_MANAGE_STATE(AfxGetStaticModuleState());`** (共有 MFC のとき必須。ビルド確認用の関数に入れた。`Api.h` と `CLAUDE.md` にも注意を書く)。MFC のオブジェクトを DLL の境界で受け渡さない注意も書く。
  - **テスト exe は MFC なし** (標準 DLL は、MFC を自分で読み込む。`--tests-only` も同じ)。**メインは何でもよい** (拡張 DLL と違い、MFC なしの exe からも使える。`console` + 標準 DLL の層も作れる)。
  - **ウィザードとの違い (意図的。拡張 DLL と同じ):** `.def`、`.rc` / `.rc2`、`Resource.h`、x86 の構成は作らない。静的リンクは、選べない。
  - 既定 (`--kind dll`) と、拡張 DLL (`--kind mfc-ext-dll`) の出力は、変えていない (テストで確認)。
- `DLL-LAYOUT.md` (「MFC 標準 DLL を作るとき」を追加)、`new-solution/SKILL.md`、README を更新。
- テスト: `add_layer_test.sh` (+12 件: 設定の各項目、`AFX_MANAGE_STATE` が最初の文であること、BOM + CRLF、テスト exe が MFC なし、`--tests-only`、拡張 DLL の不変)、`new_solution_test.sh` (+7 件: 層・テスト・`CLAUDE.md`、`console` + 標準 DLL)。生成側を壊すと、テストが失敗することも確認した。
- **実機で確認 (2026-11-04、TEST-PLAN 2-26、`MfcStdCheck`):** SD1 生成 ✔、SD2 ビルド `SUCCESS` ✔、SD3 `PASSED` (tests: 2 passed)。MFC なしのコンソールのテスト exe が、標準 DLL (共有 MFC) をロードして通った。SD4 は、実物 `MFCLibrary2.vcxproj` との静的比較 ✔ (違いは意図的な `LOGICLAYER_EXPORTS` のみ)。**未確認 (任意):** Visual Studio のプロパティページ、`AFX_MANAGE_STATE` の挙動の確認。

## [2.45.0] 2026-11-04 (機能追加: MFC 拡張 DLL の生成。既定の動作・契約の変更なし。Skill の再配置が必要)

- **`add_layer.py --kind mfc-ext-dll` と `new_solution.py --layer-kind mfc-ext-dll` (仕様書の「層の種類: mfc-ext-dll」も) で、MFC 拡張 DLL を生成できるようにした (ユーザーの決定。名前は `mfc-ext-dll`)。** これまでは、常に MFC を使わない通常の DLL (`_USRDLL`) で、拡張 DLL にするには、`.vcxproj` と定型コードを、毎回、手で直していた。
  - **実物 (`MFCLibrary1`。Visual Studio の「MFC DLL」ウィザードの拡張 DLL) を読んで、設定を合わせた:** `UseOfMfc=Dynamic`、`_AFXEXT` (`_USRDLL` なし)、`pch.h` (Use) / `pch.cpp` (Create) / `dllmain.cpp` (NotUsing)、`dllmain.cpp` の定型コード (`AFX_EXTENSION_MODULE` / `AfxInitExtensionModule` / `CDynLinkLibrary` / `AfxTermExtensionModule`)、`framework.h` / `targetver.h`。全ファイル BOM 付き UTF-8 + CRLF。
  - **テスト exe も `UseOfMfc=Dynamic`** (同じ共有 MFC ランタイム。`_AFXEXT` は付けず、DPI のマニフェストも付けない)。`--tests-only` で後から足すときは、既存の DLL の `_AFXEXT` を見て同じにする。
  - **メインが MFC (`mfc` / `mfc-mdi` / `mfc-dialog`) のときだけ指定できる** (それ以外は、何も書かずに、エラー)。`CLAUDE.md` の「層と依存の向き」に、拡張 DLL の注意 (`AFX_EXT_CLASS`、`pch.h`) を書く。
  - **ウィザードとの違い (意図的):** `.def`、`.rc` / `.rc2`、`Resource.h`、x86 の構成は作らない。`framework.h` は最小限 (OLE・DB・DAO なし)。
  - 既定 (`--kind dll` / `--layer-kind` なし) の出力は、変えていない (テストで確認)。
- `DLL-LAYOUT.md` (「`add_layer.py` に拡張 DLL を生成するオプションがない」の記述を、生成の説明に置き換え)、`new-solution/SKILL.md`、README を更新。
- テスト: `add_layer_test.sh` (+13 件: 設定の各項目、BOM + CRLF、`--tests-only`、既定の不変)、`new_solution_test.sh` (+8 件: 層・テスト・`CLAUDE.md`、MFC 以外の拒否)。生成側を壊すと、テストが失敗することも確認した。
- **実機で確認済み (2026-11-04。TEST-PLAN 2-25 の MX1〜MX3 ✔、MX4 は静的比較 ✔):** `mfc-dialog` + 層 2 つ (拡張 DLL) + テストを生成 → `build_once.sh` = `SUCCESS` → `build_test_once.sh` = `PASSED` (2 件)。`UseOfMfc=Dynamic` のコンソールのテスト exe が、拡張 DLL を読み込めた。生成した `.vcxproj` の設定は、実物 `MFCLibrary1` と一致 (違いは、意図的な `LOGICLAYER_EXPORTS` のみ)。未実施 (任意): Visual Studio のプロパティページでの見比べ、`AFX_EXT_CLASS` クラスの利用。

## [2.44.0] 2026-11-04 (Skill の削除: `/brainstorm`・`/update-from-ideas`・`/add-feature` を、別リポジトリ `claude-spec-workflow` へ移した。ウォッチャーと契約の変更なし)

- **3 つの Skill を、`skills/` から除き、別リポジトリ `claude-spec-workflow` (v1.0.0。ローカル: `~/src/claude-spec-workflow`) へ移した (ユーザーの決定。ビルドツールとは、意味が合わないため)。** 履歴は持ち越さない (移す前の版は、このリポジトリの git の履歴にある)。Skill は 15 個から 12 個になった (スラッシュコマンドだけで起動する Skill は、6 個から 3 個: `/new-solution`・`/new-solutions`・`/ui-test-first`)。
- **このリポジトリに残したもの:** (1) `/new-solution --spec` / `spec_import.py` / `new_solutions.py` が、仕様書 (`docs/specs/*.md`) を読む処理 (仕様書の形式の、読む側)。(2) `/new-solution` が `CLAUDE.md` に書く 3 行 (`claude-spec-workflow` の Skill の入口)。(3) `cpp-test-first` / `csharp-test-first` の、`/add-feature` から呼ばれたときの記述。**新しいリポジトリの `/add-feature` は、このリポジトリの Skill と scripts を、前提にする** (逆向きの依存はない)。
- **配布:** `install.sh` は、もう 3 つを配らない。**配布先 (`~/.claude/skills/`) に、すでにある 3 つは、そのまま使える** (新しいリポジトリの `install/install.sh` が、同じ名前で配る。内容は、v2.43.0 と同じ。`/add-feature` の 1 行だけ、リポジトリ名を足した)。
- **`/add-feature` は、必須ではない (ユーザーの指示)。** `claude-spec-workflow` の `/brainstorm`・`/update-from-ideas` は、`/add-feature` なしで完結し、実装は、通常の依頼 (`cpp-test-first` / `csharp-test-first`) でもよい。`/new-solution` が `CLAUDE.md` に書く 3 行の 3 つ目 (`/add-feature`) にも、「任意」と書いた (`new_solution.py` の 4 か所)。
- README、`new-solution` の `SKILL.md` (3 か所。別リポジトリであることを明記) を直した。テストから、3 つの Skill の文面の確認を除いた (`loop_hardening_test.sh`、`ui_test_first_skill_test.sh`、`ui_guideline_check_test.sh`、`new_solution_winforms_test.sh`、`new_solutions_test.sh`。新しいリポジトリの `tests/skills_test.sh` に移した)。

## [2.43.0] 2026-11-04 (**ホスト側ツールの再配置が必要: `host-tools/lib\` が増えた。** ウォッチャーの動作と契約の変更なし。`watch_and_build.ps1` の整理)

- **`host-tools/watch_and_build.ps1` (1748 行) を、機能ごとの 8 ファイル (`host-tools/lib/*.ps1`) に分けた (ユーザーの決定。動作は変えない。関数の本文は、1 行も変えていない)。** 本体は 558 行 (`param`・パス解決・ソリューションの判定・二重起動の防止・クイック編集の無効化・監視ループ) になった。`lib\` は、本体が、`. $libPath` (ドットソース) で、同じスコープに読み込む。`$script:` の変数は、そのまま共有される。
  - `gtest.ps1` (GoogleTest の取得。117 行)、`package.ps1` (nuget / vcpkg / fetch。306 行)、`common.ps1` (実行 ID・処理中の印・外部プロセスの出力の読み取りなど。73 行)、`build.ps1` (`Invoke-BuildScript`。32 行)、`test-results.ps1` (trx の集計・失敗行・ハングの判定・完了マーカー。108 行)、`ui-settings.ps1` (`uitest.settings` と、デスクトップの解決。86 行)、`uitest-desktop.ps1` (別デスクトップの実行基盤・WPF のソフトウェアレンダリング。215 行)、`tests.ps1` (テストの実行。`Invoke-Tests` ほか。276 行)。
  - **`lib\` のファイルが 1 つでも欠けると、`ERROR: library script not found: ...` (終了コード 2) で起動しない。** `install.sh` は、`host-tools/` を、フォルダごと配る (`lib\` も含む)。手で配るときは、`lib\` ごとコピーする。**ウォッチャーの再起動が要る。**
  - 変えなかったもの: ミューテックス名、フラグ名、結果ファイルの形式、終了コード (2・3)、`build-windows.cmd`、`run_watcher*.cmd`。
- テスト: `host_tools_static_test.sh` (本体 + `lib` をつなげて検査。BOM + CRLF を全ファイルで。`lib` の 8 ファイルと読み込みの確認、本体に機能の関数が残っていないこと。`--host-only` が `lib\*.ps1` の 8 ファイルを配ること)、`harness_note_test.sh` と `loop_hardening_test.sh` (本体 + `lib` をつなげて検査) の対象を広げた。括弧の釣り合いの基準値は、分割の前後で同じ。
- README・`host-tools/README.md`・DESIGN 4.59・TEST-PLAN 2-24 (実機の確認 WS1〜WS4) を更新。

## [2.42.0] 2026-11-03 (**契約の変更: ウォッチャーのミューテックス名。ホスト側ツールの再配置と、ウォッチャーの再起動が必要。** リポジトリ名と、ホスト側の配布先の既定のフォルダ名の変更。スキルと規則の動作の変更なし。疑似フォルダと文字列の確認。**実機の確認は、ウォッチャーの起動と二重起動** (TEST-PLAN 2-23))

- **リポジトリ名を、`cpp-claude-build-tools` から `claude-windows-desktop-tools` に変更する** (ユーザーの決定。C++ 専用ではなくなったため。Windows デスクトップの C++ / MFC / Win32 / WPF / WinForms / C#)。GitHub での名前の変更、手元のフォルダの名前の変更、メモリの更新は、ユーザーの作業 (DESIGN 4.58 の手順)。
- **ウォッチャーのミューテックス名を、`Local\cpp-claude-build-tools-watcher-<hash>` から `Local\claude-windows-desktop-tools-watcher-<hash>` に変えた** (`host-tools/watch_and_build.ps1`。UTF-8 BOM + CRLF を保った)。**新旧のウォッチャーは、同じフォルダで、互いを排他しない。ウォッチャーを、すべて止めてから、再配置して、起動し直す。**
- **ホスト側の配布先の既定を、`/mnt/c/tools/cpp-watcher` (`C:\tools\cpp-watcher\`) から `/mnt/c/tools/claude-watcher` (`C:\tools\claude-watcher\`) に変えた** (`install.sh`)。`cpp` が、C++ 専用に見えるため。`--host-dir` で、配布先を、変えることは、これまでどおり。旧い配布先 (`C:\tools\cpp-watcher\`) は、**ユーザーが、手で削除する** (公開前で、旧名を使う人が、ほかにいないため、`install.sh` は、警告しない)。
- README、`host-tools/README.md`、DESIGN (契約の項とリポジトリ名)、TEST-PLAN の手順の例のパスを、新しい名前に直した。**履歴の記述 (CHANGELOG の過去の版、TEST-PLAN の過去の結果、引き継ぎ文書) の旧名は、書き換えていない。**
- 変えなかったもの: 言語固有の名前 (`cpp-test-first`、`mfc-cpp.md`、`templates/cpp/`、`add_layer.py` など)。
- テスト: `host_tools_static_test.sh` に 3 件 (ミューテックス名、既定の配布先、`--host-only` が 3 つのファイルと VERSION をコピーする)。`rules_split_test.sh` の再発防止の検査に、「`--host-only` で実際に実行するテストは、`--host-dir` を渡す」を足した。`new_solutions_test.sh` の、配置先のパスを固定で書かない検査を、新旧の名前の両方に。
- **旧名の警告を、すべて、削除した (ユーザーの指示。公開前で、旧名を使う人が、ほかにいないため):** `install.sh` の、旧い配布先 `cpp-watcher` (v2.42.0)、旧名の規則 `cpp-mfc.md` (v2.41.0)、旧名の Skill `cpp-auto-build` / `cpp-build-test-loop` / `wpf-test-first` (v2.0.0 / v2.32.0) の、3 つの警告と、環境変数 `OLD_HOST_DIR`、それらのテスト (`rules_split_test.sh`、`host_tools_static_test.sh`)。README の、旧名の併記と、旧名の削除の項も、外した。**手元の環境の旧いものは、手で削除する** (`~/.claude/rules/cpp-mfc.md` は、削除済み。`C:\tools\cpp-watcher\` は、残っている)。

## [2.41.0] 2026-11-03 (規則 (`rules/`) とひな形 (`templates/`) の取り込み。規則の 1 か所の誤りの修正と、改名。スクリプトの動作と契約の変更なし。疑似フォルダと文字列の確認。**実機の確認は、`install.sh` の出力の確認のみ** (TEST-PLAN 2-22))

- **C++ / MFC の規則を、リポジトリに取り込み、`rules/mfc-cpp.md` (19KB) にした。** もとは、`~/.claude/rules/cpp-mfc.md` (2026-10-16 作成。ユーザー個人の規則で、リポジトリの外にあり、`git` の履歴が、なく、`install.sh` も配らなかった)。`paths` は、`**/*.cpp` `**/*.h` `**/*.hpp` `**/*.cc` `**/*.cxx` で、すでに C++ に絞られている。
- **名前を、`wpf-csharp.md` / `winforms-csharp.md` の `<技術>-<言語>` に揃えた** (`cpp-mfc.md` → `mfc-cpp.md`。ユーザーの指示)。命名の方針: 言語の共通 = `<言語>-common.md` (`csharp-common.md`)、技術ごと = `<技術>-<言語>.md` (`wpf-csharp.md` / `winforms-csharp.md` / `mfc-cpp.md`)。
- **規則の誤りを、1 か所、直した (113 行目):** 「MFC のクラスの **`public`** メンバー変数 (`CWnd::m_hWnd`、`CView::m_pDocument`、…)」の `CView::m_pDocument` は、`protected` (Visual Studio 2022 の `afxwin.h`、MSVC 14.44.35207 の 4668〜4669 行目で確認)。「`public` / `protected` メンバー変数」に直し、`m_pDocument` に「(`protected`。派生クラスから触れる)」を添えた。助言 (`GetDocument()` を使う) は、そのまま。**ほかは、内容を変えていない。**
- **イテレータの記述を、「推奨」に直した (「コレクションと反復」。ユーザーの指示):** もとは、「MFC のコレクションの反復には、C++20 の反復子の要件を満たす `begin()` / `end()` (自由関数) を使い、…扱えるようにする」と、必須の書き方で、実装例として、ユーザーの PC の絶対パス (`C:\Workspace\macsignee\...\mfciterators.h`) を挙げていた。「**MFC のコレクションを、イテレータ (範囲 `for`、`std::ranges`) で操作できるようにする、ライブラリ・関数・クラスを使うことを、推奨する (必須ではない。使わなくてもよい)**」に直した。`mfciterators.h` は、「一例」とし、絶対パスを外した (「どれを使うかは、プロジェクトで決める」)。重複していた 2 つ目の記述 (「上記の `begin()` / `end()` があれば…」) は、「イテレータで操作できるコレクションは、`std::ranges` と `views` が、そのまま使える」に直した。
- **C++ のひな形を、取り込んだ:** `templates/cpp/.clang-format` / `.clang-tidy` / `.editorconfig` (`~/.claude/templates/cpp/` の、そのままのコピー。`mfc-cpp.md` の 12 行目と 156 行目が参照している)。批判的に確認し、`mfc-cpp.md` と食い違わないことを確かめた (Allman、インデント 4、`SortIncludes: Never`、`readability-function-size` = 100、CRLF、`charset` を書かない)。`install.sh` が、`~/.claude/templates/cpp/` に配る (配布先の既存のファイルと同じ内容なので、`same`)。
- **旧名の警告:** 配布先に、旧名の `cpp-mfc.md` が残っていると、`mfc-cpp.md` と同じ `paths` で、二重に読み込まれる。`install.sh` が、旧名を見つけたら、警告する (自動では、消さない)。**配布のあと、`rm ~/.claude/rules/cpp-mfc.md` が必要。**
- **変換の道具 `scripts/convert_to_utf8_bom.py` を、取り込み、2 点、直した:** Shift-JIS (CP932) のソースを、UTF-8 (BOM 付き) / CRLF に変換する。`mfc-cpp.md` (29 行目) と `csharp-common.md` (87 行目) が、参照している。セッション履歴に、実行が 15 件あり、実際に使われていた (MFC のプロジェクトのソースの変換など)。もとは、`~/.claude/scripts/` にあり、リポジトリの外だった。`install.sh` が、`~/.claude/scripts/` に配る (`--scripts-dir`。`--rules-only` に含まれる)。**ビルドの流れには、組み込まれていない。手動で、ファイルを指定して、1 回だけ実行する** (規則の「変換だけの、別のコミット」)。
  - **欠陥の修正 (1): BOM なしの UTF-8 を、Shift-JIS と誤認して、文字化けを、無警告で書き込んでいた。** UTF-8 の日本語は、CP932 としても、たまたま読めることが多く、往復の確認も、通ってしまう。実測で、日本語のコメント 16 行のうち、6 行が受理された (「`// 画像を読み込む`」が、「`// 逕ｻ蜒上ｒ隱ｭ縺ｿ霎ｼ繧\x80`」になる)。**UTF-8 として読めて、非 ASCII を含むファイルは、`NG` にして、書かない。** ASCII だけのファイルは、変換する (BOM が付く)。
  - **欠陥の修正 (2): 存在しないファイルを指定すると、`FileNotFoundError` のトレースバックで止まっていた。** `NG` にして、ほかのファイルを、続けて処理する。
  - 変換の部分 (CP932 の読み込み、往復の確認、単独の CR の拒否、CRLF への統一、BOM、末尾の改行) は、変えていない。
- **見送ったもの:** `mfc-cpp.md` の分割 (`cpp-common.md` との分割。最初の非 MFC の C++ プロジェクトを取り込むときに、検討する)。ひな形の修正 (下の気づき)。ソースの文字コードを、ビルドのたびに、検出する仕組み (規則は、「編集の前に、人が、変換する」運用)。C++ の `/new-solution` が、`.clang-format` / `.editorconfig` / `.clang-tidy` を、生成する (WPF は、`.editorconfig` を生成する)。
- **気づき (誤りではない):** ひな形の `.editorconfig` の `[*.{cpp,h,hpp}]` に、規則の `paths` にある `.cc` / `.cxx` が、ない。`.clang-format` の `ColumnLimit: 120` は、規則に書かれていない。`.editorconfig` に `trim_trailing_whitespace` がない (`templates/dotnet` は、`true`)。(規則の 135 行目の、ユーザーの PC の絶対パスは、上の「イテレータの記述」の修正で、外した。)
- **テストの副作用の修正:** `install.sh` が `scripts/` を配るようになったため、`--scripts-dir` を渡さないテスト (`rules_split_test.sh` の 2 か所、`harness_note_test.sh` の 1 か所) が、**実際の `~/.claude/scripts/convert_to_utf8_bom.py` を上書きした** (2026-11-03。旧い版が `.~1~` として残った)。3 か所に `--scripts-dir` (一時フォルダ) を渡すようにした。**再発防止:** `install.sh` を実際に実行する (ドライランでも `--skills-only` でもない) テストが、`--scripts-dir` を渡していないと失敗する検査を、`rules_split_test.sh` に足した。全テストを実行しても、実際の `~/.claude/rules` `scripts` `templates` が変わらないことを、確認した。
- **README.md を、箇条書きで、整理し直した (記録の変更。ユーザーの指示):** 「Skill」の欄が、1 つのセルに、すべての Skill を詰め込んでいて、引数も分からなかったため、**フォルダの構成 / Skill (起動のしかた、種類ごとの用途・引数・スクリプトの引数) / 規約 / ひな形 / 道具 / ホスト側ツール / 配布 / テスト / 文書 / ファイル形式 / 開発の進め方 / 対応範囲** の順に、書き直した。15 の Skill すべてと、規則 4 つ、ひな形 5 ファイル、道具 1 つ、テスト 28 本が、README に載っていることを、確認した。古かった記述を直した: `csharp-test-first` は「WPF のテスト先行」ではなく、WPF / WinForms。`ui-test-first` と `new-solutions` が、一覧になかった。「検証済み: C++ のみ (v1.6.0 まで)、.NET / 混在は未検証」は、現状と合わないため、`docs/REMAINING-CHECKS.md` (実機の確認の状況の正本) への参照に直した。
- テスト: `rules_split_test.sh` に、C++ の規則とひな形の検査 (新しい名前、`paths`、113 行目の修正、配布、旧名の警告、ひな形と規則の整合) と、上の再発防止の検査を足した (計 21 件)。`tests/convert_utf8_bom_test.sh` (新規。10 件。検証だけで書かない、`--apply` の変換、BOM 付きのスキップ、単独の CR、BOM なしの UTF-8 の拒否 (6 例)、存在しないファイル、CP932 として読めないバイト列、配布)。

## [2.40.0] 2026-11-03 (Skill 側と規則の記述の変更。スクリプトの動作と契約の変更なし。疑似フォルダと文字列の確認。**実機の確認は、未実施** (TEST-PLAN 2-21))

- **`build-test-loop` の「UI テスト (FlaUI)」の節 (24.6KB) を、`references/ui-tests.md` (25.1KB) に分けた。** `SKILL.md` は、53.3KB から 30.0KB に減った (約 44%)。本文には、入口 (約 1.2KB) だけを残した: UI テストは、ビルド → テストの流れに含めない (`PASSED` になっても、自動では、続けて実行しない) / 実行するのは、ユーザーが求めたときと、`/ui-test-first` のループの中だけ / UI テストのプロジェクトがあっても、求められていなければ、実行しない / `uitest_once.sh` の基本形 / **UI テストを、実行する・書く・足す・失敗を調べるときは、先に `references/ui-tests.md` を読む**。
- **理由:** `Skill(build-test-loop)` を読み込んだ 32 のセッション (この環境の履歴) のうち、`uitest_once.sh` を実際に実行したのは、5 つだけ (約 16%)。残りの 27 (約 84%) は、24.6KB を、使わずに読み込んでいた。`/new-solution` の作成のあとのベースライン確認でも、読み込まれる。
- 移した小見出し (見出しは、1 段上げて `##` にした): UI テストの、実行の指定 / いつ実行するか / UI テストが多いとき (`TEST_TIMEOUT`) / 動いたことを、確かめる (トレースと、目で見るモード) / 失敗したら / UI テストを書く・足すとき / ダイアログ・メニュー・コンボなどの UI テスト (`UiDialogs`) / コントロール別の、実機の結果の表 / 注意。参照文書の中の「止めどき」は、「`SKILL.md` の『止めどき』」に直した。
- **参照を更新した (10 か所):** 「`build-test-loop` の『UI テスト』」→「`build-test-loop` の `references/ui-tests.md`」 (`auto-build` / `add-feature` / `new-solution` / `cpp-test-first` / `csharp-test-first` / `ui-test-first` の SKILL.md、規則 (`wpf-csharp.md` / `winforms-csharp.md`)、**`add_ui_tests.py` が生成する UI テストの文書**)。`ui-test-first` には、「実行の指定・いつ実行するか・失敗したら・書き方は、`references/ui-tests.md` を、先に読む」を明記した。
- **規則 (`rules/`) の記述も変わった:** `install.sh --rules-only` も、必要。`--skills-only` だけでは、配布先の規則の参照が、古いまま (「UI テスト」の節を見る、と書かれたまま)。
- 見送ったもの: 「テストの改変の検査 (`test_guard.py`)」の節 (4.8KB) の分離。この節は、「テストを弱めない」という安全の規則の、機械による確認の説明で、基盤のスキルなので、今回の効果を見てから、検討する。
- テスト: `ui_test_first_skill_test.sh` の 2 件を、`references/ui-tests.md` を見るように直し、5 件足した (21 件)。

## [2.39.0] 2026-11-03 (Skill 側のみ。`csharp-test-first` の description と `SKILL.md`。契約の変更なし。文字列の確認のみ。**実機の確認は、行わない** (ユーザーの決定。TEST-PLAN 2-20))

- **SK1 (空のフォルダで、スキルが呼ばれず、応答が英語になった) への対応:**
  1. **description に 1 文を足した (約 0.2KB):** 「ソリューションが、まだない (空の) フォルダで頼まれたときも、まず、このスキルを使う (前提で止まり、`/new-solution` の実行を案内する)」。description は、常に Claude の前にあるので、スキルが選ばれる可能性を上げる。
  2. **「ソリューションがないとき」の規則を、足した (約 0.6KB):** 種類 (WPF / WinForms / C++) が分からないときは、ユーザーに聞く (C++ は `cpp-test-first`)。**空のフォルダで、サンドボックスの内側に見える、0 バイトのキャラクタ特殊ファイル (`.gitconfig`・`.idea`・`.vscode`・`.mcp.json`・`.claude/skills` など) は、書き込み禁止の目隠しで、プロジェクトのファイルではない。環境の不具合と判断しない** (ソリューションの有無は、`.slnx` / `.sln` の有無だけで決める)。案内の例の層を、v2.38.0 の推奨 (`data,logic`。ViewModel もテストするなら `data,logic,viewmodel`) に合わせた。
- **限界:** 規則 (2.) は、スキルが呼ばれたあとにだけ効く。description (1.) が、呼ばれる可能性を上げる保証は、ない。**応答が英語になる件は、リポジトリでは直さない** (日本語の文脈がないために起きた、と推測。Claude Code の `language` 設定が使えるはずだが、未確認。ユーザーの環境の設定)。
- `SKILL.md` は、31.4KB (v2.37.0 は 30.6KB)。サイズの上限のテストを、31000 から 32000 バイトに上げた。
- テスト: `new_solution_winforms_test.sh` に 1 件 (52 件)。

## [2.38.0] 2026-11-03 (Skill 側のみ。`new-solution` の SKILL.md の記述。スクリプトと契約の変更なし。文字列の確認のみ。**実機の確認は、未実施** (TEST-PLAN 2-19))

- **`/new-solution --type wpf` で `--layers` を省略したときの推奨を、`data,logic` と明記した** (データ層 = Model を含める)。**選択肢に、`viewmodel` を出さない。** ViewModel を**テストしたい**と言われたら、`viewmodel` を足した `data,logic,viewmodel` を提案する (`viewmodel` がないと、ViewModel は、アプリの `ViewModels/` に入り、テストできない。あとから足すこともできる: `csharp-test-first` の `references/setup.md`)。**`--layers` の指定がある場合は、そのまま使う** (層を、勝手に足さない)。
- **経緯:** 実機の確認 (SK2・SU2) で、ViewModel 層は作られるが、データ層 (Model) が作られないことに、違和感が出た。原因は、**既定ではなく、確認の手順で案内した引数** (`--layers logic,viewmodel`、`--layers logic`) だった。スクリプトには、`--layers` の既定がなく、省略するとエラーになる (既定は、`SKILL.md` の質問にだけある)。質問の経路では、すでに `viewmodel` は選択肢になく、`logic,data` が推奨だった。今回は、WPF でも同じ推奨であることと、`viewmodel` の扱いを、明記した。
- **実機の確認 (LY1) の結果:** 推奨は `data,logic`、`ViewModels` は作られず、期待どおり。ただし、Claude は、`viewmodel` を、「ViewModel もテストしたい場合」の説明つきの、推奨ではない選択肢として出した (文面は「出さない」)。**ユーザーは、許容し、文面は直さない**。
- **見送ったもの:** 層のプロジェクト名を `<ソリューション名>.<層名>` にする案 (規模が大きく、`wpf-check` / `winforms-check` が、プロジェクト名の正規表現で層を判定するため、ソリューション名が、判定に混ざる)。
- テスト: `new_solution_wpf_test.sh` に 1 件 (61 件)。

## [2.37.0] 2026-11-02 (Skill 側のみ。`csharp-test-first` の `SKILL.md` の分割。契約の変更なし。疑似フォルダと文字列の確認。**実機の確認は、未実施** (TEST-PLAN 2-18))

- **`csharp-test-first` の「セットアップ」(層やテストを、あとから足す手順。3.9KB) を、`references/setup.md` に分けた。** `SKILL.md` は、33.1KB から 30.2KB に減った (約 9%)。本文には、入口 (約 1KB) だけを残した: 足りないときだけ `references/setup.md` を読む / **自分で `.csproj` や `.sln` / `.slnx` を手書きしない、既存のプロジェクトを上書きしない、ベースラインが緑になる前に本物のテストを書かない** (読まなくても守る規則) / `テスト: なし` のときは使えない (案内して止まる)。
- **理由:** `csharp-test-first` を読み込んだ 9 つの実機のセッション (CT1〜CT3、CW1、RS4、SK2、SK2b など) の履歴で、`add_project.py` は、一度も実行されなかった。層とテストは、`/new-solution` が最初に作る。
- `add-feature` の参照 (`csharp-test-first` の「セットアップ」) を、`references/setup.md` に更新した。`install.sh` は、`references/` も、そのまま配る (`find -type f`)。
- **Red の報告に、1 文を足した** (手順 5): テストケースの一覧に出したテストを、Red の前に外したとき (スタブで通ってしまう、など) は、外したテストの名前と理由を書く。スタブで通るテストを残すときも、その旨を書く (真偽の対のテストは、片方が通ることがある)。SK2b で、Claude が、通ってしまったテストを、黙って削除し、件数が一覧と合わなかった。SU1 では、通るテストを残して報告した (報告は出ていたが、規則 (「すべて Red」) には反していた)。**スタブの直し方 (対のテストの扱い) までは、書かない** (3 回目が起きたら、検討する)。`SKILL.md` は、30.6KB。
- 見送った案: WinForms の読み替え表の分離 (WinForms の流れが、表が本文にあることで通っていた (CW1・RS4)。分離すると、読みに行くとは限らず、再確認が要る)。`build-test-loop` (53KB) の分割 (別の作業)。
- テスト: `new_solution_winforms_test.sh` に 4 件 (51 件)。

## [2.36.0] 2026-11-02 (Skill 側のみ。SKILL.md の変更と、変数名の変更。契約 (ファイル名・結果の値・終了コード) の変更なし。疑似フォルダと文字列の確認。実機の確認: SK2・SK3 は 2 回とも ✔、**SK1 (空のフォルダで、スキルが呼ばれない) は ✗ で、直し方は未決定** (TEST-PLAN 2-17))

- **案 4: 変数 `$SLN` を、`$SLN_DIR` に改名した** (`add-feature` / `add-package` / `build-test-loop` / `cpp-test-first` / `csharp-test-first` / `ui-test-first` / `ui-design-review` / `new-solutions` の SKILL.md、`DLL-LAYOUT.md`、`PROJECT-LAYOUT.md`、`test_guard_note.sh` の出力)。`$SLN` は、「ソリューションのフォルダ」だが、名前から `.sln` のファイルと読まれ、Claude が `.sln` / `.slnx` を探しに行った (TEST-PLAN 2-15 の CT1)。定義の行に、「`.slnx` / `.sln` のファイルのパスではなく、それを含むフォルダ。スクリプトの第 1 引数も、このフォルダ」を足した。`SLN_DIR=$(... resolve ...)` も同様。
- **案 3: `csharp-test-first` に、「ソリューションがないとき」を足した。** 止まり、テストもスタブも書かず、`/new-solution --type wpf` (または `winforms`) を、ユーザー自身が実行するよう案内する。**`/new-solution` を `Skill` ツールで呼ばない** (`disable-model-invocation` でエラーになる。CT1 で起きた)。Web・MAUI・Linux / macOS 向けの .NET は、対象外と伝える。
- **案 2: `csharp-test-first` に、「飛ばさない 5 つ」を足した** (冒頭。約 0.9KB): (1) Red のあと、「この Red を、仕様として確定してよいか」と聞いて待つ (「実装まで続けて」とあるときだけ省ける。「機能を追加して」「TDD で」では省けない)、(2) Green の前に `test_guard.py snapshot`、(3) 実装のあと、報告の前に `check`、`TEST_GUARD:` の行を報告に含める、(4) `wpf-check` / `winforms-check`、(5) 最後の報告の先頭に、テストファイルの一覧と、確認の依頼。CT3 では (1)(2)(3) が守られず、(5) は CT3・CW1 で守られなかった。CT1・CT2・CW1・RS4 では、(1)〜(3) が守られていた (実行ごとの揺れ)。
- 変更しなかったもの: `cpp-test-first` の「飛ばさない」の節 (実機で、守られなかった例が、確認されていない)。`docs/DESIGN.md` と TEST-PLAN の過去の記述の `$SLN` (当時の名前のまま)。
- テスト: `new_solution_winforms_test.sh` に 3 件。

## [2.35.0] 2026-11-02 (規則 (`rules/`) の変更。契約の変更なし。疑似フォルダと文字列の確認。**配布先の `~/.claude/rules/` の更新が必要 (`install.sh --rules-only`)。読み込みの条件 (`paths`) は、実機で確認済み (TEST-PLAN 2-16 の RS1〜RS3)**)

- **C# の規約を、3 つに分けた。** 2 つの規則とも `paths: "**/*.cs"` で、`.cs` を 1 つ読むと、WPF と WinForms の両方 (約 62.5KB) が読み込まれていたため。`paths` は、ファイル名しか見られず、WPF か WinForms かを、中身で振り分けられない。
  - **`rules/csharp-common.md` (新規。約 12.9KB):** C# の共通の章 (5 C# コーディング規約 / 10 非同期 / 11 依存性注入 / 12 例外 / 13 ログ / 15 コメント / 16 テスト / 17 禁止事項)。`paths` は `**/*.cs`。**章の番号は、元のまま** (ツールの検出コードと文書が、番号を使っているため。欠けた番号は、固有の章)。
  - **`rules/wpf-csharp.md` (約 27.7KB):** WPF / XAML / MVVM の章 (1〜4、6〜9、14、18、19、付録)。`paths` は、`**/*.xaml`、`**/*.xaml.cs`、`**/ViewModels/**/*.cs`、`**/*ViewModel*.cs`、`**/Views/**/*.cs`。`**/*.cs` と `**/*.csproj` を外した。
  - **`rules/winforms-csharp.md` (約 24.2KB):** `paths` は、`**/*.Designer.cs`、`**/Forms/**/*.cs`、`**/Presenters/**/*.cs`、`**/*Presenter*.cs`、`**/I*View.cs`。共通の章への参照を、`csharp-common.md` に変えた。
- **読み込みの大きさ (バイト数。概算):** WinForms の Presenter・Form = 62.5KB → 37.1KB (約 41% 減)。WPF の ViewModel・XAML = 62.5KB → 40.6KB (約 35% 減)。画面と無関係の `.cs` = 62.5KB → 12.9KB (約 79% 減)。
- **限界:** 振り分けは、**ファイル名と置き場所の規約** (`Forms/`、`Presenters/`、`ViewModels/`、`*Presenter*.cs` など) による。生成されるソリューションは、これに従う。名前が標準と違うと、共通の規則だけが読まれる (固有の規則は、`wpf-check` / `winforms-check` が、機械で確かめる)。`.csproj` を読むときの自動の読み込みは、なくなった。
- 参照を更新した: `new-solution` (SKILL.md、生成する `CLAUDE.md`)、`csharp-test-first` (SKILL.md、`PROJECT-LAYOUT.md`)、README、`add_project.py` と `templates/dotnet/.editorconfig` のコメント。**生成済みの `CLAUDE.md` は、書き換えない** (`wpf-csharp.md` を指していても、リンクは切れない)。
- テスト: `tests/rules_split_test.sh` (新規。13 件)。
- **配布:** `install.sh --skills-only` は、規則を配らない。`install.sh --rules-only` (または、オプションなし) が要る。**v2.32.0 でも、規則の再配布が必要だった** (配布先が、旧名 `wpf-test-first` のままになっていた。2026-11-02 に、`--rules-only` で更新済み)。

## [2.34.0] 2026-11-02 (Skill 側のみ。`csharp-test-first` の本文の変更。契約の変更なし。SKILL.md の文字列の確認のみ。**実機の確認は、未実施**)

- **`csharp-test-first` の本文に、WPF と WinForms の読み替え表を足した。** 本文は WPF の用語 (ViewModel、`PropertyChanged`、`App.xaml.cs`、`wpf-check`) で書かれ、WinForms の記述は 1 行だけだった。WinForms でうまく動いたのは、`CLAUDE.md` と `rules/winforms-csharp.md` を読んだ Claude の読み替えによる (TEST-PLAN 2-15 の知見 3)。
- 読み替え表: View = `Form` / `Designer.cs`、ViewModel = **Presenter** と `IView` (置き場所は、ロジック層、なければアプリの `Presenters/`)、通知とコマンド = `IView` のイベントとプロパティ、フェイク = `IView` の Fake (`RaiseXxx()`) とサービスの Fake、組み立てる場所 = `Program.cs`、検査 = `winforms-check`、規約 = `winforms-csharp.md`。**WinForms に、ViewModel 層は、ない** (`--kind viewmodel` は、使わない)。
- **`IView` にイベントや依存 (`IDialogService`) を足すと、既存のテストがコンパイルで落ちる** (Fake と `new MainPresenter(...)` の引数)。Fake と呼び出し箇所だけを、機械的に直し、期待値とアサーションは、変えない。直した箇所は、Red の報告に書く (CT2・CT3 の実機で、実際に起きた)。
- 前提の層の表、対象外の説明、セットアップ、手順 0 の表、手順 1 の観点、手順 2 のスタブ、手順 3 の規約の参照先に、WinForms の記述を足した。
- テスト: `new_solution_winforms_test.sh` に、2 件 (表の存在と、主な語)。

## [2.33.0] 2026-11-01 (Skill 側のみ。`/new-solution` の質問の変更。契約の変更なし。疑似フォルダでの検証 + SKILL.md の文字列の確認。**実機の確認は、未実施**)

- **`/new-solution`: `--ui-tests` を、画面つきの種類 (`wpf` / `winforms` / `mfc` / `mfc-mdi` / `mfc-dialog`) で、引数にも構成案にも指定がなければ、必ず質問する。** 実機の確認 (TEST-PLAN 2-15) で、WPF だけ「UI テスト (FlaUI) を含めますか?」と聞かれ、WinForms では聞かれず (Claude が「なし」と決めた) 、揺れていたため。仕様に、質問の規則がなかった。`csharp-dll` / `win32` / `console` / `dll` / `lib` は、質問しない。既定は `none`。UI テストを、ビルド → テストの流れに含めない方針は、そのまま。
- `/new-solutions` (複数の候補) は、変更なし (候補ごとに「UIテスト」を聞く規則が、すでにある)。
- テスト: `ui_test_first_skill_test.sh` に、1 件。

## [2.32.0] 2026-11-01 (Skill 側のみ。**Skill の名前の変更: `wpf-test-first` → `csharp-test-first`**。配布先の旧名は、手で削除する)

- **`wpf-test-first` を、`csharp-test-first` に改名した。** WinForms も、同じ手順 (Red → Green。`IView` の Fake で Presenter をテストする) で扱っていたが、名前と `description` が WPF だけに見え、WinForms の依頼で選ばれにくかったため。`winforms-test-first` は、作らない (手順が同じで、重複を避ける)。
- **`description` に、対象の範囲を書いた:** `csharp-test-first` = WPF / WinForms (Windows デスクトップの C#。ASP.NET Core などの Web、MAUI、Linux / macOS 向けの .NET は、対象外)。`cpp-test-first` = Windows デスクトップの C++ (Visual Studio / MSBuild。Web、Linux / macOS 向け、組み込みは、対象外)。`cpp-test-first` の名前は、そのまま。
- 参照を、すべて更新した (`add-feature` / `new-solution` (`add_project.py` を読み込むパスを含む) / `ui-test-first` / `build-test-loop` / `rules/` / テスト / README / DESIGN)。履歴の記述 (この CHANGELOG の過去の版、TEST-PLAN、HANDOFF) は、当時の名前のまま。
- `install/install.sh`: 配布先に `wpf-test-first` が残っていたら、旧名として警告する (自動では消さない)。**再配置のあと、`rm -r ~/.claude/skills/wpf-test-first` が必要。**
- **既存のソリューションの `CLAUDE.md` に、旧名 (`wpf-test-first`) が残っていることがある** (生成済みのファイルは、書き換えない)。新しく生成する `CLAUDE.md` は、新名。

## [2.31.0] 2026-10-31 (Skill 側のみ。**旧 NuGet 方式の GoogleTest を廃止。`--gtest nuget` / `--gtest-from` は、エラーになる (契約の変更)**。疑似フォルダで検証済み。**実機の確認は、済み (TEST-PLAN 2-14 の GN1〜GN4 すべて ✔。旧方式 (NuGet) と vcpkg 方式のテストが、同じソリューションで共存して、3 件通過)**)

- **旧 NuGet 方式 (`--gtest nuget`。兄弟フォルダの `packages\` から、GoogleTest 1.8.1.8 をコピーする方式) を廃止した。** `source` は、残す (ユーザーの決定。`ClaudeProject` が source 方式で、vcpkg が使えない環境の逃げ道を、残すため)。
- `--gtest nuget` と `--gtest-from` は、**エラー (終了コード 2。何も書かない)**。理由と代替 (vcpkg / source) を、案内する。出力の `GTEST_PACKAGE` と、テストの `packages.config` の生成も、なくなった。
- **`auto`:** 既存の `gtest` プロジェクト → source / それ以外 → vcpkg。**`packages\` に旧方式のテストがあるソリューションでも、新しいテストは vcpkg** (`NOTE: … 旧 NuGet 方式 …` を出す)。**既存の旧方式のソリューションは、壊さない** (`packages\` と既存のテストには、触らない)。
- Skill の説明 (`new-solution` / `cpp-test-first` の SKILL.md、`DLL-LAYOUT.md`) から、nuget の記述を削除。`new-solution` の `description` に、vcpkg (既定) を、書き足した。
- **テスト:** `add_layer_test.sh` と `new_solution_test.sh` を、vcpkg 前提に書き直した (nuget のコピー・`GTEST_PACKAGE` の検証を、「廃止のエラー」と「旧方式のソリューションでも、新しいテストは vcpkg」の検証に置き換えた)。全 26 本が通過。
- **実機の確認 (TEST-PLAN 2-14):** 旧方式の実ソリューション (`NewClaudeProject` のコピー) で、既存のテスト 2 件が通り (GN1)、新しい層を足すと vcpkg 方式になり (GN2)、vcpkg の取得のあと、旧方式の 2 件と vcpkg 方式の 1 件が共存して通った (GN3)。廃止のエラーも、確認した (GN4)。

## [2.30.0] 2026-10-31 (Skill 側のみ。生成する MFC のひな形の変更。ホスト側の変更なし。疑似フォルダで検証済み。**実機のビルド・実行の確認は、未実施 (TEST-PLAN 2-13)**)

- **MFC の DPI 認識を、`InitInstance` の `SetProcessDPIAware()` から、マニフェストでの宣言に移した** (ガイドライン UI-DPI-002 が望む形)。MFC のアプリ (SDI・MDI・ダイアログ) の `.vcxproj` の Debug・Release に `<Manifest><EnableDpiAwareness>true</EnableDpiAwareness></Manifest>` を入れ、3 つのひな形から `SetProcessDPIAware()` を外した。値は `true` (システム DPI 対応。従来 (v2.27.0 の TP2 で確認) と同じ動作)。
- **公式の資料 (MSBuild の MT タスク) で確認:** `EnableDPIAwareness` の既定は、`UseOfMfc` が `static` / `dynamic` のとき `true`。MFC は、もとから、システム DPI 対応で、`SetProcessDPIAware()` は、実質、冗長だった。
- **未確認:** vcxproj のメタデータ名が、そのまま効くか (MT タスクの資料は、パラメータ名だけ)。実機で、既定と区別できる値 (`PerMonitorHighDpiAware`) で、一度、確かめる (TEST-PLAN 2-13 の MF2)。
- **テスト:** `ui_guideline_check_test.sh` 91 件 (MFC 3 種類の vcxproj に `EnableDpiAwareness` が Debug・Release にあること、`SetProcessDPIAware` がないこと)。生成直後の MFC は、`ui_guideline_check` が 0 件。

## [2.29.0] 2026-10-31 (**ホスト側 (`watch_and_build.ps1`) と Skill 側の変更。契約の拡張 (後方互換)。Skill 側は、疑似ウォッチャーで検証済み。ホスト側の実機の確認は、未実施 (TEST-PLAN 2-12)**)

HANDOFF §6 の 1・3 (結果の自己記述と、版の不一致の検出)。古い結果の取り違えと、再配置の忘れによる古い版での確認を、減らす。**不一致は、警告 (NOTE) にとどめ、実行は止めない。**

- **版の配布:** `install.sh` が、配布先に `VERSION` を置く (各 Skill のフォルダ、ホスト側のフォルダ)。リポジトリには、置かない。
- **ウォッチャー:** `VERSION` (スクリプトと同じフォルダ) を読み、**起動バナーに版を出す** (なければ `unknown`)。結果のマーカーを書く直前の `run_id.txt` に、**2 行目以降**を足す: `watcher=<版>` / `kind=build|test|uitest|gtest|package` / `input=<ソリューションのフォルダ>` / `finished=<時刻>`。**1 行目の `run=<ID>` は、そのまま** (古い Skill は、1 行目だけを読む)。
- **Skill:** 新しい `build-test-loop/scripts/harness_note.sh` を、`build_once.sh` / `build_test_once.sh` (`uitest_once.sh` は、これを通る) / `package_once.sh` / `gtest_once.sh` が、終了時 (trap) に呼ぶ。出力の末尾に、`RESULT_INFO: kind=… input=<フォルダ名> finished=… watcher=<版>`、版が違えば `NOTE: 版の不一致: Skill=… / ウォッチャー=…`、`watcher=` がなければ `NOTE: ウォッチャーが古い (…)`、版が分からなければ NOTE。**1 行目・終了コードは、変えない。**
- **古い組み合わせ:** 古いウォッチャー + 新しい Skill = NOTE (動作は、従来どおり)。新しいウォッチャー + 古い Skill = 1 行目だけを読み、従来どおり。
- **テスト:** `tests/harness_note_test.sh` (23 件): 配布、`harness_note.sh` の全分岐、配布した Skill の `build_once.sh` を疑似ウォッチャー (新しい形・古い形・不一致) で動かす、`watch_and_build.ps1` の静的な確認。
- **実行権限の統一:** `package_once.sh` と `test_guard_note.sh` に、実行権限を付けた (以前は、`644`。`bash` なしで呼ぶと `Permission denied` になった。実機の確認 HV8 で見つかった)。`bash` 付きの実行は、これまでどおり。
- **実機の確認が要る:** ウォッチャーの再配置・再起動のあと、起動バナーの `Version`、`run_id.txt` の内容、`RESULT_INFO` の行 (TEST-PLAN 2-12)。

## [2.28.0] 2026-10-31 (Skill 側のみ。ひな形と UI テスト生成の変更。ホスト側の変更なし。疑似フォルダで検証済み。**MFC の実機のビルド・実行の確認は、未実施**)

- **`new-solution --type mfc-dialog` のひな形に、名前の入力欄を入れた (WPF・WinForms と同じ画面):** 名前の Edit (`IDC_NAME_EDIT` = 1001)、挨拶の静的テキスト (`IDC_GREETING_TEXT` = 1002)、「クリア」ボタン (`IDC_CLEAR_BUTTON` = 1003)。入力に応じて挨拶が変わり、入力が空のときは、クリアが無効になる。これまでの MFC のひな形は、OK・Cancel・静的テキストだけで、WPF・WinForms と整合していなかった。
- **`add_ui_tests.py`:** MFC のひな形のダイアログ (`Resource.h` に 3 つの ID) なら、コントロール ID の数値 (AutomationId) を埋め込んだ、「入力 → 挨拶 → クリア」のテストを出す。それ以外の C++ は、従来の汎用のテスト (ウィンドウが開くことだけ)。
- **テスト:** `ui_tests_gen_test.sh` (標準のダイアログと、SDI の汎用)、`new_solution_test.sh`。生成した MFC ダイアログは、`mfc-check` と `ui_guideline_check.py` で、指摘 0 件。
- **契約の変更:** `mfc-dialog` で生成するファイル (`Resource.h` / `.rc` / `SampleDlg.*`) の内容。UI テストのひな形の判定 (C++)。

## [2.27.1] 2026-10-31 (Skill 側のみ。ひな形と静的検査の修正。ホスト側の変更なし。疑似フォルダで検証済み。**実機の Narrator の再確認は、済み (「名前、編集、改行」と読まれた。TEST-PLAN TP4)**)

- **実機で見つかった誤り (TEST-PLAN TP4):** v2.27.0 の WPF のひな形は、名前の入力欄と `Label` を、`Label` の `Target` だけで結んでいた。`Target` は、アクセスキーでフォーカスを移す設定で、UI Automation の名前を与えない。**Narrator は、入力欄を「名前」と読まなかった。**
- **修正:** ひな形の `Label` に `x:Name="NameLabel"`、`TextBox` に `AutomationProperties.LabeledBy="{Binding ElementName=NameLabel}"` を追加。
- **静的検査 UIG-ACC001:** `Label` の `Target` を、アクセシブル名として認めない (v2.27.0 までは、見逃していた)。`AutomationProperties.Name` / `LabeledBy` だけを見る。SKILL.md と DESIGN の記述も訂正。
- **テスト:** `Label` の `Target` だけの入力欄が `UIG-ACC001` になること、生成した WPF に `LabeledBy` があることを追加 (`ui_guideline_check_test.sh` 88 件)。

## [2.27.0] 2026-10-31 (Skill 側のみ。生成するソリューションの、ひな形の変更。ホスト側の変更なし。疑似フォルダで検証済み。**実機のビルド・実行の確認は、未実施**)

- **`/new-solution` が作るソリューションを、UI デザインガイドラインの、静的に判定できる必須の規則に合わせた** (v2.26.x の `/ui-design-review` が、生成直後に、いつも出していた既知の指摘を、なくす):
  - **UI-DPI-002 (DPI 認識モードの明示):** WPF: `app.manifest` を生成し (`<dpiAware>true</dpiAware>`。WPF の既定と同じ、システム DPI 対応)、`.csproj` に `<ApplicationManifest>app.manifest</ApplicationManifest>`。WinForms: `.csproj` に `<ApplicationHighDpiMode>SystemAware</ApplicationHighDpiMode>` (`Program.cs` の `ApplicationConfiguration.Initialize()` が使う。VS の WinForms のひな形と同じ設定)。MFC (SDI / MDI / ダイアログ): `InitInstance` の先頭 (`CWinApp::InitInstance()` の前) で `SetProcessDPIAware()` (ビルドの設定に依存しない方法。マニフェストでの宣言が望ましいことは、コメントに書いた)。
  - **UI-CTL-100 (MFC の Common Controls 6.0):** `pch.h` に、Microsoft Learn「Build Requirements for Windows Common Controls」(MFC) の公式の書式のコンパイラ指令 (`#pragma comment(linker, "/manifestdependency:...")`。x86 / x64 / その他)。
  - **UI-ACC-001・UI-CTL-020 (WPF の入力欄):** 名前の入力欄の前に、見える `Label` (`Content="名前:"`、`Target` で `NameTextBox` に結ぶ) を置いた (`DockPanel`)。`TextBox` に `x:Name="NameTextBox"` を追加 (`AutomationId` は、そのまま)。
  - **UI-LOC-001 (表示文字列のリソース化) は、変えていない:** `.resx` などの、ローカライズの仕組みを、ひな形の既定にするかは、ユーザーの判断が要る。生成直後の WPF に、`UIG-LOC001` (warning) が、1 件残る。
- **検証:** 生成した 5 種類 (WPF / WinForms / MFC SDI・MDI・ダイアログ) に `ui_guideline_check.py` を実行し、WPF は `UIG-LOC001` の 1 件だけ、ほかは warning 0 件。`wpf-check` / `winforms-check` / `mfc-check` も 0 件。
- **テスト:** `tests/ui_guideline_check_test.sh` 86 件 (74 → 86: 生成物がガイドラインの検査を通ること、`app.manifest`・`ApplicationHighDpiMode`・`pch.h` の指令・`SetProcessDPIAware` の位置)。
- **未確認 (実機のビルドと実行が要る。TEST-PLAN 2-10 の TP1〜TP4):** (1) 生成した WPF・WinForms・MFC が、ビルドできる。(2) 起動した各アプリの DPI 認識が、システム (タスクマネージャーの「DPI 認識」の列)。(3) MFC のコントロールが、ビジュアルスタイルで表示される (Common Controls 6.0)。(4) WPF の名前欄の見た目 (ラベルとの配置)。
- 設計: `docs/DESIGN.md` 4.46。

## [2.26.3] 2026-10-31 (Skill 側のみ。ホスト側の変更なし。UG3c の軽微な点の反映)

- **実機の確認 UG3c (2026-10-31) は ✔。軽微な 2 点を、`ui-design-review` の `SKILL.md` に、注記した:**
  - **「確認方法」の使い分け:** 画面を操作していないのに、確認方法を「画面の確認」とした項目があった (UI-PRN 系、UI-KEY 系)。**「画面の確認」は、実際の画面を、起動して、操作・表示して、確かめたときだけ。** ソース・リソース・設定を読んだだけなら「実装の確認」。画面を操作できなかった項目は、「確認不能」にして、必要な資料に「画面の確認」と書く。
  - **「OS に追従するか」は、色指定やスタイルの有無では判定できない:** UI-CLR-005 (OS のライト / ダーク設定への追従) を、「独自の色指定がない」ことを理由に、確認した項目 (適合) に入れた (UG3 では、確認不能としていた)。UI-DPI-005 (OS のテキストのサイズ設定への追従) など、同じ種類の規則にも当てはまる。追従するかは、フレームワークと版による。画面で確かめられないときは、確認不能にする。
- **テスト:** `tests/ui_guideline_check_test.sh` 74 件 (72 → 74)。
- 設計: `docs/DESIGN.md` 4.45 (v2.26.3 の項)。

## [2.26.2] 2026-10-31 (Skill 側のみ。ホスト側の変更なし。UG4b の実機の確認の結果の反映)

- **実機の確認 UG4b (2026-10-31) は △:** `/ui-test-first` の計画で、**「守る規則 ID」の列が、表になかった** (規則 ID は、表の外の文に入った)。付録 E の項目の番号 (表の下に 1 行) と、静的検査の指摘 (UI-ACC-001) の「この場で直すか、別に直すか」の質問は、入った。**UI-DPI-002 / UI-LOC-001 は、質問せず、黙って「別対応」にした。** 付録 E の項目の対応に、誤り (ボタンの有効 / 無効を、「9 ボタンの動作」にした。正しくは「7 状態の条件」)。結果は、TEST-PLAN 2-9。
- **Skill (`ui-test-first`):** (1) **列「守る規則 ID」を、「部品」と「操作と期待」の、2 つの表の定義に入れた** (列の並びと、例を明記。該当なしは「なし」)。規則 ID を、表の外の文に、まとめて書くだけにしない。(2) 付録 E の項目の対応表に、**7 状態の条件 (有効 / 無効 / 非表示 / 読取専用)** と、10 入力検証を追加。(3) 静的検査の指摘は、**必須のすべてについて**、「この場で直すか、別に直すか」を、承認の質問に含める (一部だけ質問して、残りを黙って「別対応」にしない)。
- **Skill (`ui-design-review`):** 付録 F.2 の「適用した付録」は、**技術別の付録** (WinUI 3 = 付録 A)。WPF・WinForms・MFC の本文だけなら「なし」。付録 F (チェックリスト) は、書かない。(UG3b・UG4b で、2 回続けて、「付録 F」と書かれた)
- **テスト:** `tests/ui_guideline_check_test.sh` 72 件 (69 → 72)、`ui_test_first_skill_test.sh` 16 件は、通る。
- 設計: `docs/DESIGN.md` 4.45 (v2.26.2 の項)。

## [2.26.1] 2026-10-30 (Skill 側のみ。ホスト側の変更なし。v2.26.0 の実機の確認 (TEST-PLAN 2-9) の結果の反映)

- **実機の確認 (2026-10-30):** UG1 (生成直後は、既知の指摘だけ)・UG2 (既存の 12 フォルダで、異常終了なし・誤検出なし)・UG5 (配置の一致) は ✔。**UG3 (起動は、自動で ✔。報告の様式が違う)・UG4 (規則 ID が、表でなく、表の後ろに入った) は △。** 結果は、TEST-PLAN 2-9。
- **重大度の食い違いを直した (`ui_guideline_check.py`):** 方針は「必須の規則への指摘は warning、推奨は info」だが、`UIG-LOC001` / `UIG-TYP001` / `UIG-CTL003T` / `UIG-CTL101` が、必須の規則なのに info だった (UG3 で、UI-LOC-001 が実質的な不適合なのに、既定で見えなかった)。**前の 3 つを、warning にした。`UIG-CTL101` は、info のまま** (違反の検出ではなく、人の確認を促すだけ。方針の唯一の例外として、Skill に明記)。**影響:** 直書きの文字列がある WPF は、warning になる (`new-solution` の WPF の生成直後も、`UIG-LOC001` が出る。既知の未対応に追加)。
- **Skill (`ui-design-review`):** (1) **付録 F.2 の報告の様式を、そのまま埋められる形で、`SKILL.md` に埋め込んだ** (適合も、「確認した項目」に、1 行ずつ)。(2) **WPF の DPI の既定の注記:** 宣言がなくても、既定で、システム DPI 対応 (「既定で PerMonitorV2 相当」と書かない。UG3 の誤り)。(3) **規則の引用は、本文を `grep` で確かめてから書く** (存在しない節の引用、§2.6 にない根拠の例を、注意として追加)。(4) 既知の未対応に UI-LOC-001 (WPF)、実プロジェクトでの検証の結果を記載。
- **Skill (`ui-test-first`):** 計画の表に、**列「守る規則 ID」**と、表の下に、**付録 E の項目の番号**を求める形に改めた (UG4: 規則 ID が、表の後ろの 1 段落に入り、付録 E との対応がなかった)。既存の画面で、静的検査の指摘が分かっているときは、「この場で直すか、別に直すか」を、承認の質問に含める。
- **テスト:** `tests/ui_guideline_check_test.sh` 69 件 (60 → 69: 重大度 4 件、様式・注記・引用・計画の表の記述)。`ui_test_first_skill_test.sh` (16)、`wpf_check_test.sh` (78)、`winforms_check_test.sh` (29)、`mfc_check_test.sh` (76)、`tools/check-formats.sh` は、通る。
- 設計: `docs/DESIGN.md` 4.45 (v2.26.1 の項)。

## [2.26.0] 2026-10-30 (Skill 側のみ。ホスト側の変更なし。疑似プロジェクトで検証済み。実プロジェクトでの確認は、未実施)

- **UI デザインガイドライン (v2.10、草案) を取り込み、`/ui-design-review` の Skill を追加した。** `skills/ui-design-review/references/UI-Design-Guidelines.md` (ガイドライン本体。`install.sh` で、バイト単位で配布される)、`SKILL.md`、`scripts/ui_guideline_check.py`。
  - **使い方:** (1) 設計: 計画に、付録 E (仕様書テンプレート) の該当項目と、守る規則 ID を書く。(2) レビュー: 静的検査 + 付録 F のチェックリスト (判定は、適合 / 不適合 / 対象外 / 確認不能)。(3) 規則の確認: ID で `grep` する (**本文は約 1,200 行。全文は読まない**)。
  - **`ui_guideline_check.py` (読み取り専用。Windows 不要):** WPF (XAML)、WinForms (`*.Designer.cs`)、MFC (`.rc` / `.vcxproj`) の、静的に判定できる規則を検査する。**15 コード** (`UIG-KEY006` `UIG-CTL091` `UIG-LAY007` `UIG-CTL003` / `UIG-CTL003T` `UIG-ACC001` `UIG-LAY005` `UIG-TYP001` `UIG-LOC001` `UIG-DPI001` `UIG-DPI002` `UIG-CTL100` / `UIG-CTL100V` / `UIG-CTL100U` `UIG-CTL101`)。**必須の規則への指摘は warning、推奨は info (`--all`)。** 終了コード: 0 (指摘があっても 0) / 2 (引数) / 3 (対象なし)。`--fail-on-warning` で、warning があれば 1。`--json` あり。
  - **新規生成のソリューションの、既知の未対応:** UI-DPI-002 (WPF / WinForms / MFC)、UI-CTL-100 (MFC。`pch.h` に、Common Controls のコンパイラ指令がない)、UI-ACC-001 (WPF の入力欄に、アクセシブル名がない) を、満たしていない。**テンプレートは、変えていない** (実機のビルドで確かめられないため)。DESIGN 4.45、NEXT-STEPS。
- **Skill:** `ui-test-first` (計画の表に、付録 E の項目と、守る規則 ID。Green のあとに、静的検査)、`add-feature` (UI 層のタスク)、`wpf-check` / `winforms-check` / `mfc-check` (案内の節) に、`/ui-design-review` への参照を追加。
- **テスト:** `tests/ui_guideline_check_test.sh` 60 件 (各コードの、検出と非検出 / テンプレートの内側と `ResourceDictionary` の除外 / 異なる Common Controls の版の衝突 / 終了コード / `--json` / 読み取り専用 / 生成したソリューションでの動作 / 検査の規則 ID が、参照文書の、有効な規則であること / 版の一致 / Skill の記述 / 配布)。`ui_test_first_skill_test.sh` (16)、`wpf_check_test.sh` (78)、`winforms_check_test.sh` (29)、`mfc_check_test.sh` (76)、`tools/check-formats.sh` は、変更なしで通る。
- 設計: `docs/DESIGN.md` 4.45。

## [2.25.0] 2026-10-30 (ホスト側に、任意のファイルを 1 つ追加。既存のファイルは、変更なし)

- **`host-tools/run_watchers.cmd` を追加: 候補をまとめて起動する。** `run_watchers.cmd [作業フォルダ] [/list]`。作業フォルダの**直下**で、`.slnx` / `.sln` があるサブフォルダを候補として、同じフォルダの `run_watcher.cmd` を起動する (ウォッチャーは、1 つのフォルダ用)。**`wt.exe` (Windows ターミナル) があれば、名前つきのウィンドウ `watchers` の、候補ごとのタブ**。ないとき、または `/windows` のときは、候補ごとに別のコンソールのウィンドウ。`/list` は、一覧だけ。名前が `.` で始まるフォルダは、飛ばす。すでに動いている候補は、`watch_and_build.ps1` の二重起動の拒否が断る。ASCII + CRLF (CP932 でも安全)。`run_watcher.cmd` / `watch_and_build.ps1` は、変えていない (ウォッチャーの再起動は、要らない)。
- `new_solutions.py create` の「次の手順」に、候補が 2 つ以上のとき、`run_watchers.cmd "<作業フォルダ>"` の案内を追加。`/new-solutions` の Skill と、`host-tools/README.md` にも記載。
- テスト: `tests/host_tools_static_test.sh` 42 件 (構造の静的な確認のみ。cmd は WSL で実行できない)、`tests/new_solutions_test.sh` 122 件。**実機の確認は、TEST-PLAN の NS11。**

## [2.24.5] 2026-10-30 (Skill 側のみ。ホスト側の変更なし。`test_guard` の段階 2)

- **`build_test_once.sh` / `uitest_once.sh` の出力の末尾に、`TEST_GUARD:` の行を、自動で足す** (新しい `test_guard_note.sh`)。Claude が、`check` を実行し忘れても、テストの改変が、目に入る。基準 (`.claude-logs/test_guard_base/`) があるときだけ、`test_guard.py check` を実行して、`TEST_GUARD: OK (...)` / `REVIEW (...)` / `ERROR (...)` (error の行を、最大 5 行つけて、「元に戻すか、止まって確認する」)。**基準がないときは、何も出さない** (「作れ」と促すと、Green のあとに `snapshot` を取られて、改変が、基準に取り込まれるため)。**1 行目と終了コードは、変えない** (`PASSED` のまま、`TEST_GUARD: ERROR` が付くことがある)。`check` は読み取りだけで、出力の行は、結果を変えない。`uitest_once.sh` は、スクリーンショットと trace の一覧のあと (最後) に出す。
- `build-test-loop` の Skill に、`TEST_GUARD:` の行の読み方 (出ない = 基準なし。出ないからといって、`snapshot` を取らない) を追加。
- 採らなかった (段階 2 の残り): 実装側の細工 (テストの入力値に対する固定の答え、`#ifdef TEST`) の検査。基準が、ソースにも要り、誤検出の見込みが高いので、見送り。
- テスト: `tests/test_guard_test.sh` 99 件 (基準なし → 出さない / OK / ERROR + TMG005 / フォルダなし / スクリプトの呼び出し)。**実機の確認は、TEST-PLAN の TG5。**

## [2.24.4] 2026-10-30 (Skill 側のみ。ホスト側の変更なし。NS2 の実機の結果から)

- **起動したフォルダの大文字小文字が、実際のフォルダ名と違っても、止まらない** (`build_once.sh` / `build_test_once.sh` (`uitest_once.sh` を含む) / `gtest_once.sh` / `package_once.sh`)。原因: サンドボックスが書き込みを許すのは、**起動したときの綴り**だけなのに、スクリプトが、パスを**実際の綴り**に直していたため、フラグを書けなかった (v2.24.2 までは、`ENV_ERROR` で止めるだけだった)。対策: 実際の綴りに直したあと、パスが起動したフォルダ (`$PWD`) の中なら、**起動したときの綴りに戻す** (`align_to_launch_case`)。Windows 側は、大文字小文字を区別しないので、ウォッチャーは、同じフォルダとして扱う。起動したフォルダの外のパスは、従来どおり、実際の綴りに直す。`ENV_ERROR` (rc=4) は、ほかの原因で書けないときのために、残す。
- テスト: `tests/loop_hardening_test.sh` 53 件 (4 本のスクリプトで、綴りの合わせ方を、文字列で確認)。**実機の確認は、TEST-PLAN の NS10。**

## [2.24.3] 2026-10-30 (Skill 側のみ。NS3 の実機の結果から)

- **`/new-solutions` の Skill に、GoogleTest (vcpkg) の仕上げのコマンドを、直接書いた。** 実機 (NS3) で、`/new-solution` を読み込んでいないセッションが、「A. の 5. と同じ」という参照を、たどれず、手順を探して、調査 (Explore) に回った。`package_once.sh "$候補" --timeout 1800 "vcpkg baseline" "vcpkg install"` を、自分の中に書き、「調査に回らず、この手順を使う」と明記した。
- テスト: `tests/new_solutions_test.sh` 121 件。

## [2.24.2] 2026-10-30 (Skill 側のみ。ホスト側の変更なし。NS2 の実機の結果から)

- **フラグを書けなかったとき、待たずに、理由を出す** (`build_once.sh` / `build_test_once.sh` (`uitest_once.sh` を含む) / `gtest_once.sh` / `package_once.sh`)。実機 (NS2) で、Claude Code を、実際のフォルダ名と大文字小文字が違う `todo` (実際は `ToDo`) で起動したところ、サンドボックスが、フラグの書き込みを許さず、**フラグがない = 回収された、と判定して、結果を最大 300 秒待ち、`TIMEOUT` になった**。ウォッチャーは、何も出さず、理由は、ユーザーに見えなかった。
  - フラグを書いた直後に、置けたかを確認し、置けていなければ、**その場で、`ENV_ERROR` (終了コード 4。ソースやテストの問題ではない) と、「何も始まっていない。最初から、やり直す」と出して、終わる**。
  - 起動したフォルダ (`$PWD`) の大文字小文字が、実際の名前 (`resolve_true_case` が、ディスクの綴りから出す) と違えば、両方の名前を挙げて、「実際の名前で、Claude Code を、起動し直す」と案内する。同じなら、書き込みの権限の確認を案内する。固定の名前は、書かない。
  - 契約: 終了コード 4 (`ENV_ERROR`) の意味を広げた (これまでの値は、変わらない)。
- テスト: `tests/loop_hardening_test.sh` に、4 つのスクリプトの検査を追加 (49 件)。**大文字小文字の違いの案内は、Linux (大文字小文字を区別する) では再現できず、自動テストなし。実機 (WSL の `/mnt/c`) で確認する**。

## [2.24.1] 2026-10-30 (Skill 側のみ。NS9 の実機の結果から)

- **`/new-solutions` の質問の出し方を直した。** 実機 (NS9) で、質問が、候補をまたいで、項目ごとに並び (`TodoCore` の種類 → `TodoWpf` の層 → ...)、どの候補の質問か、分かりにくかった。**候補ごとに、まとめて聞く** (種類 → 層 → テスト → UIテスト)。見出しに、候補の名前を入れる。共通の項目 (仕様書、名前空間) は、最後。候補の数と名前の質問の選択肢は、DLL を含む例も出し、「その他」は出さない。
- **`create` の出力に、`run_watcher.cmd` の場所を、足した** (ホスト側ツールの配置先にある、と書く。**配置先のパスは、固定で書かない**: `--host-dir` で変えられ、WSL 側のスクリプトは、ホストの配置先を、知らない)。
- テスト 120 件。

## [2.24.0] 2026-10-30 (Skill 側のみ。ホスト側の変更なし。疑似フォルダで検証済み)

- **複数の候補を作る入口を、`/new-solution` から分けて、`/new-solutions` にした。** 複数のソリューションを作るのは、まれな使い方なので、`/new-solution` は、**1 つのソリューションを作るだけ** (v2.23.1 の「A か C かの質問」は、廃止。質問なしで、新規作成に入る)。
  - `/new-solutions` (新しい Skill): 作業フォルダの `solutions.md` から、候補ごとのソリューションを作る (`create` / `sync-spec` / `resolve`)。スクリプト (`new_solutions.py`) は、これまでの場所 (`new-solution/scripts/`) のまま。
  - `/new-solution` を、`solutions.md` があるフォルダで実行すると、「`/new-solutions` で行う」と伝えて止まる (`.slnx` を作らない)。
  - **種類は、exe だけでなく、DLL も選べる** (`dll` / `lib` / `csharp-dll`。層は `none` でもよい)。スクリプトは、すでに対応していた。Skill に種類の一覧を明記し、テストを足した。
- **テスト:** `tests/new_solutions_test.sh` に、DLL の候補の作成と、2 つの Skill の記述の検査を追加 (117 件)。

## [2.23.1] 2026-10-29 (Skill 側のみ。文書の修正)

- **`new-solution` の、最初のモードの選び方を直した。** `.sln` も `solutions.md` もないフォルダでは、モード判定の表が、**黙って A (新規作成) になり、作業フォルダそのものが、ソリューションになる** (`ToDo.slnx` ができる) 不備があった (`solutions.md` は、C. の中で作るため、初回は、C. に入れなかった)。**先に、「1 つのソリューションか、複数の候補を作る作業フォルダか」を、質問する**ようにした。ユーザーが、すでに「複数の種類を比べたい」と言っている場合は C.、`--type` などで内容が指定されている場合は A.。`tests/new_solutions_test.sh` に、記述の検査を足した。TEST-PLAN の NS1 に、期待を足した。

## [2.23.0] 2026-10-29 (Skill 側のみ。ホスト側の変更なし。疑似フォルダで検証済み。実機: NS1 (作業フォルダでの一括作成) は確認済み、NS2〜NS6 は未実施)

- **作業フォルダの下に、候補ごとのソリューションを、宣言ファイル (`solutions.md`) から、まとめて作る (`new_solutions.py`)。** 同じ題材を、種類を変えて (WPF / WinForms / MFC など) 作り、個別に比べる用途。作業フォルダ (例: `...\repos\ToDo`) の `docs/` に、壁打ちのメモと仕様書の正本がたまり、候補は、その下の独立したソリューションになる。ウォッチャーは、候補ごとに 1 つ (ホスト側は、変えない)。
  - `create [--dry-run]`: **1 つでも不正なら、何も作らない** (宣言の検査 + 候補ごとの `new_solution.py --dry-run`)。すでに `.slnx` がある候補は、触らない (行を足して再実行すると、足した分だけ作られる)。仕様書 (と「元:」のメモ) を、各候補に取り込み、ハッシュを `docs/specs/.spec-sync.json` に記録する。全候補の `CLAUDE.md` に、「## 比較の候補」の節 (自動生成。改行コードを保つ) を書く・更新する。GoogleTest (vcpkg) の仕上げと、最初のベースライン確認は、しない (候補ごとのウォッチャーが要る)。
  - `sync-spec [--dry-run]`: 作業フォルダの仕様書 (正本) の更新を、各候補のコピーへ反映する。**候補側で編集されたコピーは、上書きせず、衝突として報告する** (終了コード 1)。テストケースの種 (`*.cases.md`) は、更新しない。
  - `resolve <作業フォルダ> [<候補名>]`: 対象のソリューションのパスを、1 行で出す (カレントが、ソリューションなら、そのフォルダ。候補が複数で、名前がなければ、終了コード 2 と候補の一覧)。
- **Skill:** `new-solution` に「C. 作業フォルダ (複数の候補を、まとめて作る)」を追加。`auto-build` / `build-test-loop` / `add-package` / `cpp-test-first` / `wpf-test-first` / `ui-test-first` / `add-feature` の前提に、「作業フォルダで起動しているときは、`resolve` で対象の候補を決める」を追加 (`add-feature` の `"$PWD"` は `"$SLN"` に)。`update-from-ideas` は、作業フォルダでは、構成案を出さず、`sync-spec` を案内する。`brainstorm` に、作業フォルダの注記。
- **テスト:** `tests/new_solutions_test.sh` (宣言の検査 9 種類、何も作らない、冪等、行の追加、CRLF、同期の 6 状態、`resolve`、Skill の記述。疑似フォルダで、`new_solution.py` が実際に生成する)。
- 設計: `docs/DESIGN.md` 4.44。

## [2.22.0] 2026-10-29 (Skill 側のみ。ホスト側の変更なし。疑似プロジェクトで検証済み。実プロジェクトでの確認は、未実施)

- **`test_guard.py` を追加 (`build-test-loop/scripts/`)。「Red を確認したあとの、テストの改変」を、基準との比較で検出する** (読み取り専用。Windows もウォッチャーも不要)。`snapshot` で、テストファイルを `.claude-logs/test_guard_base/` にコピーし、`check` で、いまのテストと比べる。これまで、`build-test-loop` の「止めどき」5 の禁止事項は、文章だけで、守られたかを確かめるのは、人の `git diff` だけだった。
  - 検査: `TMG001` テストの削除 (error)、`TMG002` `[Ignore]` / `Inconclusive` / `GTEST_SKIP` / `DISABLED_` / 既存のテストへの `[TestCategory]` (error)、`TMG003` アサーションがゼロ (error)、`TMG004` アサーションの減少 (warning)、`TMG005` アサーションを弱める (error)、`TMG006` 許容誤差の拡大 (warning)、`TMG007` `[Timeout]` の延長・`Sleep` の追加・待ちの延長 (warning)、`TMG008` `catch` の追加・例外を期待するアサーションの削除 (warning)、`TMG009` テストを実行から外す設定 (error)、`TMG010` アサーション行の書き換え (review)、`TMG011` Fake・ヘルパー・Setup・設定の変更 (review)。終了コード 0 / 1 / 2 / 3。
  - テストは、`[TestMethod]` / `TEST` / `TEST_F` / `TEST_P` / `TYPED_TEST` を単位に、名前で突き合わせる。コメントは無視する。文字コード・改行だけの変更、アプリのソースの変更、支援ファイル (`UiDialogs.cs` / `UiTestBase.cs`) の変更では、指摘が出ない。
  - **承認の扱い:** ユーザーが改変を承認したら、`snapshot` をやり直す (基準の更新)。**鍵ではなく、検知器** (基準のコピーを書き換えられたら、すり抜ける。ヘルパーへの判定の移動と、実装側の細工は、検出できない)。
- **Skill:** `build-test-loop` に「テストの改変の検査」の節と、「止めどき」5 からの参照。`wpf-test-first` / `cpp-test-first` の 6. (テスト確定後に `snapshot`、実装のあと `check`)、`ui-test-first` の 3. / 4. (Red 確認後に `snapshot`、毎回の実行の前後に `check`)、`add-feature` の 5.-3。
- **テスト:** `tests/test_guard_test.sh` (92 項目: 誤検出がないこと 10 種類、各コードを 1 つずつ入れた検出、承認後の再 snapshot、`--json` / `--max-lines`、終了コード)。
- **設計の出どころ:** Copilot の「UI テストファースト開発の、ハーネスとガードの案」を、批判的に検討し、**取り入れたのは、「文章の規則を、機械判定にする」部分だけ** (`docs/DESIGN.md` 4.43)。

## [2.21.1] 2026-10-28 (ホスト側と Skill 側。実機で未確認)

- **`package_once.sh` / `gtest_once.sh` に、実行 ID の照合と、処理中の印を入れた** (v2.20.0 で、`build_once.sh` などに入れたものと同じ)。フラグに、実行 ID を **コメント行** で書く (gtest: 2 行目の `# run=<ID>`。1 行目は、タグのまま。package: 先頭の `# run=<ID>`。古いウォッチャーは、コメントを、タグや操作と取り違えない。新しい Skill と古いウォッチャーの組み合わせでも動く)。ウォッチャーは、結果のマーカーの直前に、同じ ID を `run_id.txt` に書く。古い実行 (`TIMEOUT` であきらめたが、ウォッチャーは続けていた `vcpkg install` など) が、あとで書いたマーカーを、今回の結果と取り違えない。
- **ウォッチャーが処理中 (`watcher_busy.txt`) のときは、`WATCHER_NOT_RUNNING` と誤報しない。** `TIMEOUT` では、回収されていないフラグを取り下げ、メッセージに「ウォッチャーが空くまで、次の実行をしない」と書く。`CLAUDE_PICKUP_WAIT` で、回収の待ち時間を変えられる (既定 15 秒)。
- **ウォッチャー:** `Get-RunIdFromFlag` が、コメント形式 (`# run=<ID>`) も読む。gtest / package のブロックが ID を読み、`Write-GtestMarker` / `Write-PackageMarker` が、マーカーの直前に `Write-RunId` を呼ぶ。gtest のフラグの 1 行目がコメントなら、既定のタグ。

## [2.21.0] 2026-10-28 (Skill 側。GoogleTest の既定を vcpkg に変更。PoC と、生成物の実機での確認済み)

- **`--gtest auto` の既定を、vcpkg にした** (`new_solution.py` / `add_layer.py`)。判定: 既存の `gtest` プロジェクト → source / `packages\` に GoogleTest の NuGet パッケージがある (すでに旧方式) → nuget / **それ以外 → vcpkg**。以前の「兄弟フォルダの `packages\` をコピーできれば nuget」は、`--gtest nuget` を明示したときだけ。`--gtest vcpkg` を追加。
- **vcpkg 方式の生成物:** ソリューション直下の `vcpkg.json` に `gtest` (ネットワークは使わない。`builtin-baseline` は、ウォッチャー経由の `package_once.sh "vcpkg baseline" "vcpkg install"` で入る)、テスト exe の `.vcxproj` に `<PropertyGroup Label="Vcpkg">` (`x64-windows-static-md`)、テスト exe ごとに `main.cpp` (`gtest_main` は自動でリンクされないため)、`.gitignore` に `vcpkg_installed/`、`CLAUDE.md` に vcpkg の節。DLL の `.vcxproj` には、Vcpkg の設定を入れない。出力: `GTEST_MODE: vcpkg` / `GTEST_VCPKG: present | no-baseline | to-add`。
- **メインの exe の保護 (`protect_main_exes`):** vcpkg 方式のテスト exe を、アプリの exe と取り違えないよう、`vcxproj` のコメントの `GoogleTest` で、除く。
- **互換:** `cpp_pkg.py setup` は、vcpkg 方式のテスト exe を「設定済み」として飛ばし、ほかのプロジェクトに足す。nuget 方式・source 方式は、従来どおり使える。
- **違い:** 出力の「Running main() from ...」の行が出ない。`gtestd.lib` ではなく、構成ごとの `gtest.lib`。GoogleTest は C++17 以上が必要 (生成するプロジェクトは C++20)。結果の要約 (`PASSED` / `FAILED`) の形は、変わらない。
- **高速化:** vcpkg の既定のバイナリキャッシュのみ (PoC: 初回 35 秒、キャッシュありの再実行 12 秒)。共有フォルダ (`VCPKG_BINARY_SOURCES`) は、大きなライブラリ向けの任意の設定。
- **Skill:** `add-package` の「GoogleTest は対象外」を改め、`TIMEOUT` は「報告して止まる」(v2.20.0 の止めどきと整合。以前は「1 回だけ再試行」)。`new-solution` / `cpp-test-first` / `DLL-LAYOUT.md` を更新。
## [2.20.1] 2026-10-28 (ホスト側。実機で確認済み)

- **ウォッチャーの起動時に、環境変数 `GTEST_*` を消す** (`GTEST_FILTER`、`GTEST_REPEAT`、`GTEST_SHUFFLE` など)。GoogleTest はこれらを自動で読むため、親のコマンドプロンプトに `GTEST_FILTER=NoSuchTest*` が残ると、全テストが 0 件になり、`ENV_ERROR` になる (GoogleTest の vcpkg 化の PoC で、原因の特定に時間がかかった)。消したときは `[ENV] removed ...` を表示する。絞り込みは、`-TestArgs --gtest_filter=...`。0 件の `ENV_ERROR` のメッセージにも、この旨を追記。

## [2.20.0] 2026-10-28 (ホスト側と Skill 側。自動修正ループの堅牢化: 批判的レビューの指摘への対応。ホスト側は実機で未確認)

- **実行 ID の照合:** スクリプト (`build_once.sh` / `build_test_once.sh` / `uitest_once.sh`) が、フラグの 1 行目に `run=<ID>` を書き、ウォッチャーが、結果のマーカーを書く直前に、同じ ID を `.claude-logs/run_id.txt` に書く。スクリプトは、一致する結果だけを受け取る (前の実行が、あとから書いた、古い結果を、今回の結果と取り違えない)。古いウォッチャーは、書かない → 従来どおり。**`TIMEOUT` (rc 5) は、再試行せず、停止して報告する** (以前は「1 回だけ再試行可」)。`TIMEOUT` のとき、回収されていないフラグは、取り下げる。
- **処理中の印:** ウォッチャーが、処理 (ビルド・テスト・gtest 取得・パッケージ操作) の間だけ、`.claude-logs/watcher_busy.txt` を置く (起動時に、残りを消す)。処理中は、`WATCHER_NOT_RUNNING` (rc 3) とは言わず、`TIMEOUT` まで待つ。`WATCHER_NOT_RUNNING` のメッセージに、対象のフォルダの確認を足した。
- **gtest の `[  PASSED  ] 0 tests.` を `ENV_ERROR` に** (テストが 1 件も実行されていない)。
- **Skill:** `build-test-loop` に「止めどき」の節 (回数の数え方、再試行しないもの、`TEST_TIMEOUT` の 2 回、**実装側の細工の禁止**、テストファイルの編集は機械的な追従だけ、実行 ID の説明)。`auto-build` / `build-test-loop` の表に、`TIMEOUT` (停止) と `BAD_ARGS` を整理。`wpf-test-first` / `cpp-test-first` に、ベースライン (Red の前)、**Green の完了条件 (新しいテストが、実際に実行されたこと)**、バグ修正ではスタブを置かない。`add-feature` に、止めどきの参照。
- **UI:** `uitest_once.sh` は、テストまで届いた実行 (rc 0 / 1 / 7) だけ、スクリーンショットと trace を表示する。待ち時間の既定 = 600 + UI テストのプロジェクトの数 × (`--ui-timeout`、なければ 600) + `--hold` + 120 (最低 900)。`--filter` の、末尾の `\` と CR を拒否。ウォッチャーは、フラグを UTF-8 で読み、`filter=` を、コメントを除く前に読む (`#` を含められる)。`UiTestBase`: `Find` が 5 秒まで探し直す、`StopApp` が null に強い、`Snap(名前, ウィンドウ)`。`UiDialogs` は `partial`。`ui-test-first`: `Preview_<画面>`、回帰は `TestCategory!=Preview`、ループの既定は `--separate` (メニューを開くテストは、別クラスで `--visible`)、visible の了承、`TEST_TIMEOUT` の扱い (`ui-trace.txt` の最後の行、延長は 1 回、2 回続いたら停止)、MFC の ID の探し方、後始末。
- **パスの大文字小文字を、実際のものに直す** (`build_once.sh` / `build_test_once.sh` / `package_once.sh` / `gtest_once.sh`。`resolve_true_case`)。WSL の `/mnt/c` は、大文字小文字を区別しないが、Claude Code のサンドボックスの書き込み許可は、区別して比較するため、パスの大文字小文字が、実際と違うと、結果ファイルの削除・フラグの書き込みが失敗し、古い結果を読んでいた (実機で確認、修正は、コンソールの Claude が、配置先で行い、それをリポジトリに取り込んだ)。
- **実機で確認 (2026-10-28):** 実行 ID、処理中の印、処理中のビルドが `TIMEOUT` になりフラグが取り下げられること、直後の実行が自分の結果を受け取ること、ウォッチャー停止時に前回の画像を出さないこと、gtest の 0 件が `ENV_ERROR` になること。
- DESIGN 4.40 (指摘と、直した内容、直していないこと)。
- テスト: `tests/loop_hardening_test.sh` (新規、20 件)、`tests/host_tools_static_test.sh` (37 件)、`tests/ui_tests_gen_test.sh` (61 件)、`tests/uitest_once_test.sh`。

## [2.19.0] 2026-10-27 (ホスト側と Skill 側。目視確認 (プレビュー): UI テストは裏で、見たい画面だけ、ユーザーのデスクトップに出す。ホスト側は実機で未確認)

- **`UiTestBase` に `HoldForViewing()` と `Snap(名前)` を追加** (生成される `UiTestBase.cs`)。`HoldForViewing` は、環境変数 `UITEST_HOLD_SEC` の秒数だけ、いまの画面を見せる (指定がなければ、すぐ戻る。ウィンドウを閉じると、早く終わる)。`Snap` は、裏でも、PNG を残す。**`PreviewUiTests.cs` (新規。`[TestCategory("Preview")]`、アサーションなし) を生成する。** `--refresh-support-files` は、なければ足し、あれば上書きしない。
- **`uitest_once.sh` に `--hold 秒` と `--preview [秒]` を追加** (`--preview` = `--visible --hold 60`)。flag の `hold=` として、ウォッチャーへ。**`watch_and_build.ps1`:** `hold=` (flag だけ) を読み、環境変数 `UITEST_HOLD_SEC` でテストへ渡す。制限時間は、`hold + 120` 秒以上に、自動で延ばす。`[UI]` の行に `hold` も表示。
- **`uitest_once.sh --present` (デモとして再生):** `--visible` + `--slowmo 800` (指定がなければ) + `present=1` (flag)。ウォッチャーが、環境変数 `UITEST_PRESENT` でテストへ渡す (ユーザーのデスクトップに、強制)。`UiTestBase.Find` / `OpenModal` が、操作する要素を、赤い枠で囲む (`Highlight`)。`--separate` とは、同時に使えない。**再生するのは、`--filter` で指定したテストだけ** (`--filter` が必須。ないと BAD_ARGS。ウォッチャーも、`filter=` がなければ、`present=1` を無視する)。
- `ui-test-first` Skill に「目視確認」の節 (裏で回す側は `--separate`、見せるときは `--preview`、見せる前に告知、Claude 用の `Snap`)。`build-test-loop/SKILL.md`、生成される `CLAUDE.md` にも追記。DESIGN 4.39。
- **ウォッチャー: `--filter` に一致するテストが 0 件のときの、`ENV_ERROR` の文言を、専用のものに** (`no test matches the filter: ...` と、式の書き方の注意。以前は、「GoogleTest / アダプタの不備」を疑わせる汎用の文言だった)。終了コードと、1 行目 (`ENV_ERROR`) は、変えない。
- **ウォッチャー: UI テストの各段階の時刻を、`.claude-logs\ui-timing.txt` に残す** (トリガーの検知、ビルド完了、WPF の描画設定、`Invoke-Tests`、`dotnet test` の開始・終了、デスクトップ用のランナーの初回のコンパイル)。ビルド完了から UI テスト開始までに、長い空白 (実機で、14.5 分が、1 回だけ) があったときの、原因の切り分け用。実行ごとに、作り直す。
- **修正 (リリース前に、実機で発見):** 空の `trigger_uitest.flag` で、ウォッチャーが落ちた (`Get-Content -Raw` が `$null` を返し、`$null -replace` が配列になって `Trim()` が失敗)。`$null` を `""` にしてから使う。静的テストを追加。
- **既存のプロジェクトは、`--refresh-support-files` で、`UiTestBase.cs` を更新する** (旧い版のままだと、`--present` の赤い枠が出ず、操作の間隔が約 3 倍になる)。
- **実機で確認 (WPF = 2026-10-27、WinForms と MFC = 2026-10-28。赤い枠は、目視):** `--refresh-support-files`、`--filter`、`--ui-timeout`、`--present` (赤い枠、`--filter` 必須)、`--preview` / `--preview 20` (ウィンドウを閉じると、早く終わる)、`--separate`。`--filter` が 0 件のときは、`ENV_ERROR` (終了コード 4)。WinForms も、MFC も、同じ項目を確認した (2026-10-28。MFC の赤い枠も、目視)。3 つのフレームワークで、実機で確認済み。
- テスト: `tests/ui_tests_gen_test.sh` に 5 件 (59)、`tests/uitest_once_test.sh` に 9 件 (25)、`tests/host_tools_static_test.sh` に 3 件 (30)、`tests/ui_test_first_skill_test.sh` に 3 件 (16)。

## [2.18.0] 2026-10-27 (ホスト側と Skill 側。UI テストを、ビルド → テストの流れから切り離し、`/ui-test-first` のループを作る。ホスト側は実機で未確認)

- **方針の変更:** **UI テストは、ビルド → テスト (`build_test_once.sh`) の流れに、含めない。** `PASSED` になっても、自動で、続けて実行しない。ユーザーが求めたときと、`/ui-test-first` のループの中だけ、`uitest_once.sh` で、別に実行する。`add-feature` / `cpp-test-first` / `wpf-test-first` / `build-test-loop` / `new-solution` の Skill、`rules/winforms-csharp.md`、生成される `CLAUDE.md` の記述を、そろえて変更した (以前の「Green のあとに、続けて実行する」「UI テストファーストは、しない」は、取り下げ。DESIGN 4.38)。
- **`/ui-test-first` (新規 Skill):** 画面を、プロンプトで作りながら、UI テストを先に書き、`--filter` で絞って、繰り返し実行する (計画で 1 回承認 → Red → 最小の View → 実装 → Green → 全 UI テストの回帰)。
- **`uitest_once.sh` に `--filter 式` と `--ui-timeout 秒` を追加** (flag の `filter=` / `timeout=` として、ウォッチャーへ。`--ui-timeout` が 780 以上なら、待ち時間は、`秒 + 120`)。**`watch_and_build.ps1`:** flag と `uitest.settings` の、`timeout=` (UI テストの制限時間。優先順: flag > `uitest.settings` > `-UiTestTimeoutSec` / `WATCH_UI_TIMEOUT_SEC`) と、flag の `filter=` (`dotnet test --filter`。UI テストのプロジェクトだけ。引用符・バッククォート・改行は、拒否) を読む。`[UI]` の行に、`timeout` と `filter` を表示。生成される `uitest.settings` に、`timeout=` の説明 (コメント) を足した。
- 生成される `CLAUDE.md` の「進め方」に、`/ui-test-first` を追加。README の Skill の説明を更新。
- テスト: `tests/ui_test_first_skill_test.sh` (新規、13 件)、`tests/uitest_once_test.sh` に 3 件 (16 件)、`tests/host_tools_static_test.sh` に 3 件 (27 件)、`tests/ui_tests_gen_test.sh` の文言を更新。

## [2.17.0] 2026-10-27 (Skill 側。ダイアログの UI テストの、第 2 弾の取り込み。単体テストのみ。生成した C# は、実機でコンパイルしていない)

- **`UiDialogs.cs` に、実機の PoC (WinForms / WPF / MFC) で確かめた方法を取り込んだ:** `SendMessage` を 5 秒のタイムアウトつきに (固まったアプリへの同期 SendMessage で、テストごと殺されるのを防ぐ)。`SelectTab(tab, 名前, 全タブの名前...)` / `SelectTab(tab, 順番)` (**WinForms / MFC は、タブの名前を、並び順で全部渡す**。UIA の TabItem は、信用できない)。`ClickColumnHeader` / `ListItems` / `SetNumeric` / `ToggleTreeNode` / `OpenDropDown` / `FindCalendar` / `PostKey` / `FocusAndKeys` / `Vk`。`PressDialogButton` は、失敗したら `ForceCloseDialog` で閉じる。`GetAppWindow` (入力インジケーターの小窓を除く。`UiTestBase` が使う)。**契約の変更:** `SelectTab(tab, name)` は、WinForms / MFC では、全タブの名前を、渡さないと、失敗する (WPF は、従来どおり)。
- **`winforms-check` WFD008 (新規):** `ListView` の `CheckBoxes = true` と `View.Tile`。 **`wpf-check` UI004 (新規):** UI テストがあるとき、`CheckBox` を `Click` だけで受けている。
- 規約: `rules/winforms-csharp.md` 6.3.1、`rules/wpf-csharp.md`。`build-test-loop/SKILL.md` に、「コントロール別の、実機の結果の表」と、第 2 弾の道具。生成される `CLAUDE.md` の UI テストの節にも追記。`docs/NEXT-STEPS.md` の「ダイアログのテスト」を、完了に。DESIGN 4.37。
- **実機で確認 (2026-10-27):** 生成した C# が、WinForms / WPF / MFC で、コンパイルでき (警告 0)、ひな形の UI テストが通った。`uitest.settings` どおりに、デスクトップが選ばれた (WPF = `Default`、他 = `ClaudeUiTest...`)。
- テスト: `tests/ui_tests_gen_test.sh` に 6 件、`tests/winforms_check_test.sh` に WFD008 の 2 件、`tests/wpf_check_test.sh` に UI004 の 2 件。

## [2.16.0] 2026-10-27 (ホスト側と Skill 側。UI テストのデスクトップの既定を、UI テストのプロジェクトの `uitest.settings` に持たせ、1 回ごとに、Claude から指定できる。ホスト側は実機で未確認)

- **`<アプリ>.UITests/uitest.settings` (新規):** UI テストを実行するデスクトップの既定 (`desktop=visible` = ユーザーのデスクトップ / `separate` (別名 `invisible`) = 別のデスクトップ、`slowmo=N`)。**`add_ui_tests.py` (と `new_solution.py --ui-tests flaui`) が、プロジェクトを作るときに書く: WPF は `visible`** (WPF のメニューのポップアップが、別のデスクトップでは、開かないため)、**それ以外は `separate`**。`--refresh-support-files` は、なければ足し、あれば上書きしない。WPF とそれ以外の切り替えを、ウォッチャーの判定でなく、このファイルに統一した。
- **`uitest_once.sh` に、`--visible` / `--separate` (別名 `--invisible`。WPF でも、別のデスクトップにする) / `--slowmo N` を追加** (ウォッチャーを `run_watcher_visible.cmd` に切り替えなくてよい)。指定は、`trigger_uitest.flag` の中身 (`desktop=visible|separate`、`slowmo=N`) として渡る (`build_test_once.sh` の環境変数 `BUILD_TEST_FLAG_CONTENT`)。`--visible` と `--separate` の同時指定、数字でない `--slowmo` は、`BAD_ARGS` (終了コード 2)。指定がなければ、フラグは空 (従来どおり)。
- **`watch_and_build.ps1`: `-UiTestDesktop` の既定値を `auto` に (`WATCH_UI_DESKTOP` の既定も同じ。`visible` = `default`、`invisible` = `separate` の別名を追加)。** 優先順: flag の指定 > `-UiTestDesktop` / `WATCH_UI_DESKTOP` (`default` / `separate`) > UI テストのプロジェクトの `uitest.settings` (複数あれば、1 つでも visible なら visible) > separate。`slowmo=` も同じ順。フラグは、消す前に読む。実行ごとに、`[UI] desktop: ... (理由)` を表示。**ウォッチャーに、フレームワークの判定はない。**
- **契約の変更:** ウォッチャーは、`uitest.settings` がないプロジェクトを、別のデスクトップで実行する (従来どおり)。**既存の WPF の UI テストのプロジェクトは、`uitest.settings` を足す (`add_ui_tests.py <フォルダ> --refresh-support-files`) まで、別のデスクトップのまま。**
- `wpf_menu_note.sh` の文言を変更 (`uitest.settings` に `desktop=visible` がなければ「書く」、あれば「設定に従い、ユーザーのデスクトップで実行される。触らない」。別のデスクトップの記録があるときだけ、2 行目)。`UiDialogs.cs` の失敗メッセージと、生成される `CLAUDE.md` の記述も、同様。`build-test-loop/SKILL.md` (実行前に、ユーザーに、触らないよう伝える)、`auto-build/SKILL.md`、`host-tools/README.md`、DESIGN 4.36 を更新。
- テスト: `tests/uitest_once_test.sh` (13 件)、`tests/wpf_menu_note_test.sh` (13 件)、`tests/ui_tests_gen_test.sh` に `uitest.settings` の 6 件 (49 件)、`tests/host_tools_static_test.sh` に文字列の確認を追加 (24 件)。

## [2.15.0] 2026-10-26 (ホスト側の変更。Linux では検証できない。単体の静的テストのみ。実機は未確認)

- **`watch_and_build.ps1`: `-UiTestTimeoutSec` の既定値を、環境変数 `WATCH_UI_TIMEOUT_SEC` から読む** (なければ 600。明示した引数が優先)。UI テストが多く、600 秒で `TEST_TIMEOUT` (強制終了) になるとき、`set WATCH_UI_TIMEOUT_SEC=1800` で長くできる。起動画面の `UI test` の行に、`timeout N s` と出る (既存の表示)。
- `host-tools/README.md`、`build-test-loop/SKILL.md` (「UI テストが多いとき」の節。分割・ログの 1 行ごとの書き出しも)、DESIGN 4.35 を更新。

## [2.14.0] 2026-10-26 (Skill 側。UI テストの道具 `UiDialogs` の取り込み。単体テストのみ。生成された C# は、実機でコンパイルしていない)

- **`add_ui_tests.py` が、`<アプリ>.UITests/UiDialogs.cs` を、作る** (WinForms / WPF / MFC で、実機で確かめた、ダイアログ・メニュー・コンボ・リスト・スライダー・スクロールバー・タブ・MessageBox・ファイルダイアログの操作を、`FrameworkId` とウィンドウハンドルの有無で、自動で切り替える)。`UiTestBase` に、`OpenModal` / `WaitModalClosed` / `WaitWindow` / `WaitWindowClosed` を足した。`--refresh-support-files` が、`UiDialogs.cs` も、作る (既存のプロジェクトへ、足せる)。WPF のメニューを、別のデスクトップで開こうとすると、`run_watcher_visible.cmd` を案内する失敗にする。
- 生成される `CLAUDE.md` の「UI テスト (FlaUI)」の節に、`UiDialogs` の使い方、「連動の規則は、純粋な関数の単体テスト、UI テストは、ダイアログごとに、煙テスト 1 件」、メニューの注意を追記。`build-test-loop/SKILL.md` に、「ダイアログ・メニュー・コンボなどの UI テスト」の節を追加。`rules/winforms-csharp.md` 6.3 に、「メニューの `Click` で、ダイアログを直接開かない (`BeginInvoke`)」「`AccessibleName`」を追記。DESIGN 4.34 (フレームワークごとの方法の表)。
- テスト: `tests/ui_tests_gen_test.sh` に 11 件 (43 件)。
- **実機で確認 (`UiHelpWf` / `UiHelpWpf` / `UiHelpMfc`、2026-10-26):** `UiDialogs.cs` を含む UITests のコンパイルは、3 つとも成功。WPF は、ひな形の UI テスト 3 件が通り、MFC は 1 件が通った。
- **修正 (実機で見つかった、既存の不具合): WinForms のメインの `MainForm.cs` が、`error WFO1000` でビルドできなかった** (既定の TFM を `net10.0` にしたため。.NET 9 以降の WinForms 解析が、デザイナーが保存しない公開プロパティ (`IMainView` の `PersonName` / `Greeting` / `CanClear`) を、エラーにする)。生成する `MainForm.cs` の 3 つのプロパティに、`[Browsable(false)]` と `[DesignerSerializationVisibility(DesignerSerializationVisibility.Hidden)]` を付けた (`using System.ComponentModel;` を足した)。`tests/new_solution_winforms_test.sh` に 1 件 (40 → 41 件)。`rules/winforms-csharp.md` にも、追記。

## [2.13.0] 2026-10-26 (Skill 側。WPF のメニューがあるときの、ウォッチャーの使い方の通知。単体テストのみ)

- **`build-test-loop/scripts/wpf_menu_note.sh` (新規):** `UseWPF` のプロジェクトの XAML に、`Menu` / `MenuItem` / `ContextMenu` があるときだけ、「メニューの開閉を含む UI テストは、ウォッチャーを `run_watcher_visible.cmd` で起動して実行する (別のデスクトップでは、WPF のメニューのポップアップが開かない)」を、`NOTE:` の 2 行で知らせる。`build_once.sh` (auto-build) と `build_test_once.sh` (`uitest_once.sh` を含む) が、終了時に呼ぶ。**1 行目と終了コードは、変えない。** `bin` / `obj` の XAML と、WPF でないプロジェクトは、対象外。直近の UI テストが `desktop: Default` なら、出さない。
- `build-test-loop/SKILL.md` と `auto-build/SKILL.md` に、`NOTE:` が出たときの扱い (ユーザーに伝える) を追記。DESIGN 4.33。
- テスト: `tests/wpf_menu_note_test.sh` (新規、11 件)。

## [2.12.0] 2026-10-25 (Skill 側。既定の TFM を、`net8.0` から `net10.0` に。単体テストのみ。実機は未確認)

- **新規作成の既定の TFM が `net10.0` になった** (アプリは `net10.0-windows`、ライブラリとテストは `net10.0`)。方針: 明示しない限り、最新。`--tfm` / 構成案の `TFM:` で、変えられる。**ホストに SDK 10 が必要。** 既存のソリューションは、`.csproj` から TFM を読むので、影響しない (`add_project.py` / `add_ui_tests.py`)。
- **最新の版が STS (例: .NET 11) のときは、質問して決める:** `new-solution/SKILL.md` の手順に追加 (既定は、最新の LTS。スクリプトの挙動は、変えない)。
- `SKILL.md` / `PROJECT-LAYOUT.md` / `rules/*.md` の既定の記述と、生成物を検証する `tests/*.sh` の期待値を更新。DESIGN 4.32。

## [2.11.0] 2026-10-25 (Skill 側。`/brainstorm` → `/update-from-ideas` の成果を、`new_solution.py --spec` が、積極的に取り込む。単体テストのみ。実機は未確認)

- **構成案のキーを拡張:** `UIテスト` (`none` | `flaui`)、`TFM` (.NET のみ。C++ では、注意を出して、読み飛ばす) を、`--spec` が読む。`層` は、`logic:OrderLogic,data` のように、名前つきでも書ける (従来から動いたが、書式を、`update-from-ideas` に明記した)。
- **仕様書の取り込み (新規 `scripts/spec_import.py`):** 新規作成のとき、`--spec` が、(1) 仕様書と `元:` のメモを `docs/specs/`・`docs/ideas/` に置く (すでにあれば何もしない)、(2) 「具体例」「境界値と異常系」の表から、テストケースの種 `docs/specs/<名前>.cases.md` を作る (E1.. / B1..。既存なら上書きしない)、(3) `CLAUDE.md` に「## 仕様書」の節を足す。`--dry-run` は、予定だけを示す。
- `update-from-ideas` の構成案の説明に、`winforms` / `csharp-dll` (層は logic / data のみ)、UIテスト、TFM を追加。`add-feature` は、ケースの種 (`.cases.md`) を読み、WinForms / C# DLL も対象と明記。
- テスト: `tests/new_solution_spec_import_test.sh` (新規)。

## [2.10.1] 2026-10-25 (Skill 側。`build_test_once.sh` の成功時の要約。単体テストのみ。再配置のあとの実機確認は未実施)

- **`build_test_once.sh` が、`PASSED` のとき、2 行目に、要約の 1 行を出す:** `build: SUCCESS / tests: 6 passed (DataLayer.Tests 1, LogicLayer.Tests 5)` (スキップがあれば `6 passed, 1 skipped`。ソースが 6 つを超えれば `... +N more`)。**1 行目の `PASSED` と、終了コードは、変えない** (Skill が読むのは 1 行目)。以前は、`PASSED` の 1 行だけで、テストの件数を知るために、ログファイルを別に読む必要があった。警告の行は、その次。`uitest_once.sh` も、同じ (`build_test_once.sh` を呼ぶため)。
- `summarize_test_log.py` に、`--passed-line --results-dir <dir>` を追加 (構造化された結果 (trx / GoogleTest の XML) から、1 行を出す。結果が 1 件もなければ、終了コード 3 で何も出さない。`<test_error.log>` は要らない)。`build_test_once.sh` の `show_passed_line` が呼ぶ。
- テスト: `tests/summarize_test_log_test.sh` (9 件追加。43 件)、`tests/fake_watcher_test.sh` (構造化された結果つきの PASSED のケースを追加)。
- `build-test-loop/SKILL.md` の `PASSED` の説明を更新。
- **実機で確認 (H9、2026-10-25、`WfFull`):** `PASSED` の次の行に、`build: SUCCESS / tests: 6 passed (DataLayer.Tests 1, LogicLayer.Tests 5)` が出た。`uitest_once.sh` は、未確認。

## [2.10.0] 2026-10-25 (ホスト側の変更。Linux では検証できない。単体の静的テストのみ。実機は未確認)

- **ウォッチャーが、ソリューション (`.sln` / `.slnx`) がなくても起動でき、トリガーのたびに、フォルダから探し直す:** これまでは、起動時に、ソリューションを探して、なければ終了していた。そのため、`new_solution.py` で作る**前**には、ウォッチャーを起動できず、生成のあとに、起動し直す手間があった (実機の確認で、何度も、ここで止まった: `WATCHER_NOT_RUNNING`)。
  - `watch_and_build.ps1`: `-SolutionPath` を、省略可能にした (明示したときは、従来どおり。存在しなければ、終了コード 2)。**`Update-SolutionState`** (新規) が、ソリューションのパス・フォルダ・プロジェクトの一覧・C++ / .NET の判定・Platform (`auto` の解決)・ビルドの機能 (`cpp` / `restore`)・種類の表示を、まとめて決め直す。起動時と、**ビルド / テスト / UI テスト / GoogleTest 取得 / パッケージの、各トリガーが来るたび**に、呼ぶ (起動後に、ソリューションができた・プロジェクトが増えた場合も、再起動が要らない。**以前は、プロジェクトの一覧だけを読み直していたので、C++ だけで起動したあとに、.NET の UI テストを足すと、`restore` が付かない可能性があった。これも、直る**)。`Find-SolutionFile` は、`.slnx` を優先し、`.sln` は拡張子を厳密に確認する (8.3 の短い名前で、`*.sln` が `.slnx` に一致する問題)。
  - **トリガーが来たときに、ソリューションがなければ、ビルドせずに、環境エラー (終了コード 2) として返す** (`build_result.txt` = `FAILED`、`build_error.log` の先頭が `[ENVIRONMENT ERROR ...]` と `ERROR: no .sln / .slnx found in ...`。テストのトリガーなら、`test_result.txt` = `BUILD_FAILED`)。契約 (結果の値・終了コード) は変えない。Skill 側のスクリプトも、変えない。 (`build_once.sh` は、`[ENVIRONMENT ERROR` で始まる `build_error.log` を、`ENV_ERROR` (終了コード 4) として返す。)
  - **実機で確認 (H1〜H4、2026-10-25、`LazySln`):** 空のフォルダで起動 → 生成の前のトリガーは、`FAILED` (環境エラー) で、ウォッチャーは終了しない → 生成 → 再起動なしで、ビルド `SUCCESS`・テスト `PASSED`・UI テスト `PASSED` (3 件)。**H6 (従来の使い方: 既存のソリューションのフォルダで起動) も確認:** ヘッダーにソリューションのパスと種類が出て、ビルド `SUCCEEDED`、テスト `PASSED` (6 件)。**H5 (引数なしの起動は、従来どおり、エラーで終了) も確認。** H7 / H8 は、未確認 (任意)。
  - `run_watcher.cmd`: ソリューションが見つからなくても、起動する (`-SolutionPath` を、見つかったときだけ渡す)。**ただし、フォルダの引数なしで起動して (`run_watcher.cmd` のあるフォルダが対象になる)、ソリューションがないときは、指定ミスの可能性が高いので、従来どおり、エラーで終了する。**
  - **自動のつながり:** ビルド、テスト、UI テストの各トリガーが、それぞれ、今までどおり動く (ビルドのあとにテスト、など)。トリガーを、自動で連鎖させる仕組みは、入れていない。
- 検証: `tests/host_tools_static_test.sh` (16 件): 構造の静的な確認 (BOM・CRLF・CP932、`-SolutionPath` が省略可能、`Update-SolutionState` が 4 か所で呼ばれる、ソリューションがないときのビルドの分岐、括弧の対応、`.cmd` の `SLN_ARG`)。**PowerShell が使えないので、実行は未確認** (TEST-PLAN H 系)。

## [2.9.3] 2026-10-25 (`winforms-check` の起動の誘導。WC4 の実機の結果を受けて)

- **WC4 の実機の結果 (2026-10-25):** 「ウィンドウは開くのですが、中が空です。原因を調べて、直してください」に対して、Claude は、**`winforms-check` の Skill を起動せず**、`MainForm.cs` などを直接読んで、`InitializeComponent()` の呼び忘れを見つけ、足して直した (コントロールを消さない、正しい直し方)。**直したあとに**、`winforms_check.py` を実行して 0 件を確認し、ビルド・テスト・UI テストも通した。規約 (`winforms-csharp.md`) は、自動で読み込まれていた。
- **直したこと:** `SKILL.md` の `description` に、依頼の言い方に近い言葉 (「ウィンドウは開くが中が空」「何も表示されない」「コントロールが出ない」) を足し、本文の冒頭に、「コードを読む前に、まず、これを実行する」と書いた。**効果: 「ウィンドウは開くが中が空」では、効いた** (新しいセッションで、診断の前に Skill が呼ばれ、`WFD001` を検出した)。**「UI テストが ClearButton を見つけられません」では、効かなかった** (`Explore` のサブエージェントで原因を調べ、Skill は修正の後の検証だけ。診断と修正は正しかった)。そのため、`description` と冒頭に、「UI テスト (FlaUI) が要素を見つけられない」「AutomationId が見つからない」「サブエージェントなどを始める前に」を足した。**再確認 (WC4c、2026-10-25 実機): 新しいセッションで、依頼の 3 秒後に、`Skill` ツールで `winforms-check` が呼ばれ、`WFD003` を検出して、`Name` をそろえた (サブエージェントより先)。効いた。**
- 補足: `.py` のスクリプトは、すべて実行権限なし (644) で、`SKILL.md` が `python3` で実行するよう書いている。直接実行すると `Permission denied` (終了コード 126) になるが、仕様どおり。

## [2.9.2] 2026-10-25 (VS のデザイナーが、生成した Form を認識しない問題を修正。実機で原因を切り分け)

- **生成した `MainForm.cs` が、VS で Form と認識されず、デザイナーが開けなかった (WF2 の実機で発見):** Solution Explorer で通常の `.cs` のアイコンになり、「デザイナーの表示」が出なかった。VS で新しい Form (`Form1`) を追加すると、`MainForm` も認識され、デザイナーが開けた。**そのときの差 (ディスク): `WfFull.csproj.user` が新規に作られ、`Forms\MainForm.cs` に `<SubType>Form</SubType>` が書かれた。`MainForm.resx` (空のテンプレート) も新規に作られた。`MainForm.cs` / `MainForm.Designer.cs` / `.csproj` は、変わっていない** (**ファイルスコープの名前空間は、原因ではなかった**)。
- **切り分け (未使用の 2 つのソリューションで):** (A) `MainForm.cs` に `using System.Windows.Forms;` を足すだけ、(B) `.csproj` に `<Compile Update="Forms\MainForm.cs"><SubType>Form</SubType></Compile>` を足すだけ、のどちらでも、VS が Form と認識し、デザイナーが開けた。**どちらが本当の原因かは、分かっていない** (何も足さない対照は、`WfFull` の最初の状態)。
- **修正: 両方を、生成する。** (1) `csproj_winforms` が、`Forms\MainForm.cs` に `SubType` = `Form` を、書く。(2) `main_form_cs` が、`using System.Windows.Forms;` を、明示する (`ImplicitUsings` に頼らない。`dotnet format` の並びに合わせて、System が先)。既存のソリューションは、VS でデザイナーを一度開けば、VS が `.csproj.user` に書く。
- **実機での確認 (WF2b、2026-10-25):** 新しく生成した `WfDsg` を、VS で開き、ビルドも Form の追加もせずに、「デザイナーの表示」で、デザイナーが開けた。**`.csproj.user` は作られなかった** (VS が `SubType` を、追加で書く必要がなかった)。ソリューションを開いた直後は、Form のアイコンになっておらず、デザイナーを開いたあとに、Form のアイコンになった (表示の遅れ)。
- `rules/winforms-csharp.md` 5.1 に、Form を VS に認識させる決まりを追記。
- テスト: `tests/new_solution_winforms_test.sh` (40 件)。

## [2.9.1] 2026-10-25 (UI テストのスクリーンショットの切れを修正。実機で、原因を確認。修正の確認は未実施)

- **UI テストのひな形 (`Screenshots.cs`): スクリーンショットの右下が切れる不具合を修正 (WF7 の実機で発見):** 失敗したテストの PNG が **380 x 230** で、タイトルバーの最大化ボタンの途中、テキストボックスの右端、**「クリア」ボタン (下端)** が写っていなかった。**原因: テストのプロセス (testhost) が DPI 非対応**で、UI Automation の矩形も `GetWindowRect` も、**縮小された値**で返る。`PrintWindow` は、ウィンドウの実際の大きさで描くので、小さすぎる `Bitmap` に、左上だけが入る。v2.8.0 の「UIA の矩形と `GetWindowRect` の大きいほう」は、**同じ縮小値なので、効かなかった** (v2.8.0 の説明にある「原因未確定」は、これ)。**修正: (1) アセンブリの読み込み時 (`[ModuleInitializer]`) に、`SetProcessDpiAwarenessContext(Per-Monitor V2)` で、テストのプロセスを DPI 対応にする (矩形が、実際の大きさで返る)。(2) できなかったとき (すでに決まっていた場合) は、`IsProcessDPIAware()` が false で、`GetDpiForWindow` が 96 より大きければ、矩形を `dpi / 96` 倍にする。** WPF / MFC のひな形も、同じ `Screenshots.cs` なので、同じ修正が入る。既存の `*.UITests` は、`add_ui_tests.py <フォルダ> --refresh-support-files` で更新する。
- **WPF でも、実機で確認 (WF8 後半、2026-10-25、`WpfShot`):** 失敗時のスクリーンショットが 500 x 275 (`Width` 400 / `Height` 220 × 125%) で、全体 (タイトルバー、テキストボックス、挨拶、「クリア」ボタン) が写り、白一色にならない。**MFC も、実機で確認** (`MFCSHot`: 498 x 272 で、ダイアログ全体が、画像いっぱいに写る。切れない。内容が小さく写る問題も、なし)。
- 気づいた点 (修正しない): `PrintWindow` は、ウィンドウの「見えない枠」(Windows 10 / 11 の、リサイズ用の透明な枠。左端に黒い帯として写る) も含める。見た目だけの問題で、内容は読める。
- テスト: `tests/new_solution_winforms_test.sh` (39 件)。

## [2.9.0] 2026-10-25 (WinForms の検査と規約。単体テストのみ。実プロジェクトでの誤検出の確認は未実施)

- **`winforms-check` を追加 (DESIGN 4.30 段階 4。独立した Skill。読み取りだけ。ウォッチャーも Windows も .NET も不要):** `winforms_check.py`。検査: `WFD001` (Form のコンストラクターが `InitializeComponent()` を呼ばない = 画面が空)、`WFD002` (Designer の `Name` の重複)、`WFD003` (`Name` が変数名と違う)、`WFD004` (生成したコントロールが `Controls.Add` に入っていない)、`WFD005` (UI テストがあるのに `Name` がない)、`WFD006` (`InitializeComponent()` が Designer.cs 以外にある)、`WFD007` (`InitializeComponent()` の中に制御構文)、`WFT001` (`DoEvents`)、`WFT002` (Form の `Thread.Sleep`)、`WFT003` (`CheckForIllegalCrossThreadCalls = false`)、`WFL001` (ロジック・データ層への WinForms の混入)、`WFL002` (Presenter が WinForms の型を使う)、`WFL003` (参照の向き)、`WFL004` (Form で Service を `new`)、`ASY001` / `ASY002` / `EXC001` / `EXC002` / `NAM001` (`wpf-check` と同じ)。出力と終了コード (0 / 1 / 2 / 3) は、`wpf-check` と同じ形。**`new-solution` が作る WinForms (層あり・ロジック層なし・アプリのみ・UI テストつき) は、指摘 0 件。**
- **`rules/winforms-csharp.md` を追加 (ユーザー共通。`paths` は `**/*.cs` `**/*.csproj`):** MVP (Form は `IView` の実装、Presenter に振る舞い)、composition root (`Program.cs`)、ソリューション構成と層の依存、コントロールの命名 (`Name` = AutomationId)、`Designer.cs` の扱い、レイアウトと DPI、ダイアログ (`IDialogService`)、スレッド、例外 (`Program.cs` の受け口)、テスト (Presenter は `IView` の Fake、UI テストは FlaUI)、禁止事項、レビュー項目、規則と検査の対応表 (付録)。C# の共通部分は、`wpf-csharp.md` の C# の章を使う。WPF / XAML / MVVM の章は、WinForms では適用しない。
- 生成する `CLAUDE.md` (WinForms) が、`winforms-check` と `winforms-csharp.md` を指す。`add-feature` / `wpf-test-first` / `new-solution` の `SKILL.md`、README、DESIGN を更新。
- テスト: `tests/winforms_check_test.sh` (27 件: 生成物は指摘 0 件、各コードを、わざと壊した複製で確認、`async void` のハンドラーは対象外、テストプロジェクトは共通の規則の対象外、`--json`、読み取り専用)。

## [2.8.0] 2026-10-25 (WinForms の UI テスト。PoC は実機で確認済み。生成したプロジェクトのビルドは未確認)

- **WinForms の FlaUI の PoC (DESIGN 4.30 段階 3。2026-10-25 実機):** 別のデスクトップで、(1) **`AutomationId` = コントロールの `Name`** (`NameTextBox` / `GreetingLabel` / `ClearButton` / `MainTable`)。Label の `Name` は表示の文字。(2) **UIA3:** `ValuePattern` で入れた文字が `TextChanged` を起こし、Presenter が挨拶を変える。`Invoke` でクリアが動く。ボタンの有効・無効 (`CanClear`) も見える。(3) **UIA2 も、7 手順すべて OK** (WPF は、別のデスクトップで `Invoke` が失敗した。WinForms は、UIA2 が本来の UIA なので動く)。UIA3 を標準にする方針は、変えない。(4) **`PrintWindow` が、内容を写した** (WPF のような白い画像にならない。ハードウェアアクセラレーションの対策は、要らない)。(5) 起動 約 1.1 秒。
- **`--ui-tests flaui` が WinForms で使える:** `add_ui_tests.py` が、`UseWindowsForms` の exe を、アプリとして判定する (`classify` の `winforms`)。標準の `MainForm` (`Designer.cs` に `NameTextBox` / `GreetingLabel` / `ClearButton` の `Name`) なら、入力 → 挨拶 → クリアのテスト (`TESTS_WINFORMS_CS`)。標準でなければ、ウィンドウが開くだけのテストと、`Name` を付けるよう促す NOTE。層の有無に関係なく使える。作成と同時 (`new-solution --type winforms ... --ui-tests flaui`) も、後付けもできる。`DefaultStartup` がなければ、WPF / WinForms の exe を優先して選ぶ。
- **スクリーンショットの大きさ:** UIA の矩形と `GetWindowRect` の大きいほうに合わせる (PoC で、UIA3 の 1 枚だけ、右下のボタンが切れた。原因は未確定 (DPI の違いを疑う)。**ひな形の変更は、WPF / MFC にも及ぶ**。実機で、切れないことと、他の画像が崩れないことを確認する)。
- テスト: `tests/new_solution_winforms_test.sh` (38 件)。TEST-PLAN: WF0 (PoC の記録)、WF7 / WF8 (生成した UI テスト)。

## [2.7.0] 2026-10-24 (単体テストのみ。コンパイルを含めて、実機は未確認)

- **`new-solution --type winforms` を追加 (DESIGN 4.30、段階 2):** WinForms (.NET、MVP) のソリューションを作る。メインは WinForms アプリ (`UseWindowsForms`、`Program.cs` が composition root、`Forms/MainForm.cs` + `MainForm.Designer.cs`)。層は `data` / `logic` だけ。`Form` は `IMainView` を実装し、画面の振る舞いは `MainPresenter` が持つ (ロジック層があればそこ、なければアプリの `Presenters/`)。ロジック層に、`MainPresenterTests` (Fake の View、4 件) が付く。`--ui-tests flaui` は、PoC のあとに対応するため、今はエラー。
- `add_project.py`: `presenter` の種類 (`lib_files` / `test_files` / `--kind presenter`、`read_lib_info` の `is_presenter`) と、`winforms_app_files` を追加。後付けの `--tests mstest` が、Presenter のあるロジック層に、`MainPresenterTests` を足す。
- **層を持たない構成 (`--layers none` / `data`) でも、Presenter をテストできる:** ロジック層がないとき、`--tests mstest` は、アプリの `Presenters/` を対象にした `<アプリ名>.Tests` (TFM はアプリと同じ `-windows`、名前空間 `<ルート>.Presenters.Tests`) を作る (`test_files` の `app-presenter`)。後付けも同じ (`libraries_without_tests` が、`Presenters/MainPresenter.cs` のある exe を対象にする。WPF のアプリは、対象外のまま)。`csharp-dll` は、層なしでも、メイン自身がテストの対象 (v2.6.0)。
- テスト: `tests/new_solution_winforms_test.sh` (29 件)。TEST-PLAN に 2-5 (CD1〜WF5) を追加 (実機は未確認)。

## [2.6.0] 2026-10-24 (単体テストのみ。実機は未確認)

- **`new-solution --type csharp-dll` を追加 (DESIGN 4.30、段階 1):** C# のクラスライブラリ (.NET) のソリューションを作る。メインがクラスライブラリで、`<メイン>.Tests` (MSTest) の対象になる。`--layers` は `data` / `logic` (`viewmodel` はエラー)、`--ui-tests` はエラー、`.slnx` に `DefaultStartup` なし。`--spec` の「メインの種類」にも使える。後付けの `--tests mstest` は、メイン自身も対象にする (既存の仕組みのまま)。`claude_md_csharp_dll` で、専用の `CLAUDE.md` を作る。
- テスト: `tests/new_solution_csharp_dll_test.sh` (15 件)。

## [2.5.7] 2026-10-24 (U16 の C++ 側で発見。実機で確認済み)

- **ウォッチャー: 古い DLL の検出が、Debug と Release を比べて、誤検出していた (U16 の C++ 側の実機で発見):** `MixTest` を、先に `Release` でビルド (T9a)、あとで `Debug` で起動すると、増分ビルドで書き換わらなかった `bin\Debug` の `Calc.Tests.dll` (10-21) が、`bin\Release` の同名の DLL (10-24) より古いと判定され、`ENV_ERROR` になった。**比べる対象を、構成のフォルダ名と、TFM のフォルダ名が同じもの (プラットフォームのフォルダだけが違うもの: `bin\Debug\net8.0` と `bin\x64\Debug\net8.0`) に限る。** U15 / U15b の、偽の成功の検出は、そのまま働く。

## [2.5.6] 2026-10-24 (H4 / T9a / T9b は実機で確認済み)

- **ウォッチャー: 起動後に `build-windows.cmd` が消えたとき、環境エラーにする (H4 の確認の準備で発見):** `cmd /c` が、見つからないバッチに対して返す終了コードは、ビルド失敗 (1) と区別できないことがある (`build_error.log` に `[ENVIRONMENT ERROR ...]` が付かない、または、古いログが読まれる)。`Invoke-BuildScript` が、実行の前にファイルの有無を確かめ、なければ `ERROR: build script not found: ...` と終了コード 2 (環境エラー) を返す。
- **`build-windows.cmd`: `-Platform Win32` で、`.sln` / `.slnx` のソリューション構成の名前に合わせる (T9b の実機で発見):** `DoubleBufferSample.sln` (VS 製) を `-Platform Win32` でビルドすると、`MSB4126: 指定されたソリューション構成 "Debug|Win32" は無効です` で失敗した (終了コード 6 `BUILD_FAILED`)。VS が作るソリューションでは、x86 のプラットフォームの名前が **`x86`** (プロジェクトの側が `Win32` に対応づく)。ソリューション構成の一覧 (`Debug|x86 = Debug|x86`、`.slnx` は `<Platform Name="x86" />`) に、`Win32` がなく `x86` があれば、MSBuild に `x86` を渡す。`.vcxproj` を直接ビルドするときと、`Win32` があるソリューションは、従来どおり `Win32`。
- **ウォッチャー: `Win32` のテスト exe を、`<ソリューション>\<Configuration>\` からも探す (T9b の実機で発見):** `Win32` のビルドが通っても、`build_test_once.sh` が `ENV_ERROR` (`no tests found for Debug|Win32`) になった。VS の既定の出力先は、x64 が `x64\Debug\`、**Win32 だけは `Debug\` (プラットフォームのフォルダが付かない)**。`Find-TestExes` が、`Win32\<Configuration>\` のあとに、`<Configuration>\` も探す (最初に、テスト exe が見つかった側)。

## [2.5.5] 2026-10-24 (U14b / U14c の (b) は実機で確認済み。案内の行を 2 行目に移した変更は、再確認していない)

- **`build-windows.cmd`: C++ ツールのない VS のとき、案内を出す (終了コード 11、契約は変えない):** `no Visual Studio with C++ x86/x64 tools found.` だけでは、対処が分からなかった。**「Visual Studio Installer で『変更』→『C++ によるデスクトップ開発』を追加する。自動では追加できない」**という `ERROR:` 行を足した (ウォッチャーは `ERROR:` 行を `build_error.log` に渡すので、Claude に伝わる)。C++ を要求しない場合 (`MSBuild` のある VS がない) も、VS (または Build Tools) のインストールを案内する。
- **逆の場合 (.NET のビルドツールのない環境、例: C++ のワークロードだけの VS) の案内 (`watch_and_build.ps1`):** `MSB4236` / `NETSDK1045` / `NETSDK1141` で `ENV_ERROR` になるとき、および `dotnet` が見つからないとき (テスト・パッケージ操作) に、**「Visual Studio Installer で『.NET デスクトップ開発』を追加する (または .NET SDK をインストールする)。自動では追加できない」**という `ERROR:` 行を、`build_error.log` / `test_error.log` / `package_error.log` に付ける (`$DotnetInstallHint`)。`NU1301` (ネットワーク) には付けない。
- `auto-build` の `ENV_ERROR` の行と、`host-tools/README.md` に、同じ対処を記載。C++ ツールなしの VS で動くかの確認 (U14) は、環境の前提に含まないため、対象外 (DESIGN 1.)。メッセージだけを、擬似的な `vswhere.exe` で確かめる (U14b)。

## [2.5.4] 2026-10-24 (U15b を含め、実機で確認済み)

- **ウォッチャー: 古い DLL を実行する「偽の成功」の検出 (U15 の実機で発見):** 出力先が `bin\x64\Debug` のプラットフォーム別の構成で、`-DotnetTestArgs` を付けないと、`dotnet test --no-build` は `bin\Debug` を探す。そこに過去のビルドの古い DLL があると、今回のビルドの成果物ではなく、古い DLL のテストが通って `PASSED` になった。**`Get-StaleTestAssemblies`:** 実行されたアセンブリ (trx の `storage`) と同名で、より新しい DLL が、プロジェクトの `bin` 配下の別の場所にあれば、`ENV_ERROR` (成功のとき。失敗のときは `FAILED` のまま、理由を `test_error.log` に追記) にして、`-DotnetTestArgs:-p:Platform=x64` を案内する。更新時刻とビルドの開始時刻は比べない (増分ビルドで DLL が書き換わらないのは、正常なため)。出力先を切り替えて使うと、古い側が新しい側に負けて、誤って `ENV_ERROR` になることがある (古い `bin` を消せば解消)。
- **`test_error.log` の `at at` の重複 (U7 の実機で発見):** trx のスタックトレースが、すでに `at` で始まっていたため、`at at ...` と出た。先頭の `at` / `場所` を取ってから付ける。
- **`-DotnetTestArgs` の書き方 (U15 の実機で発見):** `powershell -File` から `-DotnetTestArgs "-p:Platform=x64"` と書くと、値が `-` で始まるため、PowerShell が `-p` をパラメーター名と解釈して、`ambiguous` で起動に失敗する。**`-DotnetTestArgs:-p:Platform=x64` (コロンで結ぶ)** に、README・ヘルプ・PROJECT-LAYOUT を直した。
- **生成コードの `using` の並び (WS14 の実機で発見):** `dotnet format --verify-no-changes` が、`WpfUi15.UITests/MainWindowUiTests.cs` と `WpfUi15/App.xaml.cs` の 2 件 (`IMPORTS`) を指摘。`add_ui_tests.py` (`TESTS_WPF_CS`) と `add_project.py` (`app_xaml_cs`。Views / ViewModels の名前空間を並べ替える) を直した。新しく生成した `WpfFmt14` で `exit=0`。
- 記録: U7 / U8 / U13 / U15 / WS14、P14 / P15 / U6c / U12 を、実機で確認済み。

## [2.5.3] 2026-10-21 (実機で確認済み: UT14b、P6、P14、P15、U6c、U12)

- **ウォッチャー: WPF の描画設定の復元 (`Restore-WpfRendering`):** 異常終了のあと、次の起動で、「復元した」と表示したのに、レジストリも記録ファイルも、そのままだった (UT14b の実機で発見)。失敗を握りつぶさず (`-ErrorAction Stop`)、実際に戻ったかを確かめてから、記録を消し、メッセージを出す。失敗したときは、例外の種類と理由を表示する。
- **ウォッチャー: ネットワークに届かないときの判定 (P6 の実機で発見):** (1) 日本語 OS の、接続の失敗のメッセージ (`対象のコンピューターによって拒否されたため、接続できませんでした` など) が、環境エラーの判定に含まれず、`ENV_ERROR` でなく `FAILED` になった → 判定に、日本語のメッセージを追加。(2) PowerShell 5.1 の `Invoke-RestMethod` は、プロキシの環境変数を見ず、`nuget search` / `versions` だけが、プロキシを通らなかった → `HTTPS_PROXY` / `HTTP_PROXY` を、`DefaultWebProxy` に適用。
- `build_test_once.sh`: ウォッチャーが動いていないときの案内に、実際のフラグ名と、古いウォッチャーの可能性 (`copy-host-tools.sh` で再配置) を、出す。
- 記録: U9 / U10 (混在の GoogleTest + MSTest)、UT4 / UT6 / UT8 を、実機で確認済み。

## [2.5.2] 2026-10-21

- **`mfc-check` UI004** (warning): UI テストのプロジェクト (`*.UITests`) があるとき、ダイアログの操作できるコントロール (ボタン・エディット・コンボなど) の ID が `IDC_STATIC` (`-1`) のまま、または、同じダイアログで ID が重複している (UI テストの AutomationId = コントロール ID なので、ID で探せない)。静的テキスト・グループボックス・アイコンは、対象外。UI テストのプロジェクトがなければ、出ない。実プロジェクト (`MfcUi18` / `MfcDlgLayers` / `MfcSdiLayers`) で、誤検出なし。`mfc_check_test.sh` に 7 件を追加 (76 件)。
- 生成の出力の順序 (UI テストの足し込みが、本体より先に出る) を直した (標準出力のフラッシュ)。

## [2.5.1] 2026-10-21 (UI テストを、目で確かめるモード。UT20〜UT22 は実機で確認済み)

- **`run_watcher_visible.cmd`** (新規): UI テストを、ユーザーのデスクトップで、操作の間に待ち (`WATCH_UI_SLOWMO_MS`、既定 800 ms) を入れて、実行する。ウォッチャーに `-UiTestSlowMoMs` (環境変数 `WATCH_UI_SLOWMO_MS`)、テストへの環境変数 `UITEST_SLOWMO_MS`。
- **ひな形 (`add_ui_tests.py`):** `UiTestBase` が、操作の記録 (`ui-trace.txt`) を残し、スローモーション (要素を探すたびに待つ。ウィンドウを前面に出す。終了の前に、最後の状態を見せる)。`UiNative.cs` (新規: デスクトップ名、前面表示、トレース)。`Screenshots`: ユーザーのデスクトップで PrintWindow が空白なら、画面のコピーに切り替える。`--refresh-support-files`: 既存の UI テストのプロジェクトの、ツールが持つ 4 つのファイルを、最新にする。
- **`uitest_once.sh`:** 操作の記録から、テストごとの結果の行を出す (UI テストが、実際に動いたことの確認)。
- テスト: `ui_tests_gen_test.sh` (32 件)、`uitest_once_test.sh` (6 件)。

## [2.5.0] 2026-10-20 (UI テストの自動化。段階 1 と、段階 2 の WPF (UT15 / UT16 / UT19) は実機で確認済み。MFC (UT18) と、既存ソリューションへの後付け (UT17) も、2026-10-21 に実機で確認済み)

- **段階 2 — UI テストのひな形と Skill:**
  - **UI テストを Green のあとに実行させる指示を、強めた (UT19 の実機で、実行されなかったため):** `CLAUDE.md` の「UI テスト (FlaUI)」の節に、命令形で書く (`add_ui_tests.py` が書く。既存のソリューションは `--refresh-claude-md` で更新)。`wpf-test-first` / `cpp-test-first` の「Green へ引き渡す」にも追加。(UT19 の直接の原因は、Skill の再配布 (`install.sh --skills-only`) の忘れだった。)
  - **UI テストの流れ (ユーザーの決定 2026-10-21): UI テストファースト (UI テストを先に書く) は、しない。テスト先行 (Red) → ビルド → テスト (Green) の「あとに、追加で」、UI テストを実行する。** そのため、`ui-test-first` Skill は、作らない (作ってあったものを、削除)。UI テストの書き方・実行・失敗時のスクリーンショットの読み方は、`build-test-loop` の「UI テスト」に、まとめた。`add-feature` の検証 (全体) にも、「UI テストのプロジェクトがあれば、PASSED のあとに、`uitest_once.sh`」を追加。
  - `add_ui_tests.py` (既存のソリューションに `<アプリ名>.UITests` (MSTest + FlaUI.UIA3 5.0.0、`net8.0-windows`) を足す) は、`new-solution/scripts/` に置く (`UiTestBase` (起動・終了・失敗時のスクリーンショット)、`AppLocator`、`Screenshots` (PrintWindow)、ひな形のテスト)。
  - **`new-solution --ui-tests flaui`**: 作成と同時に、または、すでにあるソリューションに後付けで、足す。
  - **生成する WPF の View に、`AutomationProperties.AutomationId`** (`NameTextBox` / `GreetingText` / `ClearButton`) を付けた。
  - **`wpf-check` UI002** (warning): ソリューションに UI テストのプロジェクト (`*.UITests`) があるとき、操作できるコントロール (Button / TextBox など。テンプレート・スタイルの中は除く) に、AutomationId (または `x:Name`) がない。
  - **規約** (`rules/wpf-csharp.md`): UI テストの書き方を、テストの節と付録に追加。
  - テスト: `tests/ui_tests_gen_test.sh` (26 件)、`wpf_check_test.sh` に UI002 を追加 (76 件)。

- **UI テストの既定を、別のデスクトップ (`separate`) にした** (推奨に基づく。ユーザーの了承は、実機の確認後)。`WATCH_UI_DESKTOP=default` で、ユーザーのデスクトップに戻せる。
- **ウォッチャー: `-UiTestDesktop separate`** — UI テストを、**別のデスクトップ** (Win32 の `CreateDesktop`) で実行する。ユーザーの画面に、ウィンドウが出ず、フォーカスも奪わない (実行中に、マウス・キーボードを使っていてよい、を目指す)。`dotnet test` を、ジョブオブジェクト (`KILL_ON_JOB_CLOSE`) に入れ、終了後・時間切れのとき、テストが起動して残ったアプリを、すべて終了する。既定は `default` (従来どおり)。UIA / スクリーンショットが、別のデスクトップで動くかは、**実機の PoC で確認する** (TEST-PLAN UT9〜UT13)。

- **ウォッチャー (別のデスクトップ、PoC の実機で発見):** WPF を PrintWindow で撮ると、クライアント領域が白くなる (ハードウェアアクセラレーションの描画)。`-UiTestDesktop separate` のとき、UI テストの間だけ、HKCU `Avalon.Graphics` の `DisableHWAcceleration=1` を設定し、終わったら元に戻す。**元の値は、変更する前に、`%LOCALAPPDATA%\claude-watcher\wpf-hwaccel-backup.txt` に記録し、ウォッチャーが異常終了して記録が残っていたら、次の起動時に元に戻す** (ユーザーの提案)。
- **ウォッチャー (UT7 の実機で発見):** テストが制限時間を超えて強制終了されたとき、リダイレクト先の `test_stdout.tmp` を、子プロセス (テストが起動したアプリ) が開いたままで、**読み取りに失敗し、`TEST_TIMEOUT` でなく `ENV_ERROR` (`別のプロセスで使用されているため...`) になった**。出力の読み取りを、共有を許す方式に変更。UI テストが時間切れのとき、残ったアプリも終了する。(ウォッチャーが固まらないこと、時間切れで強制終了されることは、実機で確認済み。)

- **ウォッチャー:** `trigger_uitest.flag` を追加 (`docs/DESIGN.md` 4.29)。UI テストのプロジェクト (名前が `UITests` / `UiTests` で終わる、または FlaUI.* を参照) だけを実行し、通常のテスト (`trigger_test.flag`) からは除く。環境変数 `UITEST_*` でテストに実行環境を渡す。実行の前後に、ソリューションのフォルダの下の残ったアプリを終了する。`-UiTestTimeoutSec` (既定 600)。
- **`build-test-loop`:** `uitest_once.sh` を追加 (失敗時のスクリーンショットの一覧を出す)。`build_test_once.sh` は、環境変数 `BUILD_TEST_FLAG` でフラグ名を変えられる。
- **PoC (`poc/flaui/`):** 段階 1 の確認用に、環境変数のテストと、わざと失敗させるスイッチ (`UIPOC_FAIL=1`) を追加。

## [2.4.2] 2026-10-19

- **`wpf-check` LAY001:** ViewModel 層のプロジェクトの `UseWPF` / `UseWindowsForms` / `-windows` も、error にした (WS13 の実機で、検査の漏れを発見。ロジック・データ層だけが対象だった)。ViewModel のソースの WPF の型は、従来どおり LAY002 (warning)。

- **ウォッチャー (`watch_and_build.ps1`):** プロジェクトの一覧を、**起動時に 1 回だけ**読んでいたため、起動後に、テストプロジェクトを後付け (`new_solution.py --tests mstest`) すると、`no tests found` の `ENV_ERROR` になり、再起動が要った (WS8 / WS9 などで 4 回再現)。**トリガーごとに、`.slnx` / `.sln` を読み直す**ようにした (2026-10-20 実機で確認済み (WS21)。ホストへの再配置が要る)。

- **`build_once.sh` / `build_test_once.sh`:** 前回の `build_summary.json` / `test_summary.json` を、実行の最初に消す (U11 の実機で発見: ENV_ERROR / PASSED / SUCCESS では、JSON が更新されず、前回の失敗の内容が、今回の結果のように残った)。

- **`new-solution` (WPF) の修正 (WS19 の実機で発見):** 層の名前を変えた (`viewmodel:Std.Presentation`) とき、アプリの `App.xaml.cs` の `using` と、`MainWindow.xaml` の `xmlns:vm` が、**存在しない `<ルート>.ViewModels`** を指し、`CS0234` でビルドが通らなかった。ViewModel のプロジェクトがあるときは、その名前空間 (`layer_namespace`) を使う (`add_project.py` の `wpf_app_files`)。テスト (`new_solution_wpf_test.sh`) を足した。

- **`wpf-check` RES002:** 同じ辞書の中の `StaticResource` の前方参照を、warning から **error** に (W8 の実機で、起動時の `InvalidOperationException` を確認。説明文も訂正)。

- **`wpf-check` BND003:** setter なしの読み取り専用プロパティへの、`TextBox.Text` などの既定 TwoWay のバインドを、warning から **error** に (W4 の実機で、起動時の `InvalidOperationException` を確認)。setter が public でない場合は、warning のまま。

- **`add-package` (実機 P9 / P11 の結果):** (1) `vcpkg search` は、マニフェストモードでは `builtin-baseline` が要る → 手順に「先に `vcpkg baseline`」を明記。(2) fmt は MSVC で `/utf-8` を要求する (C2338) → `cpp_pkg.py` の `add` / `remove` / `setup` が、各 `.vcxproj` に `<ItemDefinitionGroup Label="VcpkgDefines">` で `FMT_UNICODE=0` を自動で入れる / 外す (`/utf-8` は CP932 のソースが文字化けするので使わない。ポート別の表は `PORT_DEFINES`)。

**Skill の本文だけの変更** (再配布が必要: `install/install.sh`)。スクリプトの変更はない。

- **`auto-build` / `build-test-loop`:** 「スクリプトは、この Skill のフォルダのものだけを使う。同名の古いコピーを、探して使わない。要約が出ないときは、まず、古い版を実行していないか確認する」を追加した。
  - **きっかけ (実機の確認 U7):** コンソールの Claude が、ホーム直下の古いコピー (`~/cpp-build-test-loop/scripts/build_test_once.sh`、10/12 の版) を実行し、失敗の要約 (`[ran N: ...]`) と `test_summary.json` が出ないのを、「ツールの不具合」と記録した。**現行の配布版は、実機の trx を使った検証で、期待どおりの要約と JSON を出す** (古いコピーは、要約の処理を持たない)。古いコピーは、ホーム直下の `cpp-auto-build/` と `cpp-build-test-loop/` に残っている (ユーザーが、退避する)。
- **`add-package`:** 「C++ の NuGet は、対象外 (`packages.config` も、VS 2026 の `PackageReference` (Experimental) も)。C++ は vcpkg」を、明記した。
  - **決定 (ユーザー、2026-10-19):** VS 2026 の「C++ の NuGet PackageReference」(`EnableNativePackageReferenceSupport`。公式の記事 2026-05-19) は、**Experimental なので、対応を見送る**。手元の VS 2026 (18.8.1) と公式の記事で、仕組みは確認した (DESIGN 4.26 の調査メモ)。再開の条件も、同じ場所に記録。
- 手順書: U4 / U5 / U6b / WS5 を ✔ (2026-10-19 実機)。P22 を ✔ (公式の記事で確認)。P23 / P24 を、見送り。U7 は △ (上の原因)。U8 は △ (MSTest の実機の trx を、解釈できることを確認)。

## [2.4.1] 2026-10-18

**実機 (WPF + MSTest の最初の実行) で見つかった、ホスト側の不具合を 2 つ直した。** 設計: `docs/DESIGN.md` 4.24 の末尾。契約 (ファイル名・結果の値・終了コード) の変更は、ない。**ホスト側ツールの再配布が必要** (3 ファイルをまとめて。ウォッチャーは、起動し直す)。修正は、実機で、まだ確認していない (TEST-PLAN の U6b / U6c)。

- **文字化け:** `dotnet test` の出力 (UTF-8) を、ANSI (CP932) として読んでいたため、日本語が化けていた (`縺ｮ繝・せ繝・`)。**`Read-ProcessOutput`** を追加: 出力をバイト列で読み、UTF-8 として厳密に解釈し、できなければ ANSI として解釈する (BOM は除く)。GoogleTest の出力 (ANSI) も、そのまま読める。構造化された結果 (trx / XML) は、影響を受けていない。
- **テストが実行されなかった (`bin\auto\Debug` で DLL が見つからない):** `run_watcher.cmd` の cmd 変数 `PLATFORM` (= `auto`) が、環境変数 `Platform` として子プロセスに継承され、MSBuild がプロパティとして読んでいた (`dotnet test --no-build` だけが影響を受けた。ビルドは `/p:Platform` を明示するので、無事だった)。**`watch_and_build.ps1` が、起動時に環境変数 `Platform` を削除する。`run_watcher.cmd` の変数名を `WATCH_PLATFORM` / `WATCH_CONFIG` に変えた** (CP932 のまま)。
- 手順書に、U6b (文字化け) と U6c (環境変数の漏れ) を追加。

## [2.4.0] 2026-10-18

**WPF プログラミング規約を適用した。** ユーザーが示した規約 (19 章) で、`rules/wpf-csharp.md` を置き換え、生成物と `wpf-check` を、規約に合わせた。設計: `docs/DESIGN.md` 4.28。契約 (ファイル名・結果の値・終了コード) の変更は、ない。ホスト側ツールの変更も、ない。

**生成した C# / XAML は、まだ、コンパイルしていない** (4.27 と同じ)。**`App.OnStartup` で画面を作る形と、`Resources/Styles.xaml` の結合は、実機で確認が要る** (TEST-PLAN の WS17 / WS18)。

### 規約 (再配布が必要: `install/install.sh`。既存の `~/.claude/rules/wpf-csharp.md` は、バックアップ (`~1~`) が残る)
- **`rules/wpf-csharp.md`:** ユーザーの規約の章立て (1〜19 章: 適用範囲、基本方針、ソリューション構成 3.1 / 3.2、命名、C#、View、ViewModel、MVVM ライブラリの選択 (Toolkit / Prism)、バインディング、非同期、DI、例外、ログ、XAML、コメント、テスト、禁止事項、レビュー確認項目、最終方針) に、全面的に置き換えた。このツール群で追加した決まり (ファイルの形式、書式、`obj/` の編集禁止、`add-package`、MSTest の書き方、層のモデル) は、各章の「ツール群の補足」に残した。**規約と食い違う場合は、規約を優先する。** 末尾に、**規則と、ツール (`wpf-check` のコード) の対応表** (付録)。
- **差異を、補足に明記した:** テストは、ツール群が検証しているのは MSTest だけ (xUnit / NUnit は、未検証)。生成される構成は、アプリ + ライブラリの層 + ライブラリごとのテスト (規約 3.2 に近い)。**層の依存のモデルは、名前で 2 つに分かれる (混ぜない)。**

### Skill (再配布が必要)
- **`new-solution --type wpf` の生成物を、規約に合わせた:**
  - アプリの構成 (3.1): `App.xaml(.cs)` / **`Views/`** (`MainWindow`。名前空間 `<ルート>.Views`) / `ViewModels/` (`viewmodel` 層がないとき) / **`Resources/Styles.xaml`** (`DefaultControlMargin` / `PrimaryButtonStyle`。`App.xaml` の `MergedDictionaries` で結合)。
  - **`DataContext` の設定を、`App.xaml.cs` の `OnStartup` (composition root) に移した** (`StartupUri` を、やめた。`MainWindow` のコードビハインドは、`InitializeComponent()` だけ)。
  - 画面は `Grid` (`Auto` / `*`、`MinWidth` / `MinHeight`)、バインディングは `Mode` を明示 (TwoWay / OneWay)。
  - **`.` 区切りのプロジェクト名** (`SampleApp.Domain` など。規約 3.2 の名前) に対応 (`new-solution --layers data:SampleApp.Domain,...`、`add_project.py`)。名前空間は、その名前のまま。型名では `.` を除く。`CLAUDE.md` の雛形に、アプリの構成と、規約の場所を追記。
- **`wpf-check`:** **標準の層** (名前が `Presentation` / `Application` / `Domain` / `Infrastructure` で終わるプロジェクト) は、規約 3.2 の依存 (Presentation → Application → Domain、Infrastructure → Application / Domain。Domain は、何も参照しない。Domain / Application / Infrastructure は WPF に依存しない) で検査する (LAY001 / LAY003)。`--logic` / `--data` / `--viewmodel` の明示は、名前による推定より優先する。
  - **新しい検査 (すべて warning):** DI001 (ViewModel 内の `new XxxService()` など)、ASY001 (`.Result` / `.Wait()` / `GetAwaiter().GetResult()`)、ASY002 (イベントハンドラ以外の `async void`)、EXC001 (空の `catch`)、EXC002 (`throw ex;`)、NAM001 (bool の `Flag` / `Status` / `Check`)、UI003 (UserControl が自分自身を `DataContext` にする)。**LAY002 を拡張** (`OpenFileDialog` / `SaveFileDialog` / `Clipboard` / `.ShowDialog()` / `Views` の名前空間)。
  - **機械で判定できない項目は、検査しない** (責務の分離の妥当性、メソッドの大きさ、コメントの質など)。**通ったことは、規約を満たすことを、意味しない。**
- `wpf-test-first/PROJECT-LAYOUT.md`: アプリの構成 (3.1)、composition root、規約 3.2 の名前を追記。`new-solution` / `wpf-check` の `SKILL.md` を更新。

### テスト・文書
- `tests/wpf_check_test.sh` を 47 → **72 項目** (新しい検査と、誤検出しない形、標準の層)、`tests/new_solution_wpf_test.sh` を 51 → **59 項目** (規約の構成、composition root、`Grid`、`Mode`、`.` 区切りの名前)。`docs/DESIGN.md` に 4.28、`docs/TEST-PLAN.md` に WS17〜WS20。

## [2.3.0] 2026-10-18

**WPF のソリューションの生成 (`new-solution --type wpf`)、テスト先行 (`wpf-test-first`)、規約 (`rules/wpf-csharp.md`) を追加。** C++ / MFC で作った一式を、WPF でも同じ流れで使えるようにする。設計: `docs/DESIGN.md` 4.27。

**生成した C# / XAML は、まだ、コンパイルしていない** (WSL に .NET がない。手で読んで確認し、`wpf-check` にかけて、指摘 0 件を確認した)。**MSTest の既定のバージョン (Test.Sdk 17.12.0、MSTest 3.6.4) が、nuget.org に実在することも、未確認。** 配布前に、`docs/TEST-PLAN.md` の 2-4 (**WS6 → WS2 → WS3 の順**) を、実機で確認する。契約 (ファイル名・結果の値・終了コード) の変更は、ない。ホスト側ツールの変更も、ない。

### Skill (再配布が必要: `install/install.sh`)
- **`new-solution`:** `--type wpf` を追加 (WPF、MVVM。.NET)。
  - **構成: View (WPF アプリ) → ViewModel → ロジック → データ。** 層は、`--layers` に `data` / `logic` / `viewmodel` を、組み合わせる (既定の名前 `DataLayer` / `LogicLayer` / `ViewModels`)。**層は、WPF 非依存のクラスライブラリ** (`net8.0`。ViewModel が `System.Windows` を、使えないことを、型で強制する)。`viewmodel` を作らないと、ViewModel は、アプリの `ViewModels/` フォルダ (テストできない)。
  - **`--tests mstest`:** 層のライブラリごとに `<名前>.Tests` (MSTest v3: `Microsoft.NET.Test.Sdk` + `MSTest.TestAdapter` + `MSTest.TestFramework`)。View は、テストしない。層がないと、エラー。`--tests gtest` と、C++ 用の引数 (`--layer-kind` / `--gtest` / `--toolset`) は、エラー。
  - 追加の引数: `--tfm` (既定 `net8.0`)、`--mstest-version`、`--testsdk-version`。**テストの後付け:** すでにある .NET のソリューションで `--tests mstest`。`--spec` は、`wpf` / `mstest` / `viewmodel` を読む。
  - 作るもの: `.slnx` (構成なし。アプリに `DefaultStartup`)、SDK 形式の `.csproj`、`Directory.Build.props` (`Nullable` / `ImplicitUsings` / `LangVersion`)、`.editorconfig`、サンプル (`MainWindow` と `MainViewModel`。自前の最小実装の `ObservableObject` / `RelayCommand`。NuGet 不要)、`CLAUDE.md` (`- テスト: あり (MSTest)`) / `.gitignore` / `.gitattributes`。
  - **C++ の経路は、変えていない** (`parse_layers` に、引数を足しただけ。WPF のコードは、`--type wpf` / `--tests mstest` のときだけ、読み込む)。
- **`wpf-test-first` を追加:** `cpp-test-first` の骨格 (ゲート・正しい Red の条件・ループの規則・完了時の報告) を、WPF に移した。WPF 固有: スタブは `NotImplementedException` にしない (例外で落ちるので、Red ではない)、ViewModel のスタブは通知を上げない、`.csproj` への追加は不要 (SDK 形式)、**View は、テストしない** (ViewModel への切り出し案を示して止まる)、実装のあとに `wpf-check`、パッケージは `add-package`。
  - `PROJECT-LAYOUT.md` (構成と規約、`.sln` / `.slnx`、よくある失敗)。
  - `scripts/add_project.py`: クラスライブラリ + `<名前>.Tests` を、**`.slnx` と、Visual Studio 形式の `.sln` の両方**に追加する (`.sln` は、プロジェクトの種類の GUID と、構成の対応付け (ソリューションの構成 → プロジェクトの `Any CPU`) も足す)。`--kind lib|data|logic|viewmodel`、`--tests-only`、`--uses`、`--dry-run`。既存は、上書きしない (rc=3)。
- **`add-feature` / `update-from-ideas`:** WPF に対応 (`CLAUDE.md` の `- メイン:` / `- テスト:` で、`cpp-test-first` と `wpf-test-first` を選ぶ。構成案の値に `wpf` / `mstest` / `viewmodel` を追加。**WPF か MFC かは、ユーザーが決める**)。

### 規約・ひな形 (新規)
- **`rules/wpf-csharp.md`** (ユーザー共通。`paths` は `**/*.cs` `**/*.xaml` `**/*.csproj`): C++ の規約 (`cpp-mfc.md`) と同じ方針の項目はそろえ (UTF-8 BOM + CRLF、Allman、コメントは日本語)、.NET の慣習の項目は合わせた (定数は PascalCase、private フィールドは `_camelCase`、`Async` の接尾辞)。**WPF 固有:** 層と MVVM (View に業務ルールを書かない、ViewModel は WPF の型を使わない、`INotifyPropertyChanged`、`ObservableCollection`、コマンド、`DataContext` の設定と `d:DataContext`、バインディングの綴り、リソースの順序、UI スレッド)、例外とリソース、MSTest の書き方 (命名、AAA、期待値の順、フェイク、`[Ignore]` の禁止)。**`wpf-check` の検査項目と、対応させた。**
- **`templates/dotnet/`:** `.editorconfig` (Allman、ファイルスコープの名前空間、命名、`utf-8-bom` (`.slnx` / `.json` / `.md` は BOM なし)) と `Directory.Build.props`。**生成の定数と同じ内容** (テストで一致を確認)。
- **`install/install.sh`:** 規約を `~/.claude/rules`、ひな形を `~/.claude/templates` に配る (`--rules-dir` / `--templates-dir` / `--rules-only`)。**既存のファイルは、上書きせず、番号付きのバックアップ (`~1~`) を残す** (同じ内容なら、何もしない)。先頭が `.` のファイルも、配る。

### ツール・文書
- `tests/add_project_test.sh` (24 項目)、`tests/new_solution_wpf_test.sh` (51 項目。**生成物が `wpf-check` で指摘 0 件**を、4 つの形で確認)。
- `docs/DESIGN.md` 4.27 (方針、層を、WPF 非依存のライブラリにする理由、MVVM の基底を自前にした理由、MSTest の参照と版、取り下げた案、検証の範囲)。`docs/TEST-PLAN.md` に 2-4 (WS1〜WS16)。`README.md` を更新。`.gitattributes` に、`templates/` `rules/` `tests/fixtures/`。

## [2.2.0] 2026-10-18

**パッケージの追加 (NuGet / vcpkg / ソースの取り込み) を、ホスト側に実行させる。** WSL からは、NuGet も vcpkg も、実行できないため。設計: `docs/DESIGN.md` 4.26。

**Windows 側 (`watch_and_build.ps1` の、パッケージの操作) は、実機で未検証。** WSL のサンドボックスから PowerShell を実行できない (括弧の対応のみ確認)。vcpkg のマニフェストモードと MSBuild の連携 (`vcpkg.json` を探す場所、`Label="Vcpkg"` の効き方) も、実機で未確認。**配布前に、`docs/TEST-PLAN.md` の 1-6 (P1 から) を、実機で確認する。**

### 契約の追加 (後方互換。既存のファイル名・結果の値・終了コードは、変えていない)
- `trigger_package.flag` (Claude): 各行が 1 操作 (`nuget search/versions/add/remove`、`vcpkg search/baseline/install`、`fetch`)。上から順に実行し、最初の失敗で止まる。
- `package_output.txt` / `package_error.log` / `package_result.txt` (ウォッチャー): 出力 / 失敗時のみ (環境の問題は、先頭が `[ENVIRONMENT ERROR ...]`) / 完了マーカー `OK` / `FAILED` (最後に書く)。
- ビルド・テスト・gtest 取得とは独立。**ビルドより先に処理される。**

### ホスト側ツール (再配布が必要。3 ファイルをまとめて)
- `watch_and_build.ps1`: パッケージの操作を追加。
  - **引数は、決まった文字だけを許可して、検証する** (ID・語・リポジトリ・タグ・名前・バージョン。`-` 始まりは拒否。プロジェクトは、ソリューションの下の、存在する `.csproj` などに限る)。
  - `nuget search` / `versions` は、nuget.org の REST API (ダウンロード数と `verified` も出す)。`nuget add` / `remove` は、`dotnet add / remove package` (結果のバージョンを、`.csproj` / `Directory.Packages.props` から読んで返す)。`NU1101` (名前の誤り) は、環境エラーにしない。
  - `vcpkg search / baseline / install`: VS 同梱の vcpkg (`VC\vcpkg\vcpkg.exe`。`-VcpkgExe` → `VCPKG_ROOT` → `vswhere` の順) を使う。トリプレットは、Platform から (既定 `x64-windows-static-md`)。
  - `fetch <owner/repo> <タグ> <名前> [<サブフォルダ>]`: GitHub のタグのソースを、`ThirdParty\<名前>\` に置く (GoogleTest の取得と、同じ構造。**GoogleTest の取得は、そのまま**)。
  - 新しい引数: `-PackageTimeoutSec` (既定 1800)、`-VcpkgExe`、`-VcpkgTriplet`。`Invoke-TestProcess` に、制限時間の引数を追加 (既定は、従来どおり)。

### Skill (再配布が必要: `install/install.sh`)
- **`add-package` を追加:** どの方法を使うかの判断 (NuGet / vcpkg / `fetch`。**GoogleTest は対象外**)、共通のルール (追加する前に、実在とバージョンを確認する。名指しされた名前だけを追加する。バージョンを固定する)、各手順、完了時の報告 (変更したファイル・バージョン。`git commit` はしない)。
  - `scripts/package_once.sh`: フラグを置いて、完了を待つ。**操作の形を、フラグを置く前に、検証する** (ウォッチャーと同じ規則。多重の防御)。`--file` (`ThirdParty.manifest` の再現)、`--timeout`。1 行目と終了コード: `OK` 0 / `FAILED` 1 / `BAD_ARGS` 2 / `WATCHER_NOT_RUNNING` 3 / `ENV_ERROR` 4 / `TIMEOUT` 5。
  - `scripts/cpp_pkg.py` (WSL で完結。ネットワーク不要): `setup` (`vcpkg.json` と、各 `.vcxproj` の `Label="Vcpkg"` (マニフェストモード + プラットフォーム別トリプレット)。gtest を除く。冪等。BOM・改行・インデントを保つ)、`add` / `remove` / `list` (`vcpkg.json`)、`include-dir` (全構成の `AdditionalIncludeDirectories`)、`record-fetch` (`ThirdParty.manifest` と `.gitignore`)。
- `auto-build`: ライブラリの不足が原因のエラー (`C1083` / 外部の `LNK2019` / `CS0246` / `NU1101`) は、`.csproj` / `.vcxproj` を、自分で書き換えず、`add-package` で追加する、という規則を追加。

### ガード・文書
- `docs/RECOMMENDED-SETTINGS.md`: **`add-package` の `permissions.ask`** (`Bash(*package_once.sh*)`、`Bash(*cpp_pkg.py*)`、`Edit(**/vcpkg.json)`、`Edit(**/*.vcxproj)`、`Edit(**/ThirdParty.manifest)`)。供給網への入口になるため。`cpp_pkg.py` は別のプロセスが書くので、`Edit` のルールが効かず、`Bash` にも `ask` が要る。**実機での確認は、未実施。**
- `docs/DESIGN.md` 4.26 (方針、引数の検証、取り違えへの対策、vcpkg の採用理由とトリプレット、**取り下げた案**、検証の範囲)。`docs/TEST-PLAN.md` に 1-6 (P1〜P21)。`README.md` / `host-tools/README.md` を更新。`.gitignore` に、新しい生成ファイル。

### テスト
- `tests/package_once_test.sh` (41 項目: 疑似ウォッチャー。操作の検証 (注入・`..`・絶対パス・`-` 始まりなど 17 種類を拒否)、結果の分岐、古い結果の除去、`--file`、出力の上限)、`tests/cpp_pkg_test.sh` (35 項目: 疑似の `.vcxproj`。BOM と CRLF の保持、冪等、XML の整合)。

## [2.1.0] 2026-10-18

### Skill (再配布が必要: `install/install.sh`)
- **`wpf-check` を追加 (独立した Skill。手動で実行する。ウォッチャーも Windows も .NET も不要。読み取りだけ):** WPF の「コンパイルは通るが、実行時に壊れる」部分を、静的に検査する (`scripts/wpf_check.py`)。`mfc-check` と同じ形 (出力・`--all` / `--json` / `--max-lines`・終了コード 0 / 1 / 2 / 3)。設計: `docs/DESIGN.md` 4.25。
  - **バインディング (BND / CMD):** `{Binding}` のパスが、DataContext の型にない (綴りの近い候補を添える)、public フィールド・メソッド・非 public・static へのバインド、読み取り専用プロパティへの TwoWay、`INotifyPropertyChanged` の未実装、`Command` に `ICommand` でない型。DataContext の型は、XAML の `DataContext` / `<X.DataContext>` / `DataTemplate` の `DataType` / code-behind の `DataContext = new Xxx()` / `= this` / コンストラクター引数 / `GetService<Xxx>()` / ウィンドウを作るコードから推定する。**基底クラスが外部 (`Window` や未知のクラス) の型は、「ない」と言わない** (`--all` の BND900)。`d:DataContext` だけが根拠なら warning。CommunityToolkit.Mvvm の `[ObservableProperty]` / `[RelayCommand]` が作るメンバーを知っている。
  - **リソース (RES / CNV):** `StaticResource` の未定義・同じ辞書の後ろで定義 (前方参照)、`x:Key` の重複、`DynamicResource` の未定義、結合した辞書の `Source` が見つからない、`Converter` が `IValueConverter` を実装していない。祖先の `Resources` → `App.xaml` の辞書の順に厳密に辿る。外部の辞書 (NuGet のテーマなど) やライブラリの XAML は、error を warning に下げる。コードから足されるキー (`Resources["X"] = ...`) は知っている。
  - **起動 (UI / APP):** code-behind のコンストラクターが `InitializeComponent()` を呼んでいない (例外も出ず、画面が空になる)、`StartupUri` が見つからない。
  - **層 (LAY):** ロジック層・データ層の WPF 依存 (`UseWPF` / `-windows` / `System.Windows` / `MessageBox`)、ViewModel の View 型の使用 (warning)、プロジェクト参照の向き (View → ViewModel → ロジック → データ)。`--logic` / `--data` / `--viewmodel` で層を指定できる。
  - **対象外:** コンパイルエラーになるもの (イベントハンドラの不足、`x:Name` の重複、XAML の文法)。ビルドが `MC` / `XDG` / `CS` で教える。
  - 実装: XAML は expat で読み (行番号・属性の順序・名前空間・属性の行)、C# は軽い字句解析 (コメント・文字列・raw 文字列を除き、型・メンバー・基底クラス・コンストラクターを取り出す)。
- **契約 (ファイル名・結果の値・終了コード) の変更は、ない。** ホスト側ツールの変更も、ない。

### ツール・文書
- `tests/wpf_check_test.sh` を追加 (47 項目。**正常なプロジェクトに指摘が出ないこと**と、不具合を 1 か所ずつ入れたときの各コード、BOM + CRLF の行番号、出力の上限、終了コード、読み取り専用)。
- `docs/DESIGN.md` に 4.25、`docs/TEST-PLAN.md` に 2-3 (W1〜W12) を追加。**実プロジェクトでは、まだ検証していない。** `mfc-check` の経験から、実プロジェクトで誤検出が見つかる可能性が高い (W1 を最初に)。
- BND003 (読み取り専用への TwoWay が、実行時に例外になるか)、RES002 (前方参照が、実行時に失敗するか) の、実際の動作は、未確認 (W4 / W8)。

## [2.0.0] 2026-10-18

**C++ と .NET (WPF + MSTest) の統合。** 1 つのウォッチャーと 1 組の Skill で、C++ のみ、.NET のみ、混在のソリューションを扱う (設計: `docs/DESIGN.md` 4.24)。

**Windows 側 (`watch_and_build.ps1` / `build-windows.cmd` / `run_watcher.cmd`) の変更は、実機で未検証。** WSL のサンドボックスから PowerShell を実行できなかったため、括弧の対応と、CP932 の `rem` 行の確認だけ行った。**配布前に、`docs/TEST-PLAN.md` の 1-5 (U1 の、C++ の回帰から) を、実機で確認する。**

### Skill の名前の変更 (配り直しと、旧名の削除が必要: `install/install.sh`)
- `cpp-auto-build` → **`auto-build`**、`cpp-build-test-loop` → **`build-test-loop`**。技術名を外した。**旧名の Skill が配布先に残ると、description が重なるので、手で削除する** (`install.sh` が、残っていれば知らせる)。`cpp-test-first` / `mfc-check` / `new-solution` は、変更なし。
- 両 Skill の本文を、.NET に対応させた: XAML / C# / NuGet / SDK のエラーコードの読み方、`obj/` の生成物 (`*.g.cs`) を直接編集しない、警告の抑制 (`#pragma warning disable` / `NoWarn` / `TreatWarningsAsErrors` の解除) でビルドを通さない、`.csproj` などの変更は最小限で報告する、MSTest での禁止事項 (`[Ignore]` / `Assert.Inconclusive` / `.runsettings` で外す / アサーションを弱める / `[Timeout]` の延長)、完了時の報告のテストファイルに `*Tests/` / `*Tests.cs` を追加。

### テスト結果の共通の形式
- **`summarize_test_log.py` が、GoogleTest の XML と MSTest の trx を、共通の形式に変換して集約する** (`--results-dir`、`--root`)。同じメッセージの失敗は、フレームワークをまたいで、1 つにまとまる。見出しに `[ran N: passed / failed / skipped]`。構造化された結果がなければ、従来のテキスト解釈に戻る。クラッシュの報告 (`(no gtest failure lines ...)`、`Hung test`) は、`other:` に併記する。壊れた XML は、`other:` に残し、読めるものは使う。
- **`test_summary.json` は schema 2** (`schema` / `structured` / `totals` / `sources` を追加。**従来のキー `failed` / `groups` / `tests` / `other` は、そのまま**)。
- `build_test_once.sh` が、`.claude-logs/test-results/` を、`--results-dir` に渡す。フラグを置く前に、前回の結果を消す。
- `summarize_build_log.py` (2 つの Skill のコピー): 診断コードの接頭辞を、1〜4 文字から **1〜8 文字**に広げた (`NETSDK1045` / `MSTEST0037` が、`other:` に落ちていた)。

### ホスト側ツール (再配布が必要。3 ファイルをまとめて)
- **契約の追加 (後方互換):** `.claude-logs/test-results/` (`<exe名>.xml`、`<プロジェクト名>.trx`)。**既存のファイル名・結果の値・終了コードの意味は、変えていない。** `ENV_ERROR` の意味を広げた (テストが見つからない (C++ も .NET も)、`dotnet` がない、.NET のテストが 1 件も実行されない)。
- `watch_and_build.ps1`:
  - ソリューションの中身 (`.vcxproj` / `.csproj` / `.vbproj` / `.fsproj`) を判定する。`-Platform` の既定が **`auto`** (C++ があれば `x64`、.NET だけなら `AnyCPU`)。`AnyCPU` を追加。
  - `build-windows.cmd` に、第 6 引数 `Features` (`cpp` / `restore`) を渡す。判定できなければ、従来どおり `cpp`。
  - GoogleTest の exe に `--gtest_output=xml:` を足す。.NET のテストプロジェクト (`Microsoft.NET.Test.Sdk` / `MSTest` を参照、`IsTestProject`、名前が `Test(s)` で終わる) を、`dotnet test --no-build --logger trx` で実行する。両方ある場合は両方を実行し、結果は 1 つの `test_result.txt`。trx の `executed` が 0 なら `ENV_ERROR`。
  - .NET の環境エラー (`MSB4236` `NETSDK1045` `NETSDK1141` `NU1301`) を、`[ENVIRONMENT ERROR ...]` にする。`NU1101` は、ソースの問題として、そのまま。
  - 新しい引数: `-DotnetTestArgs`、`-DotnetExe`。起動時のヘッダーに、`Solution` (種類) と `dotnet test` の行を追加。
- `build-windows.cmd`: 第 6 引数 `Features`。`cpp` がなければ、VS の要求が MSBuild だけになり、`cl.exe` の確認もしない。`restore` で `/restore` (`Clean` では付けない)。`AnyCPU` (MSBuild には `Any CPU`)。**`Features` を省略した呼び出しは、従来と同じ動作** (`/p:Platform` を、引用符で囲む点だけが違う)。
- `run_watcher.cmd`: Platform の既定を `auto` に。

### ガード・文書
- `docs/RECOMMENDED-SETTINGS.md`: **.NET を含むプロジェクトの `permissions`** を追加。`ask`: `*Tests/**` `*.Tests/**` `*Tests.cs` `*Test.cs` (C++ 用の `*Test/**` は `MyApp.Tests/` に一致しないため)、`*.csproj` `Directory.Build.props` `Directory.Packages.props` `global.json` `*.runsettings`。`deny`: `obj/` `bin/` `*.g.cs` `*.g.i.cs` `packages.lock.json`。**実機での確認は、未実施。**
- `docs/DESIGN.md`: 4.24 (統合の方針、判定、テストの実行、共通の形式、**採らなかった案** (C++ のテストを `CppUnitTestFramework` に移す、`dotnet build` へのフォールバック)、検証の範囲)。契約の表、4.11、6 章を更新。`docs/TEST-PLAN.md`: 1-5 (U1〜U16) を追加。`README.md` / `host-tools/README.md` を更新。
- `install/install.sh`: 旧名の Skill が残っていれば、知らせる。

### テスト
- `tests/fixtures/` (GoogleTest の XML、MSTest の trx。**仕様から書いたサンプル。実機の出力で差し替える: TEST-PLAN の U8**) を追加。`tests/summarize_test_log_test.sh` を 15 → 34 項目、`tests/summarize_build_log_test.sh` を 20 → 26 項目 (.NET の診断コード)、`tests/fake_watcher_test.sh` に、構造化された結果の経路と、前回の結果が消えることを追加。

## [1.6.0] 2026-10-18

### Skill (再配布が必要: `install/install.sh`)
- **`/new-solution` に、メインの種類を 2 つ追加:** `--type mfc-mdi` (MFC MDI: `CMultiDocTemplate`・`CMDIFrameWnd`・`CMDIChildWnd`、`Window` メニュー付き) と、`--type mfc-dialog` (MFC ダイアログベース: `CDialog` 派生、`DoModal`、`IDD_SAMPLE_DIALOG` に OK / Cancel と静的テキスト)。`--type mfc` は、従来どおり SDI。層・テスト・GoogleTest の指定は、どの種類でも、同じ。
  - 生成物は、`mfc-check` で、error / warning 0 (`tests/new_solution_test.sh` で確認)。`--spec` の構成案 (`- メインの種類: mfc-mdi`) からも、読める。
  - 名前が `Test` で終わるときの出力名の変更 (`<名前>_Main`) は、新しい種類にも、効く。
- **生成する `.slnx` で、メイン (exe) に `DefaultStartup="true"` を付ける:** 層 (DLL) があると、Visual Studio が、スタートアッププロジェクトに、DLL (`DataLayer` など) を選び、F5 が「有効な Win32 アプリケーションではありません」で、失敗した (`MfcDlgLayers` の実機の確認で発見。`.slnx` で exe を先頭に置いても、効かなかった)。最初に開くときは、メインが選ばれる。個人の設定 (`.vs/` の `.suo`) が、すでにあれば、そちらが優先される。あわせて、生成する `CLAUDE.md` と、`/new-solution` の完了報告に、その旨と、選び直す手順を追加した。
- **実機の確認:** MFC の SDI / MDI / ダイアログベースの、三層 (層 2 つ、テストなし) を、ウォッチャー経由でビルドして、`SUCCESS`。
- **契約 (ファイル名・結果の値・終了コード) の変更は、ない。**

## [1.5.0] 2026-10-17

### Skill (再配布が必要: `install/install.sh`)
- **`mfc-check` を追加 (独立した Skill。手動で実行する。ウォッチャーも Windows も不要。読み取りだけ):** MFC の「コンパイルは通るが、実行時に壊れる」部分を、静的に検査する (`scripts/mfc_check.py`)。
  - **リソース (RES):** 未定義 ID、コマンド ID / 同じダイアログ内のコントロール ID / 同じ種類のリソースの、値の重複、`resource.h` の未使用 ID。リソース定義の名前だけが未定義の場合は、名前付きリソースとして、warning にする (RC は受け付けるため)。
  - **メッセージマップ (MAP):** ハンドラの宣言・定義の有無、`DECLARE_MESSAGE_MAP` と `BEGIN_MESSAGE_MAP` の対応、`afx_msg` の孤立、引数の数、ID の重複。
  - **UI との対応 (UI):** `ON_COMMAND` の ID が `.rc` のメニュー・アクセラレータ・ツールバーにあるか、コントロール通知・`DDX` の ID が `.rc` のダイアログにあるか。
  - **ダイアログ (DLG):** `DDX` / `DDV` の ID が、**そのクラスのダイアログ** (`IDD`) にあるか、`IDD` が `.rc` に DIALOG としてあるか、`DDX_Control` のメンバーの型がコントロールの種類と合うか (`EDITTEXT` に `CListCtrl` など)、ボタンにハンドラがあるか、既定ボタンが複数でないか、`OnInitDialog` / `DoDataExchange` が基底を呼んでいるか、ニーモニックの重複 (info)。ダイアログの ID は、`enum { IDD = ... }` か、コンストラクタの基底の初期化から読む。
  - **層の依存 (LAY):** ライブラリ (DLL / lib) での GUI のクラス・ヘッダーの使用、プロジェクト参照の向き (UI → ロジック → データ)。
  - **ダイアログ (DLG010):** 同じメンバーを、別の ID に対して、複数の `DDX_Control` に渡している (warning)。MFC の `DDX_Control` は、接続済みのメンバーを探さないので、2 回目以降は、実行時に、何も起きない (コピー&ペーストの誤りに多い)。実機の確認で見つけた。`else` / `case` / `default` をまたぐ呼び出しは、除く。
  - **ダイアログ (DLG009):** `AFX_DIALOG_LAYOUT` が、存在しないダイアログのもの (VS が残した不要な定義。info)。
  - **実プロジェクト (`DoubleBufferSample`) での検証で、誤検出を 4 種類修正:** 継承したハンドラ、宣言の末尾の `final` / `override`、入れ子のクラスのメッセージマップ (`BEGIN_MESSAGE_MAP(Outer::Inner, ...)`)、`AFX_DIALOG_LAYOUT` / `DESIGNINFO` の扱い。`ON_WM_CTLCOLOR_REFLECT` のハンドラ名 (`CtlColor`) も、直した。
  - **`.rc` は UTF-16 (BOM)・UTF-8・CP932 のどれでも読める** (ウィザード生成の `.rc` は UTF-16。`grep` では読めない)。出力は、ビルドの要約と同じ形式 (重大度順、最大 40 行、`--json`)。終了コード: 0 / 1 (error あり) / 2 / 3 (対象なし)。
  - 標準 ID は、`afxres.h` を読まず、接頭辞で判定する。基底クラスのハンドラ (`&CWinApp::OnFileNew`) は、宣言・定義の検査から外す。
- **契約 (ファイル名・結果の値・終了コード) の変更は、ない。** 既存の Skill とホスト側ツールは、変更していない。

### ツール・文書
- `tests/mfc_check_test.sh` を追加 (疑似プロジェクトで、全ルールの検出と、正常なプロジェクトの誤検出のなさ、層の依存、例外系、実プロジェクトでクラッシュしないこと。ダイアログの正常 / 異常のケースと、実プロジェクトで見つけた誤検出の再発防止を含む。69 項目。実プロジェクトのソースに、未コミットの変更がある間は、`error 0` の確認を、クラッシュしないことの確認に、切り替える)。
- `docs/DESIGN.md` に 4.23、`docs/TEST-PLAN.md` に K1〜K11 を追加 (実機の確認手順は、`DoubleBufferSample` の具体的な行で書いてある)。

## [1.4.1] 2026-10-15

### Skill (再配布が必要: `install/install.sh`)
- **ビルドエラーの要約 (`summarize_build_log.py`) を追加:** `cpp-auto-build` の `FAILED` と、`cpp-build-test-loop` の `BUILD_FAILED` で、`build_error.log` の先頭 40 行をそのまま出す代わりに、集約した要約を出す。
  - 同じ (コード, メッセージ) を 1 つにまとめ、件数 (`xN`) と代表の場所 (最大 3 つ) を出す。最初に出たエラー順 (連鎖エラーの原因は先頭側)。
  - 見出しに、総数・種類数・ファイル数・コンパイル/リンクの内訳。解釈できない行は、最大 5 行を `other:` として残す。出力は最大 40 行・1 行 400 文字。
  - 同じ内容を `.claude-logs/build_summary.json` にも書く (`.gitignore` 済み)。
  - `python3` がない場合や、解釈できるエラー行がない場合は、従来の生ログ表示に戻る。`ENV_ERROR` は従来どおり生ログ。
  - スクリプトは、2 つの Skill に同一のコピーを置く (`tests/summarize_build_log_test.sh` で一致を確認)。
- **テスト失敗の要約 (`summarize_test_log.py`) を追加 (`cpp-build-test-loop` のみ):** `FAILED` で、`test_error.log` の生の詳細の代わりに、集約した要約を出す。
  - **同じメッセージの失敗を 1 つにまとめる** (`xN`、テスト名は最大 5、場所は最大 3、出現順)。見出しに、失敗数とスイートごとの件数。`Expected` / `Which is` は `|` で区切って 1 行に。
  - 解釈できない行 (クラッシュの報告など) は、最大 8 行を `other:` に残す。全テスト名と、テストごとの場所・メッセージは、`.claude-logs/test_summary.json`。出力は最大 40 行。
  - 失敗したテスト名を 1 つも解釈できない (クラッシュなど) 場合と、`python3` がない場合は、従来の表示 (`Failed tests (N):` の一覧と詳細) に戻る。`TEST_TIMEOUT` / `ENV_ERROR` は従来どおり。
  - 従来の、失敗名を 50 件まで列挙する出力は、集約により、`tests:` が組ごとに最大 5 件になった (全名は JSON)。
- **警告の件数の通知 (成功時):** `SUCCESS` (`build_once.sh`) / `PASSED` (`build_test_once.sh`) の次の行に、警告があれば**1 行だけ**出す (`warnings: 12 (5 unique): C4244 x5, C4996 x3, C4101 x2, ... (+2 more)`)。警告がなければ、何も出ない。
  - `summarize_build_log.py` に、`--severity warning` (警告の集約)、`--root <dir>` (Windows のフルパスを相対パスに。`warnings.log` は、フルパスのまま)、`--oneline` を追加した。詳細は、同じスクリプトで読む。`.claude-logs/warnings_summary.json` にも書く。
  - **警告は、結果 (1 行目と終了コード) に影響しない。** 直すのは、ユーザーに頼まれたときだけ (`SKILL.md`)。**差分ビルドでは、再コンパイルされたファイルの警告だけ**が出る。`.claude-logs/warnings.log` がない (`-LogDir` で別の場所にした) 場合は、何も出ない。
- 両 `SKILL.md` に、「エラー出力の読み方 (要約形式)」を追加した (上の `[n]` から直す、`LNK` の扱い、`build_summary.json`、要約が出ない場合)。
- **契約 (ファイル名・結果の値・終了コード) の変更は、ない。** ホスト側ツール (ウォッチャー) の再配布は、不要。

### ツール・文書
- `tests/summarize_build_log_test.sh` に、警告の項目を追加した (9 項目。計 20 項目)。`tests/fake_watcher_test.sh` に、`PASSED` + 警告の行のケースを追加した。
- `tests/summarize_test_log_test.sh` を追加 (集約・パラメータ化テスト名・Linux 形式・上限・JSON・クラッシュ時のフォールバック。15 項目)。`cpp-build-test-loop/SKILL.md` に「テスト失敗の要約の読み方」を追加した。
- `tests/summarize_build_log_test.sh` を追加 (集約・並び・重複の除去・上限・JSON・フォールバック・コピーの一致。11 項目)。`tests/fake_watcher_test.sh` の `BUILD_FAILED` が要約形式になった。
- 実機の MSBuild / リンカのログでは、未確認 (サンプルのログのみ)。`docs/DESIGN.md` は未更新。

## [1.4.0] 2026-10-14

### Skill (再配布が必要: `install/install.sh`)
- **`new-solution` (`/new-solution`) を追加:** カレントのフォルダに、**フォルダ名と同名の `.slnx`** と、メインのプロジェクト (フォルダ名そのまま。`App` などは付けない) を作る。
  メインの種類は、MFC SDI / Win32 / コンソール / DLL / **静的ライブラリ**。**層 (`--layers`) とテスト (`--tests`) は、独立した 2 つの軸**で、引数で指定できる (省略したら質問。`--tests` は、必ず質問)。
  テストは、あとから後付けできる (すでにあるソリューションで `--tests gtest` を再実行)。設定は、`CLAUDE.md` の `層:` / `テスト:` に記録される。
  層の名前は、既定 (`LogicLayer` / `DataLayer`) で作り、変更は作成後 (`DLL-LAYOUT.md` に、変更するときの、直す箇所の一覧)。
- **流れを 3 段にした: `/brainstorm` (メモ) → `/update-from-ideas` (整理して、正式な仕様書) → `/add-feature` (実装)。**
  `/brainstorm` の成果物を、仕様書ではなく、**メモ (`docs/ideas/<機能名>.md`)** にした (決まらない項目は「未決」)。
  `/update-from-ideas` に、**新規作成モード (メモ → 仕様書)** を追加した (草案の全文を見せて承認。テストに落とせる具体さの点検。未決が残る間は `確定` にしない)。
  ソリューションがない場合は、仕様書のあとに、**構成案** (メインの種類・層・テスト・名前空間) と `/new-solution` のコマンドを提案する (仕様が先)。`/add-feature` は、メモだけがあるときに、`/update-from-ideas` を案内する。
- **`/add-feature` / `/brainstorm` / `cpp-test-first` が、テストの有無で動きを切り替える:** `テスト: あり` は、従来の TDD (Red → Green)。`テスト: なし` は、計画 → 承認 → 実装 → ビルド確認 → 手動確認。
  `cpp-test-first` のセットアップは、「層やテストを、あとから足すとき」に縮めた (最初の作成は `/new-solution`)。
- **`add_layer.py`:** `--tests none|gtest` (層だけ / 層 + テスト)、`--tests-only` (既存の DLL / 静的ライブラリにテストだけを足す)、`--kind dll|lib` (静的ライブラリ。公開マクロなし)、`--gtest-from` を追加。
  テストを作るとき、`packages\` に GoogleTest がなければ、**既存のもの (兄弟フォルダなど) を、コピーする** (ネットワークは使わない)。
  **exe のメインの名前が `Test` / `Tests` で終わる場合は、`<TargetName>` を `<名前>_Main` にする** (ウォッチャーが、アプリを、テストとして起動しないように)。
- 契約 (ファイル名・結果の値・終了コード) の変更は、ない。ホスト側ツールの再配布は、不要。

### ホスト側ツール (再配布が必要: `install/install.sh`)
- **`watch_and_build.ps1`: GoogleTest のソース取得 (`trigger_gtest.flag`) を追加。** Windows 側が GitHub から、固定タグのソースを取得して、`ThirdParty\googletest\` に置く
  (git clone、なければ zip。同じタグなら何もしない)。完了マーカー `gtest_result.txt` (`OK` / `FAILED`)、失敗時は `gtest_error.log`。`-GtestTag` (既定 `v1.17.0`)。
  **契約の拡張** (ファイル名の追加。既存の契約は変わらない)。DESIGN の契約表に追記。**手書きの PowerShell で、実機未確認** (TEST-PLAN の G1〜G8)。

- **`watch_and_build.ps1`: ビルド (`build-windows.cmd`) の出力が、別のコンソールに出る問題への対策。** `cmd.exe /c` を、専用の、表示しないコンソール (`CreateNoWindow`) で実行し、出力をパイプで受け取って、ウォッチャーの画面に、1 行ずつ流す
  (テストの出力と同じ画面)。バッチの `chcp` が、ウォッチャーのコンソールに影響しなくなる。`build-windows.cmd` は変更なし。**手書きで、実機未確認** (TEST-PLAN の H6〜H8、DESIGN 4.20)。

### Skill の追加機能
- **`--gtest auto|nuget|source`:** GoogleTest の入れ方。`source` は、ソースをソリューション内の静的ライブラリ `gtest` としてビルドする (NuGet 不要、新しい GoogleTest、ランタイムの不一致なし)。
  `auto` は、パッケージをコピーできれば `nuget`、できなければ `source` (取得は、`gtest_once.sh` でウォッチャーに依頼)。
- **`--layer-kind dll|lib`:** 層を、静的ライブラリにできる。 **`--layers logic:OrderLogic,data:OrderData`:** 層の名前を、作成時に指定できる (既定の動きは、変わらない)。
- **`--spec <仕様書>`:** 仕様書の `## 構成案` から、メインの種類・層・テスト・名前空間を読む (明示した引数が優先。未定の項目は、質問する)。`/update-from-ideas` の構成案を、この形式にした。
- `add_layer.py`: `--gtest`、`.cc` のソースの取り込み (GoogleTest 用)、`gtest` プロジェクトの生成。

- **`/new-solution`: 新規作成のときに、`.gitattributes` も作る** (すでにあれば、上書きしない。後付けでは、作らない)。`* text=auto eol=crlf` を中心にした、拡張子を列挙しない最小版
  (保存は LF、作業フォルダは CRLF。`*.sh` だけ LF)。WSL の git と Windows の Git の、どちらで操作しても、同じ結果になる。既存のリポジトリには、自動で足さず、提案する。

- **既存プロジェクトの、改行コードの規則の検出と提案:** `new_solution.py --check-git` (読み取りだけ。状態: `ok` / `propose` / `lf-only` / `declined` / `not-a-repo` / `unknown`) と、`--add-gitattributes` (最小版を作る。git の操作はしない)。
  `/add-feature` の最初の読み取り確認が、`propose` のときだけ、1 回、提案する (追加する / 今回は見送る / 今後も見送る)。`/new-solution` に、「C. 改行コードの規則の確認と追加」を追加。

- **`/add-feature`: 改行コードの規則の確認を、手順の最初 (0a.) に、必ず実行する形にした** (実機で、提案が出なかった。確認のコマンドが、別の Skill の `scripts/` を指すだけで、パスが曖昧だったため、`~/.claude/skills/new-solution/scripts/new_solution.py` を明記し、状態ごとの行動を表にした)。
- **`/new-solution` が作る `.gitignore` に、ウォッチャーの一時ファイル (`.claude-logs/`、`trigger_*.flag`、`*_result.txt`、`*_error.log`) を追加** (実機で、`git add -A` に、これらが入っていた)。

### ツール・文書
- `tests/gtest_once_test.sh` を追加 (取得の結果の分岐。14 項目)。`tests/new_solution_test.sh` に、source 方式・層の種類と名前・`--spec` を追加 (129 項目。`.gitattributes` の生成、実際の git での動作、既存プロジェクトの検出と提案を含む)。
- `tests/new_solution_test.sh` を追加 (層・テストの組み合わせ、後付け、静的ライブラリ、不正な入力。72 項目)。`tests/add_layer_test.sh` に、`--tests none` / `--tests-only` を追加。
- `docs/DESIGN.md` に 4.18、`docs/TEST-PLAN.md` に 2-0c (N0〜N12、N6b) と、U8〜U13 を追加 (B1〜B3、A2 を、メモ → 仕様書の流れに合わせて修正)。

## [1.3.0] 2026-10-13

### Skill (再配布が必要: `install/install.sh`)
- **`cpp-test-first` を追加:** 実装の前に、GoogleTest のテストを先に書き、スタブで、**アサーションで失敗する (Red)** ことを確認する。
  `PASSED` (空振り) と `BUILD_FAILED` (スタブなし) を、正しい Red として扱わない。確認のあと、`cpp-build-test-loop` に引き渡す (Green)。
  実行は、`cpp-build-test-loop` の `build_test_once.sh` を使う。スクリプトは持たない。
- **構成: MFC アプリ + ロジック DLL + データ DLL + DLL ごとのテスト exe (`<DLL名>Test.exe`)** を前提にした。
  対象の層を決める手順 (0.)、層ごとのテストの書き方 (ロジック: フェイク / データ: 一時フォルダの実ファイル)、DLL の公開マクロの付け忘れ (`LNK2019`) の扱い、
  層をまたぐ依頼は層ごとに順番に回す、を追加。構成と規約は、同梱の `DLL-LAYOUT.md`。
- **`brainstorm` (`/brainstorm`) と `add-feature` (`/add-feature`) を追加:** 壁打ちで仕様を固めて `docs/specs/<機能名>.md` に保存し、確定した仕様から、計画 → 承認 → テスト先行 (Red) → テストの確認 → 実装 (Green) → 検証を、ゲートを挟んで進める。
  どちらも、ユーザーが `/` で呼んだときだけ動く (`disable-model-invocation: true`)。`add-feature` は、手順の中身を、`cpp-test-first` と `cpp-build-test-loop` に任せる。
- **`update-from-ideas` (`/update-from-ideas`) を追加:** アイデアを、取り込む・保留・別機能・却下に仕分けて、承認後に、正式な仕様書へ反映する。
  確定した仕様に変更が入ると、状態が `変更あり (要再確定)` になり、変更履歴が残る。実装済みの場合は、影響を受けるテストを示して `/add-feature` に渡す。
  仕様書の状態に `変更あり (要再確定)` を追加し (`brainstorm` の様式)、`add-feature` / `cpp-test-first` が、これを未確定として扱う。
- **セットアップ (DLL とテスト exe がない場合) を追加:** Visual Studio で作った、ソリューション + MFC アプリから、データ層 → ロジック層の DLL と、各テスト exe を作る。
  生成は、同梱の `scripts/add_layer.py` (`.sln` / `.slnx` に対応、x64 のみ)。ベースラインが緑になってから、Red に進む。
- 契約 (ファイル名・結果の値・終了コード) の変更は、ない。ホスト側ツールの再配布は、不要。

### ホスト側ツール (再配布が必要)
- **`build-windows.cmd` / `watch_and_build.ps1`: MSBuild/cl.exe のビルド出力が文字化けする問題を修正。**
  `build-windows.cmd` の MSBuild.exe 呼び出しの直前後だけ `chcp 65001` / `chcp 932` を切り替え (ファイル自体は CP932 のままで、間に挟まる日本語の `rem` コメントは、この区間の外に置いた)。
  `watch_and_build.ps1` は、`[Console]::OutputEncoding = UTF8` を設定し、パイプで受け取る MSBuild/cl.exe の UTF-8 出力を正しく復号する。
  契約 (ファイル名・結果の値・終了コード) の変更は、ない。

### ツール
- `tests/add_layer_test.sh` を追加 (疑似ソリューションで、`add_layer.py` を検証)。`tools/check-formats.sh` が、`*.py` を検証する。

### 文書
- `docs/DESIGN.md` に 4.16、`docs/TEST-PLAN.md` に 2-0 (B1〜B3、A1〜A9)、2-0b (U1〜U7) と 2-1 (F0〜F13) を追加。README の構成表を更新。

## [1.2.0] 2026-10-13

### Skill (再配布が必要: `install/install.sh`)
- `cpp-auto-build` / `cpp-build-test-loop`: **「完了時の確認 (変更の報告)」を追加。** 完了時 (成功でも停止でも) に、変更したファイルを一覧し (`git -c core.fileMode=false --no-optional-locks status --short`)、
  **テストファイルの変更の有無を、報告の冒頭で明示する。** `git commit` / `git push` は、ユーザーの明示的な指示がない限り、実行しない。
  自分がファイルを編集していない場合は、実行しない。権限の確認が、拒否された場合に、別の方法で、同じ操作をしない、という規定も、追加した。
- 契約 (ファイル名・結果の値・終了コード) の変更は、ない。ホスト側ツールの再配布は、不要。

### 文書
- `docs/RECOMMENDED-SETTINGS.md` を追加: テストファイルの編集と `git commit` に、確認を付ける、権限設定 (`permissions.ask`) の例、仕様、限界、フックを採用しない理由。
- `docs/DESIGN.md` に 4.15、`docs/TEST-PLAN.md` に S9 / S10 を追加。

## [1.1.0] 2026-10-13

### ホスト側ツール
- **`watch_and_build.ps1`: 二重起動の防止:** 同じプロジェクトフォルダで、すでにウォッチャーが動いていれば、メッセージを出して、**終了コード 3** で終了する
  (名前付きミューテックス。プロセスの終了で、自動的に解放される)。同じフラグを、2 つのウォッチャーが奪い合って、結果が混ざるのを防ぐ。
- 契約 (ファイル名・結果の値・Skill のスクリプトの終了コード) の変更は、ない。Skill の再配布は、不要。

## [1.0.1] 2026-10-12

### ホスト側ツール
- `run_watcher.cmd`: 引数なしで起動したときの、案内を改善した。
  - 従来は、`ERROR: no .sln / .slnx found in <このファイルのフォルダ>` とだけ出て、原因が分かりにくかった。
  - 引数なしで、このファイルのフォルダが対象になったことを、`NOTE:` で知らせ、使い方 (`Usage` と `Example`) も表示する。
  - プロジェクトフォルダが存在しない場合も、使い方を表示する。
- 契約 (ファイル名・結果の値・終了コード) の変更は、ない。Skill の再配布は、不要。

## [1.0.0] 2026-10-12

最初のリリース (実機で、動作を確認した状態)。

### ホスト側ツール
- `watch_and_build.ps1`: `trigger_build.flag` (ビルド) と `trigger_test.flag` (ビルド + GoogleTest) を監視する。
  結果は、`build_result.txt` / `test_result.txt` (完了マーカー) と、`build_error.log` / `test_error.log`。
- `build-windows.cmd`: vswhere で最新のリリース版 VS (C++) を検出し、VsDevCmd の環境で MSBuild を実行する。
  `.claude-logs/` に、`build.log` / `errors.log` / `warnings.log` を出力する。
- `run_watcher.cmd`: プロジェクトフォルダを指定して、ウォッチャーを起動する。`.slnx` / `.sln` を自動検出する。
- ログ中のパスを、ソリューションフォルダからの相対パスに変換する。
- テストの判定: 終了コード 0 でも `[  PASSED  ]` の行がなければ、`ENV_ERROR` (テストが走っていないのを、成功と誤認しない)。
- テストの制限時間 (既定 120 秒): 超えたら、子プロセスごと強制終了し、実行中のテスト名を `Hung test` として記録する。
- 起動時に、コンソールのクイック編集モードを無効化する (クリックで、ビルドが止まるのを防ぐ)。
- 文字コード: `.cmd` は CP932 (日本語のコメント付き)、`.ps1` は BOM 付き UTF-8。

### Skill
- `cpp-auto-build`: ビルドのみのループ (成功まで、最大 5 回)。
- `cpp-build-test-loop`: ビルド + テストのループ。ソース側を優先して直し、テストの期待値の誤りは、変更前にユーザーへ確認する。
  `ENV_ERROR` / `WATCHER_NOT_RUNNING` では、ソースもテストも直さずに止まる。
  `TEST_TIMEOUT` では、直前にソースを変更していない場合は、直さずに報告して止まる。
- 待機は、バックグラウンドで1回のコマンドにし、待機中は何も読まない (古い結果の誤読を防ぐ)。
- スクリプト (`build_once.sh` / `build_test_once.sh`): 制限時間が数値でない場合は、`BAD_ARGS` (rc=2) で、すぐ終了する
  (数値でないと、待機ループの比較が毎回エラーになり、永久に待ち続けるため)。

### リポジトリ
- `install/install.sh`、`tools/check-formats.sh`、`tests/fake_watcher_test.sh`、`docs/DESIGN.md`、`docs/TEST-PLAN.md`。

### 既知の制限
- GoogleTest のみ。実行が重なったときの、古い結果の誤読は、未対策 (`docs/DESIGN.md` 4.4)。
- `Win32` / `ARM64` / `Release` / `.slnx` での、フラグ経由の実行は、未確認 (`docs/TEST-PLAN.md`)。
