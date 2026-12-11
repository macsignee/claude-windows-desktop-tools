# デモの事前準備 (ConnSet。30 分版)

当日の進行は `DEMO-SCRIPT.md`。**当日、手元に置く統合版は `DEMO-RUNBOOK.md`。**この文書は、そのための準備・手書きスケッチの用意・依頼文の台本・**事前実行の手順**・成果ページの作り方・稽古の手順をまとめたもの。**`claude-spec-workflow` は、このデモでは使わない。** 旧版 (miniCad) の準備は、`archive/DEMO-PREP-minicad.md`。

## 1. 環境の準備

- **配布が最新か:** `claude-windows-desktop-tools` は v2.130.0 以上 (`cat VERSION`、`cat ~/.claude/skills/new-solution/VERSION`)。ウォッチャーは、`HOST_VERSION` 2.129.0 以上 (`origin` の追加を見せるとき。ふだんは 2.107.0 以上)。
- **ウォッチャー (`run_watcher.cmd`) を、Windows 側で起動しておく。** 対象は、デモ用のフォルダ (後述の `ConnSet`・`ConnSet.live`)。**フォルダごとに起動する** (切り替えたら、起動し直す)。
- **フォルダ:** `C:\Workspace\macsignee\source\repos\ClaudePlayground\ConnSet` (WSL: `/mnt/c/Workspace/macsignee/source/repos/ClaudePlayground/ConnSet`)。**フォルダ名が、ソリューション名・名前空間になる (`ConnSet`)。名前に `-` は使えない。** 事前実行の用 (`ConnSet`) と、当日用 (`ConnSet.live`。第 4 節) を使う。
- **Windows 側:** `MSBUILD_COMMON_DIR` の設定、Visual Studio (MFC・C++ デスクトップ開発のワークロード)、vcpkg。**GitHub と vcpkg のサーバーに、ホストから届くこと** (場面 5・7)。
- **GitHub:** 空の非公開リポジトリ `macsignee/ConnSetDemo` を、事前に作っておく (場面 7 の push 先)。**`gh auth status` で、トークンが有効なこと** (無効だと、再認証に約 3 分かかる)。
- **許可の事前設定 (場面 7 の確認を減らす):** `ConnSet.live\.claude\settings.local.json` に、スキルのスクリプトと `gh` の許可を入れる (`Bash(bash /home/shigene_makoto/.claude/skills/*)`・`Bash(python3 -I /home/shigene_makoto/.claude/skills/*)`・`Bash(gh pr create *)` など。形は、`docs/RECOMMENDED-SETTINGS.md`)。`.claude` は、`robocopy /XD` で除外されるので、戻しても残る。`gh` は、`allowed_domains` に `github.com` と `api.github.com` の両方が要る。
- **画面:** 解像度・表示倍率 (DPI) を、稽古と本番で同じにする。場面 2 は、マウスとキーボードに触れない。画面共有の準備を、先に済ませる。
- **Claude Code:** `ConnSet.live` を作業フォルダにして起動する。**auto mode は、選ばない。** 場面 2 の前に、新しい会話にしてもよい (成果は、ファイルに残る)。
- **事前実行の会話:** 場面 1-B で見せるので、**削除せず、残す。** 当日は、**別のコンソールで `claude --resume` により開いておき**、見せる 2 か所の位置まで、スクロールしておく (何も入力しない)。

## 2. 手書きスケッチの用意 (事前実行の入力)

**紙に手書きして、写真を撮る。** 手書きは、あなたが用意する (Claude には作れない)。

**書く内容 (A5 か A4、1 枚。ファイル名 `conn-dialog.png`):**
- 上に、題名「接続設定」。
- ダイアログの枠の中に、**上から下へ**、部品を描く。ラベルには、アクセスキーを付ける:
  1. 「ホスト名(H):」と、文字を入れる欄。
  2. 「ポート(P):」と、数を入れる欄 (既定「443」)。矢印で「1〜65535」。
  3. 「プロトコル(R):」と、選ぶ欄 (コンボ。既定「HTTPS」)。矢印で「HTTP・HTTPS」。
  4. 「認証を使う(A)」のチェック (既定オフ)。
  5. 「ユーザー名(U):」と、文字を入れる欄。矢印で「認証オンのときだけ有効。オフは灰色」。
  6. 「パスワード(W):」と、文字を入れる欄。同じく「認証オンのときだけ有効」。
  7. 「タイムアウト(T):」と、数を入れる欄 (既定「10」)、右に「秒」。矢印で「1〜60」。
  8. 右下に、ボタン「接続(C)」と「閉じる」。矢印で「接続: 入力がそろったときだけ有効」。

**わざと、書かないこと:** 部品の識別名・Enter キーの動作・「接続」の有効条件の細部 (要件書 `requirement-B.txt` が決めてある)。

**撮り方:** 紙を平らにして、真上から。明るく、影を避ける。縦横を正しく。PNG か JPEG。**置き場所:** `ClaudePlayground\DEMO-ASSETS\conn-dialog.png` (デモ用のフォルダの**外**。デモのたびにフォルダを消すため)。要件書 `requirement-B.txt` も、同じ場所にコピーする (`docs/demo/requirement-B.txt` から)。**個人情報・社外秘が、写り込まないこと** (画像は、`docs/design/images/` に保存される)。

**事前に確かめる:** 観察係の Claude に、この画像を読ませて、部品を正しく読み取れるか確かめる。確信が「低」の部品があれば、字を大きく・線を濃くして、撮り直す。

## 3. 依頼文の台本

### 事前実行 (第 4 節の P2・P3)

**当日は、P2・P3 を走らせない。** P2 の保存結果 (`ConnSet.after-scene1`) を、場面 1-A で見せ、P3 の保存結果 (`ConnSet.pre`・成果ページ) を、場面 1-B で見せる (`DEMO-SCRIPT.md`)。以下は、**事前に 1 回だけ**行う手順。

**P2: `/new-solution` (2 通に分ける。1 通目は、手で打つ。貼らない):**
```
/new-solution --type mfc-dialog --layers logic --tests gtest --ui-tests flaui
```
**注:** MFC は、`--layers none` では `--tests gtest` が使えない (テスト対象の DLL が要る)。TDD を VC++ で回すために、**層は、ロジック層を 1 つ**にする。`--dry-run` の案が出たら、層 (`LogicLayer`)・名前空間 (`ConnSet`) を確かめて、「はい、この内容で進めてください」。報告に、ほかのスキル (`/brainstorm` など) の案内が出ても、使わない。

**P3: `/ui-test-first` (1 通目だけ。手で打つ。`conn-dialog.png` を添付する。カレントは `ConnSet`):**
```
/ui-test-first 接続設定ダイアログ (MFC のダイアログベース)。まず ../DEMO-ASSETS/requirement-B.txt を全文読み、添付の手書きスケッチと合わせて作って。
```
質問が来たら、「`requirement-B.txt` のとおり」と短く答える。

### 当日 (場面 2〜7。`ConnSet.live` で)

場面 2:
```
UI テストを、ユーザーのデスクトップで、ゆっくり実行して
```
場面 3:
```
ui-design-review で、このダイアログを、UI デザインガイドラインに沿ってレビューして (静的検査)
```
場面 4:
```
ホスト名の長さを、253 文字までにして。254 文字以上は無効 (「接続」も無効)。先にテストを書いて。
```
場面 5 (候補の提案まで。追加も実装もしない):
```
接続設定を JSON ファイルで保存・読み込みしたい (パスワードは保存しない)。使うライブラリを、vcpkg で探して、候補を示して。追加も、実装も、今回はしない。
```
(導入まで見せる場合は、最後の 1 文を、「選んだら、追加して、ビルドが通ることまで確かめて。実装は、今回はしない。」に替える。)
場面 6 (順に言う): 「Visual Studio で開いて」(事前でもよい) → 「変更したところに、ブレークポイントを置いて」→「デバッグを実行して」→ (手でホスト名を入力) → 「止まったところを見て」→「ステップインして」→「続けて」。

場面 7 (コミットまで):
```
ブランチ feature/host-length を作って、変更をコミットして。
```
(push と PR まで見せる場合は、「…変更をコミットして、push して。PR も作って。」。)

## 4. 事前実行と、当日用のフォルダの作り方

**事前実行 (本番の前に、1 回。約 35 分):**
1. **P1:** 空のフォルダ `ConnSet` を作り、ウォッチャーを起動し、Claude Code を `ConnSet` で起動する。
2. **P2:** `/new-solution` (第 3 節)。ベースラインが `PASSED` になるまで。`ConnSet.after-scene1` に保存。
3. **P3:** `/ui-test-first` (第 3 節)。すべて `PASSED`、報告に `TEST_GUARD:` の行が出るまで。**この実行が、場面 1 の成果になる** (セッションを残す)。
4. **P4:** `ConnSet.pre` に保存 (`PASSED` の直後)。**ここが、事前実行の完成形。**

**当日用 (`ConnSet.live`) の作り方 (事前実行のあと):**
1. `robocopy` で、`ConnSet.pre` を `ConnSet.live` にコピーする (`/MIR /XD .git .vs`。WSL の `cp -r` は遅い)。
2. **仕込み (場面 3 のため):** `ConnSet.live` の `ConnSet\ConnSet.rc` で、`IDC_PASSWORD` の `EDITTEXT` から `ES_PASSWORD` を外す (手で編集)。ビルドとテストが、通ること (UI テストは、伏せ字を確かめないので、通る)。
3. **ベースラインのコミット (場面 6 の `--changes` の前提):** WSL の端末で (サンドボックスの外):
   ```bash
   cd /mnt/c/Workspace/macsignee/source/repos/ClaudePlayground/ConnSet.live
   git init -b main
   git config core.autocrlf false
   git config core.fileMode false
   git add -A
   git commit -m "ベースライン (仕込み: パスワード欄の ES_PASSWORD なし)"
   git remote add origin https://github.com/macsignee/ConnSetDemo.git
   ```
   (`.gitignore`・`.gitattributes` は、`/new-solution` が作ってある。`origin` を外して、`--remote-add` を見せる場合は、最後の行を省く。)
4. `ConnSet.live.base` に、ここまでの状態を保存する (**`.git` を含めて**コピー)。当日のやり直しは、ここへ戻す。
5. **温めておく:** 場面 5 (vcpkg のキャッシュ)・場面 4 (ビルド) を、稽古で 1 回通す (キャッシュが効く)。稽古のあと、`ConnSet.live` を、`ConnSet.live.base` に戻す。

**戻し方 (当日):** ウォッチャーを止め、フォルダを置き換え、ウォッチャーを起動し直す。戻したあと、ビルドとテストが通ることと、`git status` がきれいなこと (場面 6 は、未コミットの変更が要る) を確かめる。

## 5. 場面 1 の成果ページと、セッションの見せ場

**事前実行のあと、観察係の Claude が、事前実行のセッションと成果から、1 ページを作る** (HTML。`ClaudePlayground\DEMO-ASSETS\conn-result.html`)。**手書きは、しない。事前実行の結果が出るまで、作れない。**

**ページの内容 (語る順):**
1. 題材と、事前実行にかかった時間 (器・ダイアログ・合計)。
2. 手書きスケッチ (画像) と、Claude の読み取りの表。
3. 計画の表 (部品・規則 ID・操作と期待)・承認の場面・**状態の局面ごとの行の有無** (`state-paths.md` の効き)。
4. 画面モデルのテスト先行: Red の件数と失敗の理由 → Green。
5. UI テスト: スモークで Red → 基準 → Green。実行回数。`TEST_GUARD:` の行。静的検査 (`mfc-check`・`ui_guideline_check`) の結果。
6. 「ここまでが事前実行 (ライブではない)」の表示。

**セッションの見せ場 (4 か所):** ページの 2〜5 に対応する、事前実行のセッションの位置 (何番目のメッセージか) を、ページの末尾に、メモしておく。当日は、別のコンソールに切り替えて、その位置だけを見せる (見せるのは、2 か所。第 3・4 の場所)。**個人情報・社外秘が、画面に出ないこと** を、事前に確かめる。

## 6. 通しの稽古

**本番の前に、最低 1 回、場面 0〜8 を通す。** 次の表を埋める。

| 場面 | 見込み | 実測 | 気づいたこと |
|---|---|---|---|
| 0 導入 | 1 分 | | |
| 1-A 器の基本 (案 1: `ConnSet.after-scene1` を見せる / 案 2: ライブで `/new-solution`。1 周目に案 2 を試す) | 3 分 | | 案 2 の実測: 承認まで ( )・ビルド ( )・合計 ( ) |
| 1-B 事前実行の成果 | 5 分 | | (事前実行そのものは、実測 約 29 分: 器 3 分 37 秒・ダイアログ 22 分 16 秒・後片づけ 約 3 分) |
| 2 UI テストの実行 | 2 分 | | |
| 3 `ui-design-review` | 3 分 | | |
| 4-0 `build-test-loop` の解説 | 2 分 | | |
| 4-1 TDD の 1 周 | 5 分 | | |
| 5 `add-package` (候補の提案まで) | 1.5 分 | | |
| 6 VS デバッグ | 4 分 | | |
| 7 Git (コミットまで) | 1.5 分 | | |
| 8 まとめ | 1 分 | | |
| 合計 | 29 分 | | |

**稽古で、必ず確かめること:**
1. **`/new-solution --type mfc-dialog --layers logic --tests gtest --ui-tests flaui` が、そのまま通るか** (層は 1 つ。ひな形のあいさつの例が、`requirement-B.txt` で置き換わるか)。
2. **手書きスケッチを、正しく読み取るか。** 確信「低」の部品がないか。
3. **計画に、状態の局面ごとの行が出るか** (起動直後・編集・認証のオン / オフ)。`state-paths.md` を読んだか、読んでも足さなかったかを、トランスクリプトで切り分ける。
4. **`requirement-B.txt` のとおりに、質問が出ないか** (承認の 1 回だけ)。UI テストの実行が 3 回以内か。
5. **場面 3:** 仕込みの `UIG-CTL024` が、確実に出るか。直したあとの再検査が、0 件か。
6. **場面 4:** テストケースの表が出て、Red の確定で止まるか。最初の実行が Red (アサーションの失敗) か。5 分に収まるか。
7. **場面 5:** `vcpkg search` の候補が、複数出るか。追加せずに、止まるか (導入は、しない)。導入まで見せる場合は、キャッシュで、導入が短いか。
7b. **場面 1-A・4-0:** **1-A は、案 2 (ライブの `/new-solution`。空のフォルダ `ConnSet.new` とウォッチャーが要る。`DEMO-SCRIPT.md`) を先に試し、3 分に収まるか測る。収まらなければ、案 1 (`ConnSet.after-scene1` を、VS のソリューションエクスプローラで開く)**。`build-test-loop.html` が、`DEMO-ASSETS` から開けるか。図と実例で、2 分に収まるか。
8. **場面 6:** ブレークポイントが、場面 4 の変更行に置かれるか。ホスト名の入力で、確実に止まるか。ステップインで、検査の関数に入れるか (ロジック層の DLL の中)。
9. **場面 7:** `main` に直接コミットしないか (コミットまで)。許可の確認が、何回出るか。push と PR まで見せる場合は、PR が作れるか・`gh` の認証が有効か。
10. **場面 0〜8 を続けて通して、合計が、30 分に収まるか。** 収まらなければ、台本の「切る順」を、先に決めておく。

## 7. 終わったあと

- デモ用のフォルダ (`ConnSet`・`ConnSet.pre`・`ConnSet.live`・`ConnSet.live.base`・`ConnSet.after-*`) と、GitHub の `ConnSetDemo` (PR を含む) は、ユーザーが削除する。
- 稽古で見つけた不具合は、台本ではなく、各スキル側の課題として、`docs/HANDOFF-*.md` に残す。
