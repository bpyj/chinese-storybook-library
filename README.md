# 小小故事屋 · Chinese Storybook Library

A static simplified-Chinese reading library for children, based on the existing storybook reader. No backend or package installation required.

## Run locally
Serve the repository root over HTTP (e.g. `python3 -m http.server 8000`) and open `http://localhost:8000/`. Do not open through file:// because the reader fetches JSON.

## Add a book
- Create `books/<book-id>/book.json`, using `books/hua-she-tian-zu/book.json` as a template.
- Add the book to `books/catalog.json`; ensure the page count, ID, edition, and bookFile match.
- Each page contains `hanzi`, `pinyin`, `english`, `words` (Chinese, pinyin, English), `grammar`, and an optional image path relative to book.json. Until illustrated, each page uses a clearly labelled placeholder.
- Add text-free WebP illustrations to `pages/`. Supply `image` and descriptive `alt` on each page; add a catalogue `cover` path relative to repository root.
- Optional recorded Mandarin/English audio goes in `audio/`. Map locale to file on a page, e.g. `"audio":{"zh-CN":"audio/page-01.mp3"}`. Use the device voice by default. Pinyin modes read the Chinese text, not the Latin-script pinyin.
- Increase edition if page order changes. Progress and favourites are stored per browser.
- Story text is editable independently of the interface. Prototype 画蛇添足 is a simplified retelling of the traditional tale; the historical wine prize is retained.

## Add a game (optional)
Add a `game` object to a book JSON with `version` and a `questions` array. The reader offers 游戏时间 after the final page. Each question needs `prompt`, `options` (two to four objects with `label` and optional `icon` or `image` + `alt`), zero-based `answer`, and `explanation`. Optional `pinyin`, `english`, and `explanationEnglish` support hints. Use `type: "picture"` for picture cards or `type: "choice"` for text/icon cards. Images resolve relative to the book JSON. Question narration uses the device Mandarin voice; completion stars save locally per book and game version. See `books/manman-friends/book.json` for the working example.

## GitHub Pages
In Settings → Pages select Deploy from a branch → main → / (root), then save. No custom domain or build system is required. GitHub Pages may take a few minutes to publish.
