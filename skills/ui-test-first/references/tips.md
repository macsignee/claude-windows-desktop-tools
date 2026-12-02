# 実行のコツ (制限時間・デスクトップ・フィルター・道具・MFC の ID)

`SKILL.md` から分けた文書。該当する場面で読む。

- **制限時間:** 1 回の `uitest_once.sh` が、`TEST_TIMEOUT` になるときは、`--ui-timeout` を長くする。毎回の指定が面倒なら、`uitest.settings` に `timeout=1800` を書く。`--filter` で、絞る (全部を、毎回、走らせない)。調査用の、重いテストは、**新しく**、テストごとに `[Timeout]` を付け、ログを 1 行ごとに書く (killed されても、結果が残る)。**既存の `[Timeout]` を、通すために延ばすのは、禁止** (`build-test-loop` の「止めどき」)。
- **デスクトップ:** `--visible` / `--separate` で、1 回だけ、変えられる。WPF のメニューは、別のデスクトップでは、開かない。
- **フィルターの式の例:** `FullyQualifiedName~LoginDialog` (クラス名に含む)、`Name=Greeting_NameEntered_ShowsGreeting` (テスト名)、`FullyQualifiedName~Settings&Name~Ok` (組み合わせ)。引用符は、使えない。
- **道具が足りないとき:** `UiDialogs` に、ない操作は、PoC で、実機で確かめてから、足す (推測で、書かない)。**`UiDialogs.cs` と `UiTestBase.cs` は、`--refresh-support-files` で、上書きされる** (プロジェクトの側で、直接、編集しない)。このプロジェクトだけの道具は、**別のファイル** `UiDialogsExtra.cs` に、`internal static partial class UiDialogs` として、足す (上書きされない)。共通の道具に足したいときは、ユーザーに、相談する (ツール群のリポジトリの変更)。
- **MFC の ID の探し方:** `grep -n "#define IDC_" <アプリ>/Resource.h` で、数値を調べる (`IDOK` = `"1"`、`IDCANCEL` = `"2"`)。**`IDC_STATIC` は、ID で探せない** (`Name` = 表示の文字で探す)。ID を、テストに、直接、書くので、`Resource.h` の ID を変えたら、テストも、直す。

## 案の比較 (画面が新規で、定まらないとき)

画面が**新規**で、部品の構成や配置が定まらず、ユーザーが迷っている (または「案を見たい」と言った) ときだけ。**2〜3 案**を、部品の一覧と配置の簡単な図 (文字で書く。画像や外部のツールは、使わない) で示し、各案の長所・短所を 1 行ずつ添えて、**1 案を選んでもらう** (推奨案と理由を添える。AskUserQuestion が使えるなら選択肢で)。選ばれた案を下の 2 つの表に落とす。定まっているときは飛ばす。案の比較は見た目の最終決定ではない (見た目の指摘は、目視確認のあとで言葉で受ける)。

## 失敗の扱い (手順 4 の続き)

  - **`TEST_TIMEOUT`:** まず、`.claude-logs/ui-screenshots/ui-trace.txt` の**最後の 10 行**を読む (どのテストの、どの操作で、止まったか。`TEST_TIMEOUT` でも、trace は、残る)。`--filter` を **1 つのテスト**に絞って、もう一度。**`--ui-timeout` を、延ばすのは、1 回だけ** (固まったアプリを、待っても、通らない。モーダルが `Invoke` で戻らない、ダイアログが閉じない、などを疑う)。**2 回続いたら、延長せずに、停止して報告する。**
  - **`TIMEOUT` (rc 5) / `WATCHER_NOT_RUNNING` (rc 3) / `ENV_ERROR` (rc 4):** 再試行せず、停止して報告する (ウォッチャーは、まだ、処理を続けている。ウォッチャーの画面で、終わったかを、ユーザーに確認してもらう)。**この場合、`uitest_once.sh` は、前回のスクリーンショットと trace を、表示しない** (古い結果と取り違えないため)。
