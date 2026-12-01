# 3層 + DLL 単位のテスト: ソリューションの構成と規約

`cpp-test-first` が前提にする、ソリューションの構成。プロジェクトを新しく作る (ユーザーが了承した) ときと、
既存の構成が規約に合っているかを確認するときに読む。**ここに書いていることを、ユーザーの了承なしに、既存プロジェクトへ適用しない。**

## 構成

```
UI (MFC exe)  ──▶  ロジック DLL  ──▶  データ DLL (のインターフェース)
                       ▲                     ▲
                 ロジックのテスト exe     データのテスト exe
```

| プロジェクト | 種類 | MFC | 参照するもの |
|---|---|---|---|
| UI (MFC アプリ) | exe | 使う (共有 DLL) | ロジック DLL、データ DLL |
| ロジック DLL | **MFC 拡張 DLL** | 使う (共有 DLL) | データ DLL の**ヘッダ** (インターフェースだけ。リンクはしない) |
| データ DLL | **MFC 拡張 DLL** | 使う (共有 DLL) | なし |
| ロジックのテスト | exe (GoogleTest) | 使う (共有 DLL) | ロジック DLL (プロジェクト参照) |
| データのテスト | exe (GoogleTest) | 使う (共有 DLL) | データ DLL (プロジェクト参照) |

- **ロジック DLL は、データ層の実装を知らない。** データ層の**インターフェース** (純粋仮想クラス。ヘッダだけ) にだけ依存する。
  実装は、UI 層が組み立てて、ロジックに渡す。これで、ロジックのテストで、データ層をフェイクに差し替えられる。
- **テストは、DLL 単位。** DLL 1 つに、テスト exe 1 つ。名前は、`<DLL名>Test` (ウォッチャーの既定の検出パターン `(Test|Tests)\.exe$` に合わせる)。
- UI 層にテストは作らない。

**`/new-solution` と `add_layer.py` は、メインが MFC のとき、層の既定の種類を MFC 拡張 DLL (`mfc-ext-dll`) にする** (v2.116.0)。標準 DLL (`--layer-kind mfc-std-dll`)・通常の DLL (`--layer-kind dll`) は、明示して指定する。

### なぜ MFC 拡張 DLL なのか
ロジック層・データ層で `CPoint` / `CObject` / `CArchive` など MFC の型やシリアライズ (`DECLARE_SERIAL` / `IMPLEMENT_SERIAL`) を扱う場合、各プロジェクトが MFC を個別に静的リンクすると、`CObject` 派生クラスの RTTI (`CRuntimeClass`) やモジュール状態が、DLL 境界をまたいで共有されず、実行時に不正な動作やクラッシュの原因になる。
**MFC 拡張 DLL (MFC Extension DLL)** として作ることで、EXE (UI) と各 DLL が、同一の共有 MFC ランタイム (`mfc1xxu.dll` など) を使い、`CObject` 派生クラスのやり取り (生成・シリアライズ・型情報) が、プロジェクトをまたいでも正しく動く。
MFC を使わない、純粋な計算・ロジックだけの DLL を作る場合は、この節は適用しない (従来どおり、通常の DLL でよい)。この構成を採るかどうかは、**仕様で MFC 型をロジック/データ層に持ち込むと決めたときだけ**、ユーザーの了承を得て選ぶ。

**ダイアログ・画面が使うデータの構造体・クラス** (入力値のまとめ、ダイアログが返す結果など) は、**基本は、ロジック DLL** に置く (MFC の型を使わない)。**ダイアログの動作と、べったり結びつくとき (`CDialog` の部品の状態に強く依存するとき) だけ、UI (MFC の exe) 側に置く。** データ DLL (データベース・API の違いを隠す、リポジトリ的なもの = Model) には、置かない。

**ダイアログには、画面モデル (`<画面名>ScreenModel`) を置く (必須。例外なし。`rules/mfc-cpp.md`)。ダイアログは、コンストラクターの引数 (参照) で、画面モデルのインターフェース (`<画面名>ScreenModelInterface`) を受け取り、`DoDataExchange` で、画面と出し入れする** (`CString` と `std::wstring` の変換は、UI 側。上のデータのクラスは、画面モデルが公開する値のまとまり)。**規則 (`Validate()` / `IsValid()` など) は、画面モデル (とデータのクラス) に置き、ロジックのテスト exe (GoogleTest) で確かめる。`CDialog` 派生クラスには、業務の規則を書かない。** **モーダルなダイアログは、確定 (OK) するまで、渡されたデータを変更しない。** 入力中の検査は、一時的なデータ (または生の文字列) で行い、OK のときに、書き戻す (キャンセル・× では、渡されたデータが、そのまま残る)。 **モードレスなウィンドウは、OK がないので、持っているデータ (コピーでなく、共有するデータそのもの) を、入力のたびに、すぐ更新する。** 変更は、通知する (WPF は `INotifyPropertyChanged`、WinForms はイベント、MFC は `UpdateAllViews` かメッセージ)。メインなど、ほかの画面も、すぐ追従する (逆向きも)。入力の途中の検査は、不正な値を、反映せず、エラーを示す (勝手に元に戻さない)。閉じても、変更は、取り消さない。「開く」を押し直したときは、すでにあるウィンドウを前面に出す (単一インスタンス)。メインを閉じると、閉じる。データと規則は、ロジック層に置く (共有するデータは、変更通知を持つクラス)。

**MFC のモードレス (`CDialog::Create`) の落とし穴:** (1) **`OnOK` は何もしない、`OnCancel` は `DestroyWindow()`** にする (既定の `OnOK` / `OnCancel` は `EndDialog` を呼び、モードレスでは不正。Enter で、閉じてしまう)。(2) **`PostNcDestroy` で、共有データへの登録を解除し、メインが持つポインタを `nullptr` に戻し、`delete this`** する (登録を解除しないと、閉じたあとの通知で、壊れたポインタを呼ぶ。`nullptr` に戻さないと、「開く」を押し直したとき、前面に出す経路に入って、新しく開かない)。(3) **単一インスタンスは、ポインタが `nullptr` でなければ、`SetForegroundWindow` で前面に出す。** 共有データは、ロジック DLL のクラス (`LOGICLAYER_API`) で、変更は `std::function` で通知し、同じ値は通知しない (ループ防止)。

## 規約 (vcxproj)

1. **出力先を、全プロジェクトで同じにする:** `$(SolutionDir)$(Platform)\$(Configuration)\`
   - ウォッチャーは、`<ソリューション>\<Platform>\<Configuration>\` の `*Test.exe` を探して実行する。
   - 実行時に、DLL がテスト exe と同じフォルダにないと、起動に失敗する。出力先をそろえれば、自然に満たされる。
   - ソリューション直下の `Directory.Build.props` で、`OutDir` / `IntDir` を設定するのが、簡単。`IntDir` は、プロジェクトごとに分ける (`$(SolutionDir)obj\$(ProjectName)\...`)。
2. **DLL の公開マクロ:** DLL ごとに `<Name>Api.h` を持つ (**MFC 拡張 DLL (`--kind mfc-ext-dll`) だけ、`<Name>.h`** (v2.113.0。標準 DLL・通常の DLL は `<Name>Api.h` のまま))。
   ```cpp
   #ifdef LOGICLAYER_EXPORTS
   #define LOGICLAYER_API __declspec(dllexport)
   #else
   #define LOGICLAYER_API __declspec(dllimport)
   #endif
   #pragma warning(disable : 4251)   // 公開クラスの std:: メンバの警告。同じコンパイラ・CRT でビルドする前提で抑止
   #pragma warning(disable : 4275)   // 公開クラスが、DLL インターフェースでない基底 (純粋仮想のインターフェース) を継承する警告。データを持たない基底なので抑止
   ```
   - DLL のプロジェクトに、プリプロセッサ定義 `LOGICLAYER_EXPORTS` を追加する。**テスト exe や UI には、定義しない** (インポート側になる)。
   - 公開するクラスに、`class LOGICLAYER_API Foo` と書く。
   - **インターフェース (純粋仮想クラス) には、`LOGICLAYER_API` を付けない** (ヘッダだけで完結する。別の DLL が実装するとき、`dllimport` が絡むのを避ける)。**インターフェースと Fake を同じ DLL に置くと、警告 C4275 が出るが、上の `Api.h` の `#pragma warning(disable : 4275)` で抑止する** (データを持たない基底なので、実害はない)。既存のプロジェクトで出たら、`Api.h` に 1 行足す。
   - **MFC 拡張 DLL の場合:** `CObject` 派生クラス (シリアライズ対象など) は、上記の `__declspec` マクロの代わりに、MFC の拡張 DLL 用マクロ `AFX_EXT_CLASS` を使う (`class AFX_EXT_CLASS Foo : public CObject`)。`CObject` を継承しない、純粋な値クラスや関数には、従来どおり `<Name>_API` を使ってよい (混在可)。
   - **CObject 派生のクラスは、名前空間に入れない** (`mfc-cpp.md`。MFC のマクロが、名前空間つきの名前を扱えない)。CObject 派生でないクラス・関数は、名前空間に入れてよい。`DECLARE_DYNAMIC` などを書く (`mfc-check` の NSP001 / DEC001)。
2.5. **MFC 拡張 DLL のプロジェクト設定 (MFC 型を使う DLL のときだけ):**
   - `<ConfigurationType>DynamicLibrary</ConfigurationType>` のまま、`<UseOfMfc>Dynamic</UseOfMfc>` を追加する (静的リンクではなく、**共有 DLL** にすること。プロジェクトをまたいだ `CObject` のやり取りに必要)。
   - プリプロセッサ定義に `_AFXDLL` と `_AFXEXT` を追加する。**`_USRDLL` は付けない (通常の DLL の印であり、`_AFXEXT` と同時に定義すると、MFC のスタブライブラリ (`mfcs1xx(u)(d).lib`) が提供する既定の `DllMain` と、拡張 DLL 用に書く `DllMain` が衝突し、`LNK2005` (二重定義) になる)。**
   - **`PrecompiledHeader` を `Use` にし、`pch.h`/`pch.cpp` 経由で `<afxwin.h>` を読み込む (`NotUsing` のまま生の `#include <afxwin.h>` を直接コンパイルすると、拡張 DLL 用のヘッダ (`afxdllx.h`) が正しく解決できず、原因の分かりにくいコンパイルエラーになることがある)。** `add_layer.py` が生成する既定は `NotUsing` なので、MFC 拡張 DLL にする場合は、ここも手動で変更する。
   - DLL のエントリポイント (`.cpp`) に、拡張 DLL の定型コード (`static AFX_EXTENSION_MODULE` と、`DllMain` 内の `AFX_MANAGE_STATE` / `AfxInitExtensionModule`) を書く。これを忘れると、実行時にモジュール状態が壊れ、クラッシュや `CRuntimeClass` の不整合につながる。
   - **新しく作るファイル (`pch.h`、`DllMain` の `.cpp` など) は、既存ファイルと同じ UTF-8 BOM + CRLF で保存する。** BOM なし・LF のまま日本語コメントを含めると、MFC のヘッダを巻き込んだコンパイルで、無関係に見える箇所 (`afxdllx.h` の内部など) に、原因不明の構文エラーが出ることがある。
3. **テスト exe:** 種類は、コンソール (`SubSystem=Console`) の exe。
   - 対応する DLL への `ProjectReference` (これで、インポートライブラリが、自動でリンクされる)。
   - `AdditionalIncludeDirectories` に、テスト対象の DLL のヘッダのフォルダ (と、ロジック側なら、データ層のインターフェースのフォルダ)。
   - MFC 拡張 DLL を参照するテストの場合: テスト exe 自身も `<UseOfMfc>Dynamic</UseOfMfc>` にする (同じ共有 MFC ランタイムにリンクするため)。MFC を使わない DLL だけを参照するテストは、従来どおり MFC なしでよい。
4. **GoogleTest (既定は vcpkg):** `vcpkg.json` (ソリューション直下) の `gtest`、トリプレット `x64-windows-static-md` (静的ライブラリ + 動的 CRT。`/MD` `/MDd` と合わせる)。
   - テスト exe の `.vcxproj` に、`<PropertyGroup Label="Vcpkg">` (`VcpkgEnableManifest`、`VcpkgTriplet`) がある。ライブラリのインクルードとリンクは、vcpkg の MSBuild 統合が、自動で行う (構成ごとに `debug\lib` / `lib` の `*.lib`)。
   - **`gtest_main` は、自動ではリンクされない** (`lib\manual-link\` にある)。テスト exe ごとに、自前の **`main.cpp`** (`InitGoogleTest` と `RUN_ALL_TESTS`) を置く。このため、出力に「Running main() from ...」の行は出ない。
   - 取得は、ウォッチャー経由 (`package_once.sh "vcpkg baseline" "vcpkg install"`)。`builtin-baseline` で版を固定する。バイナリキャッシュが効くので、2 回目以降は速い。GoogleTest は C++17 以上が必要 (生成するプロジェクトは C++20)。
   - 旧方式 (NuGet `Microsoft.googletest.v140.windesktop.msvcstl.static.rt-dyn` 1.8.1.8: `packages.config` とコピー) は、すでにその方式のソリューションだけ。`gtest_main` がリンクされるので、`main()` は書かない。
5. **ランタイム:** すべてのプロジェクトで、同じ CRT (動的 `/MD` `/MDd`) にそろえる。DLL の境界で `std::string` や `std::vector` を渡すため。
6. **PlatformToolset / C++ 標準 / 文字セット** は、全プロジェクトで同じにする。

## 新しい DLL とテスト exe を、組で作るとき (了承を得た場合)

**同梱の `scripts/add_layer.py` で作る** (手書きしない)。上の規約は、このスクリプトが生成する内容そのもの。**現状の読み取り、承認、`CLAUDE.md` の更新、ビルドとテストでの確認まで、通しで進めるときは、`/add-project`** (`add_layer.py` を呼ぶ入口)。

```bash
python3 <このSkillのフォルダ>/scripts/add_layer.py "$SLN_DIR" DataLayer
python3 <このSkillのフォルダ>/scripts/add_layer.py "$SLN_DIR" LogicLayer --uses DataLayer
python3 <このSkillのフォルダ>/scripts/add_layer.py "$SLN_DIR" DataLayer --tests none        # DLL だけ (テストなし)
python3 <このSkillのフォルダ>/scripts/add_layer.py "$SLN_DIR" DataLayer --tests-only        # すでにある DLL に、テストだけを足す
python3 <このSkillのフォルダ>/scripts/add_layer.py "$SLN_DIR" CoreLib --kind lib            # 静的ライブラリ (公開マクロなし)
```

- **`--tests none|gtest`** (既定 `gtest`): 層とテストは、独立した軸。`none` は、DLL だけ (テスト・GoogleTest は、作らない)。
- **`--tests-only`**: すでにある DLL (または静的ライブラリ) `<Name>` に、`<Name>Test` だけを足す。名前空間と参照は、既存のファイルから読む。
- **`--kind dll|lib|mfc-lib|mfc-ext-dll|mfc-std-dll`** (既定 `dll`): `mfc-lib` は MFC の静的ライブラリ (下の「MFC の静的ライブラリを作るとき」)、`mfc-ext-dll` は MFC 拡張 DLL、`mfc-std-dll` は MFC 標準 DLL (下の「MFC 拡張 DLL を作るとき」「MFC 標準 DLL を作るとき」)。`lib` は静的ライブラリ。公開マクロ (`<Name>Api.h`) は作らず、`<Link>` の設定も出さない。テスト exe は、`ProjectReference` で、ライブラリを、リンクで取り込む (実行時に、DLL を、exe のそばに置く必要もない)。
- **GoogleTest:** テストを作るとき、vcpkg 方式なら、`vcpkg.json` に gtest を入れ、`.gitignore` に `vcpkg_installed/` を足す (ネットワークは使わない。出力: `GTEST_VCPKG`)。旧 NuGet 方式は、v2.31.0 で廃止 (`packages\` に旧方式のテストがあるソリューションでも、新しいテストは vcpkg。出力に `NOTE`)。
- **メインの exe を、保護する:** テストを作るとき、exe で、名前が `Test` / `Tests` で終わるメインのプロジェクト (GoogleTest を使わないもの) に、`<TargetName>$(ProjectName)_Main</TargetName>` を足す。ウォッチャーが、`*Test.exe` を、テストとして実行するため。
- **`--gtest auto|vcpkg|source|nuget`** (既定 `auto`): GoogleTest の入れ方。`vcpkg`: 上の 4.。`source`: `ThirdParty/googletest` のソースを、ソリューション内の静的ライブラリ `gtest` としてビルドする
  (vcpkg が使えないとき。ソースは、ウォッチャー経由で取得する: `/new-solution` の `gtest_once.sh`)。`nuget`: 旧方式 (NuGet のパッケージを、コピーして使う)。
  `auto`: すでに `gtest` プロジェクトがあれば `source`、`packages\` に NuGet の GoogleTest があれば `nuget`、それ以外は `vcpkg`。
  層を足すときは、**すでにあるソリューションと同じ方式**になる (`gtest` プロジェクト・`packages\` の有無で、判定される)。
- 最初のソリューション作成と、この組み合わせの指定は、`/new-solution` (`new_solution.py`) が行う。層の名前・種類 (`--layers logic:OrderLogic` / `--layer-kind lib` / `mfc-ext-dll` / `mfc-std-dll`) も、そちらで指定できる。

- DLL (`<Name>`) と、テスト exe (`<Name>Test`) を作り、`.sln` / `.slnx` に追加する。`--dry-run` で、内容だけを見られる。
- `.vcxproj.filters` も、あわせて生成する。`.h` は「ヘッダー ファイル」、`.cpp` は「ソース ファイル」、`.rc` は「リソース ファイル」フィルターに入れる (フィルター名・GUID は、日本語版 Visual Studio のウィザードが生成するものと同じ)。
  新しいファイルを追加するとき (手順 2.) は、`.vcxproj` だけでなく、この `.filters` にも、同じ対応で追加すること。
- `--uses <別のプロジェクト>`: そのフォルダを、インクルードパスに足す (ヘッダだけを使う。リンクしない)。ロジック DLL がデータ層のインターフェースを使う場合に付ける。
  下の層 (データ) が上の層 (ロジック) を `--uses` すると、何も書かずに終了コード 2 で止まる。`--role data|logic|other` で、この層の役割を渡せる (既定は名前から。`Data` / `Logic` を含めば、その役割)。`--tests-only` とは併用できない。
- 対応は、x64 の Debug / Release だけ。ソリューションに、x86 などの構成があっても、新しいプロジェクトは、そこには対応付けない。
- `.vcxproj` を作り直したいときは、フォルダと、ソリューションへの登録を、ユーザーに確認して消してから、やり直す (スクリプトは、既存を上書きしない)。
- **MFC の静的ライブラリを作るとき: `--kind mfc-lib`** (`new_solution.py` では `--layer-kind mfc-lib`。**メインが MFC のときだけ**。`add_layer.py` は、どのソリューションにも作れるが、使う側が MFC でないと、リンクできない)。MFC の型 (`CString`・`CObject` 派生など) を使う、**DLL にならない** `.lib` (公開マクロ・`dllmain.cpp`・`.def` は、ない)。
  - ライブラリ: `ConfigurationType=StaticLibrary`、**`UseOfMfc=Dynamic`** (共有 MFC。MSBuild が `_AFXDLL` を定義する)、`_LIB`、プリコンパイル済みヘッダー (`pch.h` を Use、`pch.cpp` を Create)、`framework.h` (`afxwin.h`・`afxext.h`)、`targetver.h`。新しい `.cpp` は、先頭で `#include "pch.h"` する。
  - **使う側 (MFC の exe (SDI・MDI・ダイアログ)、MFC 標準 DLL、テスト exe) も、`UseOfMfc=Dynamic` にする** (同じ共有 MFC。違うと、MFC のランタイムが 2 つになる、または `LNK2005` / `LNK2038`。`mfc-check` の LIB001)。テスト exe は、`--tests-only` で後から足すときも、既存のライブラリの `UseOfMfc` を見て、同じにする。
  - **リンクの仕方:** 使う側から、プロジェクト参照 (`/add-project` の `add_reference.py --from <MFC の exe か MFC 標準 DLL> --to <静的ライブラリ>`)。静的ライブラリなので、使う側の exe / DLL に、リンクで取り込まれる (MFC なしの exe からは、断る)。MFC 拡張 DLL (`mfc-ext-dll`) との違い: 拡張 DLL は、別の DLL としてエクスポートする (`AFX_EXT_CLASS`)。`mfc-lib` は、エクスポートせず、使う側に取り込む。
  - **MFC のオブジェクトの受け渡し:** MFC の exe と、静的に取り込んだ `.lib` は、同じモジュールなので、`CString`・`CObject` を、そのまま受け渡せる。**MFC 標準 DLL に取り込んだ場合、その型を、DLL の境界 (エクスポート関数) で、受け渡さない** (標準 DLL の注意と同じ)。
  - **実機で未確認 (TEST-PLAN 2-53):** 生成した一式が、Visual Studio / MSBuild でビルドでき、MFC の exe と MFC 標準 DLL にリンクでき、テスト exe が実行できること。
- **MFC 拡張 DLL を作るとき: `--kind mfc-ext-dll`** (`new_solution.py` では `--layer-kind mfc-ext-dll`。**メインが MFC のときだけ**。MFC のランタイムを持たない exe は、拡張 DLL を使えない)。Visual Studio の「MFC DLL」ウィザード (拡張 DLL) の出力に合わせて、次を作る。
  - DLL: `UseOfMfc=Dynamic`、`_AFXEXT` (`_USRDLL` は付けない)、`<Name>_EXPORTS`、プリコンパイル済みヘッダー (`pch.h` を Use、`pch.cpp` を Create、`dllmain.cpp` は NotUsing)、`framework.h` (`afxwin.h` / `afxext.h`)、`targetver.h`、`dllmain.cpp` (`AFX_EXTENSION_MODULE` / `AfxInitExtensionModule` / `CDynLinkLibrary` / `AfxTermExtensionModule` の定型コード)、ビルド確認用の `<Name>ModuleInfo.h/.cpp` (`.cpp` は先頭で `pch.h`)。
  - テスト exe: `UseOfMfc=Dynamic` (同じ共有 MFC ランタイム)。`_AFXEXT` は付けない。`--tests-only` で後からテストを足すときも、既存の DLL の `_AFXEXT` を見て、同じにする。
  - **ウィザードとの違い:** `.def` ファイル、`.rc` / `.rc2`、`Resource.h` は作らない (`__declspec` / `AFX_EXT_CLASS` で公開するので `.def` は不要。リソースを持つ DLL になったら、手で足す)。`framework.h` は、OLE・DB・DAO などを含まない最小限 (必要になったら足す)。`x86` の構成は作らない (x64 のみ)。
  - **公開の付け方:** `CObject` 派生クラスには `AFX_EXT_CLASS`、それ以外 (関数・値のクラス) には `<Name>_API`。新しい `.cpp` は、先頭で `#include "pch.h"` する (忘れると、`C1010` になる)。
  - **実機で未確認 (TEST-PLAN 2-25):** 生成した一式が、Visual Studio / MSBuild でビルドでき、テスト exe が実行できること。
- **MFC 標準 DLL を作るとき: `--kind mfc-std-dll`** (`new_solution.py` では `--layer-kind mfc-std-dll`。**メインは何でもよい** (MFC なしの exe からも使える))。Visual Studio の「MFC DLL」ウィザード (標準 DLL・共有 MFC) の出力に合わせて、次を作る。
  - DLL: `UseOfMfc=Dynamic`、`_USRDLL` (`_AFXEXT` は付けない)、`<NAME>_EXPORTS`、`pch.h` (Use) / `pch.cpp` (Create)、`<Name>.h` / `<Name>.cpp` (`C<Name>App : public CWinApp` と、グローバルな `theApp`。`dllmain.cpp` は作らない)、`framework.h` / `targetver.h`、ビルド確認用の `<Name>ModuleInfo.h/.cpp`。
  - **エクスポートする関数は、先頭 (オブジェクト変数の宣言よりも前) で `AFX_MANAGE_STATE(AfxGetStaticModuleState());` を呼ぶ** (共有 MFC のとき必須。呼ばないと、MFC のリソースやモジュールの状態が、呼び出し元の exe のものになる。MFC テクニカル ノート 33・58)。ビルド確認用の関数には、入れてある。
  - **MFC のオブジェクト (`CObject` 派生・`CString` など) を、DLL の境界で、受け渡さない** (標準 DLL は、MFC の型を共有しない)。必要なら、拡張 DLL (`mfc-ext-dll`)。公開は、関数と、値のクラス (`<Name>_API`)。
  - テスト exe: **MFC なし** (`UseOfMfc` なし)。標準 DLL は、MFC を自分で読み込む。`--tests-only` も同じ。
  - **ウィザードとの違い:** `.def`、`.rc` / `.rc2`、`Resource.h`、x86 の構成は作らない (`<Name>.h` は、`resource.h` を include しない)。リソースを持つ DLL になったら、手で足す。静的リンク (`UseOfMfc=Static`) は、選べない (共有 MFC のみ)。
  - **実機で未確認 (TEST-PLAN 2-26):** 生成した一式が、ビルドでき、MFC なしのテスト exe から、標準 DLL (共有 MFC) の関数を呼べること。
- **通常の DLL (既定) で、MFC の型が必要になったとき:** 後から拡張 DLL に変える手順は、上の「MFC 拡張 DLL のプロジェクト設定」に従って、`.vcxproj` を手で直す。この追加編集は、毎回、ユーザーに内容を示してから行う。

**作ったあと:**
1. `GTEST_VCPKG: no-baseline` なら、ウォッチャー経由で、`package_once.sh "vcpkg baseline" "vcpkg install"` を実行する (初回のみ)。
2. **ベースライン (ビルドと、ベースライン用の 1 件のテストが通ること) を確認する。** 通らなければ、環境や構成の問題を、先に直す。**この状態を作る前に、本物のテストを書かない。**
3. ビルド確認用の `<Name>ModuleInfo` とそのテストは、本物の機能とテストが入ったら、削除してよい (ユーザーに伝える)。
4. 通ったら、`cpp-test-first` の手順 (Red) に進む。

## 画面を持つ DLL (UI DLL) と、画面ホストを足すとき (`add_ui_host.py`)
呼び出す exe がない (DLL だけの) 構成や、画面を DLL が提供する構成で、**DLL の画面を UI テスト (FlaUI) で確かめる**ための道具。DLL は単体で起動できないので、**画面を開くだけの exe (画面ホスト)** を足し、UI テストは、その exe を起動する。ユーザーが求めたときだけ、実行する。

```bash
python3 <このSkillのフォルダ>/scripts/add_ui_host.py "$SLN_DIR" [--name UiLayer] [--kind mfc-std-dll|mfc-ext-dll] [--logic 名前|none] [--host-name 名前] [--dry-run]
```
| 作るもの | 内容 |
|---|---|
| UI DLL (`<名前>`、既定 `UiLayer`) | 標準 DLL (既定。共有 MFC) か拡張 DLL (`--kind`)。サンプルのダイアログ (`GreetingDialog`: 名前の入力 → 挨拶の表示 → クリア)、`.rc`、`Resource.h` (ID は 3000 台)。**標準 DLL**: 公開関数 `ShowGreetingDialog(HWND)` (先頭で `AFX_MANAGE_STATE`)。**拡張 DLL**: `AFX_EXT_CLASS` のクラス |
| 画面ホスト (`<名前>Host`) | 画面を開くだけの exe。ダイアログが、そのまま、メインウィンドウになる。**標準 DLL のホストは、MFC なしの Win32 exe** (標準 DLL がどの exe からも使えることの確認)。**拡張 DLL のホストは、MFC の exe (`UseOfMfc=Dynamic`)** |
| ロジック層の画面モデル (`GreetingScreenModel`) | **画面モデル (`ScreenModel`)。** ロジック層に、**ヘッダーだけ**で足す (DLL の境界に、`std` の型を出さないため。MFC の型を使わない): `GreetingScreenModelInterface.h` (インターフェースと `GreetingProperty`)、`GreetingScreenModel.h`、`GreetingMessages.h` (文章を 1 か所)、共通の `Observable.h` (`AddHandler` / `RemoveHandler` / `Raise`)、`ScreenModelSupport.h` (`ValidationError`・`ValidationResult`・`RepositoryException`。共通の 2 つは、Skill の `assets/` の実物のコピー)。`<ロジック層>Test` に、単体テスト (`TestGreetingScreenModel.cpp`、8 件) も足す。UI DLL には、`ScreenModelUi.h` (`ToCString` / `ToWString`) を足し、ダイアログは、`GreetingScreenModelInterface&` を受け取る。ロジック層は、名前に `Logic` を含む DLL を探す (`--logic` で指定、`none` で足さない。なければ、画面モデルを UI DLL に置く) |
| UI テスト | `<ホスト>.UITests` (`add_ui_tests.py --app <ホスト>`) と、`GreetingDialogUiTests.cs` (開いたとき・名前を入れたとき・クリアしたとき) |

- **規則と画面の分け方:** 挨拶の文・入力の検査・クリアの有効・無効の規則は、画面モデルの単体テストで確かめる。UI テストは、画面と規則が、つながっていることと、主要な操作だけ。
- **ID:** DLL のダイアログの ID は、呼び出す exe の ID と、重ならない範囲 (3000 台) にする (拡張 DLL は、exe のリソースと、同じ検索の列に入る)。UI テストは、コントロール ID の数値 (`"3002"` など) で、部品を探す。
- **`mfc-check`:** 名前に `Ui` / `View` / `Dialog` の語を含む DLL は、画面を持つ層として扱い、**ライブラリの GUI の使用 (LAY001 / LAY002) を指摘しない**。層の向きは、メイン → 画面 → ロジック → データ (ロジック・データから画面への参照と、画面からメインへの参照は、LAY003)。名前がこの形でないときは、`mfc_check.py --ui <名前>`。
- 生成のあと、**ウォッチャーで、ビルドと、UI テスト (`uitest_once.sh`) を確かめる** (`/ui-test-first` のループ)。

## 層の名前を、あとから変えるとき
層の名前は、既定 (`LogicLayer` / `DataLayer`) で作られる。変えるときは、**ユーザーの了承を得て**、次の箇所を、そろえて直す (一部だけ直すと、ビルドが通らなくなる)。

| 箇所 | 例 |
|---|---|
| フォルダ名、`.vcxproj` / `.vcxproj.filters` のファイル名 | `LogicLayer/LogicLayer.vcxproj` → `OrderLogic/OrderLogic.vcxproj` |
| `.sln` / `.slnx` の、プロジェクトのパスと名前 | `<Project Path="...">` |
| `.vcxproj` の `RootNamespace`、`<NAME>_EXPORTS` の定義 | `LOGICLAYER_EXPORTS` → `ORDERLOGIC_EXPORTS` |
| 公開マクロのヘッダと、マクロ名 | `LogicLayerApi.h` / `LOGICLAYER_API` → `OrderLogicApi.h` / `ORDERLOGIC_API` (使っている全ファイル) |
| ビルド確認用の `<Name>ModuleInfo.h/.cpp` と、関数名 | `LogicLayerModuleName` (あれば。本物の機能が入ったら、削除してよい) |
| テストのプロジェクト (`<Name>Test`) の、名前・フォルダ・`.vcxproj` | `LogicLayerTest` → `OrderLogicTest` (**名前は、`Test` で終わらせる**) |
| テストの `ProjectReference`、`AdditionalIncludeDirectories` (`$(ProjectDir)..\<Name>`) | ほかの DLL の、`--uses` 相当の参照も |
| `CLAUDE.md` の `- 層:` と、層の記述 | |

変更後は、必ず、ビルドと (テストありなら) 全テストが、通ることを確認する。

## よくある失敗

| 症状 | 原因 | 対処 |
|---|---|---|
| `LNK2019` (未解決の外部シンボル) | 新しいクラス・関数に、公開マクロがない | `<NAME>_API` を付ける |
| テスト exe の起動に失敗 (`ENV_ERROR`、終了コード `0xC0000135` など) | DLL が、exe と同じフォルダにない | 出力先を、そろえる (規約 1.) |
| `error LNK2038: mismatch detected for 'RuntimeLibrary'` | CRT (`/MD` と `/MT`) の不一致 | すべて、動的 CRT にそろえる |
| `PASSED` なのに、テストが走っていない | 新しい `Test*.cpp` が `.vcxproj` にない | 追加する |
| テストが、DLL の古い版を使っている | ビルドが、DLL を更新していない (参照の欠落) | テスト exe から DLL への `ProjectReference` を確認する |
| 実行時にクラッシュ、または `CObject` 派生クラスの型情報がおかしい (MFC 拡張 DLL) | `UseOfMfc` が `Dynamic` でない (静的リンク)、または `_AFXDLL`/`_AFXEXT` 定義や `AFX_MANAGE_STATE` の定型コードが不足 | 「MFC 拡張 DLL のプロジェクト設定」の項目を、すべて満たしているか確認する |
| `LNK2005: DllMain は既に ... で定義されています` (`mfcs1xx(u)(d).lib`) | `_USRDLL` と `_AFXEXT` を同時に定義している | プリプロセッサ定義から `_USRDLL` を外す |
| `afxdllx.h` 等、MFC のヘッダ内部で、原因不明の構文エラー (`BOOL`/`WINAPI` が未定義、など) | 2 つのことが考えられる: (1) 新しいファイルが `PrecompiledHeader: NotUsing` のまま `<afxwin.h>` を生で読み込んでいる (2) 新しいファイルが UTF-8 BOM なし・LF で保存されている | (1) `PrecompiledHeader` を `Use` にし、`pch.h` 経由にする (2) ファイルを、既存と同じ UTF-8 BOM + CRLF で保存し直す |

## Model (リポジトリ) の Fake と本物: 契約テスト

画面が使う Model (データベース・API の違いを隠すもの) は、UI テストの段階では Fake で動かし、本物はあとから作る。**Fake と本物を、同じテストで確かめる書き方 (契約テスト。GoogleTest の `TYPED_TEST` / `TEST_P`) は、`CONTRACT-TESTS.md`。**

