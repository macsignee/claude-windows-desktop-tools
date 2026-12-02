---
name: winforms-check
description: WinForms のプロジェクトの「コンパイルは通るが、実行時に壊れる / 規約に反する」部分 (InitializeComponent() の呼び忘れ、Designer.cs の Name の重複・変数名との不一致・Controls への入れ忘れ、InitializeComponent の中の制御構文、ロジック層・データ層・Presenter への WinForms の混入、層の参照の向き、DoEvents / Thread.Sleep / CheckForIllegalCrossThreadCalls、.Result / async void / 空の catch / throw ex / 曖昧な bool 名) を、静的に検査して、要約を返す手順。ウィンドウは開くが中が空・何も表示されない・コントロールが出ない、画面が空になる、UI テスト (FlaUI) が要素 (ClearButton など) を探せない・見つけられない・AutomationId が見つからない、Form / Designer / Presenter を編集した、Presenter に WinForms の型が混ざっていないか確かめたい、といった依頼で使う。Windows のウォッチャーは不要 (読み取りだけ)。
---

# WinForms の「見えない部分」の検査 (winforms-check)

**「ウィンドウは開くが、中が空」「コントロールが表示されない」「UI テストが要素を探せない・見つけられない」と言われたら、コードを読んだり、別の調査 (サブエージェントなど) を始めたりする前に、まず、これを実行する** (原因が、`InitializeComponent()` の呼び忘れ、`Controls.Add` の入れ忘れ、`Name` の不一致のどれかを、数秒で絞れる)。直したあとの確認にも、使う。

WinForms は、`Form` と `*.Designer.cs` (デザイナーが書く `InitializeComponent()`) が、**呼び出しと名前で結ばれている**。
崩れても、コンパイルは通り、**「画面が空」「UI テストが要素を探せない」「スレッドの誤りが、黙って通る」**という形で現れる。
このスキルは、その対応と、規約 (`.claude/rules/winforms-csharp.md`) のうち機械で判定できる項目を、静的に検査する。ビルド (`auto-build`) とは別で、**ウォッチャーも、Windows も、要らない**。

コンパイルエラーになるもの (イベントハンドラーのメソッドの不足、フィールドの重複など) は、対象外。ビルドが教える (`CS` のエラー)。

## 実行

```bash
python3 -I <このSkillのフォルダ>/scripts/winforms_check.py "$PROJ"
```

- `$PROJ`: ソリューションまたはプロジェクトのフォルダ。以下の `.csproj` を、プロジェクトとして検査する。
- 読み取りだけ。ファイルは、変えない。C# は、UTF-8 (BOM あり・なし)・UTF-16・CP932 のどれでも読める。`obj/` `bin/` と、`*.g.cs` は、読まない (`*.Designer.cs` は、読む)。
- `--json <ファイル>` で、全件を JSON に書く。`--max-lines` で、出力の行数を変える (既定 40)。
- 層の判定は、プロジェクト名と、`.csproj` の `UseWindowsForms` / `OutputType` で決める。名前が違うときは、`--logic <名前>` / `--data <名前>` で指定する。

| 終了コード | 意味 | 次の行動 |
|---|---|---|
| 0 | error なし (warning はあるかもしれない) | warning を、読んで、判断する |
| 1 | error あり | 下記の方針で、直す |
| 2 | 引数が不正 | フォルダを確認する |
| 3 | 検査する対象がない (WinForms のプロジェクトも `Designer.cs` もない) | WinForms ではない。報告して終わり (WPF は `wpf-check`) |

## 出力の読み方
```
winforms-check: error 1 / warning 1 (3 projects: WfApp, LogicLayer, DataLayer)
[1] error   WFD001 MainForm のコンストラクターが、InitializeComponent() を呼んでいない (画面が空になる。例外も出ない)
      WfApp/Forms/MainForm.cs(9)
[2] warning WFD004 ClearButton (Button) が、どの Controls.Add / AddRange にも入っていない (画面に出ない)
      WfApp/Forms/MainForm.Designer.cs(64)
```
`[n]` は、重大度順 (error → warning)。2 行目は、`ファイル(行)` (`$PROJ` からの相対パス)。

## 検査の一覧と、直し方
コードごとの意味と直し方の表は、**`references/checks.md`**。**出力に出たコードの行だけ読む:** `grep "^| WFD001 " <このSkillのフォルダ>/references/checks.md` (全部は読まない)。コードの系統:
- **Designer・Form (WFD001〜008。`InitializeComponent()`・`Name`・`Controls.Add`・UI テストの ID)**
- **スレッド・UI (WFT001〜003。`DoEvents`・`Thread.Sleep`・`CheckForIllegalCrossThreadCalls`)**
- **層 (WFL001〜005。ロジック層・データ層・Presenter への WinForms の混入、参照の向き、リポジトリの直接参照)**
- **規約 (ASY001・ASY002 非同期、EXC001・EXC002 例外、NAM001 `bool` の名前)**

## ループのルール
1. **Form / `Designer.cs` / Presenter / `.csproj` の参照を編集したら、編集のあとで、実行する。** 編集していない状態で再実行しない。
2. error は、すべて直す。warning は、**自分が今回編集した箇所に関係するもの**だけ直し、ほかは、報告に 1 行で添える (無関係な修正はしない)。
3. 直したら、再実行して、error が減ったことを確認する。**最大 3 回**。同じ error が残るなら、停止して、原因 (誤検出の疑いを含む) を報告する。
4. error がなければ (終了コード 0)、続けて、ビルドとテスト (`auto-build` / `build-test-loop`) に進んでよい。
5. **検査を通すために、コントロールやイベントを消さない。** 直すのは、名前・呼び出し・置き場所。画面の機能を減らして、指摘を消すのは、ユーザーの許可が要る。

## 編集のときの注意
- **`*.Designer.cs` は、デザイナーが書き直すファイル。** 手で直すときは、`InitializeComponent()` の形 (`// 名前` のコメント、`SuspendLayout` / `ResumeLayout`) を保つ。**Visual Studio でデザイナーを開いて、保存すると、書き直される** ことを、ユーザーに伝える。
- イベントハンドラーの名前を変えるときは、`Designer.cs` の `+=` と、Form のメソッドを、**同時に**直す (食い違うと、ビルドで `CS0103`)。
- `Name` を変えたら、**UI テスト (`*.UITests`) の `Find("...")` も、同時に直す** (AutomationId が変わる)。
- `.csproj` の編集は、ユーザーの確認が要る設定のことがある (`docs/RECOMMENDED-SETTINGS.md`)。文字コードと改行 (UTF-8 の BOM、CRLF) を、変えない。

## UI デザインガイドラインの検査
この検査は、**実行時に壊れる部分**を見る。画面の**設計** (ボタンの並び・既定のボタン・アクセスキー・アクセシブル名・DPI・色・メッセージなど) は、UI デザインガイドラインで、`/ui-design-review` が扱う (`ui_guideline_check.py` は、WinForms の画面の、一部の規則を、静的に検査する)。

## 誤検出と限界
- **静的解析**。実行はしない。**通ったことは、動くことを意味しない** (見た目・レイアウト・DPI・データの中身は、対象外)。
- **C# の解析は、軽い字句解析。** コメントと文字列を除いて、正規表現と括弧の対応で見る。`Designer.cs` の `InitializeComponent()` は、VS が書く形 (`x = new T();`、`x.Name = "x";`、`parent.Controls.Add(x)`) を前提にする。**手で書き換えて、形を崩した** `Designer.cs` では、誤検出・見逃しがある。
- WFD004 は、**確実に `Control` である型の一覧** (`Button` / `TextBox` / `Panel` など) だけを見る。`Timer` / `ToolTip` / `ImageList` などの、Control でないものと、一覧にない型は、見ない。
- WFL001 / WFL002 は、**`using` と、型の名前 (`MessageBox` / `Control` / `Form` など) の字面**で判定する。同名の自作の型があると、誤検出になる。
- 層の判定は、**名前の推定:** `Logic` / `Domain` / `Core` / `Presenters` → ロジック、`Data` → データ、`UseWindowsForms` の exe → アプリ。テストプロジェクト (`Test` / `Tests` で終わる) は、層の検査の対象外 (共通の規則 (ASY / EXC / NAM) も、見ない)。外れるときは、`--logic` / `--data` で指定する。
- **実プロジェクトでの検証は、まだ。** 疑似のソリューションと、`new-solution` が作ったものでは、誤検出なし。実プロジェクトで誤検出を見つけたら、報告に書き (どのコードの、どの書き方か)、ユーザーに伝える。

## 規則との対応
どの規則 (規約の章・節) を、どの検査 ID が確かめるかの表は、`references/rule-map.md` (規約の付録から移した)。
