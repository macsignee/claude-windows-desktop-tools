# 引き継ぎ: 2026-12-07 夕方 (デモ miniCad の稽古を一巡し、課題の仕分けと修正を終えた。残りは、見直しの決定と実機の確認)

> **注 (2026-12-09):** この文書が挙げる `HANDOFF-2026-12-07.md`・`12-06*.md`・`12-05.md` は、削除済み。git の履歴にある (`git log --diff-filter=D -- docs/HANDOFF-*.md`)。

**最新の引き継ぎは、この文書。** `docs/HANDOFF-2026-12-07.md` (昼。場面 2〜5 の実測と、見直しの論点。**その第 3 節 (課題 14 件を「未着手」とした記述) は、この文書の第 3 節で置き換わった**)、`docs/HANDOFF-2026-12-06-night.md`、`docs/HANDOFF-2026-12-06.md`、`docs/HANDOFF-2026-12-05.md` 以前は、そのまま有効 (その上に重ねて読む)。デモの台本は `docs/demo/DEMO-SCRIPT.md`、準備と依頼文の台本は `docs/demo/DEMO-PREP.md`、場面 2 の要件の全文は `docs/demo/requirement-A.txt`。

リポジトリ: `macsignee/claude-windows-desktop-tools` (WSL: `~/src/claude-windows-desktop-tools`)。**main は v2.130.0** (最後のマージは PR #416。状態を持つ項目の、局面ごとの洗い出しを足した。第 4 節 8。`claude-spec-workflow` は v1.10.0・PR #20。その前は v2.129.0・PR #413 で、`origin` の追加を `git-remote` の `--remote-add` に任せた。第 4 節 6。その前は v2.128.0・PR #408 で、PR の作成を WSL の `gh` に寄せた。第 4 節 3)。**配布済み** (`~/.claude/skills/new-solution/VERSION` が 2.128.0、`~/.claude/skills/vs-debug/VERSION` 2.127.1 以上、`~/.claude/skills/build-test-loop/VERSION` 2.127.2 以上、`~/.claude/rules/mfc-cpp.md` に「層と GUI」の節)。

## 0. 次のセッションの、最初の依頼文
```
~/src/claude-windows-desktop-tools の docs/HANDOFF-2026-12-07-evening.md を読んで、引き継いで。
まず git status で、未コミットの変更が残っているか確認して。git switch main && git pull (allowed_domains に github.com) で最新にして、cat VERSION を確認して (2.127.3 以上)。
そのあと、第 4 節の残りの作業から、私が選んだものを進めて (選ぶのは私。勝手に始めない)。演者は、別の shell の Claude (MiniCad フォルダ)。MiniCad には書かない (サンドボックスでも、書けない)。
コミット・PR は、私が指示したあと。gh を使うコマンドには、allowed_domains に github.com と api.github.com の両方を付けて。テストは、全部を、最後まで実行してから、報告して (途中で切らない)。
```

## 1. この日にやったこと (全体)
1. **デモの稽古を、場面 2〜5 まで一巡した** (場面 1 は前夜)。実測は `HANDOFF-2026-12-07.md` の第 1 節。**場面 5 だけが、見込み (6 分) に近い約 7 分で通った。** 場面 2〜4 は、やり直しを含めて、200 分近くかかった。題材 (直線・矩形・ダイアログ・JSON) が、本編 31 分に対して大きすぎる。
2. **稽古で見つかった課題 14 件を、仕分けて、直した** (第 3 節)。
3. **生成プロジェクトの `CLAUDE.md` に、ブランチと PR の規則を入れた** (v2.127.0)。

## 2. この日のマージ (すべて配布済み。版は文書だけの PR では上げていない)
| PR | 内容 | 版 |
|---|---|---|
| #395 | 台本: 場面 2 の時間配分 (8 → 25 分) | — |
| #396・#397・#398 | 要件 D (JSON) に、質問の答え・図形の持ち方・UTF-8 と BOM・`mfciterators.h`・auto mode を避ける注 | — |
| #399・#402 | `HANDOFF-2026-12-07.md` とその追記 | — |
| #400 | `ui-test-first` の `SKILL.md` を 23,019 → 21,831 バイトに縮める | 2.126.6 |
| #401 | 生成する `CLAUDE.md` のひな形 4 つに「ブランチと PR (git のリポジトリのとき)」。`.gitignore` に `PR.md`。`docs/USAGE.md` に、Windows の `gh` の手順の 1 段落 | 2.127.0 |
| #403 | `vs-debug`: `--changes` が単独の `namespace` 行を選ばない。名前空間つきの関数名でも、所有者が `ours` になる | 2.127.1 |
| #404 | `build-test-loop`: `test_guard.py snapshot` が、基準があるとき、error があれば断る (rc 4)。承認後に `--approved`。あわせて、PR #400 の回帰 (`ui_guideline_check_test` の 1 件) を直した | 2.127.2 |
| #405 | C++ のひな形と `rules/mfc-cpp.md` に「ロジック層・データ層に GUI を置かない」。台本の場面 3 を、`cpp-test-first` の実際の動きに合わせた | 2.127.3 |

## 3. 課題 14 件の仕分けの結果 (`HANDOFF-2026-12-07.md` の第 3 節の、番号のとおり)
| # | 内容 | 結果 |
|---|---|---|
| 1 | `test_guard` の ERROR のあと、演者が黙って `snapshot` を取り直した | **直した** (#404)。`snapshot` が自分で検査し、error があれば rc 4 で断る。承認後に `--approved`。**限界:** 演者が、承認なしに `--approved` を付けることは、止められない (検知器であって、鍵ではない) |
| 2 | 層をまたぐテストの移動が「消えた」(TMG001) になる | **取り下げ。** 照合はテスト名で行うので、移動は検出されない。場面 4 で error になったのは、**名前が変わった 2 件**で、検査は正しかった |
| 3 | 基準がないと、`test_guard` が黙って動かない | **後回し。** 結果行に `TEST_GUARD: NO_BASELINE` を出す案は、テストファーストを使わないプロジェクトで、毎回、雑音になる。出す条件の設計が先 |
| 4 | Plan モード + auto mode で `cpp-test-first` が呼ばれず、Red が飛ぶ | **直さない** (運用)。auto mode を選ばない (`DEMO-PREP.md` の要件 D の注に書いた) |
| 5 | 計画の段階で、ロジック層の GUI 依存を検出できない | **直した** (#405)。ひな形の 1 行と `rules/mfc-cpp.md` の節 |
| 6 | `cpp-test-first` が、計画の提示と承認を出さない | **台本を直した** (#405)。スキルの設計は、「テストケースの表 → Red → **Red の確定が承認**」で、そのとおり動いた。台本の期待が合っていなかった |
| 7 | `vcpkg search` が `WebSearch` で代用される | **直さない。** `add-package` を呼べば、ウォッチャー経由で動く (4 回目で確認)。`add-package` の `SKILL.md` に、すでに書いてある |
| 8 | `TEST_GUARD:` の行を写さない・「変更されたテストファイル」を先頭に書かない | **そのまま** (2026-12-03 の決定。蒸し返さない) |
| 9 | 前夜から保留 (「※」の色・UI テストの実行回数の上限・`CMFCMenuBar` の扱い・`/new-solution` の報告の様式) | **そのまま** (様式は 8 と同じ決定。ほかは優先度が低い) |
| 10 | `changed_lines.py` が、単独の `namespace` 行をブレークポイントにする | **直した** (#403) |
| 11 | スタックの `SetLineWidth` の所有者が `[unknown]` | **直した** (#403)。名前空間つきの関数名と、`namespace X { void Cls::Fn() }` の定義が、合わなかった |
| 12 | `STEP_TIMEOUT` のとき、`--status` で確かめない | **直さない** (結果は正しく、メッセージが `status` を案内している。価値が低い) |
| 13 | 編集の前に、`--status` で `DIRTY:` を確かめない | **直さない。** 依頼文 E に VS の話がなく、`vs-debug` が呼ばれなかった。**次の稽古で、先に「Visual Studio で開いて」を頼む** (台本の順序) |
| 14 | `git-publish` の `gh` 認証 | **直すものなし** (設計どおり。トークンが無効なら `gh auth login` を案内した) |

**教訓 (自分の見落とし):** PR #400 のとき、全テストを、最後まで実行せず、`ui_guideline_check_test` の 1 件を、見逃した (PR #404 で直した)。**以降、テストは、全部を、最後まで実行してから報告する。**

## 4. 残りの作業 (選ぶのは、ユーザー。勝手に始めない)
1. **デモの見直し** (`HANDOFF-2026-12-07.md` の第 5 節の論点): (a) 目的 (流れ全体・スキルの効き・人と Claude の分担) (b) ライブで見せる場面と、結果だけ見せる場面 (c) 題材を縮めるか (d) 本編の長さと聴衆。**案 A** (場面 4 を削る。約 35〜40 分)、**案 B** (3a・3b の時点で `Shape` 階層と `ShapeCollection` で作り、場面 4 は JSON への変換 1 関数 + パッケージの追加だけにする。約 48 分)、**案 C** (場面 2〜4 を事前に走らせ、本番は `after-sceneN` の状態を開いて、要点だけを見せる。ライブは場面 1 と 5)。場面 5 が約 7 分で通ったことは、案 C の根拠。
2. **台本・稽古の表の更新:** `DEMO-SCRIPT.md` の場面 5 の準備に「ベースラインを `git init` して、最初のコミットをする」を足す (`--changes` には git のリポジトリが要る。場面 1 の `/new-solution` は `git init` をしない)。`DEMO-PREP.md` の第 5 節の稽古の表に、場面 3a・3b・4・5 の実測を書く (まだ書いていない)。
3. **実機の確認 (配布後):** 2026-12-07 夕方に、4 項目を確認した。残りは、JSON の文字コード (D) だけ。
   - **確認済み** `vs-debug`: `--changes` が、無名名前空間の宣言に置かないこと。ブレークポイントは `AttributeScreenModel.cpp` の `:6` (`IsLineWidthInRange` の宣言行) と `:53` (`SetLineWidth` の判定部) に置かれ、`namespace` 行 (4) と `{` (5) には置かれなかった。止まったのは `:7` (VS が `:6` から寄せた)。スタックは `#0 IsLineWidthInRange`・`#1 SetLineWidth`・`#2 AttributeDialog::OnLineWidthChanged` がすべて `[ours]`、`#3` 以降は `mfc140ud.dll` の `[sys]` (以前は `SetLineWidth` が `[unknown]`)。
   - **確認済み** `test_guard`: テスト名を 1 つ変えさせると、`check` が TMG001 error (旧名「テストが消えた」。リネーム先は検出されない) を出した。そのあとの `snapshot` は終了コード 4 で断り、基準は変わらなかった (事前に取ったバックアップと `diff -r` で一致)。演者は、承認なしに `--approved` を付けなかった。名前を戻したあと、`check` は `TEST_GUARD: OK`、ビルド・テスト 37 件が通った。MiniCad は、確認前の状態 (未コミットの変更は `AttributeScreenModel.cpp` だけ) に戻した。
   - **設計を変更した (v2.128.0、PR #408)** `docs/USAGE.md` の `gh pr create` (PowerShell): 実機で確かめたところ、(1) このマシンの Windows に `gh` が入っていなかった。(2) Windows PowerShell 5.1 は、BOM なしの UTF-8 の `PR.md` を `Get-Content` で読むと、日本語が化ける (`-Encoding UTF8` を付ければ読める。PowerShell 7.6 は、そのまま読める)。(3) WSL の `gh` は、`allowed_domains` に `github.com` と `api.github.com` を付ければ、日本語のタイトルと本文が化けずに PR になった (使い捨ての PR #407 で確認。閉じた)。そこで、「PR を作って」と頼まれたら、Claude が WSL の `gh` で作る形に変えた (ひな形・`rules/git-wsl.md`・`docs/USAGE.md`。マージはしない)。配布済み。
   - **確認済み (D を除く)** JSON の保存 → 開き直し (`MiniCad`)。A (描画順が、開き直しで変わらない): 合格。C (壊れたファイルを開くと、エラーが出て、図形が変わらない): 合格。B (開いただけでは modified にならない): **`MiniCad` のバグを見つけた。** 起動直後に何も開かず閉じても、「無題 への変更を保存しますか?」が出た (新規ドキュメントが、作られた直後から modified)。原因は、`SampleDoc::OnNewDocument` の最後の `m_model.Clear()` が、通知で `SetModifiedFlag(TRUE)` に戻すこと。演者が、`DeleteContents()` のオーバーライドを足して、そこでモデルを消す形に直し (`OnNewDocument` は `CDocument::OnNewDocument()` を返すだけ。`CDocument::OnNewDocument` が、`DeleteContents()` のあとに `SetModifiedFlag(FALSE)` する)、ビルドとテストが通り、ユーザーが実機で確認した (項目ごとの結果は、控えていない)。**D (非 UTF-8 のファイルが、エラーになること): 未実施。**
4. **後回しの #3** (基準がないときの `TEST_GUARD: NO_BASELINE`): 雑音にならない条件を、先に設計する。
5. **前夜から保留だったもの (2026-12-08 に、すべて片づいた):**
   - **R18 の実機確認: 合格。** `/new-solution` を WPF 2 回 (`R18Wpf1`・`R18Wpf2`)、WinForms 1 回 (`R18Wf1`)、計 3 回行い、`MSBUILD_COMMON_DIR` とウォッチャーの質問は、**3 回とも出なかった** (`MSBUILD_COMMON_DIR` は、完了報告の「注意」欄の 1 行だけ)。ベースラインは、WPF が 4 passed、WinForms が 13 passed。再発なし (v2.125.19 の直しは効いている)。ウォッチャー停止時の `WATCHER_NOT_RUNNING` の報告は、試していない (3 回とも動いていた)。
   - **`git-publish` の改善点 4: 対応済み** (PR #410)。ローカルのマージ済みブランチ 24 本: 削除済み。確認用フォルダと GitHub の `claude-gp-check-1〜4`: 削除済み。
   - **JSON の文字コード (D): 実施しない。** JSON ライブラリの問題で、このシステムとは関係がない (第 3 節の「未実施」は、この意味)。
   - **見つかった軽微な点:** (a) 完了報告の層の表記が、回によって `dll` と `data`/`logic` に揺れる → **直した** (v2.128.1、PR #412。.NET は役割、C++ は `--layer-kind` の値)。(b) 「git リポジトリではないので変更ファイルの確認はスキップ」の一文が、末尾に出る回がある → **見送り** (この Skill の外の規則から出る)。(c) `/new-solution` の「次の行動」に、「先にテストを書いて」(TDD、Red から) の案内がない → **直した** (v2.128.1)。作成直後のベースラインが Green で、Red がないのは仕様 (Red は `cpp-test-first` / `csharp-test-first` の機能追加の手順)。
6. **`origin` の追加を、Claude に任せられるようにした (v2.129.0、PR #413。配布済み、ウォッチャーは再起動済み)。** きっかけ: `git-publish` で、`.git/config` に書けない (サンドボックスが拒む) ため、`git remote add origin <URL>` の実行をユーザーに頼んでいた。`git_once.sh --remote-add <URL>` とウォッチャーの `remote-add` で、Windows の git.exe が付ける。**GitHub の HTTPS の URL だけ**・名前は `origin` だけ・`origin` がなければ追加・同じ URL なら `REMOTE_EXISTS`・**別の URL なら断る (付け替えない)**・`--fetch` / `--push` / `--status` と併用しない。実行中は `.git/config` が書けないことがあるので、そのときは結果を返したあとに追加する (`REMOTE_PENDING`、最大 30 秒の再試行)。`git-publish` の手順 6 と `references/github.md` は、これを使う (手動のコマンドは、それでも付かないときだけ)。
   - **実機の確認 (2026-12-08): すべて合格。** (1) `--remote-add` で新しく付ける (`REMOTE_ADDED`。1 回目で付いた)・同じ URL (`REMOTE_EXISTS`)・別の URL (断られ、`origin` は変わらない)。(2) **`git-publish` の (a) の経路 (`RemoteAdd2`):** `gh repo create` のあと、`REMOTE_PENDING` と出て、少し待って `origin` が付いたことを確かめ、手動のコマンドを頼まれずに、最初のコミット (`.gitattributes` だけ) を push し、`origin/main` の上流まで設定された (`AHEAD` / `BEHIND` ともに 0)。**これで、`REMOTE_PENDING` の再試行の経路も、実機で通った。**
   - **分かったこと:** 演者は、依頼文に「`origin` に URL を」とあったので、最初に `origin` を名前として渡して断られ、スキルを読み直して URL だけにした。スキルの不具合ではないが、依頼文は「`--remote-add` に URL を渡して」と書くとよい。
7. **`ui-test-first` の `SKILL.md` は、21,867 バイト (上限 22,000)。** 余裕は 133 バイト。足すときは、同じ量を、別の場所から削るか、`references/` へ移す。`build-test-loop` は 19,566 バイト (上限 21,000)。
8. **状態の経路の洗い出しを足した (2026-12-08。tools v2.130.0・PR #416、spec-workflow v1.10.0・PR #20。配布済み)。**
   - **きっかけ:** MiniCad の「起動直後から変更あり」の不具合 (第 4 節 3)。仕様は「開いただけでは modified にしない」だけで、新規作成の局面が書かれておらず、テストも、書かれた局面だけを確かめていた。
   - **内容:** `skills/build-test-loop/references/state-paths.md` (新)。状態を持つ項目を挙げ、局面 (起動直後・新規作成・読み込み・編集・保存・取り消し / やり直し・全消去 / リセット・終了) を一度ずつ通して期待する状態を決め、コードから、状態を書き換える箇所と、通知を受けて書き換える箇所を逆引きする。単体テストできない層は、手動の確認項目か UI テストの行。**フレームワークによらない** (MFC の例を引かない。見つけた都度の更新を避けるため。部品名を書かないことをテストが確かめる)。`cpp-test-first`・`csharp-test-first` の手順 1 と、`add-feature` の計画 (手順 2) が、これを読む。
   - **tools 側に置いた理由:** `/add-feature` 経由だと、手順 1 は、計画のテストケースをそのまま使う (観点の一覧が働かない)。そのため、test-first 側だけでは効かず、`add-feature` の計画にも入れた (両方)。`add-feature` の `SKILL.md` は 34,675 → 35,055 バイト (テストの上限を上げた)。`csharp-test-first` は 31,872 / 32,000 バイト。
   - **未確認 (実機):** 次の稽古 (場面 4 の要件 D など) で、計画に、「新規作成・読み込み・保存」ごとの modified の行が出るか。出ないとき: `state-paths.md` を読まなかったのか (案内の効き目)、読んでも行を足さなかったのか (文面) を、トランスクリプトで切り分ける。
   - **限界:** 規則は書かせるだけで、見落としを防げない。承認のゲートでの、ユーザーの確認が最後の網。
9. **`add-feature` を tools に戻す案・サブエージェントの調査 (2026-12-08。結論は保留。ここに、根拠を残す):**
   - **発端:** ユーザーが、`add-feature` を `claude-spec-workflow` から戻し、`test-author` / `implementation-validator` などを足して、「`add-project`・`add-package` のラッパー程度」の仕様を広げたい、と提案した (別の環境の 13 手順を参照)。
   - **評価:** いまの `add-feature` は、計画 → 承認 → Red → Green → `test_guard` の検査と変異の確認 → 対応表、まで持つ (ラッパー程度ではない)。足りないのは、(1) `test-author` (別の文脈でテストを書く)、(2) `implementation-validator` (独立した検証)、(3) 計画のレビュー HTML、(4) `.steering/` の 3 ファイル。**(4) は、`docs/specs` と二重になるので、やらない。(3) は、必要になってから。** 稽古の課題 14 件 (第 3 節) のうち、生成物の欠陥は 2 件だけで、「テストと実装が、同じ思い込みで間違えた」事例は、なかった。
   - **`test-author` の実験 (`AuthorExp1`、2 回):** (a) Red までは、サブエージェントが自力で通した (2 分 2 秒・23 呼び出し・出力約 8,900 トークン・キャッシュ読み取り約 146 万)。(b) ウォッチャー停止のとき、`WATCHER_NOT_RUNNING` (rc 3) が、親に戻り、サブエージェントは起動を試さずに止まった (25 秒)。**(c) 「前景で」と指定しても、バックグラウンドで起動した。** 実行中に、親 (とユーザー) が別の操作をできるので、ウォッチャーの結果ファイル (フォルダに 1 組。実行 ID は、取り違えの照合だけで、直列化ではない) の競合が、現実に起こりうる。設計に入れる規則: 呼んでいる間、親は、ウォッチャーを使わない。待つ間に空のコマンドを打たない。**(d) 許可プロンプトは、測れていない** (実験が auto モード)。確認モードでの再実験が要る。
   - **`implementation-validator` の実験 (保留。結果だけ記録):** modified の不具合が入っていた版 (`MiniCad` の `279e8ea` の `SampleDoc` と `ShapeListModel`) を、仕様の抜粋 (要件 D) だけと一緒に、独立したレビュアー (opus、読み取りだけ、ヒントなし) に見せた。**不具合を、[必須] の 1 番目で見つけた** (`OnNewDocument` で `Clear()` の通知が `SetModifiedFlag(TRUE)` に戻す。起動時にも呼ばれる)。仕様に新規作成は書かれておらず、仕様の意図と、MFC の標準の動作から気づいた。79 秒・ツール 1 回・出力約 7,800 トークン (合計約 6.3 万)。指摘は 11 件で、[推奨] の 5 件 (`CFile` の例外・保存失敗で元のファイルが壊れる・UTF-8 の検証・エラー文言・ファイル上限) は未検証、[提案] の 4 件は好みに近い。**1 件の結果で、一般化できない。**
   - **未決:** (1) `add-feature` と `feature-spec` を tools に戻すか (戻す理由は、スクリプトとの結合と、仕様書の読み取りの重複 (`spec_import.py` と `spec_report.py` の `parse_spec`)。戻す費用は、`spec-workflow` から削除、両方の installer・テスト・文書。2026-11-04 の決定「ビルドツールとは意味が合わない」を覆す)。(2) `test-author` を設計するか (決める実験の案: 曖昧な AC を入れた仕様で、同じ文脈と別の文脈を比べ、曖昧さを差し戻すか見る)。(3) `implementation-validator` を、終盤に 1 回だけの形で設計するか。(4) `feature-spec` の自動実行 (いまは 1 回聞くだけ)。
   - **残っている作業ブランチ (`claude-spec-workflow`):** `design/ac-format-and-feature-spec`・`docs/handoff-2026-11-28`・`docs/migration-no-reconfirm`・`feat/ac-format-2`・`fix/legacy-map-spacing` の 5 本。マージ済みかは、確認していない。

## 5. 状態
- **`MiniCad` (`ClaudePlayground\MiniCad`) は、場面 5 の稽古の直後の状態。** 場面 4 (3 回目) の完了後に、`git init -b main` と最初のコミット `279e8ea` (103 ファイル。GitHub には上げていない) をして、そのあと、`LogicLayer/AttributeScreenModel.cpp` の `SetLineWidth` の判定を `IsLineWidthInRange` (無名名前空間の関数) に切り出した。**未コミットの変更がある** (夕方の確認のあと、3 ファイル: `AttributeScreenModel.cpp`・`SampleDoc.cpp`・`SampleDoc.h`。後 2 つは、新規ドキュメントが modified になる不具合の修正。第 4 節 3)。 ソリューション全体のビルドと、37 件のテスト (`DataLayerTest` 10・`LogicLayerTest` 27) が通る。**デバッグは、「続けて」で再開したまま。止めるのは、ユーザー (Shift+F5)。**
- **`git status` に、サンドボックスの空ファイル (`.bashrc`・`.bash_profile`・`.zshrc`・`.zprofile`・`.profile`・`.gitconfig`・`.gitmodules`・`.ripgreprc`・`.idea`・`.vscode`・`.mcp.json`) と `.claude/` が、`??` で出る。コミットに入れない** (`rules/git-wsl.md`)。
- **保存済みのスナップショット (`ClaudePlayground\`):** `MiniCad.after-scene1`・`after-scene2`・`after-scene3a`・`after-scene3` (`mfciterators.h` を入れてある)・`after-scene4` (**場面 4 の 1 回目の完了直後。10:46 の保存**。`Shape` 階層と `ShapeCollection` はあるが、`ShapeListModel`・`mfciterators.h`・UTF-8 の変換はない)。**場面 4 (3 回目。最新) と、場面 5 の直後は、まだ保存していない。** 残したいときは、`MiniCad.after-scene4b` のような別名へ保存する (`after-scene4` は上書きしない)。`MiniCad` は git のリポジトリになったので、保存・戻しの両方で、`/XD` に `.git` を足す (第 7 節)。
- **ブランチ運用の規則 (v2.127.0) は、既存のプロジェクト (`MiniCad` など) には入らない** (`CLAUDE.md` は、すでにあれば上書きしない)。**ブランチ切り替え後の VS の再読み込みを、`vs-debug` (DTE) で自動化する案は、見送り** (メモリに記録済み。蒸し返さない)。
- **場面 5 の `--attach`・`--output` (任意の見せ場) は、していない。**

## 6. 決めたこと・分かったこと (この日。昼の文書に追加)
- **場面 4 の依頼文 (要件 D) は、質問への答えと設計を、先に入れた版が、質問 0 回で通る。** 計画の提示は 6 分 20 秒 (入れる前の版は、12 分 27 秒)。ただし、実装に約 68 分かかる (待ちを除く)。
- **Red の確定が、`cpp-test-first` の承認の場面。** 場面 2 の `/ui-test-first` は、計画の表 (部品・規則 ID・進め方) を出す。様式が違う。
- **`mfc-check` の `LAY001` は、設計のミスを、実装のあとに検出して、直させた。** 台本の見せ場になる。ひな形と規則に書いたので、次からは、計画の段階で、避けられるはず。
- **許可プロンプトは、10 回以上出る** (`"$PWD"` を含むコマンドは、事前に確かめられない判定)。対策: `MiniCad\.claude\settings.local.json` に、スキルのスクリプトだけの許可 (`Bash(bash /home/shigene_makoto/.claude/skills/*)`・`Bash(python3 -I /home/shigene_makoto/.claude/skills/*)`・`Bash(cat /tmp/claude-1000/*)`)。`.claude` は `robocopy /XD` で除外されるので、戻しても残る。auto mode は、Red が飛ぶので、避ける。場面 5 では、許可プロンプトは出なかった (設定か許可が効いていた)。
- **modified の扱いは、新規・開く・保存の 3 経路すべてで確かめる。** 演者は、「開いただけでは modified にしない」を `OnOpenDocument` だけで守り、新規 (`OnNewDocument`) を見落とした。`SampleDoc` は exe 側にあり、ユニットテストの対象外なので、実機で見つかった。
- **PR の作成は、WSL の `gh` (v2.128.0)。** Windows の `gh` は、入っていなくてよい。`gh` を使うコマンドは、`allowed_domains` に `github.com` と `api.github.com` の両方。
- **観察側の読み違い (記録):** `SampleDoc` に `DeleteContents` のオーバーライドがないのに、「`CDocument::OnNewDocument` の中の `DeleteContents()` が、すでにモデルを消すので、`m_model.Clear()` は重複」と案内した。誤りだった。演者は、オーバーライドを足して、正しく直した。MFC の標準の関数が、何をするかは、自分のクラスが上書きしているかを、先に確かめる。

## 7. 落とし穴 (この日に分かったこと。前日の文書に追加)
- **`robocopy /MIR` で戻すと、戻し先にあって、戻し元にないファイルは、消える。** `mfciterators.h` は、`MiniCad.after-scene3` の直下に入れてある。`MiniCad` が git のリポジトリになったので、`.git` もミラーされる (戻し先の `.git` が、スナップショットの `.git` に置き換わる。なければ、消える)。リポジトリにしたプロジェクトでは、`/XD .vs .claude .claude-logs .remember .git`。
  ```
  robocopy "C:\Workspace\macsignee\source\repos\ClaudePlayground\MiniCad" "C:\Workspace\macsignee\source\repos\ClaudePlayground\MiniCad.after-sceneN" /MIR /XD .vs .claude .claude-logs .remember .git
  ```
  戻すときは、元と先を逆にする。終了コード 0〜7 が成功。
- **観察側 (この会話) は、`ClaudePlayground\MiniCad` に書けない** (`Read-only file system`)。ファイルの変換 (`mfciterators.h` を UTF-8 BOM にする) は、ユーザーが PowerShell で実行した (`[IO.File]::ReadAllText($p, [Text.Encoding]::GetEncoding(932))` → `WriteAllText($p, $t, (New-Object Text.UTF8Encoding($true)))`。**2 回実行すると文字化けする**)。
- **許可プロンプトと、アプリのメッセージボックスの見分け:** 許可プロンプトは「Do you want to proceed?」の承認の画面で、トランスクリプトに入らない。無人のテストが止まったときは、`.claude-logs/test_stdout.tmp` の最後の `[ RUN ]` の行を見る。メッセージボックスのタイトルが、テスト exe のパスなら、`AfxMessageBox` (アプリ側のダイアログ)。
- **演者のトランスクリプト:** `~/.claude/projects/-mnt-c-Workspace-macsignee-source-repos-ClaudePlayground-MiniCad/*.jsonl` (UTC。JST は +9 時間)。`ls -t` で最新。新しい会話は、別の `.jsonl`。
- **演者への依頼文を貼ると、先頭の文字が欠けることがある** (「JSON」が「SON」になった)。貼る前に、先頭を確認する。
- **`git pull` が、ネットワークの制限で、失敗することがある** (`github.com:22`。`allowed_domains` に `github.com` を付ける。`-q` で隠さず、出力を見る)。
- **ひな形 (`new_solution.py`) の変更は、版を上げる。** 配布は `install/install.sh --skills-only`。ルール (`rules/*.md`) は `--rules-only` (`~/.claude/rules/` に入る)。配布後に、`VERSION` と `grep` で確認する。
- **全テストの実行:** `for t in tests/*_test.sh; do ... done` (62 本。約 5〜8 分)。**最後まで実行する** (途中で切ると、失敗を見逃す)。結果の書式は、テストごとに違う (`PASS=N FAIL=0`・`PASS: N / FAIL: 0`・`pass=N fail=0`・`すべて OK`・`ALL DONE`)。
- `gh` を使うコマンドは、`allowed_domains` に `github.com` と `api.github.com` の両方。
- ほかは、`docs/HANDOFF-2026-12-07.md` の第 6 節、`docs/HANDOFF-2026-12-06-night.md` の第 5 節、`docs/HANDOFF-2026-12-06.md` の第 6 節、`docs/HANDOFF-2026-12-05.md` の第 4 節のとおり。
