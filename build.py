#!/usr/bin/env python3
"""Kombinlik statik site üretici.

Kullanım:  python3 build.py
Yazılar:   content/posts/*.md   (ön bilgi + markdown)
Sayfalar:  content/pages/*.md
Çıktı:     public/   (Netlify bu klasörü yayınlar)
"""
import os, re, shutil, datetime, json, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "public")

# ---------------------------------------------------------------- ayarlar
SITE_NAME = "Kombinlik"
SITE_URL = "https://kombinlik.com"          # alan adı kesinleşince değiştir
TAGLINE = "Kombin fikirleri, sezon trendleri ve bütçe dostu moda rehberi"
INSTAGRAM_URL = "https://www.instagram.com/kombinlikcom/"
INSTAGRAM_HANDLE = "@kombinlikcom"

CATEGORIES = [
    ("kombin-rehberi", "Kombin Rehberi", "Parça parça kombin fikirleri: ne ile ne giyilir, hangi ortama ne yakışır."),
    ("sezon-trend", "Sezon & Trend", "Bu sezon ne giyiliyor? Renkler, kalıplar ve öne çıkan parçalar."),
    ("butce-dostu", "Bütçe Dostu", "Az parçayla çok kombin, akıllı alışveriş ve uygun fiyatlı seçkiler."),
    ("beden-kalip", "Beden & Kalıp", "Ölçü alma, beden tabloları ve doğru kalıbı bulma rehberleri."),
    ("bakim-dolap", "Bakım & Dolap", "Kıyafetlerin uzun ömürlü olsun: bakım, saklama ve dolap düzeni."),
]
PAGES_FOOTER = [
    ("hakkimizda", "Hakkımızda"),
    ("iletisim", "İletişim"),
    ("gizlilik-politikasi", "Gizlilik Politikası"),
    ("cerez-politikasi", "Çerez Politikası"),
    ("kullanim-kosullari", "Kullanım Koşulları"),
    ("satis-ortakligi-bildirimi", "Satış Ortaklığı Bildirimi"),
]
MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
          "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

# ---------------------------------------------------------------- yardımcılar
TR = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
                    "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u"})


def slugify(s):
    s = re.sub(r"<[^>]+>", "", s).translate(TR).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "bolum"


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def tr_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def parse_front(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    meta, body = {}, text
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        body = m.group(2)
    return meta, body.strip()


def inline(s):
    def link(m):
        txt, url = m.group(1), m.group(2)
        if url.startswith("http"):
            return f'<a href="{url}" target="_blank" rel="noopener">{txt}</a>'
        return f'<a href="{url}">{txt}</a>'
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    return s


def product_box(raw):
    # [[urun: Başlık | arama ifadesi | kısa açıklama]]
    inner = raw.strip()[2:-2]
    inner = inner.split(":", 1)[1]
    parts = [p.strip() for p in inner.split("|")]
    title, query = parts[0], parts[1] if len(parts) > 1 else parts[0]
    desc = parts[2] if len(parts) > 2 else ""
    q = urllib.parse.quote(query)
    ty = f"https://www.trendyol.com/sr?q={q}"
    hb = f"https://www.hepsiburada.com/ara?q={q}"
    return (
        '<aside class="product" aria-label="Benzer ürün önerisi">'
        '<div class="product-text"><span class="label">Benzer ürün ara</span>'
        f"<strong>{inline(title)}</strong>"
        + (f"<p>{inline(desc)}</p>" if desc else "")
        + "</div>"
        '<div class="product-btns">'
        f'<a class="btn btn-dark" href="{ty}" target="_blank" rel="sponsored nofollow noopener">Trendyol\'da ara</a>'
        f'<a class="btn" href="{hb}" target="_blank" rel="sponsored nofollow noopener">Hepsiburada\'da ara</a>'
        "</div></aside>"
    )


def video_block(raw):
    # [[video: dosya-adi | açıklama]]  -> /videos/dosya-adi.mp4 ve /videos/dosya-adi.jpg (poster)
    inner = raw.strip()[2:-2].split(":", 1)[1]
    parts = [p.strip() for p in inner.split("|")]
    name = parts[0]
    cap = parts[1] if len(parts) > 1 else ""
    return (
        '<figure class="clip">'
        f'<video muted loop playsinline controls preload="none" poster="/videos/{name}.jpg" '
        f'aria-label="{esc(cap)}"><source src="/videos/{name}.mp4" type="video/mp4"></video>'
        f'<figcaption>{esc(cap)} Bu video yapay zekâ ile üretilmiştir.</figcaption></figure>'
    )


def md(text):
    """Küçük markdown dönüştürücü. Dönüş: (html, h2_listesi, urun_var_mi)"""
    out, h2s, has_product = [], [], False
    for block in re.split(r"\n\s*\n", text.strip()):
        b = block.strip()
        if not b:
            continue
        lines = b.splitlines()
        if b.startswith("[[urun:"):
            out.append(product_box(b))
            has_product = True
        elif b.startswith("[[video:"):
            out.append(video_block(b))
        elif b.startswith("<"):
            out.append(b)
        elif b.startswith("## "):
            t = b[3:].strip()
            h2s.append(t)
            out.append(f'<h2 id="{slugify(t)}">{inline(t)}</h2>')
        elif b.startswith("### "):
            out.append(f"<h3>{inline(b[4:].strip())}</h3>")
        elif all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
        elif all(re.match(r"^\d+\. ", l) for l in lines):
            out.append("<ol>" + "".join(f"<li>{inline(re.sub(r'^\d+\. ', '', l))}</li>" for l in lines) + "</ol>")
        elif b.startswith("> "):
            out.append('<aside class="callout">' + inline(" ".join(l[2:] if l.startswith("> ") else l for l in lines)) + "</aside>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out), h2s, has_product


def word_count(text):
    return len(re.findall(r"\w+", re.sub(r"<[^>]+>", " ", text)))


# ---------------------------------------------------------------- şablonlar
def cat_name(slug):
    for s, n, _ in CATEGORIES:
        if s == slug:
            return n
    return slug


def head(title, desc, path, image=None, noindex=False, extra=""):
    canon = SITE_URL + path
    full_title = title if title == SITE_NAME else f"{title} | {SITE_NAME}"
    og_img = f'<meta property="og:image" content="{SITE_URL}{image}">\n<meta name="twitter:card" content="summary_large_image">' if image else '<meta name="twitter:card" content="summary">'
    robots = '<meta name="robots" content="noindex, follow">\n' if noindex else ""
    return f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}<link rel="canonical" href="{canon}">
<meta property="og:type" content="{'article' if extra else 'website'}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:locale" content="tr_TR">
{og_img}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:ital,opsz,wght@0,6..96,400;0,6..96,600;1,6..96,400&amp;family=Inter:wght@400;500;600&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css">
{extra}</head>
<body>
<a class="skip" href="#icerik">İçeriğe geç</a>
"""


def header(active_cats, current=""):
    links = "".join(
        f'<a href="/{s}/"{" aria-current=\"page\"" if s == current else ""}>{esc(n)}</a>'
        for s, n, _ in CATEGORIES if s in active_cats)
    return f"""<header class="site-header">
<div class="wrap header-row">
<a class="logo" href="/" aria-label="{SITE_NAME} ana sayfa">kombin<em>lik</em></a>
<nav aria-label="Kategoriler">{links}</nav>
</div>
</header>
<main id="icerik">
"""


def footer():
    pages = "".join(f'<a href="/{s}/">{esc(t)}</a>' for s, t in PAGES_FOOTER)
    insta = (f'<a href="{INSTAGRAM_URL}" target="_blank" rel="noopener">Instagram {esc(INSTAGRAM_HANDLE)}</a>'
             if INSTAGRAM_URL else "")
    return f"""</main>
<footer class="site-footer">
<div class="wrap footer-row">
<div class="footer-brand">
<span class="logo logo-light">kombin<em>lik</em></span>
<p>{esc(TAGLINE)}.</p>
{insta}
</div>
<nav aria-label="Kurumsal" class="footer-links">{pages}</nav>
</div>
<div class="wrap footer-note">
<p>Bu sitedeki ürün bağlantıları satış ortaklığı bağlantısı olabilir. Kapak görselleri yapay zekâ ile üretilmiştir.</p>
<p>© {datetime.date.today().year} {SITE_NAME}</p>
</div>
</footer>
</body>
</html>
"""


def card(p):
    return f"""<article class="card">
<a class="thumb" href="{p['url']}" tabindex="-1" aria-hidden="true"><img src="{p['thumb']}" width="800" height="450" alt="" loading="lazy"></a>
<span class="kicker">{esc(cat_name(p['cat']))}</span>
<h3><a href="{p['url']}">{esc(p['title'])}</a></h3>
<p class="excerpt">{esc(p['desc'])}</p>
<span class="meta">{tr_date(p['date'])} · {p['minutes']} dk okuma</span>
</article>"""


def write(path, content):
    full = os.path.join(OUT, path.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


# ---------------------------------------------------------------- üretim
def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, "images"), os.path.join(OUT, "images"))
    if os.path.isdir(os.path.join(ROOT, "videos")):
        shutil.copytree(os.path.join(ROOT, "videos"), os.path.join(OUT, "videos"))
    for f in os.listdir(os.path.join(ROOT, "assets")):
        shutil.copy(os.path.join(ROOT, "assets", f), OUT)

    # --- yazılar
    posts = []
    pdir = os.path.join(ROOT, "content", "posts")
    for fn in sorted(os.listdir(pdir)):
        if not fn.endswith(".md"):
            continue
        meta, body = parse_front(open(os.path.join(pdir, fn), encoding="utf-8").read())
        html, h2s, has_product = md(body)
        slug, cat = meta["slug"], meta["category"]
        posts.append(dict(
            title=meta["title"], desc=meta["description"], slug=slug, cat=cat,
            date=meta["date"], img=f"/images/{meta['image']}.webp",
            thumb=f"/images/{meta['image']}-kucuk.webp", alt=meta.get("image_alt", ""),
            order=int(meta.get("order", 99)),
            url=f"/{cat}/{slug}/", html=html, h2s=h2s, has_product=has_product,
            minutes=max(2, round(word_count(html) / 200)),
        ))
    posts.sort(key=lambda p: (p["date"], -p["order"]), reverse=True)
    posts.sort(key=lambda p: (p["date"], -p["order"]), reverse=True)
    active = {p["cat"] for p in posts}
    cats_active = [c for c in CATEGORIES if c[0] in active]

    # --- yazı sayfaları
    for p in posts:
        same = [q for q in posts if q["cat"] == p["cat"] and q is not p]
        rest = [q for q in posts if q is not p and q not in same]
        related = (same + rest)[:3]
        toc = ""
        if len(p["h2s"]) >= 4:
            toc = ('<nav class="toc" aria-label="Bu yazıda"><strong>Bu yazıda</strong><ol>'
                   + "".join(f'<li><a href="#{slugify(t)}">{inline(t)}</a></li>' for t in p["h2s"])
                   + "</ol></nav>")
        disclosure = ('<p class="disclosure">Bu yazıdaki ürün bağlantıları satış ortaklığı bağlantısı olabilir. '
                      '<a href="/satis-ortakligi-bildirimi/">Ayrıntılar</a></p>') if p["has_product"] else ""
        iso = p["date"]
        ld = {
            "@context": "https://schema.org", "@type": "Article",
            "headline": p["title"], "description": p["desc"],
            "image": [SITE_URL + p["img"]], "datePublished": iso, "dateModified": iso,
            "author": {"@type": "Organization", "name": SITE_NAME},
            "publisher": {"@type": "Organization", "name": SITE_NAME},
            "mainEntityOfPage": SITE_URL + p["url"], "inLanguage": "tr",
        }
        extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
        page = head(p["title"], p["desc"], p["url"], image=p["img"], extra=extra)
        page += header(active, p["cat"])
        page += f"""<article class="post wrap-narrow">
<nav class="crumbs" aria-label="Konum"><a href="/">Ana sayfa</a> / <a href="/{p['cat']}/">{esc(cat_name(p['cat']))}</a></nav>
<h1>{esc(p['title'])}</h1>
<p class="meta">{tr_date(p['date'])} · {p['minutes']} dk okuma</p>
{disclosure}
<figure class="cover"><img src="{p['img']}" width="1600" height="900" alt="{esc(p['alt'])}" fetchpriority="high"><figcaption>Kapak görseli yapay zekâ ile üretilmiştir.</figcaption></figure>
{toc}
<div class="prose">
{p['html']}
</div>
</article>
<section class="wrap related">
<h2>Bunları da beğenebilirsin</h2>
<div class="grid">{''.join(card(q) for q in related)}</div>
</section>
"""
        page += footer()
        write(p["url"] + "index.html", page)

    # --- kategori sayfaları
    for slug, name, desc in cats_active:
        items = [p for p in posts if p["cat"] == slug]
        page = head(name, desc, f"/{slug}/")
        page += header(active, slug)
        page += f"""<section class="wrap cat-head"><nav class="crumbs" aria-label="Konum"><a href="/">Ana sayfa</a> / {esc(name)}</nav>
<h1>{esc(name)}</h1><p class="lead">{esc(desc)}</p></section>
<section class="wrap"><div class="grid">{''.join(card(p) for p in items)}</div></section>
"""
        page += footer()
        write(f"/{slug}/index.html", page)

    # --- ana sayfa
    hero = posts[0]
    others = posts[1:]
    cat_cards = "".join(
        f'<a class="cat-card" href="/{s}/"><span>{esc(n)}</span><small>{esc(d)}</small></a>'
        for s, n, d in cats_active)
    insta_band = ""
    if INSTAGRAM_URL:
        insta_band = (f'<section class="band"><div class="wrap band-row"><div><h2>Günlük kombinler Instagram\'da</h2>'
                      f'<p>Yeni kombinleri ilk orada paylaşıyoruz: {esc(INSTAGRAM_HANDLE)}</p></div>'
                      f'<a class="btn btn-light" href="{INSTAGRAM_URL}" target="_blank" rel="noopener">Takip et</a></div></section>')
    page = head(SITE_NAME, TAGLINE + ".", "/", image=hero["img"])
    page += header(active)
    page += f"""<section class="wrap hero">
<a class="hero-img" href="{hero['url']}" tabindex="-1" aria-hidden="true"><img src="{hero['img']}" width="1600" height="900" alt="" fetchpriority="high"></a>
<div class="hero-text">
<span class="kicker">Öne çıkan · {esc(cat_name(hero['cat']))}</span>
<h1><a href="{hero['url']}">{esc(hero['title'])}</a></h1>
<p>{esc(hero['desc'])}</p>
<a class="btn btn-dark btn-lg" href="{hero['url']}">Yazıyı oku</a>
</div>
</section>
<section class="wrap" aria-label="Kategoriler"><div class="cat-grid">{cat_cards}</div></section>
<section class="wrap latest">
<h2>Son yazılar</h2>
<div class="grid">{''.join(card(p) for p in others)}</div>
</section>
{insta_band}
"""
    page += footer()
    write("/index.html", page)

    # --- sabit sayfalar
    cdir = os.path.join(ROOT, "content", "pages")
    for fn in sorted(os.listdir(cdir)):
        if not fn.endswith(".md"):
            continue
        meta, body = parse_front(open(os.path.join(cdir, fn), encoding="utf-8").read())
        html, _, _ = md(body)
        slug = meta["slug"]
        noindex = meta.get("noindex") == "evet"
        page = head(meta["title"], meta["description"], f"/{slug}/", noindex=noindex)
        page += header(active)
        page += f"""<article class="wrap-narrow page"><h1>{esc(meta['title'])}</h1>
<div class="prose">{html}</div></article>
"""
        page += footer()
        write(f"/{slug}/index.html", page)

    # --- 404
    page = head("Sayfa bulunamadı", "Aradığın sayfa bulunamadı.", "/404.html", noindex=True)
    page += header(active)
    page += """<section class="wrap-narrow page"><h1>Sayfa bulunamadı</h1>
<div class="prose"><p>Aradığın sayfa taşınmış ya da hiç var olmamış olabilir.</p>
<p><a class="btn btn-dark" href="/">Ana sayfaya dön</a></p></div></section>
"""
    page += footer()
    write("/404.html", page)

    # --- sitemap + robots
    urls = [("/", max(p["date"] for p in posts))]
    urls += [(f"/{s}/", max(p["date"] for p in posts if p["cat"] == s)) for s, _, _ in cats_active]
    urls += [(p["url"], p["date"]) for p in posts]
    today = datetime.date.today().isoformat()
    for s, _ in PAGES_FOOTER:
        urls.append((f"/{s}/", today))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, d in urls:
        sm.append(f"<url><loc>{SITE_URL}{u}</loc><lastmod>{d}</lastmod></url>")
    sm.append("</urlset>")
    write("/sitemap.xml", "\n".join(sm))
    write("/robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(f"Tamam: {len(posts)} yazı, {len(cats_active)} kategori, {len(PAGES_FOOTER)} sabit sayfa -> {OUT}")


if __name__ == "__main__":
    main()
