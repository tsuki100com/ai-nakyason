#!/usr/bin/env python3
"""Claudeの自動実行が使う。公式ページの読み取りをGitHub Actionsに頼み、終わるまで待つ。
使い方（このファイルのあるフォルダ＝fetch の枝の作業フォルダで）:
  python3 ask.py sources            情報源（main の src/sources.json）を全部読み直す
  python3 ask.py URL [URL ...]      公式ページを読む（許可したドメインだけ。1回40件まで）
結果は cache/ に入り、URLごとの保存ファイル名と状態をこのプログラムが表示する。"""
import json, os, subprocess, sys, time, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
WAIT = 420


def git(*a, check=True):
    r = subprocess.run(["git", "-C", HERE, "-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", *a],
                       capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit("git %s に失敗: %s" % (" ".join(a[:2]), (r.stderr or r.stdout).strip()[-400:]))
    return r


def sync():
    git("fetch", "-q", "--depth", "5", "origin", "fetch")
    git("reset", "-q", "--hard", "FETCH_HEAD")


def show(urls, want_sources):
    idx = json.load(open(os.path.join(HERE, "cache/index.json"), encoding="utf-8"))
    if want_sources:
        r = subprocess.run(["git", "-C", HERE, "show", "FETCH_MAIN:src/sources.json"], capture_output=True, text=True)
        if r.returncode == 0:
            urls = [s["url"] for s in json.loads(r.stdout)["sources"]] + urls
    for u in dict.fromkeys(urls):
        e = idx.get(u)
        if not e:
            print("未取得\t-\t%s" % u)
            continue
        ok = "読めた" if e.get("status") == 200 and e.get("chars", 0) > 600 else "読めない"
        print("%s\tHTTP %s\t%s字\t%s\t%s\t%s\t%s" % (ok, e.get("status"), e.get("chars", 0), e.get("fetched"),
                                                    os.path.join(HERE, e["file"]), u, e.get("error", "")))


def main():
    args = [a for a in sys.argv[1:] if a]
    if not args:
        sys.exit(__doc__)
    want_sources = "sources" in args
    urls = [a for a in args if a.startswith("https://")]
    sync()
    rid = time.strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8]
    with open(os.path.join(HERE, "requests.txt"), "w", encoding="utf-8") as f:
        f.write("id: %s\n" % rid + ("sources\n" if want_sources else "") + "".join(u + "\n" for u in urls))
    git("add", "requests.txt")
    git("commit", "-q", "-m", "読み取りの依頼 " + rid)
    for i in range(3):
        r = git("-c", "push.negotiate=true", "push", "-q", "origin", "HEAD:fetch", check=False)
        if r.returncode == 0:
            break
        git("fetch", "-q", "--depth", "5", "origin", "fetch")
        git("rebase", "-q", "FETCH_HEAD", check=False)
    else:
        sys.exit("依頼をGitHubに送れない: " + (r.stderr or "").strip()[-300:])
    t0 = time.time()
    while time.time() - t0 < WAIT:
        time.sleep(15)
        git("fetch", "-q", "--depth", "5", "origin", "fetch", check=False)
        r = git("show", "FETCH_HEAD:cache/done.json", check=False)
        if r.returncode == 0 and json.loads(r.stdout).get("id") == rid:
            git("reset", "-q", "--hard", "FETCH_HEAD")
            git("fetch", "-q", "--depth", "1", "origin", "main", check=False)
            git("update-ref", "FETCH_MAIN", "FETCH_HEAD", check=False)
            print("完了（%d秒）" % (time.time() - t0))
            show(urls, want_sources)
            return 0
    git("reset", "-q", "--hard", "FETCH_HEAD", check=False)
    print("時間切れ：%d秒待ってもGitHub側の読み取りが終わらない。下は前に保存された分（古い可能性あり。FETCHEDの時刻を見る）" % WAIT)
    git("fetch", "-q", "--depth", "1", "origin", "main", check=False)
    git("update-ref", "FETCH_MAIN", "FETCH_HEAD", check=False)
    show(urls, want_sources)
    return 1


if __name__ == "__main__":
    sys.exit(main())
