# Аренда инструмента — сайт

Статический сайт: HTML + CSS + чуть-чуть JS. Отдаётся через nginx в Docker.

## Как обновить
1. Контакты, категории, инструменты и цены — в `data/catalog.json`.
2. Фото кладёте в `photos/`, имя файла = slug инструмента (`photos/perforator-makita-hr2470.jpg`).
   Полный список имён — `photos/СПИСОК.txt`. Можно ещё `photos/hero.jpg` (большое фото на главной)
   и `photos/cat-<категория>.jpg` (фото категории).
3. `python3 build.py` — пересобирает страницы в `html/`. С установленным Pillow фото сжимаются в webp.

## Локально
    python3 -m http.server 8000 -d html

## Демо на GitHub Pages
При каждом push в `main` GitHub Actions сам собирает сайт и публикует его на
`https://<логин>.github.io/rent-a-tool/` (`.github/workflows/pages.yml`).
Один раз включить: Settings → Pages → Source: **GitHub Actions**.
Эта сборка закрыта от поисковиков (`noindex`).

## Деплой
    docker build -t rent-a-tool . && docker run -d -p 80:80 rent-a-tool
