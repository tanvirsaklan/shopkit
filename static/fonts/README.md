# Fonts

Put your `.ttf` files here. `static/css/main.css` loads them by these names:

| File | Family | Weight |
|------|--------|--------|
| primary-regular.ttf   | Primary   | 400 |
| primary-medium.ttf    | Primary   | 500 |
| primary-bold.ttf      | Primary   | 700 |
| secondary-regular.ttf | Secondary | 400 |
| secondary-bold.ttf    | Secondary | 700 |
| accent-regular.ttf    | Accent    | 400 |

Rename any font you download to these names (e.g. Poppins-Regular.ttf -> primary-regular.ttf).
Missing files are fine; the browser uses the system fonts until you add them.
Which family is used where (body, headings, prices, buttons, nav) is set in the `ROLES` block of `main.css`.
Bengali/Arabic/other scripts: use a font that contains those glyphs as your Primary font.
