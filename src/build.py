#!/usr/bin/env python3
"""ai.nakyason.com（なきゃそん！AIニュース）のページを作るプログラム。

使い方：リポジトリの一番上で  python3 src/build.py
- src/articles/*.md を読み、記事・一覧・会社別・分野別・固定ページ・feed.xml・sitemap.xml を
  リポジトリの一番上に書き出す（Cloudflareはリポジトリの一番上をそのまま公開する）。
- 外部のライブラリは使わない（Python 3 の標準だけで動く）。
- ページ内のリンクは相対パスにする（確認用の非公開ページでもそのまま動くように）。
"""
import html
import json
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
JST = timezone(timedelta(hours=9))

with open(os.path.join(SRC, "site.json"), encoding="utf-8") as f:
    SITE = json.load(f)

BASE = SITE["base_url"].rstrip("/")
CATS = SITE["categories"]          # slug -> {name, description}
COMPANIES = SITE["companies"]      # name -> slug
CAT_BY_NAME = {v["name"]: k for k, v in CATS.items()}
# 休止中（site.json の "paused": true）は、記事・分野・会社のページを書き出さず、
# 残すページ（トップ・固定ページ・404）に noindex を付ける。記事の元ファイルは消さない。
# 再開するときは site.json の "paused" を false に戻して build する。
PAUSED = bool(SITE.get("paused"))

GENERATED_DIRS = ["articles", "category", "company", "about", "policy", "privacy", "contact"]


# ---------- 文字の処理 ----------

def esc(s):
    return html.escape(str(s), quote=True)


def inline(text):
    """**太字** と [文字](URL) だけを扱う。"""
    out = esc(text)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        lambda m: '<a href="%s" target="_blank" rel="noopener">%s</a>' % (m.group(2), m.group(1)),
        out,
    )
    return out


def md_to_html(md):
    """段落・## 見出し・- 箇条書き だけを扱う小さな変換。"""
    lines = md.strip().split("\n")
    out, para, items = [], [], []

    def flush_para():
        if para:
            out.append("<p>%s</p>" % inline("".join(s.strip() for s in para)))
            para.clear()

    def flush_list():
        if items:
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % inline(i) for i in items))
            items.clear()

    for line in lines:
        s = line.rstrip()
        if not s.strip():
            flush_para(); flush_list(); continue
        if s.startswith("## "):
            flush_para(); flush_list()
            out.append("<h2>%s</h2>" % inline(s[3:].strip()))
        elif s.startswith("- "):
            flush_para()
            items.append(s[2:].strip())
        else:
            flush_list()
            para.append(s)
    flush_para(); flush_list()
    return "\n".join(out)


def parse_article(path):
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        sys.exit("先頭の --- の項目がありません: %s" % path)
    meta = {}
    for line in m.group(1).split("\n"):
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    need = ["title", "slug", "published", "announced", "company", "category",
            "source_url", "source_title", "checked", "description"]
    for k in need:
        if not meta.get(k):
            sys.exit("%s に %s がありません" % (path, k))
    if meta["category"] not in CAT_BY_NAME:
        sys.exit("%s の category が分野の一覧にありません: %s" % (path, meta["category"]))
    for c in split_list(meta["company"]):
        if c not in COMPANIES:
            sys.exit("%s の company が site.json にありません: %s" % (path, c))
    meta["published_dt"] = datetime.fromisoformat(meta["published"]).astimezone(JST)
    meta["companies"] = split_list(meta["company"])
    meta["tags"] = split_list(meta.get("tags", ""))
    meta["cat_slug"] = CAT_BY_NAME[meta["category"]]
    meta["body_html"] = md_to_html(m.group(2))
    meta["draft"] = meta.get("draft", "") == "true"
    return meta


def split_list(s):
    return [x.strip() for x in s.split(",") if x.strip()]


def fmt_dt(dt):
    return "%d年%d月%d日 %02d:%02d" % (dt.year, dt.month, dt.day, dt.hour, dt.minute)


def fmt_d(dt):
    return "%d年%d月%d日" % (dt.year, dt.month, dt.day)


# ---------- ページの枠 ----------

def rel(depth):
    return "../" * depth if depth else "./"


def page(depth, title, description, canonical_path, body, og_image=None, og_type="website", jsonld=None):
    r = rel(depth)
    full_title = title if title == SITE["name"] else "%s｜%s" % (title, SITE["name"])
    canonical = BASE + canonical_path
    og_img = BASE + "/" + (og_image or "assets/img/ogp.jpg")
    nav = "" if PAUSED else "".join(
        '<a href="%scategory/%s/">%s</a>' % (r, slug, esc(c["name"])) for slug, c in CATS.items()
    )
    robots = '<meta name="robots" content="noindex">\n' if PAUSED else ""
    ld = ""
    if jsonld:
        ld = '<script type="application/ld+json">%s</script>' % json.dumps(jsonld, ensure_ascii=False)
    gtm = ""
    if SITE.get("gtm_id"):
        gtm = ('<script async src="https://www.googletagmanager.com/gtm.js?id=%s"></script>'
               "<script>window.dataLayer=window.dataLayer||[];</script>" % SITE["gtm_id"])
    return """<!DOCTYPE html>
<html lang="ja">
<head>
%(gtm)s
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%(full_title)s</title>
<meta name="description" content="%(desc)s">
%(robots)s<link rel="canonical" href="%(canonical)s">
<meta property="og:title" content="%(full_title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:type" content="%(og_type)s">
<meta property="og:url" content="%(canonical)s">
<meta property="og:image" content="%(og_img)s">
<meta property="og:site_name" content="%(site)s">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="%(r)sfavicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="%(site)s" href="%(base)s/feed.xml">
<link rel="stylesheet" href="%(r)sassets/css/style.css">
%(ld)s
</head>
<body>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="%(r)s"><span class="brand-name">なきゃそん！<b>AIニュース</b></span><span class="brand-catch">%(catch)s</span></a>
  </div>
%(navbar)s</header>
<main class="wrap">
%(body)s
</main>
<footer class="site-footer">
  <div class="wrap">
    <nav class="foot-nav">
      <a href="%(r)sabout/">運営者情報</a><a href="%(r)spolicy/">編集方針</a><a href="%(r)sprivacy/">プライバシーポリシー</a><a href="%(r)scontact/">お問い合わせ</a><a href="%(r)sfeed.xml">RSS</a>
    </nav>
    <p class="foot-note">運営：なきゃそん！編集部（<a href="https://nakyason.com/">nakyason.com</a>）</p>
  </div>
</footer>
</body>
</html>
""" % {
        "gtm": gtm, "full_title": esc(full_title), "desc": esc(description), "canonical": canonical,
        "og_type": og_type, "og_img": og_img, "site": esc(SITE["name"]), "r": r, "base": BASE,
        "ld": ld, "catch": esc(SITE["catch"]), "body": body, "robots": robots,
        "navbar": ('  <nav class="cat-nav"><div class="wrap">%s</div></nav>\n' % nav) if nav else "",
    }


def card(a, depth):
    r = rel(depth)
    return """<article class="card">
  <a class="card-thumb" href="%(r)sarticles/%(slug)s/"><img src="%(r)sassets/img/cat-%(cat)s.jpg" alt="" width="1200" height="675" loading="lazy"></a>
  <div class="card-body">
    <p class="card-meta"><a class="label" href="%(r)scategory/%(cat)s/">%(catname)s</a><time datetime="%(iso)s">%(dt)s</time></p>
    <h3 class="card-title"><a href="%(r)sarticles/%(slug)s/">%(title)s</a></h3>
    <p class="card-tags">%(tags)s</p>
  </div>
</article>""" % {
        "r": r, "slug": a["slug"], "cat": a["cat_slug"], "catname": esc(a["category"]),
        "iso": a["published_dt"].isoformat(), "dt": fmt_dt(a["published_dt"]),
        "title": esc(a["title"]),
        "tags": "".join('<a href="%scompany/%s/">#%s</a>' % (r, COMPANIES[c], esc(c)) for c in a["companies"]),
    }


def company_box(articles, depth):
    r = rel(depth)
    counts = {}
    for a in articles:
        for c in a["companies"]:
            counts[c] = counts.get(c, 0) + 1
    if not counts:
        return ""
    links = "".join(
        '<a href="%scompany/%s/">#%s<span>%d</span></a>' % (r, COMPANIES[c], esc(c), n)
        for c, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))
    )
    return '<aside class="side"><h2 class="side-title">会社から探す</h2><div class="tag-cloud">%s</div></aside>' % links


def list_page(depth, heading, lead, items, all_articles, path, title, description, crumbs):
    body = breadcrumb(depth, crumbs)
    body += '<div class="cols"><section class="main-col"><h1 class="list-h1">%s</h1>' % esc(heading)
    if lead:
        body += '<p class="list-lead">%s</p>' % esc(lead)
    if items:
        body += '<div class="cards">%s</div>' % "".join(card(a, depth) for a in items)
    else:
        body += '<p class="empty">まだ記事はありません。</p>'
    body += "</section>%s</div>" % company_box(all_articles, depth)
    return page(depth, title, description, path, body)


def breadcrumb(depth, crumbs):
    """crumbs: [(名前, パス or None)]。最初はホーム。"""
    r = rel(depth)
    parts = ['<a href="%s">ホーム</a>' % r]
    for name, p in crumbs:
        parts.append('<a href="%s%s">%s</a>' % (r, p, esc(name)) if p else "<span>%s</span>" % esc(name))
    return '<nav class="crumbs" aria-label="パンくず">%s</nav>' % " › ".join(parts)


# ---------- 記事 ----------

def article_page(a, all_articles):
    depth = 2
    r = rel(depth)
    path = "/articles/%s/" % a["slug"]
    url = BASE + path
    related = [b for b in all_articles if b["slug"] != a["slug"]
               and (set(b["companies"]) & set(a["companies"]) or b["cat_slug"] == a["cat_slug"])][:4]
    share = "https://x.com/intent/tweet?text=%s&url=%s" % (
        url_quote(a["title"]), url_quote(url))
    body = breadcrumb(depth, [(a["category"], "category/%s/" % a["cat_slug"]), (a["title"], None)])
    body += """<div class="cols"><article class="main-col post">
<header class="post-head">
  <p class="post-cat"><a class="label" href="%(r)scategory/%(cat)s/">%(catname)s</a></p>
  <h1 class="post-title">%(title)s</h1>
  <p class="byline">なきゃそん！編集部　<time datetime="%(iso)s">%(dt)s</time> 公開</p>
  <p class="announced">発表：%(announced)s</p>
</header>
<figure class="post-thumb"><img src="%(r)sassets/img/cat-%(cat)s.jpg" alt="%(catname)sの記事" width="1200" height="675"></figure>
<div class="post-body">
%(body)s
</div>
<section class="source-box">
  <h2>情報源</h2>
  <p><a href="%(src)s" target="_blank" rel="noopener">%(srct)s</a></p>
  <p class="checked">確認日時：%(checked)s（日本時間）</p>
</section>
%(correction)s
<p class="post-tags">%(tags)s</p>
<p class="share"><a class="share-x" href="%(share)s" target="_blank" rel="noopener">Xでこの記事を共有する</a></p>
</article>%(side)s</div>
%(related)s
""" % {
        "r": r, "cat": a["cat_slug"], "catname": esc(a["category"]), "title": esc(a["title"]),
        "iso": a["published_dt"].isoformat(), "dt": fmt_dt(a["published_dt"]),
        "announced": esc(a["announced"]), "body": a["body_html"],
        "src": esc(a["source_url"]), "srct": esc(a["source_title"]), "checked": esc(a["checked"]),
        "correction": ('<section class="correction"><h2>訂正</h2><p>%s</p></section>' % inline(a["correction"])) if a.get("correction") else "",
        "tags": "".join('<a href="%scompany/%s/">#%s</a>' % (r, COMPANIES[c], esc(c)) for c in a["companies"])
        + "".join('<span class="tag">#%s</span>' % esc(t) for t in a["tags"]),
        "share": esc(share), "side": company_box(all_articles, depth),
        "related": ('<section class="related"><h2 class="side-title">関連記事</h2><div class="cards">%s</div></section>'
                    % "".join(card(b, depth) for b in related)) if related else "",
    }
    jsonld = [{
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": a["title"],
        "description": a["description"],
        "datePublished": a["published_dt"].isoformat(),
        "dateModified": (datetime.fromisoformat(a["modified"]).astimezone(JST).isoformat()
                         if a.get("modified") else a["published_dt"].isoformat()),
        "image": [BASE + "/assets/img/cat-%s.jpg" % a["cat_slug"]],
        "author": {"@type": "Organization", "name": "なきゃそん！編集部", "url": BASE + "/about/"},
        "publisher": {"@type": "Organization", "name": SITE["name"], "url": BASE + "/"},
        "mainEntityOfPage": url,
        "isBasedOn": a["source_url"],
    }, {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "ホーム", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": a["category"], "item": BASE + "/category/%s/" % a["cat_slug"]},
            {"@type": "ListItem", "position": 3, "name": a["title"], "item": url},
        ],
    }]
    return page(depth, a["title"], a["description"], path, body,
                og_image="assets/img/cat-%s.jpg" % a["cat_slug"], og_type="article", jsonld=jsonld)


def url_quote(s):
    from urllib.parse import quote
    return quote(s, safe="")


# ---------- 固定ページ ----------

def fixed_pages():
    out = {}
    pages_dir = os.path.join(SRC, "pages")
    for name in sorted(os.listdir(pages_dir)):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(pages_dir, name), encoding="utf-8") as f:
            raw = f.read()
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
        meta = dict(l.split(":", 1) for l in m.group(1).split("\n") if ":" in l)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        slug = name[:-3]
        body = breadcrumb(1, [(meta["title"], None)])
        body += ('<article class="main-col post fixed"><h1 class="post-title">%s</h1><div class="post-body">%s</div>'
                 '<p class="updated">最終更新：%s</p></article>') % (esc(meta["title"]), md_to_html(m.group(2)), esc(meta["updated"]))
        out[slug] = page(1, meta["title"], meta["description"], "/%s/" % slug, body)
    return out


# ---------- 書き出し ----------

def write(relpath, content):
    p = os.path.join(ROOT, relpath)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    art_dir = os.path.join(SRC, "articles")
    articles = [parse_article(os.path.join(art_dir, n)) for n in sorted(os.listdir(art_dir)) if n.endswith(".md")]
    include_drafts = "--drafts" in sys.argv
    articles = [a for a in articles if include_drafts or not a["draft"]]
    total = len(articles)
    if PAUSED:
        articles = []
    slugs = [a["slug"] for a in articles]
    if len(slugs) != len(set(slugs)):
        sys.exit("slug が重なっています")
    articles.sort(key=lambda a: a["published_dt"], reverse=True)

    for d in GENERATED_DIRS:
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)

    # トップ
    top = articles[:30]
    body = '<div class="cols"><section class="main-col"><h1 class="list-h1">新着記事</h1>'
    body += '<p class="list-lead">%s</p>' % esc(SITE["top_lead"])
    if PAUSED:
        body = ('<div class="cols"><section class="main-col"><h1 class="list-h1">記事の公開を休止しています</h1>'
                '<p class="list-lead">%s</p>' % esc(SITE.get("paused_note", "現在、記事の公開を休止しています。")))
    else:
        body += ('<div class="cards">%s</div>' % "".join(card(a, 0) for a in top)) if top else '<p class="empty">まだ記事はありません。</p>'
    body += "</section>%s</div>" % company_box(articles, 0)
    jsonld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": BASE + "/",
              "description": SITE["description"], "inLanguage": "ja"}
    write("index.html", page(0, SITE["name"], SITE["description"], "/", body, jsonld=jsonld))

    # 記事
    for a in articles:
        write("articles/%s/index.html" % a["slug"], article_page(a, articles))

    # 分野
    for slug, c in CATS.items():
        if PAUSED:
            break
        items = [a for a in articles if a["cat_slug"] == slug]
        write("category/%s/index.html" % slug, list_page(
            2, c["name"], c["description"], items, articles, "/category/%s/" % slug,
            c["name"], "%s。%s" % (c["description"], SITE["name"]), [(c["name"], None)]))

    # 会社（記事がある会社だけ）
    for name, slug in COMPANIES.items():
        items = [a for a in articles if name in a["companies"]]
        if not items:
            continue
        write("company/%s/index.html" % slug, list_page(
            2, "#%s" % name, "%sの公式発表をもとにした記事の一覧です。" % name, items, articles,
            "/company/%s/" % slug, "%sの最新情報" % name,
            "%sの新モデル・新機能・料金・日本での提供などを公式発表をもとに日本の利用者向けにまとめた記事の一覧。" % name,
            [("#%s" % name, None)]))

    # 固定ページ
    for slug, html_ in fixed_pages().items():
        write("%s/index.html" % slug, html_)

    # 404
    write("404.html", page(0, "ページが見つかりません", "お探しのページは見つかりませんでした。", "/404.html",
                           '<section class="main-col"><h1 class="list-h1">ページが見つかりません</h1>'
                           '<p class="list-lead">URLが変わったか、ページが削除された可能性があります。</p>'
                           '<p><a href="/">トップページへ</a></p></section>'))

    # RSS
    now = datetime.now(JST)
    items = "".join("""<item><title>%s</title><link>%s</link><guid>%s</guid><pubDate>%s</pubDate><description>%s</description></item>""" % (
        esc(a["title"]), BASE + "/articles/%s/" % a["slug"], BASE + "/articles/%s/" % a["slug"],
        a["published_dt"].strftime("%a, %d %b %Y %H:%M:%S +0900"), esc(a["description"])) for a in articles[:30])
    write("feed.xml", """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>%s</title><link>%s/</link><description>%s</description><language>ja</language><lastBuildDate>%s</lastBuildDate>%s</channel></rss>
""" % (esc(SITE["name"]), BASE, esc(SITE["description"]), now.strftime("%a, %d %b %Y %H:%M:%S +0900"), items))

    # sitemap
    urls = [("/", articles[0]["published_dt"] if articles else now)]
    urls += [("/articles/%s/" % a["slug"], datetime.fromisoformat(a["modified"]).astimezone(JST) if a.get("modified") else a["published_dt"]) for a in articles]
    urls += [("/category/%s/" % s, None) for s, _ in CATS.items() if any(a["cat_slug"] == s for a in articles)]
    urls += [("/company/%s/" % COMPANIES[c], None) for c in COMPANIES if any(c in a["companies"] for a in articles)]
    urls += [("/%s/" % s, None) for s in ["about", "policy", "privacy", "contact"]]
    if PAUSED:
        urls = []
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % "".join(
        "<url><loc>%s%s</loc>%s</url>" % (BASE, u, ("<lastmod>%s</lastmod>" % d.date().isoformat()) if d else "") for u, d in urls))

    if PAUSED:
        print("休止中：記事 %d 本は書き出していません（元ファイルは残っています）" % total)
    else:
        print("記事 %d 本を書き出しました" % len(articles))


if __name__ == "__main__":
    main()
