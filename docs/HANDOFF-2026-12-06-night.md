# 引き継ぎ: 2026-12-06 夜 (デモ miniCad の稽古 2 回目・場面 2 の短縮)

**最新の引き継ぎは、この文書。** `docs/HANDOFF-2026-12-06.md` (昼の引き継ぎ。稽古の準備の手順・落とし穴)、`docs/HANDOFF-2026-12-05.md` 以前は、そのまま有効 (その上に重ねて読む)。デモの台本は `docs/demo/DEMO-SCRIPT.md`、準備と依頼文の台本は `docs/demo/DEMO-PREP.md`、場面 2 の要件の全文は `docs/demo/requirement-A.txt`。

リポジトリ: `macsignee/claude-windows-desktop-tools` (WSL: `~/src/claude-windows-desktop-tools`)。**main は v2.126.5** (PR #392・#393 がマージ・配布済み。`~/.claude/skills/ui-test-first/VERSION` が 2.126.5、と確認した)。

## 0. 次のセッションの、最初の依頼文
```
~/src/claude-windows-desktop-tools の docs/HANDOFF-2026-12-06-night.md を読んで、引き継いで。
まず git status で、未コミットの変更 (docs/demo/ の 3 ファイル) が残っているか確認して。git switch main && git pull (allowed_domains に github.com) で最新にして、cat VERSION を確認して (2.126.5 以上)。
そのあと、デモの稽古 3 回目の観察係になって。演者は、別の shell の Claude (MiniCad フォルダ)。MiniCad には書かない。「場面 N の稽古を見て」と頼んだら、トランスクリプトとフォルダを読んで、所要時間と、台本・依頼文との差を報告して。
コミット・PR は、私が指示したあと。gh を使うコマンドには、allowed_domains に github.com と api.github.com の両方を付けて。
```

## 1. 状態 (この文書を書いた時点)
- **未コミットの変更 (ブランチ `docs/handoff-2026-12-06-night`。この文書も含む):**
  - `docs/demo/requirement-A.txt` (新規。場面 2 の要件の全文。短縮版)
  - `docs/demo/DEMO-PREP.md` (要件 A を、「1 通目だけ手で打ち、ファイルを読ませる」形に直した)
  - `docs/demo/DEMO-SCRIPT.md` (場面 2 の「打つもの」を同じ手順に直した)
  - `docs/HANDOFF-2026-12-06-night.md` (この文書)
  - 文書だけの変更。版は上げない。コミット・PR は、ユーザーの指示を待つ。
- **`ClaudePlayground\MiniCad.after-scene1`** (場面 1 の直後) と **`MiniCad.after-scene2`** (場面 2 の稽古 2 回目の直後。ダイアログ実装済み) が、保存されている。
- **`MiniCad` は、場面 2 の稽古 2 回目の直後の状態** (`after-scene2` と同じ)。演者のセッションは、場面 2 のまま。
- **ユーザーの未了:** `requirement-A.txt` を `ClaudePlayground\DEMO-ASSETS\` にコピーする。`MiniCad\.remember` と `.claude-logs` の中身の削除 (演者の記憶と古い `test_guard` の基準が、前回の稽古を引きずるため)。

## 2. この日の稽古の結果
| 場面 | 実測 | 結果 |
|---|---|---|
| 1 `/new-solution` | 約 2 分 10 秒 (応答待ちを除く。目標 4 分) | 器だけが作られた。`PASSED`。説明文は無視された |
| 2 (1 回目) | 36 分 (目標 8 分) | 要件の全文を貼らず。ScreenModel は Red → Green。ダイアログを UI テストより先に実装し、UI テストは初回 `PASSED` (Red なし) |
| 2 (2 回目。v2.126.5 の配布後) | 約 50 分 (計画の承認まで約 25 分、実装 約 25 分) | **順序は守られた:** ScreenModel の Red → Green → 最小の View で UI テストの Red → 基準 → 本物につなぐ → Green。全文は、質問の回答欄に貼って渡した |

**2 回目の差:**
- **「※」が赤くない。** 計画は「平常時黒、警告時赤」。実装は表示・非表示の切り替えで、色の処理 (`ON_WM_CTLCOLOR`) がない。最終報告は「赤文字は目視未確認」と書き、未実装には触れていない。
- **UI テストの実行が 9 回** (上限は 5 回)。`CMFCMenuBar` の調査 (診断テストを足して消した) で膨らんだ。止まらなかった。
- 最小の View のあとに UI テストを書いた (段階 ③ の順序が逆)。Red は出た。
- `TEST_GUARD:` の行は、「test_guard: error 0 / warning 0 / review 2」と書き換えられた (そのまま写す規則が、守られていない)。
- 計画の提示に 8 分 26 秒。質問が 4 回出た。

## 3. 決めたこと・分かったこと
- **スラッシュコマンドは、貼り付けでは起動しない。** `/new-solution`・`/ui-test-first` は、1 行を手で打つ。場面 1 は 2 通に分けた (1 通目は引数だけ、2 通目に説明文。#392)。
- **場面 2 の「2 通目の全文」は、手順として成立しない。** `/ui-test-first` を打つと、スキルが画像を読み、すぐに質問の画面を出す。質問の画面が開いている間は、2 通目を送れない。**1 通目の 1 行に、ファイルを読ませる:** `/ui-test-first 図形の属性ダイアログ (モードレス)。まず ../DEMO-ASSETS/requirement-A.txt を全文読み、添付の手書きメモと合わせて作って。`
- **`requirement-A.txt` は、質問を、あらかじめ、すべて答えてある** (線幅の範囲・「10 以上」の読み・塗りつぶしの条件・選択機能なし・開閉の方法・「※」の扱い・識別名・UI テストの範囲 (連続操作 1 本、図形の種類の切り替えは ScreenModel の単体テストだけ)・実行回数の上限・`CMFCMenuBar` の注意)。見せ場として質問を残したいときは、その行を消す。
- **`CMFCMenuBar` の落とし穴 (実機で分かった):** メニュー「表示」は、ExpandCollapse でなく Invoke で開く。メニュー項目は Toggle を公開しない。チェックは `LegacyIAccessible` の State (`STATE_SYSTEM_CHECKED` = 0x10) で読む。非表示の static は UIA のツリーから消える。
- **聴衆への説明 (場面 2 の要件):** 画面に `requirement-A.txt` を出して、4 つ (何を渡したか・要件の 4 つのまとまり・なぜ質問を減らしたか・見どころの予告) を話す。台本の「話すこと」には、まだ反映していない。
- 場面 3 以降の依頼文 (要件 B・D・E) は、スラッシュコマンドを含まない通常の発言。そのまま貼れる (2 通に分けない)。

## 4. 残作業 (NEXT-STEP)
1. **ユーザーの作業:** `requirement-A.txt` を `DEMO-ASSETS` にコピー。`MiniCad\.remember`・`.claude-logs` を空にする。
2. **場面 2 のやり直し (短縮版の効果を測る) か、場面 3a に進むか、をユーザーが決める。**
   - やり直す場合: `after-scene1` に戻す (`HANDOFF-2026-12-06.md` 第 5 節)。1 通目は、上の 1 行 (`dialog2.jpg` を添付)。観察点: 質問が出ないか、計画の提示の時間、実行回数 (3 回まで)、「※」が赤くなるか、`TEST_GUARD:` の行、`Step` のシナリオ、合計の時間。
   - 進める場合: `MiniCad.after-scene2` の状態から、場面 3a (直線)。要件 B1 を、`DEMO-PREP.md` から貼る。
3. **場面 3 (直線・矩形。各 4・3 分)・場面 4 (JSON。4 分)・場面 5 (デバッグ。6 分):** `DEMO-PREP.md` 第 5 節の表を埋める。場面ごとに、`robocopy` で `MiniCad.after-sceneN` を保存する。
4. **台本の直し:** 場面 2 は、50 分かかった。31 分の本編に収まらない。短縮版の結果を見て、場面 2 を、さらに削るか (部品・Step の区間)、時間配分を直す。
5. **スキル側の課題 (稽古で見つかったもの。いずれも未着手):**
   - 「※」の色 (要件にあっても、実装・テストされない)。目視で確認する項目として、スキルの報告に入れるか。
   - UI テストの実行回数の上限 (5 回) が、守られない。
   - `TEST_GUARD:` の行を、そのまま写さない。
   - `CMFCMenuBar` の扱いを、`ui-test-first` の `references/tips.md` か、`UiDialogs` の道具に入れる。
   - 効かない場合の将来案: `test_guard.py` に、「UI テストの基準がないのに、View のファイルが変わった」の検査を足す (`CHANGELOG.md` の 2.126.5)。
   - `/new-solution` の報告の様式が崩れる。`references/gtest.md` を、案の前に読まない。dry-run の案の「baseline 未設定」が古い。
6. **前の引き継ぎから、保留のまま:** R18 の実機確認、`git-publish` の改善点 4、ローカルのマージ済みブランチの整理 (`HANDOFF-2026-12-05.md` の 3-4・3-6)。

## 5. 落とし穴 (この日に分かったこと)
- **`robocopy` のコマンドは、Windows のコマンドプロンプト・PowerShell では、ダブルクォート `"..."`。** シングルクォート `'...'` は、パスの一部として渡され、エラー 123 になる。保存するときは:
  ```
  robocopy "C:\Workspace\macsignee\source\repos\ClaudePlayground\MiniCad" "C:\Workspace\macsignee\source\repos\ClaudePlayground\MiniCad.after-sceneN" /MIR /XD .vs .claude .claude-logs .remember
  ```
  戻すときは、元と先を逆にする。**`MiniCad` の中身が置き換わる。** 終了コード 0〜7 が成功。
- **`/XD .claude-logs .remember` で除外すると、古い `test_guard` の基準と、演者の記憶が残る。** 戻したあとの稽古で、演者が「前回の作業が消えた」と質問した。戻すときは、この 2 つを空にする (`rm -rf` は、権限で拒否される。ユーザーの作業)。
- **スラッシュコマンドを、観察側の会話に打つと、観察側で展開される。** 演者の Claude のウィンドウに打つ。
- **演者の会話の記録は、時刻つきで読める** (UTC。JST は +9 時間)。新しいセッションは別の `.jsonl` (`ls -t` で最新)。全文を渡したかは、全文だけにある語句 (「進め方」) を `grep` する。ただし、スキルの展開文に、同じ語句が入っていることがある。ユーザー発言だけを見る。
- `gh` を使うコマンドは、`allowed_domains` に `github.com` と `api.github.com` の両方。
- ほかは、`docs/HANDOFF-2026-12-06.md` の第 6 節、`docs/HANDOFF-2026-12-05.md` の第 4 節のとおり。
