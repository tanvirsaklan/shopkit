# SHOPKIT – Deployment Guide

A reusable Django e-commerce skeleton. **One `.env` file = one customer's shop.**
Clone the project, fill in `.env`, drop in logo/fonts, add products, deploy.

---

## 1. Project map (where to change what)

```
shopkit/
├── .env                    ← ALL customer info + switches (company, chat icons, Meta, theme, shipping…)
├── .env.example            ← template for .env (copy it)
├── config/settings.py      ← reads .env. Normally never edited.
├── static/
│   ├── css/main.css        ← MASTER styling: fonts, colour profiles, shapes, buttons, layout
│   ├── css/dashboard.css   ← admin-dashboard layout only
│   ├── fonts/*.ttf         ← customer fonts (names listed in fonts/README.md)
│   ├── images/logo/        ← logo-32/64/128/192/256/512.png + logo.svg (always here)
│   └── js/                 ← main.js (store), search.js (suggestions), dashboard.js, charts.js
├── templates/              ← base.html, partials/ (header, footer, chat widget, product card), store/, accounts/, dashboard/
├── accounts/               ← custom user: email + phone + password; login by email OR phone
├── store/                  ← products, categories, discounts, coupons, cart, checkout, orders
├── dashboard/              ← staff-only pages: products, coupons, discounts, banners, orders, analytics
└── tracking/               ← Meta Pixel + Conversions API + own analytics + webhook + catalog feed
```

## 2. Quick start (local)

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit .env
python manage.py migrate
python manage.py createsuperuser                       # asks for email, phone, password
python manage.py seed_demo                             # OPTIONAL demo products to preview the look
python manage.py runserver
```
* Store: http://localhost:8000
* Dashboard: http://localhost:8000/dashboard/ (log in with the superuser; any user with `is_staff` can enter)
* Advanced Django admin: http://localhost:8000/django-admin/

## 3. Checklist for a NEW customer

1. Copy the project folder (or `git clone`) and create a new `.env` from `.env.example`.
2. **Company**: fill `COMPANY_*`, social URLs, `SITE_URL`, `TIME_ZONE`, currency.
3. **Logo**: replace files in `static/images/logo/` (same names, see its README).
4. **Fonts**: put `.ttf` files in `static/fonts/` (see its README), choose roles in `main.css`.
5. **Look**: set `THEME`, `THEME_MODE`, `THEME_SHAPE` in `.env`.
6. **Chat icons**: set `CHAT_ICON_*` (section 6).
7. **Meta**: set `META_*` (section 7).
8. Run migrations, create the superuser, log in to `/dashboard/`.
9. Add categories → products → home banners → discounts/coupons.
10. Set `DEBUG=False`, a strong `SECRET_KEY`, real `ALLOWED_HOSTS`, then deploy (section 10).

## 4. `.env` reference

| Group | Keys | Notes |
|---|---|---|
| Core | `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SITE_URL`, `HTTPS`, `TIME_ZONE`, `DATABASE_URL` | Empty `DATABASE_URL` = SQLite. Postgres: `postgres://user:pass@host:5432/db` |
| Company | `COMPANY_NAME`, `_LEGAL_NAME`, `_TAGLINE`, `_ABOUT`, `_EMAIL`, `_PHONE`, `_WHATSAPP`, `_ADDRESS`, `_CITY`, `_COUNTRY`, `_HOURS`, `_TAX_ID` | Shown in header, footer, emails, SEO |
| Social | `FACEBOOK_URL`, `INSTAGRAM_URL`, `YOUTUBE_URL`, `TIKTOK_URL`, `TWITTER_URL`, `FACEBOOK_PAGE_USERNAME`, `INSTAGRAM_USERNAME` | Blank = hidden |
| Chat | `CHAT_ICON_SHOW`, `CHAT_ICON_LIST`, `CHAT_ICON_BG_LINKERS`, `CHAT_GREETING` | Section 6 |
| Meta | `META_PIXEL_ID`, `META_ACCESS_TOKEN`, `META_TEST_EVENT_CODE`, `META_API_VERSION`, `META_WEBHOOK_VERIFY_TOKEN`, `META_APP_SECRET`, `META_DOMAIN_VERIFICATION` | Section 7 |
| Look | `THEME`, `THEME_MODE`, `THEME_SHAPE` | Section 5 |
| Shop | `CURRENCY_SYMBOL`, `CURRENCY_CODE`, `SHIPPING_FLAT_FEE`, `FREE_SHIPPING_OVER`, `LOW_STOCK_THRESHOLD`, `SEARCH_MIN_CHARS`, `PRODUCTS_PER_PAGE`, `CHECKOUT_REQUIRES_LOGIN`, `PAYMENT_METHODS` | `FREE_SHIPPING_OVER=0` = never free |
| Email | `EMAIL_*`, `DEFAULT_FROM_EMAIL` | Default prints emails to the console. Use SMTP in production |

## 5. Branding: fonts, colours, styling (`static/css/main.css`)

`main.css` has three clearly marked master sections at the top:

1. **FONTS** – `@font-face` blocks load `static/fonts/*.ttf` (families *Primary*, *Secondary*, *Accent*).
   Role variables decide where each is used: `--font-body`, `--font-heading`, `--font-price`, `--font-button`, `--font-nav`.
   Example: make headings use the Accent font → `--font-heading: var(--font-accent);`
   Need another family? Copy a `@font-face` block, add `--font-fourth: "Fourth", …`, point a role at it.
2. **COLOUR PROFILES** – `default, ocean, sunset, forest, mono, rose`. Select with `THEME=` in `.env`.
   Create your own: copy a `[data-theme="…"]` block, rename, change the hex values, set `THEME=yourname`.
   Dark mode: `THEME_MODE=dark` or `auto` (follows the visitor's device).
3. **STYLE TOKENS** – corner shapes (`THEME_SHAPE=soft|sharp|pill`), shadows, spacing, container width.

Reusable style classes: buttons `btn btn--primary|secondary|accent|outline|ghost|danger` + `btn--sm|lg|block`;
cards `card--flat|bordered|raised`; badges `badge--sale|ok|warn|out`. Components never use raw colours, so changing a token restyles the whole site **and** the dashboard charts.

## 6. Chat icons (Messenger / WhatsApp / Instagram)

```env
CHAT_ICON_SHOW=True
CHAT_ICON_LIST="messenger, whatsapp"
CHAT_ICON_BG_LINKERS="https://m.me/yourpage, https://wa.me/8801700000000"
```
* `CHAT_ICON_SHOW=False` hides everything.
* Allowed names: `messenger`, `whatsapp`, `instagram`. Order = order on screen (bottom of the stack = last).
* `CHAT_ICON_BG_LINKERS` = the link behind each icon, **same order** as the list. Leave an entry empty to auto-build it from `FACEBOOK_PAGE_USERNAME` (`m.me/…`), `COMPANY_WHATSAPP` (`wa.me/…` with a greeting) or `INSTAGRAM_USERNAME` (`ig.me/m/…`).
* Every click is recorded as a Meta **Contact** event (browser Pixel + server) and appears in *Dashboard → Traffic & Meta → Chat icon clicks*.
* A real automated chatbot is configured inside Meta (Messenger/Instagram Inbox automations, WhatsApp Business app/Cloud API). The icons open that conversation; the optional webhook (section 7) counts inbound messages.

## 7. Meta (Facebook + Instagram + WhatsApp) analytics

**How it works:** every storefront event (PageView, ViewContent, Search, AddToCart, InitiateCheckout, Purchase, CompleteRegistration, Contact) is
1. saved in our database (`AnalyticsEvent`, used by the dashboard),
2. sent from the server to Meta **Conversions API**, and
3. fired in the browser by the **Pixel** with the **same event ID** → Meta de-duplicates, so numbers match on both sides.

Setup:
1. Meta Events Manager → create a Pixel → copy the ID to `META_PIXEL_ID`.
2. Events Manager → Settings → Conversions API → *Generate access token* → `META_ACCESS_TOKEN`.
3. While testing, paste the "Test events" code into `META_TEST_EVENT_CODE`; **clear it for production**.
4. Check *Dashboard → Traffic & Meta*: the Meta panel shows sent / failed counts.
5. Domain verification: put the meta tag value in `META_DOMAIN_VERIFICATION`.
6. **Catalogue for FB/IG Shops & dynamic ads:** Commerce Manager → Data sources → *Data feed* → URL `https://YOURDOMAIN/feeds/meta-catalog.csv` (schedule daily).
7. **Attribution from Instagram / WhatsApp / Facebook posts:** tag every link you share with UTM parameters, e.g.
   `https://shop.com/products/shoe/?utm_source=whatsapp&utm_medium=broadcast&utm_campaign=eid`
   (`fbclid` and referrers from facebook/instagram are detected automatically). Orders store source/medium/campaign, so the dashboard shows revenue per channel.
8. *(Optional)* Inbound-message counts: Meta App → Webhooks → callback `https://YOURDOMAIN/meta/webhook/`, verify token = `META_WEBHOOK_VERIFY_TOKEN`; set `META_APP_SECRET` to verify signatures. Only counts are stored, never message text.

Customer email/phone are SHA-256 hashed before they go to Meta. Add a cookie-consent banner if your market requires it (GDPR etc.).

## 8. Day-to-day admin (`/dashboard/`)

* **Sales overview** – revenue, orders, average order, new customers, revenue/orders chart, status, top products, source and category charts, latest orders, low stock.
* **Traffic & Meta** – visitors, page views, conversion, funnel, traffic sources, chat clicks, inbound messages, most viewed products, top searches, Meta delivery status.
* **Products** – create/edit/delete. The description uses a **rich-text editor** (headings, lists, colours, links, inline images uploaded to `media/editor/`). Add any number of **images and videos** (upload a file or paste a YouTube/Vimeo link); first image is the cover. Descriptions are sanitised on save.
* **Categories, Home banners (hero slider)**.
* **Discounts** – automatic % or fixed price cuts with start/end dates; target specific products, categories, or leave both empty for a store-wide sale. The best applicable discount wins; the product shows the old price struck through and a "-x%" badge.
* **Coupons** – code, % or fixed, minimum order, max uses, validity window.
* **Orders** – filter, view, change status (cancelling restocks items).

## 9. Customising behaviour

| I want to… | Edit |
|---|---|
| Change header/footer layout | `templates/partials/header.html`, `footer.html` |
| Change product card | `templates/partials/product_card.html` |
| Change home page sections | `templates/store/home.html` |
| Add a payment gateway (bKash, SSLCommerz, Stripe…) | Add the key to `PAYMENT_METHODS`, add a label in `store/forms.py`, and call the gateway in `store/views.py::checkout` before `cart.clear()` |
| Change shipping rules | `store/cart.py::summary` |
| Allow guest checkout | `CHECKOUT_REQUIRES_LOGIN=False` |
| Add a new tracked event | `tracking.services.track(request, "EventName", custom={...})` – appears in the Pixel, CAPI and dashboard automatically |
| Add a new dashboard CRUD page | Add a form in `dashboard/forms.py` and an entry to `CRUD` in `dashboard/views.py` + a sidebar link |
| Translate text | Wrap strings in `{% trans %}`, set `LANGUAGE_CODE` |
| Password reset by email | Add `django.contrib.auth.views.PasswordResetView` urls + templates and configure `EMAIL_*` |

Search suggestions start after `SEARCH_MIN_CHARS` characters (default 3) and match product name, SKU and category.
Sorting: newest, oldest, name A–Z/Z–A, price low/high (sorted on the list price; discounts are shown but not used for sorting).

## 10. Deployment

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```
* Production `.env`: `DEBUG=False`, long random `SECRET_KEY`, `ALLOWED_HOSTS=shop.com,www.shop.com`, `CSRF_TRUSTED_ORIGINS=https://shop.com`, `SITE_URL=https://shop.com`, `HTTPS=True`, a Postgres `DATABASE_URL`.
* Static files are served by WhiteNoise. For uploads (`media/`) either keep `SERVE_MEDIA=True` (small shops) or set it `False` and let nginx serve `/media/` from the `media/` folder.
* Put nginx/Caddy in front for HTTPS; make sure it sends `X-Forwarded-Proto`.
* Back up the database and the `media/` folder.
* Cron suggestion (keeps the analytics table small): `python manage.py prune_events --days 180`.
* Remove demo data before launch (delete "Demo product …", "Demo sale", coupon `WELCOME10` in the dashboard).

## 11. Known limits (by design, for a skeleton)

* Cash-on-delivery only until you add a gateway.
* Cart is session-based (not synced across devices).
* Analytics page views are stored one row per page view (fine for small/medium shops; prune regularly).
* Charts use Chart.js and the editor uses Quill, both loaded from the jsDelivr CDN; vendor them into `static/` for offline/air-gapped hosting.
* Auth has no email verification / password-reset screens yet (see table above).
