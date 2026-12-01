#pragma once
#include <functional>
#include <map>
#include <utility>

// 公開する通知の窓口 (購読できる)。AddHandler / RemoveHandler だけの、小さなインターフェース。
// C# の INotifyPropertyChanged に当たる。画面のインターフェースは、これを継承し (仮想継承)、ダイアログが、
// 画面のインターフェースだけを知って、通知を購読できるようにする (規約 cpp-common.md: 1 つの能力を表す小さなインターフェースは XXXable)。
class Subscribable
{
public:
    virtual ~Subscribable() = default;

    // ハンドラーを足す。戻り値の id は、RemoveHandler に渡す。
    virtual int AddHandler(std::function<void(int)> handler) = 0;
    virtual void RemoveHandler(int id) = 0;
};

// 画面モデルの変更通知 (小さなクラス。MFC に依存しない。std::function だけ)。Subscribable の実装。
//   - 画面モデルが、継承 (public) して、状態を変えたあとに Raise(識別) を呼ぶ。識別は、画面ごとの列挙 (PropertyId) を int にしたもの。
//     画面モデルは、AddHandler / RemoveHandler を、自分で書かない (Observable が実装する。画面のインターフェースから見えるのは、Subscribable の窓口)。
//   - 複数の値を変える操作は、最後に「全体 (All)」を 1 回通知する (操作の途中の通知は、出てよい。ハンドラーは、通知のたびに状態を読み直す)。
//   - ダイアログは、OnInitDialog で AddHandler (戻り値の id を持つ)、OnDestroy で RemoveHandler する。
//   - スレッドセーフではない。画面モデルは、UI スレッドからだけ呼ぶ (別スレッドからの通知は、規約違反)。
//   - Subscribable を仮想継承するので、画面モデル (画面のインターフェースと Observable の両方を継承) は、MSVC の警告 C4250
//     (「支配によって継承する」。意図した動作) を出す。下の pragma で抑止する。
#pragma warning(disable : 4250)

class Observable : public virtual Subscribable
{
public:
    int AddHandler(std::function<void(int)> handler) override
    {
        const int id = ++m_lastId;
        m_handlers[id] = std::move(handler);
        return id;
    }

    void RemoveHandler(int id) override
    {
        m_handlers.erase(id);
    }

protected:
    // 変わった識別を、すべてのハンドラーへ通知する。通知の途中で、ハンドラーを足し引きしても、壊れない (コピーを呼ぶ)。
    void Raise(int property)
    {
        const auto handlers = m_handlers;
        for (const auto& entry : handlers)
        {
            entry.second(property);
        }
    }

private:
    int m_lastId = 0;
    std::map<int, std::function<void(int)>> m_handlers;
};
