# wpf-check の検査の一覧と、直し方

`SKILL.md` から分けた表。出力に出たコードの行だけ読む: `grep "^| BND001 " <このSkillのフォルダ>/references/checks.md`。

| コード | 重大度 | 内容 | 直し方 |
|---|---|---|---|
| BND001 | error | `{Binding}` のパスが、DataContext の型にない。メソッド・非 public・static のプロパティの場合は、その旨が出る | 綴りを直す (「もしかして」を見る)。**ViewModel 側に足すのが、正しいとは限らない** (XAML の綴りの誤りのことが多い)。メソッドには、`ICommand` のプロパティ (`[RelayCommand]` なら `○○Command`) を足す。 |
| BND002 | error | public **フィールド**にバインドしている | `{ get; set; }` のプロパティにする (WPF は、フィールドをバインドできない)。 |
| BND003 | error / warning | 読み取り専用のプロパティに TwoWay でバインドしている。setter なしなら、明示の `Mode=TwoWay` も、`TextBox.Text` などの既定が TwoWay の項目も error (実機で、起動時の例外を確認)。setter が public でない場合は warning | `Mode=OneWay` にする、または setter を足す。**実行時に `InvalidOperationException`。** |
| BND004 | warning | ViewModel が `INotifyPropertyChanged` を実装していない | `ObservableObject` (CommunityToolkit.Mvvm) などを基底にし、`SetProperty` / `[ObservableProperty]` を使う。**値を変えても、画面が更新されない。** |
| BND900 | info | DataContext の型を、解決できない / 基底クラスが外部で、メンバーを知れない | 何もしない (検査を、省略したという印)。 |
| CMD001 | warning | `Command` に、`ICommand` でない型のプロパティをバインドしている | `ICommand` (`RelayCommand` など) のプロパティにする。 |
| RES001 | error / warning | `StaticResource` のキーが、どこにも定義されていない。**外部の辞書 (NuGet のテーマなど) があると、確実ではないので warning** | キーの綴りを直す、または辞書に足す。**起動時に `XamlParseException`。** |
| RES002 | error | `StaticResource` が、同じ辞書の、後ろで定義されたキーを参照している | 定義の順序を直す (参照される側を、先に)。または `DynamicResource` にする。**起動時に `InvalidOperationException` (実機で確認)。** |
| RES003 | error | 同じ辞書に、同じ `x:Key` が、複数ある | キーを変える。**読み込み時に例外。** |
| RES004 | warning | `DynamicResource` のキーが、どこにも定義されていない | キーの綴りを直す。**例外にならず、黙って既定値になる。** |
| RES005 | error | `MergedDictionaries` の `Source` が、プロジェクト内に見つからない | パスを直す (ファイルの移動・改名のあとに多い)。**読み込み時に例外。** |
| CNV001 | error | `Converter` に、`IValueConverter` / `IMultiValueConverter` を実装していないクラスを指定している | クラスにインターフェースを実装する。 |
| UI001 | error | code-behind のコンストラクターが、`InitializeComponent()` を呼んでいない | コンストラクターで、呼ぶ。**画面が、空になる (例外も出ない)。** |
| APP001 | error | `App.xaml` の `StartupUri` の XAML が、プロジェクト内に見つからない | パスを直す。**起動時に例外。** |
| LAY001 | error | ロジック層・データ層が、WPF に依存している (**プロジェクトの `UseWPF` / `-windows` は、ViewModel 層も対象**。ViewModel のソースの WPF の型は LAY002) (`UseWPF`、`-windows` の TargetFramework、`System.Windows` の名前空間、`MessageBox` など) | UI の処理を、ViewModel / View に移す。ロジックは、`net8.0` などの、Windows 非依存にする。 |
| LAY002 | warning | ViewModel が、View の型を使っている (`MessageBox.Show` / `OpenFileDialog` / `SaveFileDialog` / `Clipboard` / `.ShowDialog()` / `Application.Current` / `new XxxWindow(...)` / `System.Windows.Controls` / `...Views` の名前空間など) | `IDialogService` などの、抽象に分ける (テストしにくい。MSTest は、STA スレッドも `Application` もない)。 |
| LAY003 | error | プロジェクト参照の向きが、層 (View → ViewModel → ロジック → データ) に反する。**`Presentation` / `Application` / `Domain` / `Infrastructure` の名前のプロジェクトは、標準の依存** (Presentation → Application → Domain、Infrastructure → Application / Domain。Domain は、何も参照しない) | 参照を逆にするか、共通部分を下の層に移す。 |
| LAY004 | warning | **View (code-behind。`*.xaml.cs`。`App.xaml.cs` は対象外)** が、リポジトリ (型名が `Repository` で終わる) を、直接参照している | ViewModel を通す (組み立ては、`App.xaml.cs`)。 |
| DI001 | warning | ViewModel 内で、`new XxxService()` / `new XxxRepository()` (`Client` `Provider` `Gateway` も) を生成している | コンストラクターで、インターフェースを受け取る (組み立ては、`App.xaml.cs`)。 |
| ASY001 | warning | `.Result` / `.Wait()` / `GetAwaiter().GetResult()` で、非同期処理を同期的に待っている | `await` にする (UI スレッドのデッドロックの恐れ)。 |
| ASY002 | warning | イベントハンドラ (引数に `sender` または `EventArgs`) 以外の `async void` | `Task` を返す。 |
| EXC001 | warning | 空の `catch` (コメントだけの `catch` を含む) | ログを書くか、再スローする。 |
| EXC002 | warning | `catch (Exception ex) { throw ex; }` | `throw;` にする (スタックトレースを保つ)。 |
| NAM001 | warning | `bool` のプロパティ・フィールドに、`Flag` / `Status` / `Check` という名前を付けている | `IsXxx` / `HasXxx` / `CanXxx` にする。 |
| UI003 | warning | `UserControl` が、`DataContext="{Binding RelativeSource={RelativeSource Self}}"` で、自分自身を `DataContext` にしている | 依存関係プロパティで、値を受け取る。 |
| UI004 | warning | UI テストのプロジェクト (`*.UITests`) があるとき、`CheckBox` / `ToggleButton` / `RadioButton` を、`Click` だけで受けている (`Checked` / `Unchecked` / `Command` がない) | **UIA の `Toggle` (UI テスト・支援技術) は、`Click` を起こさず、`Checked` / `Unchecked` だけを起こす** (実機で確認)。`Checked` / `Unchecked` (または、バインディング) で受ける。 |
| XAML001 | info | XAML を、XML として解析できなかった | ビルドが、詳しいエラーを出す。そのファイルは、検査から外れている。 |
