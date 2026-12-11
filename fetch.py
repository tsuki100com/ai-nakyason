#!/usr/bin/env python3
"""情報源と、頼まれた公式ページをGitHub Actionsの中で読み、cache/ に保存する。
Claudeの自動実行はWebページを直接開かず、この保存を読む（2026-12-11 MM決定）。
読んでよいのは下の ALLOW にある公式ドメインだけ。"""
import argparse, hashlib, html, json, os, re, subprocess, sys, tempfile, time
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

JST = timezone(timedelta(hours=9))
ALLOW = ["openai.com", "anthropic.com", "claude.com", "gemini.google", "blog.google",
         "deepmind.google", "google.com", "googleblog.com", "ai.google", "google.dev",
         "microsoft.com", "meta.com", "fb.com", "x.ai", "spacexsi.com", "nakyason.com"]
# spacexsi.com：x.ai/news の転送先（2026-12-11確認）
# 正直に名乗る。読み取りを拒むサイトは読まない（ブラウザのふりで通さない）
UA = "nakyason-ai-news/1.0 (+https://ai.nakyason.com/policy/)"
MAX_TEXT = 400_000
KEEP_HOURS = 72


def allowed(url):
    p = urlparse(url)
    if p.scheme != "https" or not p.hostname:
        return False
    h = p.hostname.lower()
    return any(h == d or h.endswith("." + d) for d in ALLOW)


class Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template", "iframe"}
    BLOCK = {"p", "div", "section", "article", "li", "ul", "ol", "tr", "table", "br", "header",
             "footer", "main", "nav", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "figure"}

    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.out, self.skip, self.href, self.title = base, [], 0, [], ""
        self.in_title = False
        self.ld = []
        self.in_ld = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.in_ld = True
            self.ld.append("")
        if tag in self.SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "title":
            self.in_title = True
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag in ("h1", "h2", "h3", "h4"):
            self.out.append("#" * int(tag[1]) + " ")
        if tag == "li":
            self.out.append("- ")
        if tag == "a":
            self.href.append(a.get("href"))
            self.out.append("[")
        if tag == "time" and a.get("datetime"):
            self.out.append("(time:" + a["datetime"] + ") ")
        if tag == "meta":
            k = a.get("property") or a.get("name") or ""
            if k in ("article:published_time", "article:modified_time", "og:title", "description",
                     "og:description", "date", "pubdate") and a.get("content"):
                self.out.append("\n(meta " + k + ": " + a["content"] + ")\n")

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_ld = False
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.href:
            h = self.href.pop()
            self.out.append("](" + urljoin(self.base, h) + ")" if h else "]")
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, d):
        if self.in_ld and self.ld:
            self.ld[-1] += d
        if self.skip:
            return
        if self.in_title:
            self.title += d
        self.out.append(d)

    def text(self):
        t = "".join(self.out)
        t = re.sub(r"[ \t\r\f\v]+", " ", t)
        t = re.sub(r" ?\n ?", "\n", t)
        t = re.sub(r"\n{3,}", "\n\n", t)
        return t.strip()


def sitemap_lines(body):
    """サイトマップ（数MBになることがある）を「更新日時<TAB>URL」の行に直す。新しい順。
    ヘルプセンターで最近足された・直された記事を探すために使う（2026-12-11）。"""
    rows = []
    for m in re.finditer(r"<(url|sitemap)>(.*?)</\1>", body, re.S):
        loc = re.search(r"<loc>\s*([^<\s]+)", m.group(2))
        if not loc:
            continue
        mod = re.search(r"<lastmod>\s*([^<\s]+)", m.group(2))
        rows.append((mod.group(1) if mod else "", html.unescape(loc.group(1))))
    total = len(rows)
    langs = [r for r in rows if re.match(r"https://[^/]+/(en|ja)(-[a-z]{2})?/", r[1], re.I)]
    if langs:
        rows = langs  # 言語別のURLがあるサイトは英語と日本語だけ残す
    rows.sort(key=lambda r: r[0], reverse=True)
    head = "# サイトマップを「更新日時<TAB>URL」に直したもの。新しい順。全%d件のうち%d件（英語と日本語）" % (total, len(rows))
    return "\n".join([head] + ["%s\t%s" % r for r in rows])


def fetch(url):
    rec = {"url": url, "fetched": datetime.now(JST).isoformat(timespec="seconds")}
    if not allowed(url):
        rec.update(status=0, error="許可していないドメイン")
        return rec, ""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        tmp = f.name
    try:
        r = subprocess.run(
            ["curl", "-sS", "-L", "--max-redirs", "5", "--proto", "=https", "--proto-redir", "=https",
             "--max-time", "45", "--compressed", "--max-filesize", "8000000", "-A", UA,
             "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
             "-H", "Accept-Language: en-US,en;q=0.9,ja;q=0.8",
             "-o", tmp, "-w", "%{http_code}\t%{url_effective}\t%{content_type}", url],
            capture_output=True, text=True, timeout=70)
        parts = (r.stdout or "").split("\t")
        code = int(parts[0]) if parts and parts[0].isdigit() else 0
        final = parts[1] if len(parts) > 1 else url
        ctype = parts[2] if len(parts) > 2 else ""
        rec.update(status=code, final_url=final, content_type=ctype)
        if r.returncode != 0:
            rec["error"] = (r.stderr or "").strip()[:200] or "curl %d" % r.returncode
        if not allowed(final):
            rec.update(status=0, error="許可していないドメインへ転送された")
            return rec, ""
        raw = open(tmp, "rb").read()
    except Exception as e:  # noqa
        rec.update(status=0, error=str(e)[:200])
        return rec, ""
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    body = raw.decode("utf-8", "replace")
    head = body[:600].lower()
    if "<urlset" in body[:3000].lower() or "<sitemapindex" in body[:3000].lower():
        kind, text = "sitemap", sitemap_lines(body)
    elif "<rss" in head or "<feed" in head or "<?xml" in head or "xml" in ctype and "html" not in ctype:
        kind, text = "xml", body
    elif "json" in ctype:
        kind, text = "json", body
    else:
        kind = "html"
        p = Text(final)
        try:
            p.feed(body)
            text = p.text()
            rec["title"] = p.title.strip()[:200]
            ld = [x.strip() for x in p.ld if x.strip()]
            if ld:
                text += "\n\n==== JSON-LD ====\n" + "\n".join(ld)[:60000]
        except Exception as e:  # noqa
            text = ""
            rec["error"] = "HTMLを読めない: " + str(e)[:100]
        if len(text) < 600:
            kind = "html-raw"
            text = body
    rec.update(kind=kind, chars=len(text), truncated=len(text) > MAX_TEXT)
    return rec, text[:MAX_TEXT]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", required=True)
    ap.add_argument("--mode", default="schedule")
    a = ap.parse_args()
    os.makedirs("cache", exist_ok=True)
    idx_path = "cache/index.json"
    idx = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    srcs = [s["url"] for s in json.load(open(a.sources))["sources"]]
    req_id, urls = "", []
    if os.path.exists("requests.txt"):
        for line in open("requests.txt", encoding="utf-8"):
            line = line.strip()
            if line.startswith("id:"):
                req_id = line[3:].strip()
            elif line == "sources":
                urls += srcs
            elif line.startswith("https://"):
                urls.append(line)
    done_path = "cache/done.json"
    done = json.load(open(done_path)) if os.path.exists(done_path) else {}
    if a.mode != "push" or done.get("id") == req_id:
        urls = list(srcs)  # 定時の回、または頼まれごとが処理済みのときは、情報源だけ読み直す
    seen, todo = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            todo.append(u)
    todo = todo[:40]
    for u in todo:
        rec, text = fetch(u)
        name = hashlib.sha1(u.encode()).hexdigest()[:16] + ".txt"
        rec["file"] = "cache/" + name
        with open(rec["file"], "w", encoding="utf-8") as f:
            f.write("URL: %s\nFINAL: %s\nSTATUS: %s\nFETCHED: %s\nKIND: %s\n%s\n==== BODY ====\n" % (
                u, rec.get("final_url", ""), rec.get("status"), rec["fetched"], rec.get("kind", ""),
                ("ERROR: " + rec["error"]) if rec.get("error") else ""))
            f.write(text)
        idx[u] = rec
        print(rec.get("status"), rec.get("kind"), rec.get("chars"), u, rec.get("error", ""))
        time.sleep(1)
    now = datetime.now(JST)
    for u in list(idx):
        try:
            old = (now - datetime.fromisoformat(idx[u]["fetched"])).total_seconds() > KEEP_HOURS * 3600
        except Exception:  # noqa
            old = True
        if old and u not in srcs:
            try:
                os.unlink(idx[u]["file"])
            except OSError:
                pass
            del idx[u]
    json.dump(idx, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.mode == "push" and req_id:
        json.dump({"id": req_id, "finished": now.isoformat(timespec="seconds"), "count": len(todo)},
                  open(done_path, "w"), ensure_ascii=False)


if __name__ == "__main__":
    sys.exit(main())
