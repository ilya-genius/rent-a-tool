#!/usr/bin/env python3
"""
Генератор статического сайта аренды инструмента.

  data/catalog.json  — контакты, категории, инструменты, цены
  photos/            — ваши фото (любой jpg/png/webp), имя файла = slug:
                         photos/<slug инструмента>.jpg   — фото инструмента
                         photos/cat-<slug категории>.jpg — фото категории (иначе берётся фото первого инструмента)
                         photos/hero.jpg                 — большое фото на главной
                       полный список имён — в photos/СПИСОК.txt (создаётся при сборке)
  html/              — готовый сайт (его и отдаёт nginx)

Запуск:  python3 build.py
Если установлен Pillow (pip install pillow), фото уменьшаются и пережимаются в webp.
"""
import json
import os
import re
import shutil
from datetime import date
from html import escape as e
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:  # без Pillow фото просто копируются
    Image = None

ROOT = Path(__file__).parent
OUT = ROOT / "html"
SRC_PHOTOS = ROOT / "photos"
OUT_PHOTOS = OUT / "images" / "photos"
DATA = json.loads((ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))

S = DATA["site"]
CATS = DATA["categories"]
CAT = {c["slug"]: c for c in CATS}
TOOLS = DATA["tools"]
V = date.today().strftime("%Y%m%d")
# Для GitHub Pages сайт лежит в подпапке: BASE_PATH=/rent-a-tool python3 build.py
# Такая сборка ещё и закрыта от поисковиков (это демо, не основной домен).
BASE = os.environ.get("BASE_PATH", "").rstrip("/")
EXTS = (".webp", ".jpg", ".jpeg", ".png", ".avif")


# ───────────────────────── фото ─────────────────────────

def photo(name, max_side=1100):
    """Ищет photos/<name>.*, кладёт оптимизированную копию в html/images/photos/ и возвращает URL."""
    src = next((SRC_PHOTOS / f"{name}{x}" for x in EXTS if (SRC_PHOTOS / f"{name}{x}").exists()), None)
    if not src:
        return None
    OUT_PHOTOS.mkdir(parents=True, exist_ok=True)
    if Image:
        dst = OUT_PHOTOS / f"{name}.webp"
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            im = ImageOps.exif_transpose(Image.open(src))
            im.thumbnail((max_side, max_side))
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
            im.save(dst, "WEBP", quality=82, method=6)
    else:
        dst = OUT_PHOTOS / src.name
        shutil.copy2(src, dst)
    return f"/images/photos/{dst.name}"


for t in TOOLS:
    t.setdefault("icon", CAT[t["cat"]]["icon"])
    t["photo"] = photo(t["slug"])
for c in CATS:
    items = [t for t in TOOLS if t["cat"] == c["slug"]]
    c["items"] = items
    c["min_price"] = min((t["price"] for t in items), default=0)
    c["photo"] = photo(f"cat-{c['slug']}") or next((t["photo"] for t in items if t["photo"]), None)
HERO = photo("hero", 1800)
# авторы чужих фото (лицензии CC требуют их указывать); показываем только для фото, которые реально есть
CREDITS = [c for c in DATA.get("photo_credits", []) if any((SRC_PHOTOS / f"{c['file']}{x}").exists() for x in EXTS)]


def plural(n, one, few, many):
    n = abs(n) % 100
    if 11 <= n <= 19:
        return many
    n %= 10
    return one if n == 1 else few if 2 <= n <= 4 else many


def icon(name, cls="i"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="/images/tools.svg#i-{name}"/></svg>'


def pic(src, alt, icon_name, cls="", eager=False):
    """Фото, а пока его нет — нейтральная заглушка с силуэтом инструмента."""
    if src:
        load = 'fetchpriority="high"' if eager else 'loading="lazy"'
        return f'<img class="{cls}" src="{src}" alt="{e(alt)}" {load} decoding="async">'
    return f'<span class="ph {cls}"><svg viewBox="0 0 240 160" aria-hidden="true"><use href="/images/tools.svg#{icon_name}"/></svg><small>фото скоро</small></span>'


def rub(n):
    return f"{n}&nbsp;руб."


# ───────────────────────── layout ─────────────────────────

def layout(*, title, desc, path, body, ld=None, active=None):
    url = S["domain"] + path
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (ld or []))
    cats_nav = "".join(
        f'<a href="/catalog/{c["slug"]}.html"{" class=on" if active == c["slug"] else ""}>{e(c["name"])}</a>' for c in CATS)
    tel = S["phone_raw"]
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#ffffff">{'<meta name="robots" content="noindex, nofollow">' if BASE else ''}
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ru_BY">
<link rel="icon" href="/images/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/fonts/manrope-cyrillic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/style.css?v={V}">
<script src="/js/app.js?v={V}" defer></script>
{ld_html}
</head>
<body>

<div class="topbar">
  <div class="wrap topbar-in">
    <span>{icon('pin')}{e(S['address'])}</span>
    <span>{icon('clock')}{e(S['hours'])}</span>
  </div>
</div>

<header class="hdr">
  <div class="wrap hdr-in">
    <a href="/" class="logo" aria-label="{e(S['brand'])} — на главную">
      <span class="logo-top">{e(S['logo_top'])}</span>
      <span class="logo-bot">{e(S['logo_bottom'])}</span>
    </a>
    <form class="hsearch" action="/catalog/" role="search">
      <input type="search" name="q" placeholder="Поиск: перфоратор, болгарка, генератор…" aria-label="Поиск по каталогу">
      <button type="submit" aria-label="Найти">{icon('search')}</button>
    </form>
    <div class="hdr-contacts">
      <a class="hdr-phone" href="tel:{tel}">{e(S['phone'])}</a>
      <span class="hdr-note">звоните, подскажем что взять</span>
    </div>
    <button class="burger" type="button" data-menu aria-label="Каталог" aria-expanded="false">{icon('menu')}</button>
  </div>
  <nav class="catnav" id="catnav" aria-label="Категории">
    <div class="wrap catnav-in">
      <a href="/catalog/" class="catnav-all{' on' if active == 'all' else ''}">{icon('grid')}Весь каталог</a>
      {cats_nav}
    </div>
  </nav>
</header>

<main>
{body}
</main>

<footer class="ftr">
  <div class="wrap ftr-in">
    <div>
      <a href="/" class="logo logo-inv"><span class="logo-top">{e(S['logo_top'])}</span><span class="logo-bot">{e(S['logo_bottom'])}</span></a>
      <p>Прокат строительного и электроинструмента в {e(S['city'])}е и районе.</p>
    </div>
    <div>
      <h4>Контакты</h4>
      <a class="ftr-phone" href="tel:{tel}">{e(S['phone'])}</a>
      <p>{e(S['address'])}<br>{e(S['hours'])}</p>
    </div>
    <div class="ftr-cats">
      <h4>Каталог</h4>
      <div>{''.join(f'<a href="/catalog/{c["slug"]}.html">{e(c["name"])}</a>' for c in CATS)}</div>
    </div>
  </div>
  <div class="wrap ftr-bot"><span>© {date.today().year} {e(S['brand'])}, {e(S['city'])}. Цены указаны за сутки аренды.</span>{'<a href="/foto.html">Источники фото</a>' if CREDITS else ""}</div>
</footer>

<div class="mbar">
  <a href="tel:{tel}" class="mbar-call">{icon('phone')}Позвонить</a>
</div>
</body>
</html>
"""


# ───────────────────────── блоки ─────────────────────────

def card(t):
    spec = " · ".join(v for _, v in t["specs"][:2])
    search = " ".join([t["name"], t["brand"], t["model"], CAT[t["cat"]]["name"]]).lower()
    return f"""<article class="card" data-search="{e(search)}">
  <a class="card-img" href="/tool/{t['slug']}.html">{pic(t['photo'], t['name'], t['icon'])}</a>
  <div class="card-body">
    <h3 class="card-title"><a href="/tool/{t['slug']}.html">{e(t['name'])}</a></h3>
    <p class="card-spec">{e(spec)}</p>
    <div class="card-price"><b>{rub(t['price'])}</b><span>/ сутки</span></div>
  </div>
</article>"""


def cat_tile(c):
    return f"""<a class="tile" href="/catalog/{c['slug']}.html">
  <span class="tile-img">{pic(c['photo'], c['name'], c['icon'])}</span>
  <span class="tile-name">{e(c['name'])}</span>
  <span class="tile-meta">{len(c['items'])} {plural(len(c['items']), 'модель', 'модели', 'моделей')} · от {rub(c['min_price'])}</span>
</a>"""


def crumbs(items):
    parts = [f'<a href="{h}">{e(n)}</a>' if h else f"<span>{e(n)}</span>" for h, n in items]
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, **({"item": S["domain"] + h} if h else {})}
        for i, (h, n) in enumerate(items)]}
    return f'<nav class="crumbs" aria-label="Навигация">{" → ".join(parts)}</nav>', ld


def conditions():
    return f"""<div class="cond">
  <div class="cond-col">
    <h3>Что нужно, чтобы взять инструмент</h3>
    <ul class="ticks">
      <li>Паспорт или вид на жительство</li>
      <li>Залог — зависит от инструмента, указан на его странице. Возвращаем сразу, когда сдаёте инструмент</li>
      <li>Организациям — договор, оплата по счёту, закрывающие документы</li>
    </ul>
  </div>
  <div class="cond-col">
    <h3>Как считаем</h3>
    <ul class="ticks">
      <li>Цена указана за сутки — это 24 часа с момента выдачи</li>
      <li>На долгий срок (неделя, месяц) — звоните, сделаем цену ниже</li>
      <li>Продлить аренду можно по телефону, не приезжая к нам</li>
    </ul>
  </div>
  <div class="cond-col">
    <h3>Если что-то сломалось</h3>
    <ul class="ticks">
      <li>Перед выдачей проверяем инструмент при вас</li>
      <li>Отказал по износу — меняем на исправный без доплаты</li>
      <li>Расходники (буры, диски, электроды) можно купить у нас на месте</li>
    </ul>
  </div>
</div>"""


def contacts_block():
    lon, lat = S["map_ll"].split(",")
    return f"""<section class="sec sec-gray" id="contacts">
  <div class="wrap contacts">
    <div class="contacts-info">
      <h2>Где нас найти</h2>
      <dl>
        <dt>Адрес пункта проката</dt><dd>{e(S['address'])}</dd>
        <dt>Телефон</dt><dd><a href="tel:{S['phone_raw']}">{e(S['phone'])}</a></dd>
        <dt>Режим работы</dt><dd>{e(S['hours'])}</dd>
      </dl>
    </div>
    <div class="map">
      <iframe title="Карта: {e(S['address'])}" src="https://yandex.ru/map-widget/v1/?ll={lon}%2C{lat}&z=17&pt={lon},{lat},pm2rdm&scroll=false" loading="lazy" referrerpolicy="no-referrer"></iframe>
    </div>
  </div>
</section>"""


def business_ld():
    return {"@context": "https://schema.org", "@type": "LocalBusiness", "name": S["brand"], "telephone": S["phone"], "url": S["domain"],
            "address": {"@type": "PostalAddress", "streetAddress": S["address"], "addressLocality": S["city"], "addressCountry": "BY"},
            "openingHours": "Mo-Su 08:00-20:00"}


# ───────────────────────── страницы ─────────────────────────

def page_index():
    popular = [t for t in TOOLS if t.get("popular")][:8]
    min_price = min(t["price"] for t in TOOLS)
    hero_img = f'<img class="hero-photo" src="{HERO}" alt="" fetchpriority="high">' if HERO else ""
    body = f"""
<section class="hero{' hero-has-photo' if HERO else ''}">
  {hero_img}
  <div class="wrap">
    <div class="hero-in">
      <h1>Аренда строительного инструмента в&nbsp;{e(S['city'])}е</h1>
      <p>Перфораторы, отбойные молотки, болгарки, виброплиты, генераторы, леса — всего {len(TOOLS)} позиций на складе. Выдаём по паспорту, цены от {rub(min_price)} в сутки.</p>
      <div class="hero-btns">
        <a class="btn btn-y" href="/catalog/">Смотреть каталог</a>
        <a class="btn btn-line" href="tel:{S['phone_raw']}">{icon('phone')}{e(S['phone'])}</a>
      </div>
      <ul class="hero-facts">
        <li>{icon('check')}Инструмент проверяем перед каждой выдачей</li>
        <li>{icon('check')}Выдаём по паспорту за 5 минут</li>
        <li>{icon('check')}Работаем ежедневно с 8:00 до 20:00</li>
      </ul>
    </div>
  </div>
</section>

<section class="sec">
  <div class="wrap">
    <div class="sec-head"><h2>Каталог инструмента</h2><a href="/catalog/">Весь каталог →</a></div>
    <div class="tiles">{''.join(cat_tile(c) for c in CATS)}</div>
  </div>
</section>

<section class="sec sec-gray">
  <div class="wrap">
    <div class="sec-head"><h2>Чаще всего берут</h2><a href="/catalog/">Все {len(TOOLS)} позиций →</a></div>
    <div class="grid">{''.join(card(t) for t in popular)}</div>
  </div>
</section>

<section class="sec" id="usloviya">
  <div class="wrap">
    <div class="sec-head"><h2>Условия аренды</h2></div>
    {conditions()}
  </div>
</section>

{contacts_block()}
"""
    return layout(
        title=f"Аренда строительного инструмента в {S['city']}е — от {min_price} руб./сутки",
        desc=f"Прокат перфораторов, отбойных молотков, болгарок, виброплит, генераторов и другого инструмента в {S['city']}е. Выдача по паспорту, работаем ежедневно.",
        path="/", body=body, ld=[business_ld()])


def page_catalog(cat=None):
    items = cat["items"] if cat else TOOLS
    if cat:
        title = f"{cat['name']} в аренду в {S['city']}е — от {cat['min_price']} руб./сутки"
        h1, lead, path = cat["name"], cat["desc"], f"/catalog/{cat['slug']}.html"
        cr, cr_ld = crumbs([("/", "Главная"), ("/catalog/", "Каталог"), (None, cat["name"])])
    else:
        title = f"Каталог инструмента в аренду — {S['city']}"
        h1, lead, path = "Каталог инструмента", "Цены указаны за сутки аренды. Нужен инструмент на неделю или месяц — позвоните, договоримся о цене.", "/catalog/"
        cr, cr_ld = crumbs([("/", "Главная"), (None, "Каталог")])
    side = "".join(
        f'<a href="/catalog/{c["slug"]}.html"{" class=on" if cat and cat["slug"] == c["slug"] else ""}>{e(c["name"])}<span>{len(c["items"])}</span></a>'
        for c in CATS)
    body = f"""
<div class="wrap page">
  {cr}
  <div class="catalog">
    <aside class="side">
      <a href="/catalog/"{' class="on"' if not cat else ''}>Весь каталог<span>{len(TOOLS)}</span></a>
      {side}
    </aside>
    <div>
      <h1>{e(h1)}</h1>
      <p class="lead">{e(lead)}</p>
      <p class="found" data-found hidden></p>
      <div class="grid grid-3" data-grid>{''.join(card(t) for t in items)}</div>
      <div class="empty" data-empty hidden>
        <p><b>Ничего не нашлось.</b> Позвоните — подскажем, есть ли нужный инструмент.</p>
        <a class="btn btn-y" href="tel:{S['phone_raw']}">{icon('phone')}{e(S['phone'])}</a>
      </div>
    </div>
  </div>
</div>"""
    return layout(title=title, desc=f"{lead} Аренда в {S['city']}е.", path=path, body=body, ld=[cr_ld],
                  active=cat["slug"] if cat else "all")


def page_tool(t):
    c = CAT[t["cat"]]
    cr, cr_ld = crumbs([("/", "Главная"), ("/catalog/", "Каталог"), (f"/catalog/{c['slug']}.html", c["name"]), (None, t["name"])])
    specs = "".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in t["specs"])
    kit = "".join(f"<li>{e(k)}</li>" for k in t["kit"])
    kit_html = f'<h2>Комплектация</h2><ul class="ticks">{kit}</ul>' if kit else ""
    note = f'<p class="note">{e(t["note"])}</p>' if t.get("note") else ""
    others = [x for x in c["items"] if x["slug"] != t["slug"]]
    others += [x for x in TOOLS if x.get("popular") and x["cat"] != t["cat"]][: max(0, 4 - len(others))]
    ld = {"@context": "https://schema.org", "@type": "Product", "name": t["name"], "brand": {"@type": "Brand", "name": t["brand"]},
          "model": t["model"], "description": t["desc"], "category": c["name"], **({"image": S["domain"] + t["photo"]} if t["photo"] else {}),
          "offers": {"@type": "Offer", "price": t["price"], "priceCurrency": "BYN", "availability": "https://schema.org/InStock"}}
    body = f"""
<div class="wrap page">
  {cr}
  <div class="tool">
    <div class="tool-img">{pic(t['photo'], t['name'], t['icon'], eager=True)}</div>
    <div class="tool-info">
      <h1>{e(t['name'])}</h1>
      <p class="tool-desc">{e(t['desc'])}</p>
      <div class="pricebox">
        <div class="pricebox-main"><b>{rub(t['price'])}</b><span>за сутки</span></div>
        <div class="pricebox-row"><span>Залог</span><b>{rub(t['deposit'])}</b></div>
        <div class="pricebox-row"><span>Наличие</span><b class="ok">есть на складе</b></div>
        <a class="btn btn-y btn-wide" href="tel:{S['phone_raw']}">{icon('phone')}Позвонить и забронировать</a>
      </div>
      {note}
      <p class="small">Нужен на неделю или дольше — скажите по телефону, посчитаем дешевле.</p>
    </div>
  </div>
  <div class="tool-more">
    <div><h2>Характеристики</h2><table class="specs">{specs}</table></div>
    <div>{kit_html}</div>
  </div>
</div>
<section class="sec sec-gray">
  <div class="wrap">
    <div class="sec-head"><h2>Ещё из раздела «{e(c['name'])}»</h2><a href="/catalog/{c['slug']}.html">Все →</a></div>
    <div class="grid">{''.join(card(x) for x in others[:4])}</div>
  </div>
</section>"""
    return layout(
        title=f"{t['name']} — аренда в {S['city']}е, {t['price']} руб./сутки",
        desc=f"Аренда: {t['name']}. {t['desc']} {t['price']} руб. в сутки, залог {t['deposit']} руб.",
        path=f"/tool/{t['slug']}.html", body=body, ld=[ld, cr_ld], active=c["slug"])


def page_credits():
    rows = "".join(
        f'<li><b>{e(c["what"])}</b><br>Автор: {e(c["author"])} · '
        f'<a href="{e(c["url"])}" target="_blank" rel="noopener">{e(c["source"])}</a> · '
        f'лицензия <a href="{e(c["license_url"])}" target="_blank" rel="noopener">{e(c["license"])}</a></li>'
        for c in CREDITS)
    body = f"""<div class="wrap page credits"><h1>Источники фото</h1><p class="lead">Часть фотографий на сайте взята из открытых источников и используется по свободным лицензиям.</p><ul>{rows}</ul></div>"""
    return layout(title="Источники фото", desc="Авторы и лицензии фотографий на сайте", path="/foto.html", body=body)


def page_404():
    body = f"""<div class="wrap page nf"><h1>Страница не найдена</h1><p class="lead">Возможно, инструмент убрали из каталога. Посмотрите, что есть сейчас:</p><a class="btn btn-y" href="/catalog/">Открыть каталог</a></div>"""
    return layout(title="Страница не найдена", desc="Страница не найдена", path="/404.html", body=body)


def sitemap():
    urls = ["/", "/catalog/"] + [f"/catalog/{c['slug']}.html" for c in CATS] + [f"/tool/{t['slug']}.html" for t in TOOLS]
    today = date.today().isoformat()
    items = "".join(f"<url><loc>{S['domain']}{u}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>\n'


def photo_list():
    lines = ["Положите фото в эту папку с такими именами (расширение любое: jpg, png, webp).",
             "Отмечено [есть] — фото уже найдено.", "",
             f"{'[есть]' if HERO else '[    ]'} hero  — большое фото для главной (широкое, например человек с инструментом на объекте)", ""]
    for c in CATS:
        has_own = any((SRC_PHOTOS / f"cat-{c['slug']}{x}").exists() for x in EXTS)
        lines.append(f"── {c['name']}")
        lines.append(f"{'[есть]' if has_own else '[    ]'} cat-{c['slug']}  — фото категории (необязательно)")
        for t in c["items"]:
            lines.append(f"{'[есть]' if t['photo'] else '[    ]'} {t['slug']}  — {t['name']}")
        lines.append("")
    return "\n".join(lines)


def write(rel, text):
    if BASE and rel.endswith(".html"):
        text = re.sub(r'((?:href|src|action)=")/(?!/)', rf"\1{BASE}/", text)
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def main():
    for d in ("catalog", "tool"):
        shutil.rmtree(OUT / d, ignore_errors=True)
    write("index.html", page_index())
    write("catalog/index.html", page_catalog())
    for c in CATS:
        write(f"catalog/{c['slug']}.html", page_catalog(c))
    for t in TOOLS:
        write(f"tool/{t['slug']}.html", page_tool(t))
    write("404.html", page_404())
    if CREDITS:
        write("foto.html", page_credits())
    else:
        (OUT / "foto.html").unlink(missing_ok=True)
    write("sitemap.xml", sitemap())
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {S['domain']}/sitemap.xml\n")
    SRC_PHOTOS.mkdir(exist_ok=True)
    (SRC_PHOTOS / "СПИСОК.txt").write_text(photo_list(), encoding="utf-8")
    have = sum(1 for t in TOOLS if t["photo"])
    print(f"OK: {3 + len(CATS) + len(TOOLS)} страниц → {OUT}")
    print(f"Фото: {have} из {len(TOOLS)} инструментов, hero: {'есть' if HERO else 'нет'}. Список имён — photos/СПИСОК.txt")


if __name__ == "__main__":
    main()
