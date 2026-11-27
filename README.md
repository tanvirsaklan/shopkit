# Shopkit

A Django e-commerce starter I can reuse for any client. The idea is simple: every client gets the same codebase, and everything that differs (company name, contacts, address, chat icons, Meta keys, colours, shipping) lives in one `.env` file.

It comes with a storefront (product grid and slider, search with suggestions, cart, coupons, checkout), email/phone/password accounts, a staff dashboard with a rich-text product editor and sales charts, and Facebook/Instagram/WhatsApp tracking that matches what you see in Meta.

Stack: Django, plain HTML/CSS/JS, SQLite by default (Postgres via `DATABASE_URL`).

## Screenshots

### Storefront

![Home page](source/screenshots/home.png)

| Product page | Search suggestions |
|---|---|
| ![Product page](source/screenshots/product-page.png) | ![Search suggestions](source/screenshots/search.png) |

| Product list | Cart |
|---|---|
| ![Product list](source/screenshots/product-list.png) | ![Cart](source/screenshots/cart.png) |

### Dashboard

![Sales overview](source/screenshots/dashboard-overview.png)

| Traffic and Meta analytics | Product editor |
|---|---|
| ![Analytics](source/screenshots/dashboard-analytics.png) | ![Product editor](source/screenshots/product-editor.png) |

### On mobile

| Home | Product | Menu |
|---|---|---|
| ![Mobile home](source/screenshots/mobile-home.png) | ![Mobile product](source/screenshots/mobile-product.png) | ![Mobile menu](source/screenshots/mobile-menu.png) |

## Quick setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # open it and fill in the company details
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open:

- Store: http://localhost:8000
- Dashboard: http://localhost:8000/dashboard/ (log in with the superuser you just made)

Want to see it with some products in it first? Run `python manage.py seed_demo`.

Before it looks like the client's shop, drop their logo files into `static/images/logo/` and their fonts into `static/fonts/` (each folder has a README with the file names).

Everything else, including going live, is in [GUIDE.md](GUIDE.md).