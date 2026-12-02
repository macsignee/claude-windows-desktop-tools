# 画面モデルの使い方 (WinForms と MFC の実装例つき)

この文書は、画面モデル (ScreenModel) を「どう書き、どう使うか」を、WinForms と MFC の実装例で説明する。決定の経緯や細かい規則は、`docs/UI-MODEL-GUIDE.md` (設計の記録) にある。**まず、この文書を読み、規則の根拠を知りたくなったときに、設計の記録を引く**という使い分けを想定している。

## 実機での確認の状況 (2026-11-30 時点)

この文書のコードは、次の範囲で、実機 (確認用のソリューション) で、目視により確かめた。**確かめていない範囲は、コンパイルも、実機の動作も、確認していない**ので、そのつもりで使う。

| 範囲 | 状況 | 備考 |
|---|---|---|
| WinForms: 注文入力ダイアログ (3 章。`DataBindings` 版) | 目視 OK | ボタンの並び (OK → キャンセル) も OK |
| WinForms: `/new-solution` のひな形の `MainForm` (`DataBindings` 版。v2.118.0) | 目視 OK | 誤りの欄 (`NameErrorLabel`)・`InvalidName` の UI テストを含む。ビルド・単体テスト 13 件・UI テスト 6 件・静的検査 (`winforms-check`・`ui_guideline_check.py --all` が 0 件) も合格 (2026-12-01) |
| MFC: 注文入力ダイアログ (4.1〜4.6。モーダル) | 目視 OK | 差分は、手引きに反映済み (4.3 の「実機で確かめて分かった注意点」)。静的検査 (`UIG-LAY006`・`UIG-LAY005T`) は、指摘 0 件 |
| WinForms: 誤りをメッセージボックスで見せる版 (3.3) | 目視 OK | フォーカスと全選択、先頭の誤り 1 件だけが出ること、メッセージボックスを閉じてもダイアログが閉じないことを確認。静的検査 (`ui_guideline_check.py --all`)・`winforms-check` は、指摘 0 件 |
| MFC: `DoDataExchange` に検査を入れる形 (4.3 の「検査を行う場所は、2 つある」) | 実機・UI テストで確認 (2026-12-01) | 範囲外・21 文字で OK を押すと、閉じず、誤りの欄にフォーカスが移り、全選択された。メッセージボックスなし。誤りを直して OK で閉じる。**VS の出力ウィンドウの ASSERT・TRACE は、未確認** (確認用セッションから見えない)。`pDX->Fail()` の挙動は、MFC のソース (VS 2022・VS 18 の `dlgdata.cpp`) でも確認済み |
| MFC: `/new-solution --type mfc-dialog` のひな形 `SampleDlg` (`DoDataExchange` に検査を入れる形。v2.120.0) | 実機・UI テスト・目視で確認 (2026-12-01、MfcV3。v2.122.0 の「誤りの欄を、誤りがないとき隠す」も、実機で確認 (2026-12-02、MfcV5): 起動直後は、誤りの欄が UIA の木に出ず (`WS_VISIBLE` なし・文字列は空)、21 文字で表示 (`WS_VISIBLE` あり、文章は「名前は 20 文字以内で入力してください」)、直すと隠れる。出入りの前後で、ほかのコントロールの位置は変わらない。挨拶の `Name` は、誤りの文章にすり替わらない。`InvalidName` (起動時から誤りがある) では、起動直後から表示。UI テスト 5 本が通り、目視 OK、出力ウィンドウに ASSERT・警告なし。v2.121.0 の「誤りがある間は OK を無効にする」も、実機で確認 (2026-12-01、MfcV4): 起動直後 (名前が空) は OK 有効、21 文字で無効、直すと有効に戻る。21 文字で名前の欄にフォーカスがある状態の Enter キー (`WM_KEYDOWN` の `VK_RETURN` を送る) では、閉じない。「太郎」・空のままの OK は閉じる。目視 OK、VS の出力ウィンドウに ASSERT・警告なし) | ビルド警告 0、単体テスト 11 件・UI テスト 5 件が通り、`mfc-check`・`ui_guideline_check.py --all` が 0 件。21 文字の名前で OK を押すと、閉じず、名前の欄にフォーカスと全選択、赤い誤りの文章 (一時の UI テスト 3 件で確認。確認後に削除)。「太郎」に直す・空のままの OK は、閉じる。目視でも OK、VS の出力ウィンドウに ASSERT・警告なし |
| MFC: モードレスな倍率ダイアログ (4.8) | 目視 OK | 持ち主のフレーム・ビュー・破棄の順序も確認。`ES_NUMBER` の edit に数字以外を打つと、OS のバルーン (「許可されていない文字」) が出る。**これは、OS に任せる決定** (4.3 の「型付きのメンバーの変換エラーの対処」) |
| 型違いの入力の UI テスト (4.7。自動化) | 実機で確認 (2026-12-01、ScreenModelMfc3 の注文ダイアログ) | 表の行のうち、全角数字・空・範囲外 (数量・単価)・桁あふれ・誤りを直す・スピンボタン・`ES_NUMBER` に `abc` の 7 項目 (テスト 8 本) を自動化。既存 15 本と合わせて 23 本が通った。クリップボードの貼り付け・IME の実際のキー操作・打つ途中のカーソルの位置は、**目視** |
| DPI 125% / 150% での文字切れ | 目視 OK (2026-12-02) | 100%・125%・150% の 3 倍率 (倍率を変えて、サインインし直した) で、4 画面 (MFC ひな形 `MfcV6`、注文デモ `ScreenModelMfc3` (メインと注文ダイアログ。誤りが 2 行になる入力を含む)、倍率ダイアログ `ScreenModelMfcZoom` (モードレス)、WinForms ひな形 `WfMain2`) を見て、文字切れ・重なり・はみ出しなし。MFC の DLU による見積り (0 章) と、`UIG-LAY005T` の数値は、この範囲で、実機と食い違わなかった。UI テストの自動化は、していない (目視のみ) |

**実機で確かめるときの注意 (落とし穴)**
- **実行中のアプリ (Visual Studio のデバッグなど) が、DLL をロックしていると、ビルドの結果が反映されず、古い `LogicLayer.dll` で動く。** WinForms の確認で、「単価が選択される」ように見えた現象は、これが原因で、コードの誤りではなかった。動きが、手引きと食い違うときは、まず、アプリを終了して、ビルドし直してから、確かめる。

## 0. 例にする画面

例は、**注文の内容を入力するダイアログ**にする。入力欄は 3 つある。

```
┌ 注文の入力 ──────────────────┐
│ 商品名: [ ペン        ]             │
│ 単価(円): [ 100       ]             │
│ 数量:   [ 5           ]             │
│ 小計:   500 円                      │
│ (誤りがあれば、ここに赤字)          │
│             [ OK ] [ キャンセル ]   │
└───────────────────────────┘
```

- 商品名は 20 文字まで。単価は 1〜9999 の整数、数量は 1〜99 の整数。**3 つとも、入力されるまでは、OK を押せない** (未入力は、誤りとして表示しない)。
- **小計 (単価 × 数量) が 50000 円を超える入力は、誤り**にする。この誤りは、単価と数量の**2 つの欄にまたがる**。
- 入力した値に誤りがあるあいだも、OK を押せない。OK を押せるのは、3 つとも入力されていて、誤りがないときだけ。OK を押すと、注文を確定して閉じる。キャンセルなら、何も確定せず閉じる。

入力欄が複数あり、計算で決まる値 (小計)・欄ごとの誤り・欄にまたがる誤り・確定が出てくるので、画面モデルの使い方を、通して見られる。この例は、この文書のために書いたもので、`/new-solution` が生成するサンプル (挨拶の画面) とは別である。

**画面の見た目と配置 (ボタンの位置、既定のボタン、Tab 順など) は、画面モデルの話ではなく、UI デザインガイドラインの話である。** 画面を作るときは、`ui-design-review` のスキル (規則 ID `UI-XXX-nnn`。本文は `skills/ui-design-review/references/UI-Design-Guidelines.md`) に従って設計し、作ったあとにレビューする。この例のダイアログに関わる主な規則は、次のとおり。

| 規則 | 内容 | この例での対応 |
|---|---|---|
| UI-LAY-006 [推奨] | ダイアログの標準ボタンは、ウィンドウ下端の行末側にまとめ、**OK → キャンセル**の順 (行頭 → 行末) に並べる | 3.3 (WinForms)、4.3 (MFC) の配置の例 |
| UI-LAY-007 [推奨] | 既定のボタンを 1 つ置く | OK を既定のボタンにする (`AcceptButton`、`DEFPUSHBUTTON`) |
| UI-LAY-009 [必須] | 同種のダイアログの標準ボタンは、位置と順序を同一にする | 注文のダイアログが複数あっても、同じ配置にする |
| UI-LAY-005 [必須] | 最小サイズ・対象言語の文字列・OS 既定のフォントのいずれでも、**文字切れ**・重なり・操作不能が起きない | ボタンやラベルの幅は、**文字列の長さから見積もって決める** (下の「文字切れの見積り」) |
| UI-LAY-004 [推奨] | 余白と間隔は、アプリ内で一貫させ、4 を基本単位にする (既存の MFC の DLU 配置は、そのためだけには変えない) | ボタンの余白・間隔を 4 の倍数にする |
| UI-CTL-020 [必須] | ラベル・入力形式・**単位**・必須性を明示する | 単価のラベルを「単価(円)」にする。必須の欄の示し方は、画面全体で統一する |
| UI-CTL-023 / 031 [必須] | 入力長・許容文字・最小値・最大値・単位を、仕様と一致させる | 商品名は 20 文字まで (`SetLimitText`)、数量は 1〜99、単価は 1〜9999 (円)。画面モデルの定数と、同じ値を使う |
| UI-CTL-032 [推奨] | 入力途中の状態を許容し、1 文字ごとに不要なエラーを出さない | 未入力は、誤りにしない (`CanCommit` が確定を止める) |
| UI-CTL-010 / 011 [必須] | OK は「確定して閉じる」、キャンセルは「破棄して閉じる」。右上の閉じる操作・Esc・キャンセルの動作を、食い違わせない | `CancelButton` (Esc)、`IDCANCEL`。取消は何も確定しない |
| UI-KEY-002 / 006 [必須] | Tab 順は、読み順 (または作業順)。アクセスキーは重複させず、ラベルと対象を関連づける | `TabIndex`、`.rc` の定義順。ラベルの `&P` など |

**文字切れの見積り (MFC の `.rc`、目安)。** ボタンやラベルの幅 (DLU) は、「表示される文字列の幅 + 左右の余白」より、大きくする。日本語のダイアログの目安は、次のとおり。

| 項目 | 目安 (DLU) |
|---|---|
| 全角 1 文字 | 約 8 |
| 半角 1 文字 | 約 4 |
| ボタンの左右の余白 (合計) | 約 8 |
| アクセスキーの `&` | 表示されない。`(&O)` は、`(O)` の 3 文字として数える |

例: 「キャンセル」は、8 × 5 + 8 = 48 で、標準の幅 50 に、ぎりぎり収まる。**「注文入力(&O)...」は、8 × 4 + 4 × 6 + 8 = 64 になり、幅 50 では切れる**ので、余裕を見て 70 にする。これは**目安**で、フォントと DPI に依存する。**実機で、100%・125%・150% の表示と、OS 既定のフォントで、文字が切れないことを確認する** (WinForms は、機能のボタンに `AutoSize = true` を使うと、文字列に合わせて、幅が決まる)。

画面の配置の細部 (ウィンドウの種類・大きさ・初回の位置、余白など) は、ガイドラインの該当の章に従う。依頼文には、**「`ui-design-review` に従って画面を作り、作ったあとにレビューする」**を、必ず入れる。

## 1. 画面モデルとは何か

画面モデルは、**「画面が何を見せ、何ができるか」を、画面の部品を使わずに書いたクラス**である。

ふつうに Form やダイアログを作ると、「数量が範囲外なら赤字を出す」「誤りがあれば OK ボタンを無効にする」といった判断が、イベントハンドラーの中に散らばる。こうなると、判断を確かめるには、画面を実際に開くしかない。

画面モデルを置くと、役割が次のように分かれる。

```
Form / ダイアログ ──▶ 画面モデル ──▶ リポジトリ (データの出し入れ。この例では、なし)
 見せる・操作を渡す     状態と規則を持つ
```

- **画面モデル:** 状態 (入力された商品名・単価・数量、小計の文章)、規則 (各欄の範囲、小計の上限)、操作 (確定) を持つ。Form もボタンも知らない。
- **Form / ダイアログ:** 画面モデルの状態を、コントロールに映す。利用者の操作を、画面モデルの操作に渡す。**判断はしない。**

画面モデルが Form を知らないので、**画面を開かずに、普通の単体テストで規則を確かめられる**。これが、一番の利点である。

## 2. 画面モデルが公開するもの

どの UI (WinForms・WPF・MFC) でも、画面モデルは次の 5 つを公開する。

| 公開するもの | 意味 | 例の画面での名前 |
|---|---|---|
| 状態 | 画面に出す値、入力欄の値 | `ProductName`・`UnitPriceText`・`QuantityText` (入力欄)、`TotalText` (小計の文章) |
| 操作 | 画面から呼ぶ処理 | `Commit()` (確定) |
| 実行可否 | 操作がいま実行できるか (ボタンの有効・無効になる) | `CanCommit` |
| 検査 | 入力した値の誤りの一覧。`Validate()` で調べ、`IsValid` で「誤りがない」かを返す。**未入力は、誤りにしない** | 各欄の誤り、小計の上限の誤り |
| 変更の通知 | 上の 4 つが変わったことを、画面に知らせる仕組み | `PropertyChanged` (C#)、`AddHandler` (C++) |

守ることは、次の 3 つだけ覚えておけばよい。

1. **状態は、画面モデルだけが持つ。** Form が値を覚えておいて、画面モデルと二重に持つことはしない。
2. **規則は、画面モデルに書く。** Form に `if (qty < 1 || qty > 99)` を書かない。
3. **画面モデルは、画面の型を使わない。** WinForms なら `Form` / `Control` / `MessageBox`、MFC なら `CWnd` / `CDialog` / `HWND` を使わない。

**検査の規則は、`Validate()` の 1 か所だけに書く。** `IsValid`・`CanCommit`・`Commit()`・小計は、すべて、`Validate()` の結果を使う。同じ規則を、2 か所に書かない。

**`IsValid` と `CanCommit` は、別のものである。** `IsValid` は「入力した値に、誤りがない」、`CanCommit` は「確定できる」(誤りがなく、必要な欄が入力済み) である。画面を開いた直後は、欄が空でも誤りは出ず (`IsValid` は true)、OK は押せない (`CanCommit` は false)。誤りを赤字で出すのは、利用者が、不正な値を入力したときだけにする。

**通知は、変わった値ごとに出し、画面は、変わった値のコントロールだけを更新する。** 通知のたびに、全部のコントロールを書き換えると、変わっていないコントロールにも、再描画と、`EN_CHANGE` などの Window メッセージが出る。スピンボタンやスライダーと edit のように、互いに値を書き換える連動したコントロールでは、書き換えが書き換えを呼んで、値が乱れる。画面モデルが「何が変わったか」を伝え、画面は、その値のコントロールだけに触る。入力欄が変わると、小計・`IsValid` など、そこから決まる値も変わるので、それらも通知する (書き方は、3.2)。

「どの通知で、どのコントロールを更新するか」は、`if` を並べて振り分けず、**値とコントロールの対応を、1 行ずつ宣言する**形にする (WinForms は `DataBindings`、MFC は対応表。3.3 と 4.3)。

## 3. WinForms の例

ファイルは次のとおり。画面モデルの 3 つは、ロジック層 (`ScreenModels/`) に置き、Form は、アプリ側に置く。

| ファイル | 役割 |
|---|---|
| `IOrderScreenModel.cs` | 画面モデルのインターフェース (Form が知っているのは、これだけ) |
| `OrderScreenModel.cs` | 画面モデルの本体。状態と規則 |
| `OrderMessages.cs` | 画面に出す文章を作る 1 か所 |
| `OrderForm.cs` | Form。画面モデルの状態を映し、操作を渡す |

### 3.1 インターフェース

```csharp
public sealed record Order(string ProductName, int UnitPrice, int Quantity);   // 確定した注文

public interface IOrderScreenModel : INotifyPropertyChanged
{
    string ProductName { get; set; }     // 状態 (入力欄。利用者が打った文字列そのもの)
    string UnitPriceText { get; set; }
    string QuantityText { get; set; }
    string TotalText { get; }            // 状態 (表示専用。小計の文章)
    string ErrorText { get; }            // 状態 (表示専用。誤りの文章。誤りがなければ空。Validate() の結果から作る)
    Order? Ordered { get; }              // 状態 (確定した注文。確定前は null)

    bool IsValid { get; }                // 検査の結果 (入力した値に、誤りがなければ true。未入力は、誤りではない)
    bool CanCommit { get; }              // 実行可否 (確定できるか。誤りがなく、3 つの欄が入力済み)

    IReadOnlyList<ValidationResult> Validate();   // 検査
    bool Commit();                                // 操作 (確定)。誤りがあれば false
}
```

`INotifyPropertyChanged` を継承しているのが、「変更の通知」である。前の節の 5 つが、1 つのインターフェースにそろっている。`ValidationResult` は、.NET 標準の `System.ComponentModel.DataAnnotations.ValidationResult` で、追加のパッケージは要らない。

単価と数量の入力欄は、**`int` ではなく `string`** にしている。利用者が打つのは文字列で、「空」「数字でない」という入力も、画面モデルが受け取り、誤りとして検査するためである。

### 3.2 実装

```csharp
public sealed class OrderScreenModel : IOrderScreenModel
{
    private const int MaxProductNameLength = 20;
    private const int MaxTotal = 50000;

    private string _productName = "";
    private string _unitPriceText = "";
    private string _quantityText = "1";

    public event PropertyChangedEventHandler? PropertyChanged;

    // 入力欄: 値を入れ替える (Update)。欄が増えても、setter は 1 行
    public string ProductName   { get => _productName;   set => Update(ref _productName, value); }
    public string UnitPriceText { get => _unitPriceText; set => Update(ref _unitPriceText, value); }
    public string QuantityText  { get => _quantityText;  set => Update(ref _quantityText, value); }

    public string TotalText =>
        OrderMessages.Total(CanCommit ? ParseInt(_unitPriceText) * ParseInt(_quantityText) : 0);

    // 誤りの文章 (表示用)。Validate() の結果を、1 つの文章にする
    public string ErrorText => string.Join(Environment.NewLine, Validate().Select(e => e.ErrorMessage));

    public Order? Ordered { get; private set; }

    public bool IsValid => Validate().Count == 0;

    // 確定できるのは、3 つの欄がそろっていて、誤りがないとき
    public bool CanCommit => _productName.Length > 0 && _unitPriceText.Length > 0 && _quantityText.Length > 0 && IsValid;

    // 入力した値の誤りを返す。未入力の欄は、誤りにしない (まだ入力していないだけ。CanCommit が、確定させない)
    public IReadOnlyList<ValidationResult> Validate()
    {
        var errors = new List<ValidationResult>();      // 誤りは、規則を書いた順に、全部集める

        if (_productName.Length > MaxProductNameLength)
            errors.Add(new ValidationResult(OrderMessages.TooLong("商品名", MaxProductNameLength), new[] { nameof(ProductName) }));

        var unitPrice = ReadNumber(_unitPriceText, nameof(UnitPriceText), "単価", 1, 9999, errors);
        var quantity = ReadNumber(_quantityText, nameof(QuantityText), "数量", 1, 99, errors);

        // 複数の欄にまたがる誤り。対象の欄を、2 つ書く (両方の欄が正しいときだけ調べる)
        if (unitPrice is int p && quantity is int q && p * q > MaxTotal)
            errors.Add(new ValidationResult(OrderMessages.TotalTooLarge(MaxTotal), new[] { nameof(UnitPriceText), nameof(QuantityText) }));

        return errors;                                  // 誤りなし = 空の一覧
    }

    public bool Commit()
    {
        if (!CanCommit)                                 // 未入力か、Validate() に誤りがあれば、確定しない
            return false;

        Ordered = new Order(_productName, ParseInt(_unitPriceText), ParseInt(_quantityText));
        OnPropertyChanged(nameof(Ordered));
        return true;
    }

    // 数字だけの欄を読む。未入力は、誤りにせず null。誤りなら、errors に足して null を返す
    private static int? ReadNumber(string text, string member, string label, int min, int max, List<ValidationResult> errors)
    {
        if (text.Length == 0)
            return null;

        string? message = null;
        var value = 0;
        if (!text.All(char.IsAsciiDigit))               // 半角の数字だけ。全角・符号・空白・小数点は、数字でないとする
            message = OrderMessages.NotNumber(label);
        else if (!int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out value)   // 桁あふれ (失敗) も、範囲外
                 || value < min || value > max)
            message = OrderMessages.OutOfRange(label, min, max);

        if (message is null)
            return value;
        errors.Add(new ValidationResult(message, new[] { member }));
        return null;
    }

    private static int ParseInt(string text) => int.Parse(text, CultureInfo.InvariantCulture);

    // 入力欄の値を入れ替え、変えた欄と、そこから決まる値の変更を、通知する
    private void Update(ref string field, string value, [CallerMemberName] string? property = null)
    {
        if (field == value) return;                     // 同じ値なら、何もしない (通知も出さない)
        field = value;
        OnPropertyChanged(property);                    // 変えた欄 (呼んだ setter の名前。ProductName など)

        // 入力欄が変わると、これらも変わる。3 つの入力欄に共通なので、setter ごとではなく、ここ 1 か所に並べる
        OnPropertyChanged(nameof(TotalText));
        OnPropertyChanged(nameof(ErrorText));
        OnPropertyChanged(nameof(IsValid));
        OnPropertyChanged(nameof(CanCommit));
    }

    private void OnPropertyChanged(string? propertyName)
    {
        PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(propertyName));
    }
}
```

(`using System.Runtime.CompilerServices;` が要る。`[CallerMemberName]` が、呼んだ setter の名前を、自動で渡す。)

読むときの要点は 5 つある。

- **`Validate()` が、規則の唯一の置き場所である。** 各欄の誤りと、欄にまたがる誤りを、ここだけで判断する。誤りがなければ、空の一覧を返す。**未入力の欄は、誤りにしない。** **状態は変えない**ので、同じ入力なら、何度呼んでも同じ結果になる。
- **`CanCommit` は、「3 つの欄が入力済み」と「`IsValid`」の両方を見る。** 開いた直後 (欄が空) は、誤りが出ないが、OK は押せない。
- **誤りの `MemberNames` に、対象の欄の名前 (`nameof(...)`) を入れる。** 1 つの欄の誤りは 1 件、小計の上限のように、複数の欄にまたがる誤りは 2 件 (先頭が主たる欄) にする。
- **`IsValid`・`TotalText`・`CanCommit` は、保存した値ではなく、入力欄の文字から毎回計算する。** 値を二重に持たないので、食い違わない。
- **通知は、変わった値ごとに、明示して並べる。書く場所は、`Update` の 1 か所である。** 入力欄の setter は 1 行で、「変えた欄」と「そこから決まる値 (小計・誤りの文章・`IsValid`・`CanCommit`)」の通知は、`Update` の中に、並べて書いてある。何が連動して変わるかが、1 か所で読める。欄が増えても、setter に、通知を並べない。

画面に出す文章は、規則の中に直書きせず、`OrderMessages` にまとめる。

```csharp
internal static class OrderMessages
{
    public static string NotNumber(string label) => $"{label}は、半角の数字で入力してください";
    public static string OutOfRange(string label, int min, int max) => $"{label}は {min} から {max} の間で入力してください";
    public static string TooLong(string label, int max) => $"{label}は {max} 文字以内で入力してください";
    public static string TotalTooLarge(int max) => $"小計が {max} 円を超えています。単価か数量を減らしてください";
    public static string Total(int amount) => $"小計: {amount} 円";
}
```

文章をここにまとめておくと、あとで多言語対応をするとき、この 1 か所を、リソースを引く実装に置き換えるだけで済む。

### 3.3 Form

```csharp
public partial class OrderForm : Form
{
    public OrderForm() { InitializeComponent(); }       // 引数なし (デザイナーが開けるように)

    public void Bind(IOrderScreenModel model)
    {
        _model = model;

        // コントロールのプロパティと、画面モデルのプロパティを結ぶ (1 行ずつの宣言)。
        // 結んだあとの更新は、WinForms が行う。画面モデルのプロパティが変わったときに、そのコントロールだけを更新し、
        // 同じ値は書き戻さない。入力欄は、利用者が打つたびに、画面モデルへ値を渡す (OnPropertyChanged)。
        ProductNameTextBox.DataBindings.Add(nameof(TextBox.Text), model, nameof(IOrderScreenModel.ProductName),
                                            false, DataSourceUpdateMode.OnPropertyChanged);
        UnitPriceTextBox.DataBindings.Add(nameof(TextBox.Text), model, nameof(IOrderScreenModel.UnitPriceText),
                                          false, DataSourceUpdateMode.OnPropertyChanged);
        QuantityTextBox.DataBindings.Add(nameof(TextBox.Text), model, nameof(IOrderScreenModel.QuantityText),
                                         false, DataSourceUpdateMode.OnPropertyChanged);

        // 表示専用 (画面モデルへは、書き戻さない)
        TotalLabel.DataBindings.Add(nameof(Label.Text), model, nameof(IOrderScreenModel.TotalText), false, DataSourceUpdateMode.Never);
        ErrorLabel.DataBindings.Add(nameof(Label.Text), model, nameof(IOrderScreenModel.ErrorText), false, DataSourceUpdateMode.Never);
        OkButton.DataBindings.Add(nameof(Button.Enabled), model, nameof(IOrderScreenModel.CanCommit), false, DataSourceUpdateMode.Never);
    }

    private IOrderScreenModel? _model;

    private void OkButton_Click(object? sender, EventArgs e)
    {
        if (_model is not null && _model.Commit())       // 確定できたときだけ、閉じる
            DialogResult = DialogResult.OK;
    }
}
```

Form には、**判断が 1 つもない。** やっていることは、次のとおり。

- **コントロールと画面モデルのプロパティを、1 行ずつ結ぶ** (`DataBindings.Add`)。通知を受けて、どのコントロールを更新するかを振り分ける処理は、書かない。WinForms の `Binding` が、「通知された名前のプロパティに結んだコントロールだけ」を更新する。
- **同じ値は書き戻さない。** `Binding` は、書き込み中の再入を止める。利用者が打っている欄に、同じ文字を書き戻して、カーソルが跳ぶことも、`TextChanged` が再び起きることもない。
- **操作 (`Commit`) だけを、イベントハンドラーで呼ぶ。** 入力欄の `TextChanged` を、自分で受ける必要はない (`DataSourceUpdateMode.OnPropertyChanged` が、打つたびに、画面モデルへ渡す)。

取消ボタンは、`DialogResult = Cancel` にするだけでよい。**画面モデルに何も渡さない (確定していないので、何も書かない)。**

#### ダイアログの配置 (UI ガイドライン)

ボタンの位置と順序は、UI ガイドラインの規則 (0 章の表) に従う。`OrderForm.Designer.cs` では、次のようにする。

```csharp
// ボタンの行: ウィンドウ下端。行末側 (左から右に書く言語では、右) に寄せ、OK → キャンセルの順 (UI-LAY-006)
ButtonRow.Dock = DockStyle.Bottom;
ButtonRow.AutoSize = true;
ButtonRow.Padding = new Padding(8);                                      // 余白は 4 の倍数 (UI-LAY-004)
ButtonRow.ColumnCount = 3;
ButtonRow.RowCount = 1;
ButtonRow.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100F));    // 行頭側の余白 (ここを伸ばして、ボタンを行末側へ寄せる)
ButtonRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 88F));    // OK
ButtonRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 88F));    // キャンセル (OK と同じ幅)
ButtonRow.Controls.Add(OkButton, 1, 0);
ButtonRow.Controls.Add(CancelDialogButton, 2, 0);

OkButton.Dock = DockStyle.Fill;                                          // 同じ大きさ・同じ上下の位置にする
OkButton.Margin = new Padding(4);
OkButton.Text = "OK";
OkButton.TabIndex = 3;                                                   // 入力欄 (0〜2) のあと (UI-KEY-002)

CancelDialogButton.Dock = DockStyle.Fill;
CancelDialogButton.Margin = new Padding(4);
CancelDialogButton.Text = "キャンセル";
CancelDialogButton.DialogResult = DialogResult.Cancel;                   // 押すと、何も書かずに閉じる (UI-CTL-010)
CancelDialogButton.TabIndex = 4;

AcceptButton = OkButton;                                                 // 既定のボタン。Enter で押される (UI-LAY-007)
CancelButton = CancelDialogButton;                                       // Esc で押される。キャンセルと、動作が一致する (UI-CTL-011)
```

- **OK は、`DialogResult` を設定しない。** `OkButton_Click` が、`Commit()` が `true` のときだけ、`DialogResult = OK` にして閉じる。誤りがあるうちは、閉じない。
- **キャンセルのコントロールを、`CancelButton` と名づけない。** `Form` に、`CancelButton` というプロパティ (Esc のボタン) があり、同名のコントロールが、それを隠してしまう。
- 2 つのボタンは、**同じ列の幅 (88)・`Dock = Fill`・同じ行**に置く。位置を、座標 (`Location`) で、個別に決めない (大きさや上下の位置が、ずれる原因になる)。
- 同種のダイアログが増えたら、この行の作り (`ButtonRow` の組み立て) を、共通の部品にして、位置と順序を同一にする (UI-LAY-009)。
- 入力欄のラベルの、アクセスキー (`商品名(&P)` など) は、画面内で重複させない (UI-KEY-006)。
- ウィンドウの種類 (固定サイズか、リサイズできるか)・大きさ・初回の位置は、ガイドラインの 3 章 (UI-WIN) に従う。

結びつけは、`DataBindings` を使えるコントロールのプロパティ (`TextBox.Text`・`Label.Text`・`Button.Enabled`・`NumericUpDown.Value` など) に限る。型が合わない (`TextBox.Text` に `int` など)、または、結べないコントロールがあるときだけ、`PropertyChanged` を受けて、**そのコントロールだけ**を、違うときだけ更新する処理を、手で書く。

#### 誤りをメッセージボックスで見せる場合 (View の選択)

上の `OrderForm` は、誤りを `ErrorLabel` (赤文字の `Label`) に出している。**メッセージボックスで見せるのも、View の選択として、よい** (4 章の「誤りの見せ方は、View が選ぶ」と同じ)。その場合、`ErrorLabel` の結びつけは要らず、OK を押したときに、`Commit()` が `false` なら、メッセージボックスを出して、先頭の誤りの欄にフォーカスを移す。

```csharp
private void OkButton_Click(object? sender, EventArgs e)
{
    if (_model is null) return;

    if (_model.Commit())
    {
        DialogResult = DialogResult.OK;
        return;
    }

    // 確定できなかった。先頭の誤りの文章を、メッセージボックスで出し、その欄にフォーカスして全選択する
    var first = _model.Validate().FirstOrDefault();
    if (first is null) return;

    MessageBox.Show(this, first.ErrorMessage, Text, MessageBoxButtons.OK, MessageBoxIcon.Exclamation);
    var box = ControlOf(first);
    box?.Focus();
    box?.SelectAll();
}

// 誤りの対象の欄 (先頭が、主たる欄) → コントロール。名前との対応は、Form が持つ (画面モデルは、コントロールを知らない)
private TextBox? ControlOf(ValidationResult error) => error.MemberNames.FirstOrDefault() switch
{
    nameof(IOrderScreenModel.ProductName) => ProductNameTextBox,
    nameof(IOrderScreenModel.UnitPriceText) => UnitPriceTextBox,
    nameof(IOrderScreenModel.QuantityText) => QuantityTextBox,
    _ => null,                              // 画面全体の誤り (MemberNames が空)
};
```

- **文章は、どちらの見せ方でも、`Validate()` のもの** (`first.ErrorMessage`)。
- `MessageBox.Show` を呼んでよいのは、Form (View) だけである。画面モデルは呼ばない (単体テストが、画面なしで動かなくなるため)。ダイアログを開く処理が増えたときは、Presenter (任意) が、`IDialogService` 越しに開く。
- **OK ボタンの `Enabled` を `CanCommit` に結ばない。** 結ぶと、誤りがあるとき OK を押せず、メッセージボックスが出ない。
- **未入力は、この例の `Validate()` では誤りにしていない**ので、未入力で OK を押しても、メッセージが出ない (`first` が `null` になる)。メッセージボックスで見せる画面で、未入力も知らせたいときは、その画面モデルの `Validate()` に、必須の誤りを含める (入力中に誤りを表示しない画面なので、開いた直後に誤りが出ることはない)。
- 2 つの見せ方は、併用もできる (入力中は赤文字の `Label`、確定の失敗はメッセージボックス)。

### 3.4 ダイアログを開く側

```csharp
var model = new OrderScreenModel();
using var dialog = new OrderForm();
dialog.Bind(model);                       // Form に、画面モデルを結ぶ
if (dialog.ShowDialog() == DialogResult.OK)
{
    var order = model.Ordered;            // 確定した注文を、画面モデルから読む
}
```

実装を作って結ぶ場所は、アプリの入口に近い **1 か所だけ** (composition root という)。Form の中で `new OrderScreenModel()` をしない。Form が受け取るのはインターフェース (`IOrderScreenModel`) なので、テストや状態の再現のとき、別の実装に差し替えられる。

#### 開く側の配置 (UI ガイドライン)

メイン画面に、「注文入力...」ボタンと、確定した注文の表示を足すときも、ガイドラインに従う。

- **「注文入力...」ボタンは、結果の表示 (確定した注文) の隣に置き、1 つのグループにする** (UI-LAY-001・004。関連項目をグループ化し、関連の強い項目ほど近づける)。例: `注文: ペン / 100 円 × 5  [注文入力...]` を、同じ行に置く。
- **標準ボタン (OK・キャンセルなど) の行に、機能のボタンを混ぜない** (UI-LAY-006。標準ボタンは、下端の行末側にまとめる)。機能のボタンが、標準ボタンの行に混ざると、利用者は、どれが確定の操作か判別しにくい。
- 同じ行に並べるボタンは、同じ高さ・上下の位置にそろえる。機能のボタン (「注文入力...」) は、`AutoSize = true` にして、文字列に合わせて幅が決まるようにし、文字切れを防ぐ (UI-LAY-005)。

### 3.5 単体テスト

画面モデルは Form を知らないので、`new` して、プロパティを設定し、結果を読むだけでテストできる。

```csharp
[TestClass]
public class OrderScreenModelTests
{
    private static OrderScreenModel ValidModel() =>
        new() { ProductName = "ペン", UnitPriceText = "100", QuantityText = "5" };

    [TestMethod]
    public void Validate_AllValid_ReturnsNoErrorsAndTotal()
    {
        var model = ValidModel();

        Assert.AreEqual(0, model.Validate().Count);
        Assert.IsTrue(model.IsValid);
        Assert.IsTrue(model.CanCommit);
        Assert.AreEqual("小計: 500 円", model.TotalText);
    }

    [TestMethod]
    public void Validate_ProductNameTooLong_ReturnsAnErrorForProductName()
    {
        var model = ValidModel();
        model.ProductName = new string('あ', 21);

        var errors = model.Validate();

        Assert.AreEqual(1, errors.Count);
        CollectionAssert.AreEqual(new[] { "ProductName" }, errors[0].MemberNames.ToArray());
        Assert.AreEqual("商品名は 20 文字以内で入力してください", errors[0].ErrorMessage);
        Assert.IsFalse(model.CanCommit);
    }

    [TestMethod]
    public void NewModel_NothingEntered_HasNoErrorsButCannotCommit()
    {
        var model = new OrderScreenModel();               // 開いた直後。商品名と単価が、空

        Assert.AreEqual(0, model.Validate().Count);       // 未入力は、誤りではない
        Assert.IsTrue(model.IsValid);
        Assert.IsFalse(model.CanCommit);                  // ただし、確定はできない
        Assert.IsFalse(model.Commit());
    }

    // 入力欄の型違い。画面に打てる (または貼り付けられる) 文字は、数字とは限らない
    [TestMethod]
    [DataRow("abc")]
    [DataRow("5a")]
    [DataRow("１２")]      // 全角の数字
    [DataRow("-5")]
    [DataRow("+5")]
    [DataRow(" 5")]
    [DataRow("5 ")]
    [DataRow("1.5")]
    [DataRow("1,5")]
    public void Validate_QuantityNotDigits_ReturnsNotNumberError(string text)
    {
        var model = ValidModel();
        model.QuantityText = text;

        var errors = model.Validate();

        Assert.AreEqual(1, errors.Count);
        CollectionAssert.AreEqual(new[] { "QuantityText" }, errors[0].MemberNames.ToArray());
        Assert.AreEqual("数量は、半角の数字で入力してください", errors[0].ErrorMessage);
        Assert.IsFalse(model.CanCommit);
    }

    [TestMethod]
    [DataRow("0")]
    [DataRow("100")]
    [DataRow("1234567890")]     // int に収まるが、範囲外
    [DataRow("99999999999")]    // int に収まらない (桁あふれ)。例外にならず、範囲外の誤りになる
    public void Validate_QuantityOutOfRange_ReturnsOutOfRangeError(string text)
    {
        var model = ValidModel();
        model.QuantityText = text;

        var errors = model.Validate();

        Assert.AreEqual(1, errors.Count);
        CollectionAssert.AreEqual(new[] { "QuantityText" }, errors[0].MemberNames.ToArray());   // フォーカスを移す欄 (ControlOf) を決める
        Assert.AreEqual("数量は 1 から 99 の間で入力してください", errors[0].ErrorMessage);
        Assert.IsFalse(model.CanCommit);
    }

    [TestMethod]
    public void Validate_QuantityEmpty_HasNoErrorButCannotCommit()
    {
        var model = ValidModel();
        model.QuantityText = "";

        Assert.AreEqual(0, model.Validate().Count);       // 未入力は、誤りではない
        Assert.IsFalse(model.CanCommit);
    }

    [TestMethod]
    public void Validate_TotalTooLarge_ReturnsAnErrorForBothFields()
    {
        var model = ValidModel();
        model.UnitPriceText = "9999";
        model.QuantityText = "99";                        // 各欄は範囲内だが、小計が上限を超える

        var errors = model.Validate();

        Assert.AreEqual(1, errors.Count);
        CollectionAssert.AreEqual(new[] { "UnitPriceText", "QuantityText" }, errors[0].MemberNames.ToArray());
    }

    [TestMethod]
    public void Commit_Invalid_ReturnsFalseAndDoesNotCommit()
    {
        var model = ValidModel();
        model.QuantityText = "abc";

        Assert.IsFalse(model.Commit());
        Assert.IsNull(model.Ordered);
    }

    [TestMethod]
    public void Commit_Valid_CommitsTheOrder()
    {
        var model = ValidModel();

        Assert.IsTrue(model.Commit());
        Assert.AreEqual(new Order("ペン", 100, 5), model.Ordered);
    }

    [TestMethod]
    public void UnitPriceText_Changed_NotifiesTheFieldAndDerivedValuesOnly()
    {
        var model = ValidModel();
        var names = new List<string?>();
        model.PropertyChanged += (_, e) => names.Add(e.PropertyName);

        model.UnitPriceText = "200";

        // 変えた欄と、そこから決まる値だけ。ほかの欄 (ProductName・QuantityText) は、通知しない
        CollectionAssert.AreEquivalent(new[] { "UnitPriceText", "TotalText", "ErrorText", "IsValid", "CanCommit" }, names);
    }

    [TestMethod]
    public void UnitPriceText_SameValue_DoesNotNotify()
    {
        var model = ValidModel();
        var count = 0;
        model.PropertyChanged += (_, _) => count++;

        model.UnitPriceText = "100";                     // すでに同じ値

        Assert.AreEqual(0, count);
    }
}
```

画面を開くテスト (UI テスト) は、「開く・閉じる・主要な流れ」に絞ってよい。規則は、ここで済んでいるからである。

### 3.6 動きを追う

ダイアログを開いた直後は、商品名と単価が空だが、未入力は誤りではないので、誤りの表示は空である。`CanCommit` が false なので、OK だけが無効になっている。

利用者が、商品名に「ペン」と打つと、次の順に進む。

1. テキストボックスの `TextChanged` が起きる。
2. `OrderForm` が、`_model.ProductName = "ペン"` を実行する。
3. `OrderScreenModel` が、値を入れ替えて、`ProductName`・`TotalText`・`ErrorText`・`IsValid`・`CanCommit` の変更を、順に通知する。
4. WinForms の `Binding` が、通知された名前に結んだコントロールだけを更新する。商品名のテキストボックスは、すでに同じ文字なので、書き換えない。小計のラベルと、誤りの欄 (空のまま) と、OK ボタン (単価がまだ空なので、無効のまま) を、更新する。**単価と数量のテキストボックスには、触らない。**

続けて、単価に「100」を打つと、3 つの欄がそろい、小計が「小計: 100 円」(数量は、初期値の 1) になり、OK が有効になる。単価に「abc」と打つと、`Validate()` が「単価は、半角の数字で入力してください」を返し、赤字で出て、OK が無効になる。数量を「5」にすれば、小計は 500 円になる。単価を 9999、数量を 99 にすると、各欄は範囲内だが、`Validate()` が「小計が 50000 円を超えています」を返し、OK が無効になる。**どれも、Form が自分で判断した結果ではなく、画面モデルの `Validate()` と `CanCommit` の結果を、映しただけである。**

## 4. MFC の例

MFC も、考え方は同じである。違いは、次の 3 つである。

- **C++ には `INotifyPropertyChanged` がない**ので、通知の部品 (`Subscribable` と、その実装の `Observable`。どちらも `Observable.h`) を使う。
- **MFC の型 (`CString`・`CDialog`) と画面モデルの型 (`std::wstring`) の境目を、はっきり分ける。**
- **ダイアログの入力は、標準の `DoDataExchange` (DDX) を主軸にする。ただし、DDV は使わない** (4.3)。

MFC のダイアログと画面モデルの関係は、WinForms の `DataBindings` に当たる仕組みを、MFC 標準の DDX (`UpdateData`) で行う、と考えるとよい。

この章の 4.3 は**モーダル**なダイアログ、4.8 は**モードレス**なダイアログ (入力のたびに反映する) の例である。

ファイルの置き場所は次のとおり。

| ファイル | 置き場所 | 役割 |
|---|---|---|
| `OrderScreenModelInterface.h` | ロジック層 | 画面モデルのインターフェース (ダイアログが知るのは、これだけ) |
| `OrderScreenModel.h` | ロジック層 | 画面モデルの本体 (ヘッダーだけ) |
| `OrderMessages.h` | ロジック層 | 文章を作る 1 か所 |
| `Observable.h`・`ScreenModelSupport.h` | ロジック層 | 通知の部品 (`Subscribable` と `Observable`)、検査の誤りの型 (`/new-solution` が配置する。MFC を使わない) |
| `OrderDlg.h` / `.cpp` | アプリ (UI 側) | ダイアログ |
| `ScreenModelUi.h` | アプリ (UI 側) | `CString` と `std::wstring` の変換 (`/new-solution` が配置する) |

ロジック層のヘッダーは、MFC の型 (ウィンドウのクラス、`HWND`、リソース ID) を使わない。だから、画面を作らない単体テスト (GoogleTest) で動く。コードの `md::` は、ソリューション名から決まる名前空間の**仮の名前**である。実際のコードでは、自分のソリューション名 (PascalCase) に読み替える (例: ソリューション `ScreenModelMfc3` なら `ScreenModelMfc3::OrderScreenModel`)。`/new-solution` が配置するひな形の名前空間と同じである。

### 4.1 インターフェース

```cpp
struct Order { std::wstring productName; int unitPrice; int quantity; };   // 確定した注文

// 通知の識別 (変わった値)。誤りの対象の欄も、これで表す。All は、最初の表示のように、全部を映すとき
enum class OrderProperty : int { ProductName, UnitPriceText, QuantityText, TotalText, IsValid, Ordered, All };

class OrderScreenModelInterface : public virtual Subscribable   // 通知の窓口 (AddHandler / RemoveHandler)。C# の INotifyPropertyChanged に当たる
{
public:
    virtual ~OrderScreenModelInterface() = default;

    virtual std::wstring GetProductName() const = 0;                 // 状態 (入力欄。利用者が打った文字列)
    virtual void SetProductName(const std::wstring& text) = 0;
    virtual std::wstring GetUnitPriceText() const = 0;
    virtual void SetUnitPriceText(const std::wstring& text) = 0;
    virtual std::wstring GetQuantityText() const = 0;
    virtual void SetQuantityText(const std::wstring& text) = 0;
    virtual std::wstring GetTotalText() const = 0;                   // 状態 (表示専用。小計の文章)
    virtual std::optional<Order> GetOrdered() const = 0;             // 状態 (確定した注文。確定前は空)

    virtual bool IsValid() const = 0;                                // 検査 (入力した値に、誤りがなければ true。未入力は、誤りではない)
    virtual ValidationResult Validate() const = 0;
    virtual bool CanCommit() const = 0;                              // 実行可否 (誤りがなく、3 つの欄が入力済み)
    virtual bool Commit() = 0;                                       // 操作 (確定)。誤りがあれば false
};
```

C# の `INotifyPropertyChanged` の代わりが、`Subscribable` (`Observable.h`。`AddHandler` / `RemoveHandler` だけの、小さなインターフェース) である。画面のインターフェースは、これを**仮想継承**して、通知の窓口を持つ。ダイアログは、画面のインターフェースだけを知って、通知を購読できる。名前は、規約 (`rules/cpp-common.md`) の「1 つの能力を表す小さなインターフェースは `XXXable`」に従った。通知は、C# と同じく、**変わった値ごとに、識別 (`OrderProperty`) を出す。** 4.3 のダイアログは、識別を見ず、「画面モデルが、自分で値を変えた」ことだけを知れば足りる (`OnModelChanged`)。`OrderProperty` の `ProductName` などは、`Validate()` が返す誤りに、対象の欄を持たせるために使う (4.3 の `ControlOf`)。`All` は、全部が変わったことを表す。C++ のインターフェースの名前は、`I` を付けず、`〜Interface` にする。

### 4.2 実装

`OrderScreenModel.h` の先頭の include は、次のとおり (使う標準ヘッダーを、書き落とさない)。

```cpp
#include <algorithm>      // 数字だけかの判定 (std::ranges::all_of)
#include <cstdlib>        // std::stoi
#include <optional>       // GetOrdered、数値の読み取り結果
#include <string>
#include "Observable.h"
#include "OrderMessages.h"                  // 文章を作る関数 (<format> を使う)
#include "OrderScreenModelInterface.h"
```

```cpp
class OrderScreenModel : public OrderScreenModelInterface, public Observable   // AddHandler / RemoveHandler は、Observable が実装する (転送を書かない)
{
public:
    static constexpr int MaxProductNameLength = 20;     // 画面 (入力欄の文字数の制限) からも使う

    // 入力欄: 値を入れ替える (Update)。欄が増えても、setter は 1 行
    std::wstring GetProductName() const override { return m_productName; }
    void SetProductName(const std::wstring& text) override { Update(m_productName, text, OrderProperty::ProductName); }
    std::wstring GetUnitPriceText() const override { return m_unitPriceText; }
    void SetUnitPriceText(const std::wstring& text) override { Update(m_unitPriceText, text, OrderProperty::UnitPriceText); }
    std::wstring GetQuantityText() const override { return m_quantityText; }
    void SetQuantityText(const std::wstring& text) override { Update(m_quantityText, text, OrderProperty::QuantityText); }

    std::wstring GetTotalText() const override
    {
        return OrderMessages::Total(CanCommit() ? std::stoi(m_unitPriceText) * std::stoi(m_quantityText) : 0);
    }

    std::optional<Order> GetOrdered() const override { return m_ordered; }

    bool IsValid() const override { return Validate().empty(); }

    // 確定できるのは、3 つの欄がそろっていて、誤りがないとき
    bool CanCommit() const override
    {
        return !m_productName.empty() && !m_unitPriceText.empty() && !m_quantityText.empty() && IsValid();
    }

    // 入力した値の誤りを返す。未入力の欄は、誤りにしない (まだ入力していないだけ。CanCommit が、確定させない)
    ValidationResult Validate() const override
    {
        ValidationResult errors;                                 // 誤りは、規則を書いた順に、全部集める

        if (m_productName.size() > MaxProductNameLength)
            errors.push_back({ { Id(OrderProperty::ProductName) }, OrderMessages::TooLong(L"商品名", MaxProductNameLength) });

        const auto unitPrice = ReadNumber(m_unitPriceText, OrderProperty::UnitPriceText, L"単価", 1, 9999, errors);
        const auto quantity = ReadNumber(m_quantityText, OrderProperty::QuantityText, L"数量", 1, 99, errors);

        // 複数の欄にまたがる誤り。対象の欄を、2 つ書く (両方の欄が正しいときだけ調べる)
        if (unitPrice && quantity && *unitPrice * *quantity > MAX_TOTAL)
            errors.push_back({ { Id(OrderProperty::UnitPriceText), Id(OrderProperty::QuantityText) },
                               OrderMessages::TotalTooLarge(MAX_TOTAL) });

        return errors;                                           // 誤りなし = 空の一覧
    }

    bool Commit() override
    {
        if (!CanCommit())                                        // 未入力か、Validate() に誤りがあれば、確定しない
            return false;

        m_ordered = Order{ m_productName, std::stoi(m_unitPriceText), std::stoi(m_quantityText) };
        Raise(Id(OrderProperty::Ordered));
        return true;
    }

private:
    static constexpr int MAX_TOTAL = 50000;

    static constexpr int Id(OrderProperty property) { return static_cast<int>(property); }

    // 数字だけの欄を読む。未入力は、誤りにせず、空を返す。誤りなら、errors に足して、空を返す
    static std::optional<int> ReadNumber(const std::wstring& text, OrderProperty property, const std::wstring& label,
                                         int min, int max, ValidationResult& errors)
    {
        if (text.empty())
            return std::nullopt;
        // 半角の数字だけ。全角・符号・空白・小数点は、数字でないとする
        const bool isNumber = std::ranges::all_of(text, [](wchar_t c) { return c >= L'0' && c <= L'9'; });
        if (!isNumber)
        {
            errors.push_back({ { Id(property) }, OrderMessages::NotNumber(label) });
            return std::nullopt;
        }
        // 桁が多すぎる数字 (9 桁を超えると、std::stoi があふれうる) も、範囲外 (C# の桁あふれと、そろえる)
        const bool tooLong = text.size() > 9;
        const int value = tooLong ? 0 : std::stoi(text);
        if (tooLong || value < min || value > max)
        {
            errors.push_back({ { Id(property) }, OrderMessages::OutOfRange(label, min, max) });
            return std::nullopt;
        }
        return value;
    }

    // 入力欄の値を入れ替え、変えた欄と、そこから決まる値の変更を、通知する
    void Update(std::wstring& field, const std::wstring& value, OrderProperty property)
    {
        if (field == value) return;                              // 同じ値なら、何もしない (通知も出さない)
        field = value;
        Raise(Id(property));                                     // 変えた欄

        // 入力欄が変わると、これらも変わる。3 つの入力欄に共通なので、setter ごとではなく、ここ 1 か所に書く
        Raise(Id(OrderProperty::TotalText));
        Raise(Id(OrderProperty::IsValid));                       // 検査の結果が変わった (誤りの表示を、やり直す)
    }

    std::wstring m_productName;
    std::wstring m_unitPriceText;
    std::wstring m_quantityText = L"1";
    std::optional<Order> m_ordered;
};
```

C# 版との違いは、通知の出し方が、`PropertyChanged` ではなく、`Observable` の `Raise` であることだけである。`CanCommit()` の通知は、出さない。ダイアログが、通知を待たず、**入力のたびに、出力のコントロール (小計・誤り・OK ボタン) を更新する**ためである (次の 4.3)。

`Validate()` が規則の唯一の置き場所で、`IsValid()`・`GetTotalText()`・`CanCommit()`・`Commit()` が、それを使うのは、C# と同じである。未入力は誤りにせず、`CanCommit()` が確定させない点も、C# と同じである。

`Observable` (約 25 行) は、ハンドラーを `std::map` に持ち、`Raise(識別)` で、全部のハンドラーを呼ぶだけの小さなクラスである。文章は、C# の `OrderMessages` と同じく、`OrderMessages.h` に 1 か所にまとめる (`std::format` で作る)。

```cpp
namespace md::OrderMessages
{
    inline std::wstring NotNumber(const std::wstring& label) { return std::format(L"{}は、半角の数字で入力してください", label); }
    inline std::wstring OutOfRange(const std::wstring& label, int min, int max) { return std::format(L"{}は {} から {} の間で入力してください", label, min, max); }
    inline std::wstring TooLong(const std::wstring& label, int max) { return std::format(L"{}は {} 文字以内で入力してください", label, max); }
    inline std::wstring TotalTooLarge(int max) { return std::format(L"小計が {} 円を超えています。単価か数量を減らしてください", max); }
    inline std::wstring Total(int amount) { return std::format(L"小計: {} 円", amount); }
}
```

### 4.3 ダイアログ (標準の DDX を使い、DDV は使わない)

ダイアログの入力は、MFC 標準の `DoDataExchange` (DDX) で行う。**DDV (`DDV_MaxChars` や `DDV_MinMaxInt` など) は使わない。** DDV は、失敗すると、自分でメッセージボックスを出して `UpdateData` を失敗させる。画面モデルの検査 (`Validate()`) と、誤りの表示から外れ、同じ規則が 2 か所になるためである。

```cpp
OrderDlg::OrderDlg(md::OrderScreenModelInterface& model, CWnd* pParent)
    : CDialog(IDD, pParent), m_model(model), m_updating(true) {}   // 初期値は true (初期化が終わるまで、通知と EN_CHANGE の戻りを止める)

void OrderDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialog::DoDataExchange(pDX);
    DDX_Text(pDX, IDC_ORDER_PRODUCT_EDIT, m_productName);     // CString のメンバーで受ける (変換で失敗しない)
    DDX_Text(pDX, IDC_ORDER_UNITPRICE_EDIT, m_unitPrice);
    DDX_Text(pDX, IDC_ORDER_QUANTITY_EDIT, m_quantity);
    DDX_Control(pDX, IDC_ORDER_QUANTITY_SPIN, m_quantitySpin);
    // DDV_* は、書かない。検査は、画面モデルの Validate() が行う
}

BOOL OrderDlg::OnInitDialog()
{
    CDialog::OnInitDialog();                            // 中で UpdateData(FALSE) が走る (メンバーは、まだ空)

    m_quantitySpin.SetBuddy(GetDlgItem(IDC_ORDER_QUANTITY_EDIT));
    m_quantitySpin.SetRange32(1, 99);                   // クリックで動く幅。規則は、Validate() が決める
    m_quantitySpin.SetWindowText(_T("数量の増減"));      // スピンボタンのアクセシブル名 (UIA の Name)。付けないと空になる (下の注意)
    static_cast<CEdit*>(GetDlgItem(IDC_ORDER_PRODUCT_EDIT))
        ->SetLimitText(md::OrderScreenModel::MaxProductNameLength);   // DDV_MaxChars の代わり。数は、画面モデルの定数

    m_handlerId = m_model.AddHandler([this](int) { OnModelChanged(); });   // 通知を受ける登録
    LoadFromModel();                                    // 画面モデル → メンバー
    UpdateData(FALSE);                                  // メンバー → コントロール (DDX)
    RefreshOutputs();
    m_updating = false;
    return TRUE;
}

void OrderDlg::OnDestroy()
{
    m_model.RemoveHandler(m_handlerId);                 // 閉じるときに、必ず解除する
    CDialog::OnDestroy();
}

// メンバー ↔ 画面モデル。メンバーは、DDX の受け渡し用の一時の値で、状態の持ち主は、画面モデル
void OrderDlg::LoadFromModel()
{
    m_productName = ToCString(m_model.GetProductName());
    m_unitPrice = ToCString(m_model.GetUnitPriceText());
    m_quantity = ToCString(m_model.GetQuantityText());
}

void OrderDlg::SaveToModel()
{
    m_model.SetProductName(ToWString(m_productName));       // 通知は出るが、m_updating が、OnModelChanged を止める
    m_model.SetUnitPriceText(ToWString(m_unitPrice));
    m_model.SetQuantityText(ToWString(m_quantity));
}

// 入力欄が変わったとき (EN_CHANGE)。コントロールを読んで、画面モデルへ渡す
void OrderDlg::OnInputChanged()
{
    if (m_updating) return;
    m_updating = true;
    UpdateData(TRUE);                                   // DDX: コントロール → メンバー (読むだけ)
    SaveToModel();                                      // メンバー → 画面モデル
    RefreshOutputs();                                   // 出力のコントロールだけを更新する
    m_updating = false;
}

// 画面モデルが、自分で値を変えたとき (入力欄の変更への反応ではないとき)。Clear などの操作
void OrderDlg::OnModelChanged()
{
    if (m_updating) return;
    m_updating = true;
    LoadFromModel();
    UpdateData(FALSE);                                  // メンバー → コントロール (DDX)
    RefreshOutputs();
    m_updating = false;
}

// 出力のコントロール (小計・誤り・OK ボタン) だけを更新する。入力欄は、書かない。違うときだけ書く
void OrderDlg::RefreshOutputs()
{
    ShowText(IDC_ORDER_TOTAL_TEXT, m_model.GetTotalText());
    ShowErrors();
    GetDlgItem(IDOK)->EnableWindow(m_model.CanCommit());   // 状態が変わらなければ、EnableWindow は、実質、何も起こさない
}

void OrderDlg::OnOK()
{
    if (!m_model.CanCommit()) return;                   // OK は、確定できるときだけ有効だが、Enter キーなどでも確かめる
    OnInputChanged();                                   // 最後の入力まで取り込む (UpdateData(TRUE) → SaveToModel)
    if (!m_model.Commit())                              // 業務の規則 (Validate) に誤りがあれば、確定しない
    {
        ShowFirstError();                               // DDV の失敗と同じ見せ方: メッセージボックス + 欄にフォーカス
        return;
    }
    EndDialog(IDOK);                                    // CDialog::OnOK() は呼ばない (中で、もう一度 UpdateData(TRUE) が走るため)
}

// DDV の失敗と同じ見せ方を、DDV を使わずに行う (文章は、画面モデルの Validate() のもの)
void OrderDlg::ShowFirstError()
{
    const auto errors = m_model.Validate();
    if (errors.empty()) return;

    AfxMessageBox(ToCString(errors.front().message), MB_ICONEXCLAMATION);
    if (const int id = ControlOf(errors.front()); id != 0)
    {
        auto* edit = static_cast<CEdit*>(GetDlgItem(id));
        edit->SetFocus();
        edit->SetSel(0, -1);                            // 欄にフォーカスして、全選択 (DDV と同じ)
    }
}

// 誤りの対象の欄 (先頭が、主たる欄) → コントロールの ID。ID との対応は、ダイアログが持つ (画面モデルは、ID を知らない)
int OrderDlg::ControlOf(const ValidationError& error) const
{
    if (error.properties.empty()) return 0;             // 画面全体の誤り
    switch (static_cast<md::OrderProperty>(error.properties.front()))
    {
    case md::OrderProperty::ProductName:   return IDC_ORDER_PRODUCT_EDIT;
    case md::OrderProperty::UnitPriceText: return IDC_ORDER_UNITPRICE_EDIT;
    case md::OrderProperty::QuantityText:  return IDC_ORDER_QUANTITY_EDIT;
    default:                               return 0;
    }
}

void OrderDlg::ShowErrors()                             // 誤りの一覧を読んで、全部の文章を、ダイアログ内の欄に表示する
{
    CString errorText;
    for (const auto& error : m_model.Validate())
    {
        if (!errorText.IsEmpty()) errorText += _T("\r\n");
        errorText += ToCString(error.message);
    }
    ShowText(IDC_ORDER_ERROR_TEXT, ToWString(errorText));

    // 誤りの欄は、誤りがないとき隠す (空の LTEXT は、UIA が、直前の兄弟 (小計) の文字を、Name として借りるため。
    // 隠した欄は、UIA の木に出ない。ダイアログは固定配置なので、ほかのコントロールは動かない)。
    CWnd* errorControl = GetDlgItem(IDC_ORDER_ERROR_TEXT);
    const bool showError = !errorText.IsEmpty();
    const bool shownNow = (errorControl->GetStyle() & WS_VISIBLE) != 0;   // 子の可視判定 (ウィンドウとして見えるか) は使わない (親が、まだ表示されていない OnInitDialog の間は、常に false)
    if (shownNow != showError)
    {
        errorControl->ShowWindow(showError ? SW_SHOW : SW_HIDE);
    }
}

std::wstring OrderDlg::TextOf(int id) const
{
    CString text;
    GetDlgItemText(id, text);
    return ToWString(text);
}

void OrderDlg::ShowText(int id, const std::wstring& value)
{
    if (TextOf(id) != value) SetDlgItemText(id, ToCString(value));   // 同じなら書き換えない
}

BEGIN_MESSAGE_MAP(OrderDlg, CDialog)
    ON_WM_DESTROY()
    ON_WM_CTLCOLOR()                                                    // 誤りの文章を赤字にする (下の OnCtlColor)
    ON_EN_CHANGE(IDC_ORDER_PRODUCT_EDIT, &OrderDlg::OnInputChanged)     // 3 つの入力欄は、同じ意味 (入力) なので、同じハンドラー
    ON_EN_CHANGE(IDC_ORDER_UNITPRICE_EDIT, &OrderDlg::OnInputChanged)
    ON_EN_CHANGE(IDC_ORDER_QUANTITY_EDIT, &OrderDlg::OnInputChanged)
END_MESSAGE_MAP()
```

誤りの文章 (`IDC_ORDER_ERROR_TEXT`) を赤字にするのは、`OnCtlColor` である。ヘッダーには `afx_msg HBRUSH OnCtlColor(CDC* dc, CWnd* wnd, UINT ctlColor);` を宣言する。

```cpp
HBRUSH OrderDlg::OnCtlColor(CDC* dc, CWnd* wnd, UINT ctlColor)
{
    HBRUSH brush = CDialog::OnCtlColor(dc, wnd, ctlColor);
    // 誤りの文章は、赤字にする (色だけに頼らない。文章そのものが、誤りを伝える)。
    if (wnd->GetDlgCtrlID() == IDC_ORDER_ERROR_TEXT)
    {
        dc->SetTextColor(RGB(192, 0, 0));
    }
    return brush;
}
```

**実機で確かめて分かった注意点 (MFC)**

- **リソース ID は、画面ごとの接頭辞をつけ、アプリ全体で重複させない。** 既存のメインのダイアログ (`/new-solution` のサンプル) が、すでに `IDC_ERROR_TEXT` を使っていて、同じ名前を足すと、`resource.h` の `#define` が衝突する。注文のダイアログは `IDC_ORDER_ERROR_TEXT`、倍率のダイアログ (4.8) は `IDC_ZOOM_ERROR_TEXT` のように、画面名を前につける。
- **`ValidationError` と `ValidationResult` は、グローバル名前空間にある** (`/new-solution` が配置する `ScreenModelSupport.h`)。`md::ValidationError` や `using md::ValidationResult;` と書くと、ビルドエラーになる。`md` (ソリューション名から決まる名前空間) に入っているのは、`OrderScreenModel`・`OrderProperty` などである。
- **コンテナの操作は、`std::ranges` を使う** (`rules/cpp-common.md`)。`std::all_of(text.begin(), text.end(), ...)` ではなく、`std::ranges::all_of(text, ...)`。この文書のコードは、そう書いてある。
- ボタンの文言は、アプリ内で統一する (UI-LAY-009)。既存のメインのダイアログが「キャンセル」なら、注文のダイアログも「キャンセル」にする。

ダイアログのクラスには、メンバー (`CString m_productName, m_unitPrice, m_quantity;`、`CSpinButtonCtrl m_quantitySpin;`、`bool m_updating;`、`int m_handlerId;`) を持たせる。

#### ダイアログのリソース (UI ガイドライン)

ボタンの位置と順序は、UI ガイドラインの規則 (0 章の表) に従う。`.rc` では、次のようにする。

```
IDD_ORDER DIALOGEX 0, 0, 220, 118
STYLE DS_SETFONT | DS_MODALFRAME | DS_FIXEDSYS | WS_POPUP | WS_CAPTION | WS_SYSMENU
CAPTION "注文の入力"
FONT 9, "MS Shell Dlg", 0, 0, 0x1
BEGIN
    LTEXT           "商品名(&P):",IDC_STATIC,7,9,40,8
    EDITTEXT        IDC_ORDER_PRODUCT_EDIT,52,7,161,14,ES_AUTOHSCROLL
    LTEXT           "単価(円)(&U):",IDC_STATIC,7,27,45,8
    EDITTEXT        IDC_ORDER_UNITPRICE_EDIT,56,25,56,14,ES_AUTOHSCROLL | ES_NUMBER
    LTEXT           "数量(&Q):",IDC_STATIC,7,45,40,8
    EDITTEXT        IDC_ORDER_QUANTITY_EDIT,52,43,60,14,ES_AUTOHSCROLL | ES_NUMBER
    CONTROL         "",IDC_ORDER_QUANTITY_SPIN,"msctls_updown32",UDS_SETBUDDYINT | UDS_ALIGNRIGHT | UDS_AUTOBUDDY | UDS_ARROWKEYS,112,43,11,14
    LTEXT           "",IDC_ORDER_TOTAL_TEXT,7,63,206,8
    LTEXT           "",IDC_ORDER_ERROR_TEXT,7,75,206,16                         // 誤りの赤文字は、OnCtlColor で付ける
    DEFPUSHBUTTON   "OK",IDOK,109,97,50,14                                // 既定のボタン (UI-LAY-007)
    PUSHBUTTON      "キャンセル",IDCANCEL,163,97,50,14                    // OK と同じ大きさ・同じ上下の位置 (UI-LAY-006)
END
```

- **ボタンは、ウィンドウ下端の行末側にまとめ、OK → キャンセルの順**にする (`IDOK` の右に `IDCANCEL`)。この例は、Windows の標準的なレイアウトの寸法 (外側の余白 7、ボタン 50×14、ボタンの間隔 4。単位は DLU) で、**OK と キャンセルの `y` と高さ (97、14) が同じ**である。UI-LAY-004 は、既存の MFC の DLU 配置を、4 の倍数に合わせるためだけには変えなくてよいとしている。
- **OK は `DEFPUSHBUTTON`、キャンセルは `PUSHBUTTON`** にする。Enter で OK、Esc で `IDCANCEL` が働く (UI-LAY-007、UI-CTL-011)。キャンセルは、`CDialog::OnCancel` の既定の動き (`EndDialog(IDCANCEL)`) のままでよい。何も確定しない (UI-CTL-010)。
- **`.rc` の定義の順が、Tab 順になる。** 入力欄を読み順に並べ、最後に OK、キャンセルを置く (UI-KEY-002)。ラベルのアクセスキー (`&P` など) は、重複させない (UI-KEY-006)。
- 同種のダイアログが増えたら、ボタンの位置と順序を同一にする (UI-LAY-009)。
- `ES_NUMBER` は、数字以外を打てなくする補助である (数字かどうかを決めるのは `Validate()`)。
- **ラベル (`LTEXT`) は、入力欄の直前に置く。** MFC (Win32) は、`.rc` で直前にあるスタティックの文字を、入力欄のアクセシブル名 (UIA の `Name`) にする (`&P` は「(P)」の形になる)。UI-ACC-001・002 は、これで満たされ、`AutomationProperties` に当たる明示は要らない (実機の UI テストで確認。2026-12-01)。ラベルを入力欄から離して置く、間に別の部品を挟むと、名前が付かない。
- **スピンボタン (`msctls_updown32`) には、`OnInitDialog` で `SetWindowText` により名前を付ける** (上のコードの 1 行)。付けないと、`Name` は空になる (直前が入力欄で、ラベルではないため)。`SetWindowText` で、UIA の `Name` と `LegacyIAccessible` の `Name` に「数量の増減」が付くことを、実機で確認した (2026-12-01。見た目と動きに変化なし。`IAccPropServices` は要らない)。`.rc` の `CONTROL` の最初の文字列は、同じ効果かを、確かめていない。

**流れ**

| 場面 | 流れ |
|---|---|
| 開く | `LoadFromModel` → `UpdateData(FALSE)` (DDX) → `RefreshOutputs` |
| 入力欄を打つ | `EN_CHANGE` → `UpdateData(TRUE)` (DDX。読むだけ) → `SaveToModel` → `RefreshOutputs` |
| OK を押す | 最後の入力を取り込む → `Commit()` → `true` なら `EndDialog`、`false` なら `ShowFirstError` |
| 画面モデルが自分で値を変える (`Clear` など) | `OnModelChanged` → `LoadFromModel` → `UpdateData(FALSE)` → `RefreshOutputs` |

#### 検査を行う場所は、2 つある

`Validate()` を呼ぶ場所は、**確定のとき**と**逐次更新のとき**で、分ける。どちらも、規則は `Validate()` の 1 か所である。

| 場面 | 検査を行う場所 | 誤りのとき |
|---|---|---|
| **確定のとき** (OK・適用)。`UpdateData(TRUE)` | **`DoDataExchange` の中。** `DDX_Text` で読んだあと、`SaveToModel()` → `Validate()` | `pDX->PrepareEditCtrl(誤りの欄)` → `pDX->Fail()`。`UpdateData(TRUE)` が `FALSE` を返し、OK のときは閉じない |
| **逐次更新**。`EN_CHANGE`・`EN_UPDATE`、`WM_HSCROLL`、`UDN_DELTAPOS` など、メッセージを受けるハンドラ | **そのハンドラ。** `UpdateData(TRUE)` (読むだけ) → `SaveToModel()` → `Validate()` | 画面内に表示する (赤文字の static など)。`Fail()` は使わない |

**確定のときの形 (`DoDataExchange` に検査を入れる):**

```cpp
void OrderDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialog::DoDataExchange(pDX);
    DDX_Text(pDX, IDC_ORDER_PRODUCT_EDIT, m_productName);       // 標準の DDX (CString で受ける)
    DDX_Text(pDX, IDC_ORDER_UNITPRICE_EDIT, m_unitPrice);
    DDX_Text(pDX, IDC_ORDER_QUANTITY_EDIT, m_quantity);
    if (pDX->m_bSaveAndValidate)
        ExchangeModel(pDX);                               // 全部の DDX のあとに、1 回 (欄にまたがる規則があるため)
}

void OrderDlg::ExchangeModel(CDataExchange* pDX)         // 名前に DDV_ を使わない (「DDV は使わない」と紛らわしいため)
{
    SaveToModel();                                        // メンバー → 画面モデル。通知は、m_updating が止める
    if (!m_validateOnExchange) return;                    // 逐次更新のときは、検査しない (下の注意)
    const auto errors = m_model.Validate();
    if (errors.empty()) return;
    ShowError(errors.front());                            // 見せ方は View が選ぶ (赤文字の static、またはメッセージボックス)
    pDX->PrepareEditCtrl(ControlOf(errors.front()));      // 誤りの欄を決める (先頭の欄)
    pDX->Fail();                                          // UpdateData(TRUE) が FALSE を返す
}

void OrderDlg::OnOK()
{
    m_validateOnExchange = true;                          // 確定のときだけ、DoDataExchange で検査する
    m_updating = true;                                    // SaveToModel の通知で、OnModelChanged が UpdateData(FALSE) を呼ばない (再入は ASSERT)
    const bool ok = UpdateData(TRUE);                     // 読み取り・画面モデルへの受け渡し・検査を、1 回で行う
    m_updating = false;
    m_validateOnExchange = false;
    if (!ok) return;                                      // 誤りがあれば、閉じない (欄へのフォーカスは、PrepareEditCtrl)
    if (!m_model.Commit()) return;
    EndDialog(IDOK);                                      // CDialog::OnOK() は呼ばない
}
```

**逐次更新のときの形 (いまの例)。** 入力欄のハンドラが、`UpdateData(TRUE)` で読み、`SaveToModel()` し、`RefreshOutputs()` (`Validate()` の結果を画面内に表示) を行う。`m_validateOnExchange` は `false` のままなので、`DoDataExchange` では検査しない。 (`DoDataExchange` に検査を入れる形では、`SaveToModel()` は `ExchangeModel` が行うので、ハンドラでは呼ばない。下の注意を参照。)

- **OK ボタンを、有効にするか、無効にするかは、誤りの見せ方で決まる (UI ガイドライン UI-CTL-002: 無効なボタンは、理由が分かるようにする)。**

  | 誤りの見せ方 | OK ボタン | 理由 |
  |---|---|---|
  | **画面内に、常に見える** (赤文字の欄。ひな形、注文ダイアログ) | **誤りがある間は、無効にする** (`RefreshOutputs` で、`IsValid` または `CanCommit`) | 理由は、すでに見えている。押しても反応しないボタンは、無効にする |
  | **OK を押したときに、知らせる** (メッセージボックス) | **有効のまま** | OK を押す操作が、知らせる契機になる (無効にすると、押せず、何も出ない) |

  **画面内に出す作りでも、`OnOK` の検査 (`DoDataExchange` の `Fail()`) は、残す。** Enter キー (既定のボタン) など、OK ボタン以外の経路の安全網である。ひな形 (v2.121.0) は、`IsValid` の間だけ OK を有効にし (空の名前は、誤りではないので、有効)、`OnOK` で検査も行う。**OK が無効のとき、Enter キーでは、ダイアログは閉じない** (実機で確認。2026-12-01、MfcV4。既定のボタンが無効だと、ダイアログの Enter の処理 (`IsDialogMessage`) が、コマンドを出さないと見られる。`OnOK` が呼ばれたかどうかは、見ていない。呼ばれても、検査で止まる)。下の「実機で確かめた」(OK を押すと、閉じず、フォーカスと全選択) は、OK が有効だった v2.120.0 のひな形の結果である。
- **逐次更新で、`DoDataExchange` の検査を行わない理由:** `pDX->Fail()` は、`PrepareEditCtrl` で決めた欄にフォーカスを移し、**文字を全選択**する (`SetFocus` と `EM_SETSEL(0, -1)`。`PrepareCtrl` だけだと、フォーカスだけで、全選択はしない)。打つたびに誤りで失敗すると、次の 1 文字が、全部を置き換えてしまう。**この挙動は、MFC のソース (VS 2022・VS 18 の `dlgdata.cpp` の `CDataExchange::Fail`) で確認した。** そのあと `CUserException` を投げ、`CWnd::UpdateData` が、黙って受けて `FALSE` を返す (`Fail()` 自身は、メッセージボックスを出さない)。
- OK も適用もない画面 (4.8 のモードレス) は、逐次更新だけなので、`DoDataExchange` には、検査を入れない。
- **この形 (`DoDataExchange` に検査を入れる) は、実機で確かめた** (2026-12-01。**ひな形 (`/new-solution` の `SampleDlg`、`/add-ui-host` の `GreetingDialog`) も、この形 (v2.120.0)。ひな形も、実機で確認した (MfcV3、2026-12-01。下の「確認状況」)**。ScreenModelMfc3 の注文ダイアログ。上のコードのとおりに変えて、UI テスト 11 件・単体テスト 22 件が通った)。範囲外 (数量 100) と 21 文字 (商品名) で OK を押すと、ダイアログは閉じず、誤りの欄にフォーカスが移り、全選択される。メッセージボックスは出ない。誤りを直して OK を押すと、閉じる。未入力の欄があるとき (誤りではない) は、`CanCommit()` が `false` なので、`Fail()` は呼ばれず、フォーカスも動かず、閉じない。
- **この形で、気をつけること (MFC のソースで確認した 3 点と、実機で見つかった 1 点):**
  - **`UpdateData` の最中は、このダイアログへのコントロール通知 (`EN_CHANGE` など) は、配信されない** (`m_hLockoutNotifyWindow`)。`DoDataExchange` の中から、`UpdateData` を呼ぶ (再入する) と、デバッグ版で ASSERT になる。`ExchangeModel` が呼ぶ `SaveToModel()` や、通知で動く `OnModelChanged` は、`UpdateData` を呼ばない。
  - **`PrepareEditCtrl(0)` と `PrepareEditCtrl(-1)` は、ASSERT になり、存在しない ID は、例外になる** (「内部エラー」のメッセージボックスが出る)。誤りの対象の欄がない (`properties` が空) 画面全体の誤りでは、`ControlOf` が 0 を返す形にせず、`PrepareEditCtrl` を呼ばずに `Fail()` だけを呼ぶ (その場合、フォーカスは、最後に `DDX` が通った欄に移る)。
  - **`OnOK` でも、`m_updating` を `true` にして `UpdateData(TRUE)` を呼ぶ。** `ExchangeModel` の `SaveToModel()` が、値を変えて通知を出すと、`OnModelChanged` が `UpdateData(FALSE)` を呼び、**再入になる** (ASSERT)。ふだんは、逐次更新で、画面モデルの値が、すでに入力欄と同じなので、通知は出ないが、`m_updating` で、確実に止める (ひな形は、この形)。
  - **逐次更新のハンドラ (`OnInputChanged`) が `UpdateData(TRUE)` を呼ぶと、`DoDataExchange` が走り、`ExchangeModel` の `SaveToModel()` も走る。** ハンドラ側で、続けて `SaveToModel()` を呼ぶと、打つたびに、2 回実行される (実害はないが、無駄)。この形では、ハンドラは、`UpdateData(TRUE)` の後、`SaveToModel()` を呼ばず、`RefreshOutputs()` だけを呼ぶ。
  - VS の出力ウィンドウの ASSERT・TRACE (`CDataExchange::Fail` の警告など) は、確認用セッションから見えない。**ひな形 (`SampleDlg`) のデバッグ版では、ユーザーが、出力ウィンドウを目で見て、ASSERT も警告も出ないことを確認した** (MfcV3、2026-12-01)。注文ダイアログ (ScreenModelMfc3) の形では、まだ見ていない。デバッグ版を VS で実行して、目で見ること。

#### 型付きのメンバーの変換エラーの対処

`DDX_Text` を `int`・`double`・日付などの型付きのメンバーで受けると、DDX が、文字を型に変換する。**変換に失敗すると (空・数字でない・範囲外)、MFC が自分でメッセージボックスを出し、`UpdateData` が `FALSE` になる。** 文章は MFC の固定のもので、値は画面モデルに届かない。さらに、上の流れのように、入力欄の `EN_CHANGE` で `UpdateData(TRUE)` を呼ぶ形では、「abc」と打つ**たびに**、メッセージボックスが出てしまう。

対処は、次の 4 案がある。

| 案 | 内容 | 評価 |
|---|---|---|
| **A (採用)** | **`CString` のメンバーで受け、変換と検査は、画面モデルが行う。** 数字でないことは、`Validate()` の誤り (`NotNumber`) になる | 変換エラーが起きない。誤りの文章と表示が、1 経路 |
| B | 型付きで受け、変換エラーは、MFC のメッセージボックスに任せる | 即時反映ができない (`EN_CHANGE` ごとに出る)。文章が MFC のもの。非推奨 |
| C | `CWinApp::DoMessageBox` を上書きして、MFC のメッセージを横取りする | アプリ全体に影響し、横取りする文章の判別が、壊れやすい。採らない |
| D | 自作の DDX (失敗しない): 文字を読み、変換できれば値、できなければ「無効」として、画面モデルに渡す | 型付きのメンバーが、どうしても要るときだけ。画面モデルが、「無効」を誤りにする。部品が増えるので、当面は作らない |

**案 A を採る。** 補助として、次の 2 つを使える。

- **`ES_NUMBER` スタイル** (リソースエディターの「数字のみ」) を、数値の入力欄につける (決定)。数字以外を打つ・貼り付けると、**OS の標準のバルーン** (「許可されていない文字」「ここには数字のみ入力できます」) が出て、文字は入らない。**このバルーンは、OS に任せる** (View の選択。文言は、OS の言語に従う。アプリのリソースではないので、アプリでは変えられない)。
  - 数字以外は edit に入らないので、**画面モデルには届かず、画面モデルの「数字でない」の誤りと、二重にならない。**
  - ただし、`ES_NUMBER` は補助である。**範囲外・桁あふれ・空・欄の組み合わせは防げない**ので、`Validate()` は、`ES_NUMBER` があっても、必ず検査する。
  - アプリで文言を管理したい (多言語・用語の統一) 画面だけ、`ES_NUMBER` を付けず、画面モデルの `NotNumber` の誤りを、画面内に出す。
- **型付きの値が要る処理** (小計の計算など) は、画面モデルが、**検査に通った文字列から**変換して使う (`std::stoi`)。ダイアログのメンバーは、`CString` のままにする。

変換が失敗しない DDX (`DDX_Check`・`DDX_Radio`・`DDX_CBIndex`・`DDX_LBIndex`・`DDX_Slider`・`DDX_Scroll`・`DDX_Control`) は、型付きのメンバーでも使ってよい。

#### 誤りの見せ方は、View が選ぶ

画面モデルは、誤りの**文章と、対象の欄** (`properties`) を返すだけである。**どう見せるかは、View (ダイアログ) が選ぶ。** どちらでもよく、画面ごとに選べる (併用もできる)。

| 見せ方 | 内容 | 向く場面 |
|---|---|---|
| 画面内の表示 | 赤文字の static (この例の `ShowErrors`)、対象の欄の強調など | 入力のたびに知らせたい (即時反映) |
| メッセージボックス | `AfxMessageBox` で出し、先頭の誤りの欄にフォーカスして全選択する (この例の `ShowFirstError`)。**DDV の失敗と同じ見せ方** | OK を押したときに、まとめて知らせたい |

- **DDV を使うことと、DDV と同じ見せ方をすることは、別である。** 前者は使わない (検査と文章が、`Validate()` から外れるため)。後者 (メッセージボックスとフォーカス) は、View の選択として、使ってよい。文章は、どちらでも `Validate()` のもの。
- メッセージボックスを出してよいのは、View (ダイアログ) だけである。画面モデルは、メッセージボックスを出さない (単体テストが、画面なしで動かなくなるため)。
- WinForms でも同じである (`ErrorLabel` に出す、または、`MessageBox.Show` で出す)。

MFC で気をつけることが、6 つある。

- **DDV は使わない。** 検査は `Validate()` の 1 か所にし、誤りの表示も、画面モデルの文章で行う。DDV の失敗と同じ見せ方 (メッセージボックスと欄へのフォーカス) が要るときは、`ShowFirstError` のように、ダイアログが自分で行う。
- **`DDX_Text` は、`CString` のメンバーで受ける。** `int` や日付のメンバーで受けると、変換に失敗したとき、MFC がメッセージボックスを出して `UpdateData` が失敗し、値が画面モデルに届かない。数字かどうか・範囲は、`Validate()` が決める。
- **入力欄は、通知から書き戻さない。** 通知で更新するのは、出力のコントロール (小計・誤り・OK ボタン) だけである。入力欄を書き戻すのは、画面モデルが自分で値を変えたとき (`OnModelChanged`) だけにする。これで、入力のたびに全コントロールを書き換える Window メッセージの増加と、連動するコントロール (スピンやスライダー) の乱れが、起きない。
- **`m_updating` で、再入を防ぐ。** 初期値は `true` にし、`OnInitDialog` の終わりで `false` にする (`CDialog::OnInitDialog` が `UpdateData(FALSE)` を呼ぶ間の `EN_CHANGE` を止めるため)。`SaveToModel` が出す通知も、これで止める。
- **`OnOK` では、`CDialog::OnOK()` を呼ばず、`EndDialog(IDOK)` で閉じる。** `CDialog::OnOK()` は、中でもう一度 `UpdateData(TRUE)` を呼ぶ。
- **`CString` と `std::wstring` の変換は、`ToCString` / `ToWString` を通す** (`ScreenModelUi.h`)。画面モデルの側に `CString` を出さない。

`DDX_Text` (`CString`) は、同じ文字なら `SetWindowText` を呼ばない実装だと記憶している (MFC のソース `dlgdata.cpp` の `AfxSetWindowText`)。そのため、`UpdateData(FALSE)` を呼んでも、変わっていない入力欄には、メッセージが出ない。**この点は、MFC のソースで確認すること。**

OK ボタンは、IDOK の既定の動き (`OnOK`) を、確定の呼び出しに置き換えている。ID ごとにハンドラーを置き、ハンドラーは、画面モデルのメソッドを呼ぶ数行にする (`switch (nID)` で 1 つにまとめない)。同じ意味の ID の並び (ここでは、3 つの入力欄) だけ、同じハンドラーにしてよい。

#### 連動するコントロール (スピンボタンやスライダーと edit)

1 つの値を、複数のコントロールで入力・表示することがある (数量の edit と、スピンボタンやスライダーなど)。**スピンボタンは、その一例である。** 上の流れ (入力欄を通知から書き戻さない) なら、多くの場合、特別な処理は要らない。

- **値の持ち主は、画面モデルの 1 つの状態だけ** (ここでは `QuantityText`)。コントロールごとに、別の値を持たない。
- **どのコントロールを操作されても、その値を、同じ画面モデルのプロパティへ渡す。**
- **ほかの連動するコントロールは、「値が違うときだけ」書き換え、更新中は `m_updating` で、`EN_CHANGE` / `WM_HSCROLL` などの戻りを止める。**

**スピンボタン (`CSpinButtonCtrl`) をバディ (`UDS_SETBUDDYINT`) として edit につなぐ場合 (上のコード):** スピン自身が、edit の文字を書き換え、スピンの位置も、バディの edit の文字から読む。利用者がスピンを押すと、スピンが edit の文字を書き換え、`EN_CHANGE` が起きて、ふつうの入力と同じ流れ (`OnInputChanged`) に入る。**通知から、スピンの位置 (`SetPos`) を書かない。** 書くと、スピンがバディの edit を書き換え、その `EN_CHANGE` が、また画面モデルへ戻り、連鎖して、値が乱れる。

**スライダー (`CSliderCtrl`) のように、バディの仕組みがないコントロールの場合:** edit とスライダーは、互いを自動では更新しない。**操作された側の値を画面モデルへ渡し、もう一方を、違うときだけ書く。**

```cpp
// スライダーを動かしたとき (WM_HSCROLL)。操作された側 (スライダー) の値を、画面モデルへ渡す
void OrderDlg::OnHScroll(UINT code, UINT pos, CScrollBar* bar)
{
    CDialog::OnHScroll(code, pos, bar);
    if (m_updating) return;
    m_updating = true;
    m_model.SetQuantityText(std::to_wstring(m_quantitySlider.GetPos()));
    LoadFromModel();
    UpdateData(FALSE);                                  // edit は、文字が違うときだけ書き換わる
    RefreshOutputs();
    m_updating = false;
}

// edit に打ったとき。OnInputChanged の RefreshOutputs の前に、もう一方 (スライダー) を合わせる
//     ShowSlider(m_model.GetQuantityText());
void OrderDlg::ShowSlider(const std::wstring& text)
{
    // 数字として読めるときだけ、位置を合わせる ("abc" や空は、スライダーに映さない)
    if (!IsDigits(text)) return;
    const int value = std::stoi(text);
    if (m_quantitySlider.GetPos() != value) m_quantitySlider.SetPos(value);
}
```

- スライダーを動かす → `OnHScroll` が `SetQuantityText` を呼び、edit は文字が違うので書き換わる (`m_updating` が、その `EN_CHANGE` を止める)。
- edit に打つ → `OnInputChanged` が `SetQuantityText` を呼び、`ShowSlider` が、位置が違うときだけスライダーを書き換える (`m_updating` が、その `WM_HSCROLL` の戻りを止める)。
- 画面モデルは、スライダーも edit も知らない。**連動の面倒は、すべて、ダイアログの「違うときだけ書く」と `m_updating` で見る。**

WinForms でも同じである (`TrackBar` と `TextBox`、`NumericUpDown` と `TextBox` など)。画面モデルの 1 つのプロパティを、各コントロールに結び (`DataBindings`)、同じプロパティに値を渡す。`Binding` が、同じ値の書き戻しと、再入を止める。

### 4.4 ダイアログを開く側

```cpp
md::OrderScreenModel model;             // 画面モデルを作る
OrderDlg dlg(model);                    // ダイアログに、インターフェースとして渡す
if (dlg.DoModal() == IDOK)
{
    const auto order = model.GetOrdered();   // 確定した注文を、画面モデルから読む
}
```

実装を作って渡す場所は、WinForms と同じく、アプリの入口に近い 1 か所である。

#### 開く側の配置 (UI ガイドライン)

メインのダイアログに、「注文入力...」ボタンと、確定した注文の表示を足すときも、ガイドラインに従う。

- **「注文入力...」ボタン (`IDC_ORDER_BUTTON`) は、結果の表示 (`IDC_ORDER_RESULT`) の隣に置き、1 つのグループにする** (UI-LAY-001・004)。
- **標準ボタン (OK・キャンセル) の行に、機能のボタンを混ぜない** (UI-LAY-006)。標準ボタンの行に混ぜると、「注文入力...」「OK」「キャンセル」が、1 つの標準ボタンのグループに見え、確定の操作と区別できない。
- 同じ行のボタンは、同じ高さ・上下の位置にそろえる。幅は、**文字列に合わせて決める** (0 章の「文字切れの見積り」。「注文入力(&O)...」は、標準ボタンの幅 50 では切れる。70 DLU にすると余裕がある)。

```
// メインのダイアログの .rc (抜粋)。注文のグループは、標準ボタンの行より上に置く
// IDD_SAMPLE_DIALOG DIALOGEX 0, 0, 240, 111   (/new-solution のサンプルの幅 240。高さは、注文の行の分だけ足す)
LTEXT           "注文:",IDC_STATIC,7,62,26,8
LTEXT           "(注文なし)",IDC_ORDER_RESULT,36,62,120,8
PUSHBUTTON      "注文入力(&O)...",IDC_ORDER_BUTTON,163,60,70,14      // 結果の表示と同じ行 (ラベルの y=62 と、ボタンの y=60 で、文字の中心がそろう)。幅は、文字列に合わせる (見積り 64 + 余裕)
// ...
PUSHBUTTON      "クリア(&C)",IDC_CLEAR_BUTTON,7,90,50,14              // /new-solution のサンプルの「クリア」。標準ボタン (右端の OK・キャンセル) から、左端に離してある
DEFPUSHBUTTON   "OK",IDOK,129,90,50,14                                // 標準ボタンの行は、右端の OK とキャンセル
PUSHBUTTON      "キャンセル",IDCANCEL,183,90,50,14
```

確定した注文を `IDC_ORDER_RESULT` に出す文章は、ダイアログ側の関数で作る (画面モデルの `Order` を読むだけ。画面モデルには、書式を持たせない)。

```cpp
#include <format>

namespace
{
    // 確定した注文を、IDC_ORDER_RESULT に表示する文章にする。
    CString FormatOrderResult(const md::Order& order)
    {
        return ToCString(std::format(L"{} {} 円 × {} = {} 円",
            order.productName, order.unitPrice, order.quantity, order.unitPrice * order.quantity));
    }
}

// 「注文入力...」ボタンのハンドラー
if (dlg.DoModal() == IDOK)
{
    if (const auto order = model.GetOrdered())
    {
        ShowText(IDC_ORDER_RESULT, FormatOrderResult(*order));
    }
}
// キャンセルなら、何も確定しない (IDC_ORDER_RESULT は、変えない)
```

### 4.5 単体テスト

ロジック層のヘッダーだけで動くので、GoogleTest で、画面なしに確かめられる。

```cpp
namespace
{
    OrderScreenModel ValidModel()
    {
        OrderScreenModel model;
        model.SetProductName(L"ペン");
        model.SetUnitPriceText(L"100");
        model.SetQuantityText(L"5");
        return model;
    }
}

TEST(OrderScreenModelTest, Validate_AllValid_ReturnsNoErrorsAndTotal)
{
    OrderScreenModel model = ValidModel();

    EXPECT_TRUE(model.Validate().empty());
    EXPECT_TRUE(model.IsValid());
    EXPECT_TRUE(model.CanCommit());
    EXPECT_EQ(model.GetTotalText(), L"小計: 500 円");
}

TEST(OrderScreenModelTest, Validate_ProductNameTooLong_ReturnsAnErrorForProductName)
{
    OrderScreenModel model = ValidModel();
    model.SetProductName(std::wstring(21, L'あ'));

    const ValidationResult errors = model.Validate();

    ASSERT_EQ(errors.size(), 1u);
    EXPECT_EQ(errors[0].properties, std::vector<int>{ static_cast<int>(OrderProperty::ProductName) });
    EXPECT_EQ(errors[0].message, L"商品名は 20 文字以内で入力してください");
    EXPECT_FALSE(model.CanCommit());
}

TEST(OrderScreenModelTest, NewModel_NothingEntered_HasNoErrorsButCannotCommit)
{
    OrderScreenModel model;                                  // 開いた直後。商品名と単価が、空

    EXPECT_TRUE(model.Validate().empty());                   // 未入力は、誤りではない
    EXPECT_TRUE(model.IsValid());
    EXPECT_FALSE(model.CanCommit());                         // ただし、確定はできない
    EXPECT_FALSE(model.Commit());
}

// 入力欄の型違い。画面に打てる (または貼り付けられる) 文字は、数字とは限らない
TEST(OrderScreenModelTest, Validate_QuantityNotDigits_ReturnsNotNumberError)
{
    const std::vector<std::wstring> inputs = { L"abc", L"5a", L"１２" /* 全角 */, L"-5", L"+5", L" 5", L"5 ", L"1.5", L"1,5" };
    for (size_t i = 0; i < inputs.size(); ++i)
    {
        SCOPED_TRACE(::testing::Message() << "inputs[" << i << "]");
        OrderScreenModel model = ValidModel();
        model.SetQuantityText(inputs[i]);

        const ValidationResult errors = model.Validate();

        ASSERT_EQ(errors.size(), 1u);
        EXPECT_EQ(errors[0].properties, std::vector<int>{ static_cast<int>(OrderProperty::QuantityText) });
        EXPECT_EQ(errors[0].message, L"数量は、半角の数字で入力してください");
        EXPECT_FALSE(model.CanCommit());
    }
}

TEST(OrderScreenModelTest, Validate_QuantityOutOfRange_ReturnsOutOfRangeError)
{
    // "1234567890": int に収まるが範囲外。"99999999999": int に収まらない (桁あふれ)。どちらも、例外にならず、範囲外の誤り
    const std::vector<std::wstring> inputs = { L"0", L"100", L"1234567890", L"99999999999" };
    for (size_t i = 0; i < inputs.size(); ++i)
    {
        SCOPED_TRACE(::testing::Message() << "inputs[" << i << "]");
        OrderScreenModel model = ValidModel();
        model.SetQuantityText(inputs[i]);

        const ValidationResult errors = model.Validate();

        ASSERT_EQ(errors.size(), 1u);
        EXPECT_EQ(errors[0].properties, std::vector<int>{ static_cast<int>(OrderProperty::QuantityText) });   // フォーカスを移す欄 (ControlOf) を決める
        EXPECT_EQ(errors[0].message, L"数量は 1 から 99 の間で入力してください");
        EXPECT_FALSE(model.CanCommit());
    }
}

TEST(OrderScreenModelTest, Validate_QuantityEmpty_HasNoErrorButCannotCommit)
{
    OrderScreenModel model = ValidModel();
    model.SetQuantityText(L"");

    EXPECT_TRUE(model.Validate().empty());                   // 未入力は、誤りではない
    EXPECT_FALSE(model.CanCommit());
}

TEST(OrderScreenModelTest, Validate_TotalTooLarge_ReturnsAnErrorForBothFields)
{
    OrderScreenModel model = ValidModel();
    model.SetUnitPriceText(L"9999");
    model.SetQuantityText(L"99");                            // 各欄は範囲内だが、小計が上限を超える

    const ValidationResult errors = model.Validate();

    ASSERT_EQ(errors.size(), 1u);
    const std::vector<int> expected{ static_cast<int>(OrderProperty::UnitPriceText), static_cast<int>(OrderProperty::QuantityText) };
    EXPECT_EQ(errors[0].properties, expected);
}

TEST(OrderScreenModelTest, Commit_Invalid_ReturnsFalseAndDoesNotCommit)
{
    OrderScreenModel model = ValidModel();
    model.SetQuantityText(L"abc");

    EXPECT_FALSE(model.Commit());
    EXPECT_FALSE(model.GetOrdered().has_value());
}

TEST(OrderScreenModelTest, Commit_Valid_CommitsTheOrder)
{
    OrderScreenModel model = ValidModel();

    ASSERT_TRUE(model.Commit());
    ASSERT_TRUE(model.GetOrdered().has_value());
    EXPECT_EQ(model.GetOrdered()->productName, L"ペン");
    EXPECT_EQ(model.GetOrdered()->quantity, 5);
}

TEST(OrderScreenModelTest, SetUnitPriceText_Changed_NotifiesTheFieldAndDerivedValuesOnly)
{
    OrderScreenModel model = ValidModel();
    std::vector<int> received;
    model.AddHandler([&received](int property) { received.push_back(property); });

    model.SetUnitPriceText(L"200");

    // 変えた欄と、そこから決まる値だけ。ほかの欄 (ProductName・QuantityText) は、通知しない
    const std::vector<int> expected{ static_cast<int>(OrderProperty::UnitPriceText),
                                     static_cast<int>(OrderProperty::TotalText),
                                     static_cast<int>(OrderProperty::IsValid) };
    EXPECT_EQ(received, expected);
}

TEST(OrderScreenModelTest, SetUnitPriceText_SameValue_DoesNotNotify)
{
    OrderScreenModel model = ValidModel();
    int count = 0;
    model.AddHandler([&count](int) { ++count; });

    model.SetUnitPriceText(L"100");                          // すでに同じ値

    EXPECT_EQ(count, 0);
}
```

通知のテストは、「何が通知されたか」を配列に集めて、あとから確かめる形にするとよい。

### 4.6 動きを追う

ダイアログを開くと、`OnInitDialog` が、画面モデルの値をメンバーに写し (`LoadFromModel`)、`UpdateData(FALSE)` で入力欄に出す。商品名と単価が空だが、未入力は誤りではないので、誤りの表示は空で、`CanCommit()` が false なので、OK だけが無効になっている。

利用者が、商品名に「ペン」と打つと、次の順に進む。

1. 入力欄の `EN_CHANGE` が起きて、`OnInputChanged` が呼ばれる。
2. `UpdateData(TRUE)` (DDX) が、3 つの入力欄の文字を、メンバー (`CString`) に読む。
3. `SaveToModel` が、メンバーを画面モデルの setter に渡す。変わったのは商品名だけなので、通知が出るのは、そのときだけである。通知は、`m_updating` が止める。
4. `RefreshOutputs` が、出力のコントロールだけを更新する。小計と、誤りの欄 (空のまま) は、同じなので、書き換えない。OK ボタンは、単価がまだ空なので、無効のままである。**入力欄には、触らない。**

単価に「abc」と打つと、2 の DDX は、`CString` に読むだけなので、失敗しない (メッセージボックスは出ない)。4 で、`Validate()` が「単価は、半角の数字で入力してください」を返し、赤字の欄に出て、OK が無効になる。単価と数量を、9999 と 99 にすると、各欄は範囲内だが、「小計が 50000 円を超えています」が出て、OK が無効になる。

3 つの欄がそろって、誤りがなければ、OK が有効になる。OK を押すと、`Commit()` が `true` を返し、`EndDialog(IDOK)` で閉じる。もし `Commit()` が `false` なら (Enter キーなど)、`ShowFirstError` が、メッセージボックスを出し、先頭の誤りの欄にフォーカスを移す。

### 4.7 入力欄の型違いを、実機 (UI テスト) で確かめる

単体テストは、画面モデルが、型違いの文字列を、例外なしに誤りにすることを確かめる。**ダイアログの側 (`Edit` コントロールと DDX) で、型違いを打ったときに、画面が壊れないか**は、UI テストで確かめる。確かめることは、次のとおり (数量の欄を例にする)。

| 入力 | 期待 |
|---|---|
| 数字以外を打つ (`abc`) | **`ES_NUMBER` を付けていれば、文字は入らず、OS のバルーン (「許可されていない文字」) が出る。これは正しい動作 (OS に任せる決定)。** アプリのメッセージボックスは、出ない (MFC の DDX が、変換で失敗していない)。`ES_NUMBER` を付けていない欄では、誤りの文章が、誤りの欄に出て、OK が無効になる |
| 数字以外を貼り付ける (クリップボードの `abc`) | 同じ (`ES_NUMBER` があれば、OS のバルーンが出て、入らない)。貼り付けは、打つのとは別に、確かめる |
| 全角の数字を打つ (IME) | 数字でないとして、誤りになる。メッセージボックスは出ない |
| 空にする | 誤りは出ず、OK だけが無効になる。メッセージボックスは出ない |
| 範囲外 (`0`・`100`) | 範囲外の誤りが出る。OK が無効になる |
| 桁あふれ (`99999999999`) | 例外にならず、範囲外の誤りが出る |
| 数字以外 → 正しい数字に直す | 誤りが消え、OK が有効になる |
| 打っている途中 | カーソルの位置が、跳ばない (同じ文字を、書き戻していない) |
| スピンボタンを押す | 値が変わり、誤りの表示が正しく更新される。edit とスピンが、互いに書き換え続けない |

- **メッセージボックスが出ないことの確かめ方:** 入力のあとに、アプリのトップレベルのウィンドウ (ダイアログのクラス `#32770`) が、増えていないことを確かめる (下の `CountOtherTopLevelDialogs`)。
- **型付きの `DDX_Text` に戻したときの退行を防ぐ:** 静的には、`mfc-check` の検査 (型付きの `DDX_Text` の `DLG012` と `DDV_*` の `DLG011`。v2.119.0) で防ぐ。
- **フォーカスと全選択を UI テストで確かめるときの注意 (実機で分かった。2026-12-01):** 別のデスクトップで実行する MFC の標準コントロールは、UIA の `Automation.FocusedElement()` の `AutomationId`・`Equals`・`NativeWindowHandle` の比較が、使えなかった。**`GetWindowThreadProcessId(メインウィンドウの hwnd)` で、アプリのスレッド ID を取り、`GetGUIThreadInfo(スレッド ID, ref info)` の `hwndFocus` を、入力欄の `NativeWindowHandle` と比べる** と、確かめられた。全選択は、`TextPattern.GetSelection()` の文字が、入力欄の全文と一致するかで確かめる。
#### 自動化した UI テスト (実機で確認済み。2026-12-01)

注文ダイアログ (ScreenModelMfc3) の、上の表の行を、FlaUI の UI テストにした (`UiDialogs` の道具だけで書ける。テスト 8 本が通った)。補助メソッド 2 つと、代表のテストを示す。

```csharp
[DllImport("user32.dll", CharSet = CharSet.Unicode)] private static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder text, int count);
[DllImport("user32.dll")] private static extern IntPtr GetDlgItem(IntPtr hDlg, int id);
[DllImport("user32.dll")] private static extern bool PostMessage(IntPtr hWnd, uint msg, IntPtr wParam, IntPtr lParam);
private const uint WM_CHAR = 0x0102;

// 誤りの文章は、UIA の Name ではなく、実際のウィンドウの文字列で読む (下の注意 1)。
// 誤りがないとき、欄は隠してある (UIA の木に出ない) ので、Find ではなく、Win32 の GetDlgItem で HWND を取る
private string ErrorMessage(Window dialog)
{
    var sb = new System.Text.StringBuilder(512);
    GetWindowText(GetDlgItem(UiDialogs.Hwnd(dialog), int.Parse(ErrorText)), sb, sb.Capacity);   // ErrorText = "1012" (コントロール ID)
    return sb.ToString();
}

// アプリのトップレベルのダイアログ (#32770。メイン・この注文ダイアログ以外) の数。増えていれば、メッセージボックスが出た
private int CountOtherTopLevelDialogs(Window orderDialog)
{
    var mainHwnd = UiDialogs.Hwnd(MainWindow);
    var orderHwnd = UiDialogs.Hwnd(orderDialog);
    return Automation.GetDesktop().FindAllChildren(cf => cf.ByClassName("#32770"))
        .Count(w =>
        {
            try { return w.Properties.ProcessId.ValueOrDefault == App.ProcessId
                      && UiDialogs.Hwnd(w) != mainHwnd && UiDialogs.Hwnd(w) != orderHwnd; }
            catch (Exception) { return false; }
        });
}

[TestMethod]   // 全角数字: 数字でないので誤り。OK は無効。メッセージボックスは出ない
public void UnitPrice_FullWidthDigits_ShowsNotNumberError_NoMessageBox()
{
    var dialog = OpenModal(Find(OrderButton));
    var before = CountOtherTopLevelDialogs(dialog);

    UiDialogs.SetText(Find(dialog, UnitPriceEdit), "１２");   // WM_SETTEXT は ES_NUMBER を通らないので、全角を入れられる

    Assert.IsTrue(WaitFor(() => ErrorMessage(dialog).Contains("半角の数字で入力してください")));
    Assert.IsFalse(Find(dialog, OkButton).IsEnabled);
    Assert.AreEqual(before, CountOtherTopLevelDialogs(dialog), "メッセージボックスが出た");
    UiDialogs.PressDialogButton(MainWindow, dialog, 2);        // キャンセルで閉じる
}

[TestMethod]   // 誤りを直す: 誤りが消えて、OK が有効に戻る
public void Quantity_FixedAfterError_ClearsError_EnablesOk()
{
    var dialog = OpenModal(Find(OrderButton));
    UiDialogs.SetText(Find(dialog, ProductEdit), "ペン");
    UiDialogs.SetText(Find(dialog, UnitPriceEdit), "100");
    UiDialogs.SetText(Find(dialog, QuantityEdit), "１２");     // 誤り
    Assert.IsTrue(WaitFor(() => ErrorMessage(dialog).Contains("半角の数字で入力してください")));

    UiDialogs.SetText(Find(dialog, QuantityEdit), "5");        // 直す

    Assert.IsTrue(WaitFor(() => ErrorMessage(dialog) == ""));
    Assert.IsTrue(WaitFor(() => Find(dialog, OkButton).IsEnabled));
    UiDialogs.PressDialogButton(MainWindow, dialog, 2);
}

[TestMethod]   // ES_NUMBER: 数字でない文字を打っても、入らない。メッセージボックスは増えない
public void Quantity_NonDigitChar_IsRejectedByEsNumber_NoMessageBox()
{
    var dialog = OpenModal(Find(OrderButton));
    var before = CountOtherTopLevelDialogs(dialog);
    var quantity = Find(dialog, QuantityEdit);
    UiDialogs.SetText(quantity, "5");

    PostMessage(UiDialogs.Hwnd(quantity), WM_CHAR, (IntPtr)'a', IntPtr.Zero);   // 打鍵の代わり
    Thread.Sleep(300);

    Assert.AreEqual(5, UiDialogs.NumericValue(Find(dialog, QuantityEdit)));
    Assert.AreEqual(before, CountOtherTopLevelDialogs(dialog));    // OS のバルーンは、ウィンドウとして増えない
    UiDialogs.PressDialogButton(MainWindow, dialog, 2);
}
```

同じ形で、**空にする** (数量を空にしても、誤りは出ず、OK が無効)、**範囲外** (数量 `0`・`100`、単価 `0`・`10000`。「数量は 1 から 99 の間で入力してください」)、**桁あふれ** (`99999999999`。アプリは落ちず、範囲外の誤り)、**スピンボタン** (`UiDialogs.SetNumeric(edit, 値, spin)`。増減したあと、500 ms 待って、値が変わり続けないこと) を書いた。実際の誤りの文面は、「単価は、半角の数字で入力してください」「数量は 1 から 99 の間で入力してください」「単価は 1 から 9999 の間で入力してください」。

**書くときの注意 (実機で分かった):**
1. **誤りの文章の `Name` は、使わない。** 空の `LTEXT` は、UIA (MSAA のプロキシ) が、直前の兄弟 (小計) の文字を `Name` として借りる。誤りが消えたことを `Name` で確かめると、「誤りの文章が消えない」と誤って失敗する (実際に起きた)。**`GetWindowText` で、実際のウィンドウの文字列を読む。** この借りる現象は、**誤りの欄を、誤りがないとき隠す** (`RefreshOutputs` の `ShowWindow`。4.3) ことで、避けている。隠した欄は、UIA の木に出ないので、**テストは、`Find` ではなく、Win32 の `GetDlgItem` で `HWND` を取って読む** (`ErrorMessage`)。**試した 3 つの方法 (実機。2026-12-02、ScreenModelMfc3):** (1) 空のとき隠す → 借用が消える (採用)。(2) `IAccPropServices::SetHwndPropStr` で、名前を空に固定する → **効かない** (Win32 の Static の UIA プロキシは、`PROPID_ACC_NAME` の上書きを、反映しないと見られる。`oleacc.h` の GUID の実体 (`CLSID_AccPropServices` など) には、`INITGUID` を `pch.h` で立てると、ATL/MFC の GUID と衝突して、ビルドできない)。(3) 空のとき半角スペース 1 つを書く → 借用は消えるが、誤りがないのに文字が空でなくなり、「空であること」を確かめるテストが壊れる (不採用)。
2. **MFC のスピンボタンは、`RangeValue` パターンを持たない。** `spin.Patterns.RangeValue.Pattern.SetValue(...)` は、`PatternNotSupportedException` になる。`UiDialogs.SetNumeric(edit, 値, spin)` を使う。
3. **`UiDialogs.SetText` は、`WM_SETTEXT` で入れるので、`ES_NUMBER` を通らない。** 全角数字のような、打てない値を、入れられる (誤りの検査を確かめるのに、都合がよい)。`ES_NUMBER` が弾くことは、`WM_CHAR` を送って確かめる (3 本目)。
4. **自動化していないもの (目視):** クリップボードからの貼り付け、IME での実際の全角入力のキー操作、打っている途中のカーソルの位置 (同じ文字を書き戻していないこと)。

- WinForms の `TextBox` も、同じ表で確かめる (`DataBindings` が、`string` のプロパティに結んでいるので、型変換の失敗は、そもそも起きない)。

### 4.8 モードレスなダイアログ (即時反映)

モードレスなダイアログは、開いたまま、メインの画面を操作できる。**入力のたびに、すぐ反映する** (確定の操作はない)。モーダルの例 (4.3) との違いは、次の 4 つである。

| | モーダル (4.3) | モードレス (4.8) |
|---|---|---|
| 反映 | OK の `Commit()` で確定する | 入力のたびに、**正しければ、すぐ反映する**。不正な値は反映せず、誤りを示す |
| 画面モデルの持ち主 | ダイアログを開く側が作り、閉じたら役目を終える | **メインの側が持ち、ダイアログより長く生きる。** ダイアログは、開くたびに、同じ画面モデルをつなぐ |
| 画面モデルを変えるもの | そのダイアログだけ | **ダイアログの外も** (メインのビューの操作、メニューなど)。外から変わったら、ダイアログの入力欄を書き換える |
| 閉じ方 | `EndDialog` | `DestroyWindow` と `delete this` (生成と破棄を、自分で管理する) |

例は、メインのビューの表示倍率 (25〜400%) を変える「倍率」ダイアログで、edit とスライダーで入力する。

#### 画面モデル

「不正な値は反映しない」は、**画面モデルが、1 か所で決める。** 画面モデルは、入力欄の文字列 (`ZoomText`) と、反映済みの倍率 (`Zoom`) を、別に持つ。

```cpp
enum class ZoomProperty : int { ZoomText, Zoom, IsValid, All };

class ZoomScreenModelInterface : public virtual Subscribable
{
public:
    virtual ~ZoomScreenModelInterface() = default;

    virtual std::wstring GetZoomText() const = 0;                // 状態 (入力欄。打った文字列そのもの)
    virtual void SetZoomText(const std::wstring& text) = 0;      // 正しければ、すぐ反映する (Zoom が変わる)
    virtual int GetZoom() const = 0;                             // 状態 (反映済みの倍率 %。メインのビューが、これで描く)

    virtual bool IsValid() const = 0;                            // 入力欄の文字に、誤りがなければ true (空は、誤りではない)
    virtual ValidationResult Validate() const = 0;

    virtual void Reset() = 0;                                    // 操作 (100% に戻す)
    virtual bool CanReset() const = 0;                           // 実行可否 (100% 以外のとき)
};

class ZoomScreenModel : public ZoomScreenModelInterface, public Observable
{
public:
    static constexpr int MinZoom = 25;
    static constexpr int MaxZoom = 400;
    static constexpr int DefaultZoom = 100;

    std::wstring GetZoomText() const override { return m_zoomText; }
    int GetZoom() const override { return m_zoom; }

    void SetZoomText(const std::wstring& text) override
    {
        if (m_zoomText == text) return;                          // 同じ値なら、何もしない
        m_zoomText = text;
        Raise(Id(ZoomProperty::ZoomText));
        Raise(Id(ZoomProperty::IsValid));

        // 正しいときだけ、反映する。不正な値は、Zoom を変えない (誤りは、Validate() が返す)
        if (const auto zoom = ReadZoom(m_zoomText); zoom && *zoom != m_zoom)
        {
            m_zoom = *zoom;
            Raise(Id(ZoomProperty::Zoom));                       // メインのビューが、これを受けて、描き直す
        }
    }

    bool IsValid() const override { return Validate().empty(); }

    ValidationResult Validate() const override
    {
        if (m_zoomText.empty()) return {};                       // 入力の途中 (空)。誤りではない。反映もしない
        if (!IsDigits(m_zoomText))
            return { { { Id(ZoomProperty::ZoomText) }, ZoomMessages::NotNumber() } };
        if (!ReadZoom(m_zoomText))                               // 桁あふれも、範囲外
            return { { { Id(ZoomProperty::ZoomText) }, ZoomMessages::OutOfRange(MinZoom, MaxZoom) } };
        return {};
    }

    void Reset() override
    {
        m_zoomText = std::to_wstring(DefaultZoom);
        m_zoom = DefaultZoom;
        Raise(Id(ZoomProperty::All));                            // 複数の値が変わる操作は、最後に All を 1 回
    }

    bool CanReset() const override { return m_zoom != DefaultZoom; }

private:
    static constexpr int Id(ZoomProperty property) { return static_cast<int>(property); }

    static bool IsDigits(const std::wstring& text)
    {
        return std::ranges::all_of(text, [](wchar_t c) { return c >= L'0' && c <= L'9'; });
    }

    // 数字だけで、範囲内のときだけ、倍率を返す (空・数字でない・範囲外・桁あふれは、空を返す)
    static std::optional<int> ReadZoom(const std::wstring& text)
    {
        if (text.empty() || !IsDigits(text) || text.size() > 9) return std::nullopt;
        const int value = std::stoi(text);
        if (value < MinZoom || value > MaxZoom) return std::nullopt;
        return value;
    }

    std::wstring m_zoomText = std::to_wstring(DefaultZoom);
    int m_zoom = DefaultZoom;
};
```

- **入力欄の文字 (`ZoomText`) と、反映済みの倍率 (`Zoom`) が、別の状態である。** 不正な入力 (`abc`) のあいだも、`Zoom` は直前の正しい値のままで、メインのビューは、変わらない。
- 空は、誤りにも反映にもしない (打ち直している途中だから)。

#### ダイアログ

```cpp
class ZoomDlg : public CDialog
{
public:
    enum { IDD = IDD_ZOOM };
    ZoomDlg(md::ZoomScreenModelInterface& model, std::function<void()> onClosed, CWnd* pParent);

protected:
    void DoDataExchange(CDataExchange* pDX) override;
    BOOL OnInitDialog() override;
    void OnOK() override;               // Enter では閉じない
    void OnCancel() override;           // Esc で閉じる
    void PostNcDestroy() override;
    afx_msg void OnDestroy();
    afx_msg void OnZoomEditChanged();
    afx_msg void OnHScroll(UINT code, UINT pos, CScrollBar* bar);
    afx_msg void OnReset();
    DECLARE_MESSAGE_MAP()

private:
    // m_model、m_onClosed、CString m_zoomText、CSliderCtrl m_zoomSlider、int m_handlerId = 0、bool m_updating = true
    void SyncFromModel();
    void OnModelChanged();
    void RefreshOutputs();
    void ShowSlider(int zoom);
};

ZoomDlg::ZoomDlg(md::ZoomScreenModelInterface& model, std::function<void()> onClosed, CWnd* pParent)
    : CDialog(IDD, pParent), m_model(model), m_onClosed(std::move(onClosed)) {}   // m_updating の初期値は true

void ZoomDlg::DoDataExchange(CDataExchange* pDX)
{
    CDialog::DoDataExchange(pDX);
    DDX_Text(pDX, IDC_ZOOM_EDIT, m_zoomText);           // CString で受ける。DDV は使わない
    DDX_Control(pDX, IDC_ZOOM_SLIDER, m_zoomSlider);
}

BOOL ZoomDlg::OnInitDialog()
{
    CDialog::OnInitDialog();
    m_zoomSlider.SetRange(md::ZoomScreenModel::MinZoom, md::ZoomScreenModel::MaxZoom);
    m_handlerId = m_model.AddHandler([this](int) { OnModelChanged(); });   // 通知を受ける登録
    SyncFromModel();                                    // 開くたびに、画面モデルの現在の値を映す
    m_updating = false;
    return TRUE;
}

void ZoomDlg::OnDestroy()
{
    m_model.RemoveHandler(m_handlerId);                 // 画面モデルは、ダイアログより長く生きる。閉じるときに、必ず解除する
    CDialog::OnDestroy();
}

void ZoomDlg::OnCancel() { DestroyWindow(); }           // モードレスは、EndDialog ではなく、DestroyWindow
void ZoomDlg::OnOK() {}                                 // Enter で、閉じない

void ZoomDlg::PostNcDestroy()
{
    CDialog::PostNcDestroy();
    if (m_onClosed) m_onClosed();                       // 持ち主に、閉じたことを知らせる (ポインターを、空にさせる)
    delete this;                                        // new で作ったので、自分で破棄する
}

// edit に打ったとき。画面モデルへ渡す。正しければ、ここで、すぐ反映される
void ZoomDlg::OnZoomEditChanged()
{
    if (m_updating) return;
    m_updating = true;
    UpdateData(TRUE);                                   // DDX: コントロール → メンバー (読むだけ)
    m_model.SetZoomText(ToWString(m_zoomText));
    ShowSlider(m_model.GetZoom());                      // スライダーは、反映済みの倍率に合わせる (不正な入力では、動かない)
    RefreshOutputs();
    m_updating = false;
}

// スライダーを動かしたとき。操作された側 (スライダー) の値を、画面モデルへ渡す
void ZoomDlg::OnHScroll(UINT code, UINT pos, CScrollBar* bar)
{
    CDialog::OnHScroll(code, pos, bar);
    if (m_updating) return;
    m_updating = true;
    m_model.SetZoomText(std::to_wstring(m_zoomSlider.GetPos()));
    SyncFromModel();                                    // edit は、文字が違うときだけ書き換わる
    m_updating = false;
}

void ZoomDlg::OnReset() { m_model.Reset(); }            // 操作を渡すだけ。結果は、通知 (OnModelChanged) で映る

// 入力欄の変更への反応ではない通知。画面モデルが、ダイアログの外 (メインのビューなど) や、Reset で変わったとき
void ZoomDlg::OnModelChanged()
{
    if (m_updating) return;                             // 自分の入力で起きた通知は、無視する
    m_updating = true;
    SyncFromModel();
    m_updating = false;
}

void ZoomDlg::SyncFromModel()                           // 画面モデル → メンバー → コントロール
{
    m_zoomText = ToCString(m_model.GetZoomText());
    UpdateData(FALSE);                                  // DDX。同じ文字なら、書き換えない
    ShowSlider(m_model.GetZoom());
    RefreshOutputs();
}

void ZoomDlg::ShowSlider(int zoom)
{
    if (m_zoomSlider.GetPos() != zoom) m_zoomSlider.SetPos(zoom);   // 違うときだけ書く
}

void ZoomDlg::RefreshOutputs()                          // 出力のコントロールだけ。誤りは、赤文字の static (View の選択)
{
    CString errorText;
    for (const auto& error : m_model.Validate()) { errorText = ToCString(error.message); break; }
    SetDlgItemText(IDC_ZOOM_ERROR_TEXT, errorText);
    GetDlgItem(IDC_ZOOM_RESET_BUTTON)->EnableWindow(m_model.CanReset());
}

BEGIN_MESSAGE_MAP(ZoomDlg, CDialog)
    ON_WM_DESTROY()
    ON_WM_CTLCOLOR()                                    // 誤りの赤字 (OnCtlColor は 4.3 と同じ形。対象は IDC_ZOOM_ERROR_TEXT)
    ON_WM_HSCROLL()
    ON_EN_CHANGE(IDC_ZOOM_EDIT, &ZoomDlg::OnZoomEditChanged)
    ON_BN_CLICKED(IDC_ZOOM_RESET_BUTTON, &ZoomDlg::OnReset)
END_MESSAGE_MAP()
```

モーダル (4.3) との違いは、3 つである。

- **画面モデルが、ダイアログの外から変わる。** そのため、`OnModelChanged` が、入力欄 (と、スライダー) を書き換える。自分の入力で起きた通知は、`m_updating` で無視する。
- **`Commit` も OK もない。** `OnOK` は何もせず、`OnCancel` (Esc、閉じるボタン) が `DestroyWindow` する。
- **`OnDestroy` で `RemoveHandler`、`PostNcDestroy` で持ち主に知らせて `delete this`。** 画面モデルは、ダイアログより長く生きる。解除を忘れると、閉じたあとの通知で、破棄されたダイアログを呼ぶ。

誤りの見せ方は、ここでは、赤文字の static にした (View の選択。4.3 の「誤りの見せ方は、View が選ぶ」)。入力のたびに反映するので、メッセージボックスは向かない (打つたびに出てしまう)。

#### ダイアログの配置 (UI ガイドライン)

このダイアログは、**設定を即時に反映する画面**なので、OK やキャンセルのボタンを置かない (UI-CTL-010・014)。代わりに、次のようにする。

- **変更が反映されたことを、画面上で分かるようにする** (UI-CTL-014)。メインのビューが、倍率の変更で、すぐ描き直される。
- **閉じる操作は、反映済みの変更を取り消さない** (UI-CTL-014)。`OnCancel` (Esc、閉じるボタン) は、`DestroyWindow` するだけで、倍率を戻さない。
- **既定値に戻す手段を置く** (UI-CTL-014)。「100%」ボタン (`Reset`) が、これに当たる。
- 「閉じる」ボタンを置くときは、標準ボタンと同じく、ウィンドウ下端の行末側に置く (UI-LAY-006 の考え方)。「100%」のような、この画面固有のボタンは、閉じるボタンと混ぜず、操作の対象の近くに置く。
- Esc、右上の閉じる操作、「閉じる」ボタンの動作は、同じ (閉じるだけ) にして、食い違わせない (UI-CTL-011)。

#### 持ち主 (メインのフレーム) とビュー

```cpp
// フレーム: 画面モデルを持ち、ダイアログを開く
void CMainFrame::OnViewZoom()                           // メニュー「倍率...」
{
    if (m_zoomDlg)                                      // すでに開いていれば、前面に出すだけ (2 つは開かない)
    {
        m_zoomDlg->ShowWindow(SW_SHOW);
        m_zoomDlg->SetFocus();
        return;
    }
    m_zoomDlg = new ZoomDlg(m_zoomModel, [this] { m_zoomDlg = nullptr; }, this);
    m_zoomDlg->Create(ZoomDlg::IDD, this);              // モードレスで作る
    m_zoomDlg->ShowWindow(SW_SHOW);
}

// ビュー: 画面モデルの倍率で描く。ダイアログが、開いていても閉じていても、同じ
m_handlerId = m_zoomModel.AddHandler([this](int property)
{
    if (property == static_cast<int>(md::ZoomProperty::Zoom) || property == static_cast<int>(md::ZoomProperty::All))
        Invalidate();                                   // 倍率が変わったときだけ、描き直す
});
```

メインのビューのマウスホイールの操作や、メニューの「100%」も、同じ画面モデル (`SetZoomText` / `Reset`) を呼べばよい。ダイアログが開いていれば、`OnModelChanged` が、edit とスライダーを更新する。

#### 単体テスト

画面モデルは、ダイアログもビューも知らないので、反映の規則を、画面なしで確かめられる。

```cpp
TEST(ZoomScreenModelTest, SetZoomText_Valid_AppliesImmediately)
{
    ZoomScreenModel model;
    model.SetZoomText(L"150");

    EXPECT_EQ(model.GetZoom(), 150);                         // すぐ反映される
    EXPECT_TRUE(model.Validate().empty());
}

TEST(ZoomScreenModelTest, SetZoomText_Invalid_DoesNotApplyAndReturnsAnError)
{
    ZoomScreenModel model;
    model.SetZoomText(L"150");                               // 直前の、正しい値

    for (const std::wstring text : { L"abc", L"10", L"401", L"99999999999" })
    {
        model.SetZoomText(text);

        EXPECT_EQ(model.GetZoom(), 150);                     // 反映されず、直前の値のまま
        EXPECT_EQ(model.Validate().size(), 1u);
        EXPECT_EQ(model.GetZoomText(), text);                // 入力欄の文字は、打ったまま
    }
}

TEST(ZoomScreenModelTest, SetZoomText_Empty_HasNoErrorAndDoesNotApply)
{
    ZoomScreenModel model;
    model.SetZoomText(L"150");
    model.SetZoomText(L"");

    EXPECT_TRUE(model.Validate().empty());
    EXPECT_EQ(model.GetZoom(), 150);
}

TEST(ZoomScreenModelTest, SetZoomText_Valid_NotifiesZoom)
{
    ZoomScreenModel model;
    std::vector<int> received;
    model.AddHandler([&received](int property) { received.push_back(property); });

    model.SetZoomText(L"150");

    // 入力欄・検査・反映済みの倍率。メインのビューは、Zoom だけを見て、描き直す
    const std::vector<int> expected{ static_cast<int>(ZoomProperty::ZoomText), static_cast<int>(ZoomProperty::IsValid),
                                     static_cast<int>(ZoomProperty::Zoom) };
    EXPECT_EQ(received, expected);
}

TEST(ZoomScreenModelTest, SetZoomText_Invalid_DoesNotNotifyZoom)
{
    ZoomScreenModel model;
    std::vector<int> received;
    model.AddHandler([&received](int property) { received.push_back(property); });

    model.SetZoomText(L"abc");

    EXPECT_EQ(std::ranges::count(received, static_cast<int>(ZoomProperty::Zoom)), 0);   // ビューは、描き直さない
}

TEST(ZoomScreenModelTest, Reset_AfterZoom_RestoresDefaultAndNotifiesAllOnce)
{
    ZoomScreenModel model;
    model.SetZoomText(L"150");
    std::vector<int> received;
    model.AddHandler([&received](int property) { received.push_back(property); });

    model.Reset();

    EXPECT_EQ(model.GetZoom(), 100);
    EXPECT_EQ(model.GetZoomText(), L"100");
    EXPECT_FALSE(model.CanReset());
    ASSERT_EQ(received.size(), 1u);
    EXPECT_EQ(received[0], static_cast<int>(ZoomProperty::All));
}
```

#### 実機で確かめること

| 操作 | 期待 |
|---|---|
| 倍率に `150` を打つ | メインのビューが、打った時点で、150% で描き直される。スライダーが動く |
| `abc` や `401` を打つ | 赤文字の誤り。**ビューは変わらず**、直前の倍率のまま。スライダーも動かない |
| 全部消す | 誤りは出ず、ビューも変わらない |
| スライダーを動かす | ビューが、ドラッグ中に追従する。edit の数字が更新される。**Window メッセージが暴れず、値が乱れない** |
| 「100%」ボタン (`Reset`) | edit・スライダー・ビューが、100 になる。ボタンが無効になる |
| ダイアログを開いたまま、メインのビューで倍率を変える (ホイールなど) | ダイアログの edit とスライダーが、追従する。**書き戻しの連鎖が起きない** |
| メニューを 2 回選ぶ | ダイアログが、2 つ開かない (前面に出るだけ) |
| Esc で閉じる、閉じるボタンで閉じる | 閉じる。そのあとで、メインのビューの倍率を変えても、落ちない (`RemoveHandler` ができている) |
| Enter を押す | 閉じない |
| 閉じて、もう一度開く | 現在の倍率が、edit とスライダーに出ている |
| ダイアログを開いたまま、メインのフレームを閉じる | 落ちない (子のダイアログが、いっしょに破棄される) |

WinForms でも、同じ考え方である (`Form.Show(owner)`、画面モデルを持ち主が持ち、`DataBindings` で結ぶ。閉じるときに `DataBindings` を解除する)。

## 5. 二つを並べて比べる

| | WinForms | MFC |
|---|---|---|
| 画面モデルの名前 | `OrderScreenModel` / `IOrderScreenModel` | `OrderScreenModel` / `OrderScreenModelInterface` |
| 状態の書き方 | プロパティ (`ProductName { get; set; }`) | `GetProductName()` / `SetProductName()` |
| 実行可否 | プロパティ (`CanCommit`) | `const` のメソッド (`CanCommit()`) |
| 検査 | `Validate()` → `IReadOnlyList<ValidationResult>` | `Validate()` → `ValidationResult` (`std::vector<ValidationError>`) |
| 誤りの対象の欄 | `MemberNames` (欄の名前の文字列。複数なら、欄にまたがる) | `properties` (`OrderProperty` の列挙を `int` にしたもの。複数なら、欄にまたがる) |
| 確定 | `Commit()` → `bool` | `Commit()` → `bool` |
| 変更の通知 | `PropertyChanged` (変わった値ごと。名前なし = 全部) | `Observable` の `Raise` (変わった値ごと。`All` = 全部) |
| 通知の受け取り | `PropertyChanged +=` (解除は不要) | `AddHandler` / `RemoveHandler` (`OnDestroy` で解除) |
| 文字列の型 | `string` | `std::wstring` (MFC の境目で `CString` と変換) |
| 画面への反映 | `DataBindings` で、コントロールとプロパティを 1 行ずつ結ぶ (更新は WinForms) | 入力欄: `UpdateData(FALSE)` (DDX。開いたときと、画面モデルが自分で値を変えたときだけ)。出力のコントロール: `RefreshOutputs` (入力のたびに、違うときだけ書く) |
| 画面からの入力 | `DataBindings` が、打つたびにプロパティへ代入 (入力欄のイベントは、書かない) | `EN_CHANGE` と OK のとき、`UpdateData(TRUE)` (DDX。`CString` のメンバー) → `SaveToModel` |
| OK ボタン | `OkButton_Click` で `Commit()` を呼び、`true` なら `DialogResult = OK` | `OnOK` を置き換え、`Commit()` が `true` なら `EndDialog(IDOK)` (`CDialog::OnOK()` は、呼ばない) |
| 誤りの見せ方 | View が選ぶ。例: `ErrorText` を、ラベルに結ぶ (メッセージボックスでもよい) | View が選ぶ。例: ダイアログ内の赤文字の static、または、メッセージボックス + 先頭の誤りの欄にフォーカス (DDV と同じ見せ方。DDV は使わない) |
| 型変換の失敗 | 起きない (`string` で受ける) | 起きない (`CString` で受ける。型付きの `DDX_Text` は、使わない) |
| 再入・連動の防止 | `Binding` が行う | `m_updating` の旗 (初期値は true) と、入力欄を通知から書き戻さないこと、出力は比べてから代入 (`ShowText`) |

**共通しているのは、「画面モデルが状態と規則を持ち、画面は映して、操作を渡すだけ」という分担と、「画面は、変わった値のコントロールだけを、違うときだけ更新する」という流れである。** 違うのは、画面モデルと画面をつなぐ道具だけである (WinForms は `DataBindings`、MFC は標準の DDX)。

## 6. よくある間違い

- **Form に規則を書く。** 「数量が 99 を超えたら赤くする」を `TextChanged` に書くと、単体テストで確かめられない。`Validate()` に書き、Form は、結果を表示するだけにする。
- **規則を、2 か所に書く。** `Validate()` と、`CanCommit` の中の `if` に、同じ条件を書くと、片方だけ直して食い違う。`CanCommit` は、`IsValid` (= `Validate()` の結果) を使い、足すのは「入力済みか」だけにする。
- **未入力を、誤りとして返す。** 画面を開いた直後から、赤字の誤りが出る (利用者は、まだ何もしていない)。未入力は、`Validate()` の誤りにせず、`CanCommit` で、確定させないだけにする。
- **`Validate()` の中で、状態を変える。** `Validate()` は、何度呼んでも同じ結果で、何も変えない。変えると、画面が呼ぶたびに、状態が動く。
- **通知のたびに、全部のコントロールを書き換える。** 変わっていないコントロールにも、再描画と `EN_CHANGE` などの Window メッセージが出る。スピンボタンやスライダーと edit のような連動するコントロールでは、書き換えが書き換えを呼んで、値が乱れる。変わった値のコントロールだけを、違うときだけ更新する。
- **通知を出し忘れる。** 状態を変えても、通知がないと、画面が変わらない。入力欄の setter は、値を入れ替える 1 か所 (`Update`) にまとめ、その中で、変えた欄と、そこから決まる値 (小計・`IsValid` など) を、必ず通知する。
- **画面モデルで、画面の型を使う。** `MessageBox.Show` や `CWnd` を呼ぶと、単体テストが、画面なしで動かなくなる。ダイアログを開く、画面を遷移するなどの、WinForms の型がないと書けない処理は、Presenter (WinForms の任意の層) に置く。
- **MFC で `RemoveHandler` を忘れる。** ダイアログを閉じたあとに、通知が来て落ちる。
- **MFC で `m_updating` を忘れる。** `SetDlgItemText` が `EN_CHANGE` を起こし、値が画面モデルへ戻って、入力が乱れる。初期値を `true` にして、`OnInitDialog` の終わりで `false` にすることも、忘れない (`CDialog::OnInitDialog` の `UpdateData(FALSE)` の間の通知を止めるため)。
- **MFC で、DDV や、型付きのメンバーの `DDX_Text` を使う。** 失敗すると、MFC がメッセージボックスを出し、`UpdateData` が失敗する。画面モデルの検査と誤りの表示から外れ、値も画面モデルに届かない。`EN_CHANGE` で `UpdateData(TRUE)` を呼ぶ画面では、打つたびに出る。検査は `Validate()`、入力は `CString` のメンバーで受ける。
- **MFC で、入力欄を通知から書き戻す。** 入力のたびに入力欄を書き換えると、`EN_CHANGE` の連鎖と、連動するコントロール (スピンやスライダー) の乱れが起きる。通知から書くのは出力のコントロールだけ。入力欄を書き戻すのは、画面モデルが自分で値を変えたときだけ。
- **MFC の `OnOK` で `CDialog::OnOK()` を呼ぶ。** 中でもう一度 `UpdateData(TRUE)` が走る。`EndDialog(IDOK)` で閉じる。
- **別のスレッドから画面モデルを呼ぶ。** 画面モデルは、UI スレッドからだけ呼ぶ。別のスレッドの結果は、UI スレッドへ戻してから、画面モデルに渡す。
- **画面モデルを作らない。** 単純な画面でも、画面モデルは置く (例外は、MFC の SDI・MDI のメインのビューだけ)。薄くなるのは、かまわない。

## 7. 新しい画面を足す手順

1. 利用者がやりたいことを、1〜3 行で書く。
2. 前の 2 節の 5 つ (状態・操作・実行可否・検査・通知) を、画面モデルのインターフェースとして書き出す。入力欄の状態は、利用者が打つ形 (文字列) で持つ。
3. **画面モデルの単体テストを先に書く (Red)。** `new` して、値を設定して、`Validate()` の結果や、操作のあとの状態を確かめる。
4. 画面モデルを実装して通す (Green)。規則は `Validate()` に書き、`IsValid`・`CanXxx`・操作は、それを使う。リポジトリ (データの出し入れ) が要るなら、インターフェースで受け取り、テストでは、メモリ上の偽物を渡す。
5. Form / ダイアログを作る。WinForms は、コントロールと画面モデルの値の対応を、`DataBindings` で 1 行ずつ宣言する。MFC は、`DoDataExchange` に `DDX_Text` (`CString`) と `DDX_Control` を書き (DDV は書かない)、`LoadFromModel` / `SaveToModel` / `RefreshOutputs` を作る。どちらも、変わった値のコントロールだけを、違うときだけ更新する。
6. 入口 (ダイアログを開く側) で、画面モデルを作って、Form / ダイアログに結ぶ。

画面の配置 (ボタンの位置、既定のボタン、Tab 順) は、手順 5 で、`ui-design-review` のガイドラインに従って作り、作ったあとに、静的検査と付録 F のチェックリストで、レビューする。

作業の途中で、「Form の中で、足りない値を補いたい」と感じたら、画面モデルに足りないものがある印である。Form の中で補わず、画面モデルに足してから (3 に戻って、テストから) 進める。

## 8. 関連する文書

- `docs/UI-MODEL-GUIDE.md`: 設計の記録 (決定の経緯と、細かい規則。Fake の画面モデル、契約テスト、国際化の方針など)
- `skills/ui-design-review/references/UI-Design-Guidelines.md`: UI デザインガイドライン (ボタンの配置、既定のボタン、Tab 順、ウィンドウの種類など)
- `rules/winforms-view-model.md`: WinForms の規約
- `rules/mfc-cpp.md`: MFC の規約
- `docs/MIGRATION-SCREEN-MODEL.md`: 旧 Presenter 構成から、画面モデルへ移す手順
- `/new-solution` が生成するサンプル (名前を入れると挨拶が出る画面) も、同じ構造である。ただし、WinForms のサンプルは、プロパティごとに通知を出している (個別のバインドにも使える形)。この文書の例と見比べるとよい。
