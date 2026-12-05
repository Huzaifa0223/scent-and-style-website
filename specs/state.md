# State

Durable project memory. The agent reads this first in every session and updates it at the end of
every stage. It is the answer to "where are we and what is not obvious from the code".

Keep it factual and short. Append to the log; do not rewrite history. If this file and the code
disagree, the code is right and this file is stale — fix it.

---

## Current position

**Stage:** 13 — Hardening and go-live readiness (**complete — P0 complete**)
**Status:** Stage 13 is complete — see the Stage 13 log entry below for the full per-gate record
(each of the 6 acceptance gates marked done-and-shown, with what's genuinely blocked on
infrastructure honestly separated out rather than stubbed). Before any design work, the human was
asked explicitly which gates need infrastructure not yet provided (R2 credentials, hosting, domain,
SMTP — all confirmed empty first) versus which are fully buildable against local Postgres alone;
the answer shaped the whole stage. Highlights: a shared DB-backed rate limiter
(`core.ratelimit`) now covers login/checkout/search (order tracking keeps its own Stage 11
mechanism, deliberately not migrated); a real `pg_dump`/`pg_restore`/verify cycle was executed
against local Postgres with matching checksums shown, not just scripted; a least-privilege Postgres
role was created and *proven* live (a real `CREATE TABLE` attempt failed under it) then torn back
down; Django's built-in `mail_admins` error-monitoring hook was restored after finding it had been
silently disabled by this project's own `LOGGING` config since Stage 1; and wiring that hook up
surfaced (and fixed, with a test) a real customer-PII leak risk into admin exception emails via
checkout's POST data. Per CLAUDE.md, P0 is now complete — **the next session should stop and wait
for the human to confirm P1 priorities (Stage 14 dashboard/analytics onward) before starting**, not
proceed automatically.
**Last updated:** 2026-08-25
**CI:** workflow committed (`.github/workflows/ci.yml`), never executed — no push has been made
to any remote (the human pushes, per CLAUDE.md). Everything it runs has been run locally instead;
see the Stage 1 log entry for that output.

---

## Design System Overhaul — Ajmal Perfumes (Aug 15, 2026)

**Status:** Partial implementation, design tokens complete, templates 75% updated, assets pending

**Scope:** Visual-only transformation of storefront (no model changes, no view logic changes). User
requested rebranding from current storefront design (dark editorial, Cormorant Garamond) to Ajmal
Perfumes palette (warm luxury, Satoshi/Gambetta/Tajawal). This is outside P0 roadmap per CLAUDE.md.

**Completed:**
- ✅ Color tokens: Replaced all `sf-*` palette with Ajmal values (`ajmal-*`): ink #2B2826, gold
  #D8A448, cream #FFF7EE, sand, blush gradients, utility colors (muted, star, sale, whatsapp, ok/
  warn/danger)
- ✅ Radius tokens: Updated to rounder aesthetic (`ajmal-card` 12px, `ajmal-button` 24px pill)
  from previous 2px sharp editorial style
- ✅ Motion tokens: 300ms interactions (cubic-bezier .4,0,.2,1), 1.2–1.7s scroll-triggered slide-ins,
  3000ms hero autoplay; preserved motion guards for prefers-reduced-motion
- ✅ Component CSS: `.p-card` (cream bg, gold border, subtle shadows), `.btn-primary` (gold pill,
  ink text), `.field` (cream, gold accents), focus rings (gold on cream)
- ✅ Font setup: Added @font-face declarations for Satoshi, Gambetta, Tajawal; updated tailwind
  `fontFamily` config; actual .woff2 files not yet acquired (fonts will render as system fallbacks)
- ✅ Template updates: `storefront/base.html` (header/footer), `home.html` (hero gradient, headings,
  sections), `product_detail.html`, `product_list.html`, `search/_search_input.html`, `cart/_widget.html`
- ✅ Backward compatibility: Added `sf-*` color aliases in tailwind.config.js mapping to new Ajmal
  values; allows untouched templates to render correctly without mass refactoring

**Pending:**
- ⏳ Font acquisition: Download Satoshi, Gambetta from fontshare.com (free/OFL), Tajawal from Google
  Fonts, place .woff2 files in `static/fonts/`
- ⏳ Product card texture: Gold geometric line pattern background (CSS or SVG overlay)
- ⏳ Swiper theming (if used): pagination bars (30×4px), navigation arrows (48px circular), hero
  timing (verified not present in codebase)
- ⏳ Mobile bottom navigation: Sand (#F0E6DB) bar, Home button overlap, FABs (WhatsApp, Contact)
- ⏳ Testing & QA: Contrast audits, motion guard verification, template rendering checks

**Implementation approach:**
1. CSS-first: All color/radius/motion logic in `tailwind.config.js` and `static/css/input.css`
2. Template compatibility: Used `sf-*` alias tokens to avoid breaking existing templates; only updated
   critical visual elements (hero gradient, section backgrounds, headings to Gambetta italic)
3. Incremental commits: Design system ready; assets/polish features staged for later
4. No breaking changes: Portal unaffected, models/views untouched, database schema unchanged

**Known issues:**
- Fonts render as system fallbacks until .woff2 files acquired
- Product card texture not yet applied
- Some templates (product_detail.html lightbox controls, order tracking, checkout) still use old
  color aliases (functional but not fully branded)
- Swiper pagination/nav styling deferred (not found in codebase)

**What's landed so far (all committed, quality gate green):**
`accounts/` (login/logout, `PortalPermissionRequiredMixin`, seeded "Staff" Django Group),
`portal/` product list + Category/Brand/Attribute CRUD + product create/edit with the variant
inline formset + product image management (upload, drag-reorder, primary selection, delete,
replace) + publish/unpublish/feature/unfeature/archive quick actions + a merchant inventory page,
`inventory/` (`StockReservation`, `InventoryAdjustment`, the reservation service layer, the
`release_expired_reservations` sweeper), `search/` (`Product.search_text` denormalisation +
rebuild signals, `PostgresSearchBackend` blending `ts_rank` with trigram word-similarity, the
`rebuild_search_index` command, an HTMX type-ahead endpoint, now wired into every storefront page's
header), `storefront/` (home page with featured/new-arrivals/category tiles, category and listing
pages with composable filters + facet counts + sort + pagination, PDP with a variant selector,
lightbox gallery, and skeleton loaders), `cart/` (session-keyed `Cart`/`CartItem`, HTMX-driven badge
and drawer, add/increment/decrement/remove/clear with no page reload), `customers/` (`Customer`
matched on normalised phone), `payments/` (`PaymentProvider` protocol + state enum only, no
implementation), `shipping/` (`DeliveryZone`, the three `DeliveryCalculator` strategies), `orders/`
(`Order`/`OrderItem` with full snapshot fields, the `ORD-{seq}-{rand}` order-number sequence, the
`create_order()` transaction, single-page checkout, a session-scoped confirmation page),
`notifications/` (`NotificationChannel` protocol, `WhatsAppLinkChannel`, order-confirmation message
building with budget-aware truncation, six status-update templates on `StoreSettings`, now wired
into the portal order detail page's "Notify customer" panel), a project-wide design system
(`docs/design.md`, `tailwind.config.js` tokens, self-hosted IBM Plex). Stage 10 adds the order
status state machine (`orders/status.py`'s explicit transition map, `orders/state_machine.py`'s
`transition_status()` — the first real caller of Stage 4's `commit_reservation()`), order editing
(`orders/editing.py`: quantity/add-line/remove-line/price-override, each routed through new
`inventory.services` functions — `release_reserved()`, `consume()`, and three per-order bulk
wrappers — so `orders/` never touches `StockReservation` directly), `OrderStatusEvent`/
`OrderEditEvent` audit models, and the portal order list/detail UI. Stage 11 adds public order
tracking (`/track/`, `orders/tracking.py`) — a two-tier, DB-backed rate limiter
(`OrderTrackingAttempt`, no cache dependency) checked before every lookup, and a single collapsed
not-found/phone-mismatch response path that makes the byte-identical-response requirement true by
construction rather than by convention. Stage 12 adds SEO (`storefront/seo.py`'s JSON-LD builders,
`ProductSlugRedirect` for old-slug 301s, `sitemap.xml`/`robots.txt`, canonical/OG/Twitter tags via a
new `core.context_processors.canonical_url`), a repo-wide `<img>` width/height gate
(`tests/test_image_dimensions.py`), and `core/forms.py`'s `StyledFieldMixin`/`AriaDescribedByMixin`
(applied to every portal `ModelForm` plus `CheckoutForm`/`OrderTrackingForm`, retroactively fixing a
real gap — those two forms had rendered completely unstyled, sub-44px inputs since Stage 8/11).
Stage 13 adds hardening and go-live readiness: `core.ratelimit` (a shared rate limiter behind
login/checkout/search), `core/validators.py`'s image size cap (content-check was already real, via
Django's own `ImageField`), `core/backup.py` (nightly dump + media mirror, dump/restore/verify
proven live against local Postgres), `deploy/create_app_role.sql` (a least-privilege runtime DB
role, proven live), a restored `mail_admins` error-monitoring hook plus the `sensitive_post_parameters`
fix that keeps checkout PII out of it, `SECURE_PROXY_SSL_HEADER`/`TRUST_X_FORWARDED_FOR` (resolving
Stage 11's open question about a trusted reverse proxy), and `deploy/Caddyfile` + `docs/deploy.md`
(completing §36's static-caching half Stage 12 deferred here). Stages 1-13 are fully built; **P0 is
complete.** P1 (Stage 14 onward) needs the human's explicit go-ahead per CLAUDE.md before starting.

---

## Maintenance log

### 2026-12-04 — Visitors and Carts analytics (owner request) — `3531c9a`, `d6df82a`

**Deployed 2026-12-05** (`689a895`, PREV `0386497`, bundle `/root/backups/deploy-analytics.bundle`,
DB dump `/root/backups/shop-20261205-165629.dump`, 43 table-data entries verified). Tailwind build,
`check --deploy` no issues, migrate `analytics.0001`, collectstatic, HUP. Smoke: storefront 200s,
portal pages 302 to login when anonymous, `ss_vid`/`ss_vday` set Secure+HttpOnly, counters
incrementing, no errors in the journal. The first 6 visitors/page views on 2026-12-05 are the
smoke test itself.

- New `analytics` app (the app CLAUDE.md already lists): `DailyVisitor` (one row per anonymous
  cookie id per shop-local day: new/returning, phone, source, landing path) and `DailyTraffic`
  (per-day page views and add-to-carts). `VisitorCounterMiddleware` (last in `MIDDLEWARE`)
  counts only 200 `text/html` GETs; skips staff, empty/bot/link-preview user agents, HTMX
  requests and `/admin-portal/ /django-admin/ /accounts/ /api/ /static/ /media/ /healthz/`.
  Counter failures are logged and swallowed. Cookies `ss_vid` (1 y) and `ss_vday` (1 day),
  HttpOnly, Lax, Secure in prod. Add-to-cart counted by `cart.views.CartAddView` via
  `analytics.tracking.record_cart_add()` after a successful add only.
- Portal: `/admin-portal/analytics/visitors/` (perm `analytics.view_dailyvisitor`) and
  `/admin-portal/analytics/carts/` (perm `cart.view_cart`) — Owner-only, like inventory.
  Carts page relies on checkout emptying the cart (`create_order` → `clear_cart`): any cart
  still holding items is unordered; abandoned = no item touched for
  `CART_ABANDONED_AFTER_MINUTES` (60, `core/config.py`). Query count flat (tested).
- Gates: full suite 1146 passed + the one fixed afterwards (`wa.me` architecture test — the
  referrer map entry was removed, test untouched); analytics coverage 92–100%, total 97%;
  ruff, format, `python -m mypy .` clean (note: the `.venv/Scripts/mypy.exe` shim resolves a
  different interpreter and falsely reports `anthropic` missing — use `python -m mypy`);
  `makemigrations --check` clean. Checked in a browser against the local server.
- Deploy needs: migrate `analytics.0001`, Tailwind build (new grid classes), collectstatic, HUP.

### 2026-12-04 — DEPLOYED to the production VPS (`0386497`)

- `root@169.58.228.147` via the `scentandstyle-vps` SSH alias (key `~/.ssh/scentandstyle_vps`).
  `git push` to GitHub was declined in this session, so commits were moved as **git bundles**
  (`/root/backups/deploy*.bundle`) and fast-forwarded on the server. **GitHub `origin/main` is
  still at `8ba99a9`** — the human should `git push origin main` (plain fast-forward).
- Before: `PREV=8ba99a9`, DB dump `/root/backups/shop-20261204-122903.dump` (pg_restore TOC
  verified, 42 table-data entries), static tarball `static-before-20261204-122903.tgz`.
- Steps: `pip install -r requirements/prod.txt` (anthropic 2.17.0), Tailwind build,
  `makemigrations --check` clean, `check --deploy` **no issues**, migrate (`noor.0002`,
  `store.0008`, `store.0009` → live hours 10:30–21:00, delivery 3–4 days), collectstatic,
  `kill -HUP` gunicorn master. All management commands run with
  `DJANGO_SETTINGS_MODULE=config.settings.prod` — **on the VPS `manage.py` defaults to the dev
  settings module** (pre-existing); gunicorn's wsgi uses prod.
- Smoke test: 200 for /, /products/, ?scent=oud, /category/perfumes/, /brands/, /product/veloce/,
  /track/, both public feeds, sitemap, CSS, logo, hero image; `/api/noor/understand/` → 503
  `ai_disabled` (no `ANTHROPIC_API_KEY` yet — expected). Content verified: new title, logo,
  hours, Store JSON-LD, PDP h1 "Riiffs Veloce", 3–4 day text, Offer seller, notes pyramid, no
  Product JSON-LD on listings.
- Found on live data: **no product uses the structured note fields** (146/184 keep notes as
  description lines) → scent matching now also reads `description` (`5bd8a5b`); tiles prefer
  distinct bottles (`0386497`). Live counts: oud 114, fresh 53, sweet 93, floral 94, spicy 129.
- Rollback: `git checkout 8ba99a9`, `migrate noor 0001`, `migrate store 0007` (hours/delivery
  columns dropped), HUP; restore the dump only if data was harmed.
- Still to do: set `ANTHROPIC_API_KEY` in the server `.env` + HUP, then deploy the ScentIQ web
  build (AI + chat on). `.env` on the server has `NOOR_PUBLIC_LINKS` defined twice.

### 2026-12-04 (later) — Owner answers: hours, delivery, logo, AI (committed, NOT deployed)

- **Hours / delivery** (`e796417`): `StoreSettings.opens_at/closes_at` + `delivery_days_min/max`
  (migrations `store.0008`, `store.0009` — 0009 fills 10:30–21:00 on the existing row only if
  unset). Delivery text everywhere now reads "3 to 4 days" from settings. Hours in "Visit us",
  footer and a homepage `Store` (LocalBusiness) JSON-LD block.
- **Logo:** the only artwork is the 64px S&S favicon (gold + black monogram). Not redrawn; the
  header/footer wordmark is styled like it (spaced caps, gold `&`). A hi-res/SVG logo is still
  wanted. Palette already matches the logo (gold/near-black/cream) — no colour change.
- **Real product photos:** each homepage scent tile shows a real catalogue bottle of that family.
- **AI** (`ba9ac7a`): `POST /api/noor/understand/` — Claude (Haiku 5.5, low effort, JSON schema)
  restates a ScentIQ message in the offline parser's vocabulary; ScentIQ parses it. Key only on
  the server (`ANTHROPIC_API_KEY`), PII stripped, never logged, `AiUsageMonth` hard monthly cap
  (`NOOR_AI_MONTHLY_BUDGET_USD`, default 10), 20/min/IP, HTTPS-only. **New dependency:
  `anthropic==2.17.0`** (owner approved the AI service; pinned). **Never called live** — no key in
  this environment; all tests use a fake client. Smoke-test after setting the key.
- ScentIQ side (`685febe`, D-084): `NoorRewriter` + `preferredParse`, chat back on the web build.
  **Deploy order:** set `ANTHROPIC_API_KEY` on the server first, then deploy the ScentIQ web build.
- Gate: 1098 passed; ruff/format/mypy/makemigrations clean. ScentIQ: analyze clean, 544 passed.
- **COD: not offered** (owner, 4 Dec 2026) — resolves blueprint §E.6; the existing "advance
  payment only" wording is correct and unchanged.
- **Logo** (`16f23e8`): owner asked to use the logo already on the site. Its only artwork is the
  favicon, so the S&S mark is cropped from it (`static/img/brand/logo-mark.png`, 46px) and shown
  in the header/footer at about native size and as `logo` in the Store JSON-LD. ScentIQ's app
  and web icons (still Flutter's default) were replaced with it too (`8527dcc`); large sizes are
  upscaled and soft — a hi-res/SVG logo is still the one open brand asset.

### 2026-12-04 — Design refresh: fonts, homepage, shop-by-scent (committed, NOT deployed)

Owner approved the upgrade plan ("do your best"). Commits `fe84a92` (fonts) and `dc1c646`
(homepage + scent filter); the SEO fixes below are `44bfe36`.
- **Fonts:** every token named Futura first, which Windows/Android lack, so visitors saw Arial.
  Now self-hosted Jost (body, OFL, `static/fonts/LICENSE-Jost.txt`) + vendored Cormorant
  Garamond (headings, variable weight range). Inline-element font override removed.
- **Homepage:** real shop photo hero (blueprint H1, preload, width/height), trust strip,
  shop-by-scent tiles, "Featured fragrances" (bestseller wording removed), ScentIQ band (behind
  `NOOR_PUBLIC_LINKS`), gifts band (price chips + gift category matched by slug or name), visit
  section from `StoreSettings` + Google Maps directions link. Opening hours not shown: not on the
  live site and not supplied.
- **`?scent=` on `/products/`** (query param, no new URL): `core.config.SCENT_FAMILIES` keyword
  match over name/scent_family/notes; one aggregate count query; unknown values ignored. Tile
  colour classes live outside `@layer` because template-built class names are purged otherwise.
- **Photos:** owner sent 10; only 3 are real photographs (`static/img/home/*.webp`, EXIF
  stripped). The other 7 are AI renders with garbled labels and fake watch-brand dials; not used.
  Palette unchanged pending the owner's colour choice.
- Local dev DB migrated (`catalog.0014`, `store.0007`) and its placeholder products given notes
  for screenshots; StoreSettings address/phone set to the live public values.
- Gate: 1056 passed, ruff/format/mypy/makemigrations clean; same 4 pre-existing StoreSettings
  failures. Checked visually in headless Chrome at 1366px and 500px (Chrome's minimum width).
- **Product page** (`de7cdd1`): notes as a top/heart/base pyramid of chips, "Scent character"
  chips (same keywords as the listing filter, so each chip's listing contains the product), trust
  line, and a phone buy bar inside the cart form that appears once the main buttons scroll away
  (floating WhatsApp/ScentIQ buttons lift via `html.buy-bar-on .fab-lift`). The bar's markup and
  behaviour are tested; its appearance on a real phone was not screenshotted (headless Chrome
  can't capture the scrolled state) — check on a device before deploy.
- **Test isolation** (`86fa462`): the 4 long-standing StoreSettings failures were a leak, not a
  bug — `transaction=True` tests commit and their flush skips `django_cache_table`, and
  `--reuse-db` kept the stale rows. Root `conftest.py` clears the cache at session start and after
  committing tests. Full suite now 1066 passed, twice in a row on a reused DB.
- **ScentIQ** (separate repo, `ddc1a06`): Admin → Analytics "Buying list". AI chat untouched
  (local only, D-072) pending the owner's option choice.

### 2026-12-04 — Handover blueprint v2: the four no-sign-off SEO fixes (uncommitted, NOT deployed)

Source: `SEO/Scent_and_Style_Developer_Handover_Blueprint_Django_v2.docx` §E.1–E.2 ("FIX NEXT · NO
CLIENT SIGN-OFF"). No model, migration or URL change.
- Product JSON-LD (`storefront.seo.product_json_ld`, new required `seller_name`): `brand` = the
  perfume house (omitted, never the shop, when unset), `offers.seller` = Organization (store name +
  home URL), `offers.itemCondition` = NewCondition, `@id` = `<url>#product`, `name` = display name.
- Listing cards (home rails, `/products/`, categories, PDP related rail) no longer emit Product
  JSON-LD; `_attach_json_ld` deleted. Listing pages emit one `CollectionPage`/`ItemList`
  (`seo.collection_page_json_ld`) of the current page's products.
- `Product.display_name` (house + name, no double prefix). PDP `<h1>` = `seo.product_heading()`:
  display name + `concentration` variant attribute + a size only when the product has exactly one
  variant and a value literally reads as a volume (`^\d+(\.\d+)?\s?ml$`). Nothing is guessed.
- Homepage `<title>`/OG/Twitter title and meta description = blueprint copy. Hero H1/tagline
  untouched (owner approval required per §E.6).
- `test_markup_contract.py` stagger test updated as its own docstring asked once cards stopped
  emitting `<script>`: now asserts every grid child is a `.p-card` `<a>` (equally strict).
- Gate: 1043 passed; ruff/format/mypy strict/makemigrations clean. **4 failures pre-exist on clean
  HEAD** (verified in a throwaway worktree): `store/tests/test_models.py` ×3 and
  `store/tests/test_admin.py::test_admin_changelist_shows_the_singleton_row` — StoreSettings
  singleton tests, unrelated; not yet investigated.
- Local dev DB is 2 migrations behind (`catalog.0014`, `orders.0007` order-on-request); not applied.
- Human tasks: validate one PDP and one category in Google Rich Results Test after deploy; owner
  decisions in blueprint §E.6 (delivery days, COD, returns, hours, WhatsApp number, hero copy) still
  open.

### 2026-10-13 — POS ⇄ website stock sync (`possync/`, branch `pos-sync`, NOT deployed)

- New app `possync/` (reference, formula, mapping workflow, deploy + rollback runbook:
  `docs/pos-sync.md`). Private POS API `/api/pos/sync/` (`ping/`, `stock/`, `web-orders/`,
  `web-orders/<id>/ack/`) on a **separate** `SCENT_POS_TOKEN`, reusing noor's bearer pipeline
  (`noor.security.bearer_endpoint`, now parameterised by token setting and rate-limit scope;
  `kiosk_endpoint` behaves exactly as before). Portal "POS mapping" pages (Owner only, permission
  `possync.manage_pos_mapping`): CSV upload, top-3 suggestions with scores, confirm / not sold
  online / unmap, export, price-difference report, audit trail, sync status incl. oversold.
- Additive schema only: `catalog.0013` (`ProductVariant.pos_sku` unique-when-set with a CHECK against
  `""`, `pos_price`) and `possync.0001` (four new tables). No change to `orders_order`.
- Formula: `stock_quantity = max(onHand − unacknowledged web-order units, 0)`, and the existing
  reservation logic subtracts active reservations, so
  `available = onHand − awaiting-ack web orders − active reservations`.
- **Addition beyond the brief: a web-order cut-off** (`PosSyncState.orders_since`, default = first
  use, editable in the portal). Without it every historical confirmed order — none will ever be
  acknowledged — would be subtracted on the first snapshot.
- Movements use `inventory.services.adjust()` (reason *Manual adjustment*, note `POS sync: …`), not a
  new reason, to avoid an `inventory` migration. Mapping changes are audited in
  `possync.PosMappingEvent` (there is no `audit` app yet).
- Follow-ups from review: a bad item (empty/duplicate SKU, unusable count/price) is skipped and listed
  in the response's `skipped` array — only a malformed body is a 400; Owner-only "Mark as recorded"
  (reason required, audited, `possync.0002`) for web orders the POS will never record; stock edit
  forms warn "POS updates will overwrite this" for POS-mapped variants.
- **Owner decision (2026-10-13): start read-only.** `POS_SYNC_SUBTRACT_WEB_ORDERS` (env, default
  `false`): web orders are not subtracted and "oversold" is not computed, so `stock_quantity =
  max(onHand, 0)` (reservations still subtracted). Staff ring web orders up at the till, so the POS
  on-hand already drops. The web-orders endpoints, acknowledgement and "Mark as recorded" still work
  but change no stock; the mode is shown at the top of Portal → POS mapping. Set `true` only if web
  orders get recorded in the POS and acknowledged.
- Deploy note: `scentandstyle.service` has **no `ExecReload`**, so `systemctl reload` fails. Reload
  gunicorn gracefully with `kill -HUP $(systemctl show -p MainPID --value scentandstyle.service)`
  (docs/pos-sync.md and docs/noor-integration.md corrected).
- Verification: see the Stage log numbers in the commit/report; `ruff`, `mypy`, `makemigrations
  --check` clean. `pyproject.toml`: `possync` added to the existing CBV `ANN401` glob (same shape as
  `storefront`).

### 2026-10-13 — Noor integration (`noor/`, branch `noor-integration`, NOT deployed)

- New self-contained app `noor/`: public feeds `GET /api/noor/catalog.json` and
  `/api/noor/products.json` (no token, exact-origin CORS, `Cache-Control: public, max-age=300`) and a
  Bearer-token tablet sync API under `/api/kiosk/sync/` (`ping/`, `catalog/`, `backup/`,
  `backup/latest/`). Reference and the VPS deploy/rollback runbook: `docs/noor-integration.md`.
- Only schema change: new table `noor_kioskbackup` (`noor/migrations/0001_initial.py`).
  `makemigrations --check --dry-run` clean; no migration in any existing app.
- Existing files touched: `config/settings/base.py` (`NOOR_ORIGIN`, `SCENT_SYNC_TOKEN`,
  `INSTALLED_APPS`), `config/urls.py` (one `include`), `.env.example`, and templates
  (`storefront/base.html`, `product_detail.html`, `checkout.html`, `order_confirmation.html`, new
  `templates/noor/_ask_noor_fab.html`).
- Decisions worth knowing: price/`inStock`/`stockQty` come from one *representative variant* (see
  `noor/catalog.py`); `stockQty` = on-hand minus live reservations; the rate limiter reuses
  `core.ratelimit` with scope `"kiosk_sync"` cast past `RateLimitScope` to avoid a `core` migration;
  backups are a `TextField` (jsonb rejects `\u0000`) read from the stream because `request.body` caps
  at 2.5 MB; CORS exists only on the two public feeds — the private sync API (native Android
  client) sends no CORS headers and answers no preflight (owner decision, 2026-10-13).
- `NOOR_PUBLIC_LINKS` (env bool, default **false**) hides both storefront buttons ("Ask ScentIQ",
  "Find similar with ScentIQ") until `scentiq.scentandstyle.pk` is live; the API endpoints ignore it.
- Verification (local Postgres, fresh test DB; figures below are from before the flag was added —
  after it: 774 passed): `pytest --create-db` 750 passed (baseline `ab9097d`:
  644 passed + 7 skipped; +99 noor tests), noor coverage 98%; `ruff check .`, `ruff format --check .`,
  `mypy .` clean; `check` clean; `check --deploy` under `config.settings.prod` adds only the
  `noor.W001` warning while the token is unset and nothing once it is set.
- Note for future sessions: a `--reuse-db` test DB that has already run a `transaction=True` test can
  be missing the `StoreSettings` singleton row, making four `store/tests` fail on an otherwise green
  tree (they pass with `--create-db`). Not caused by this change; pre-existing isolation weakness.
- Not done from this session: the live deploy. It has no access to the VPS (see 2026-10-03
  entries); steps 1–2 and 7–10 of the safety brief are in `docs/noor-integration.md` for a session
  or the owner with SSH.

### 2026-10-03 — Google Search Console verification replacement blocked

- The SEO handoff identifies `https://scentandstyle.pk/googlea0804ef5f37cef71.html` as the
  current live verification file. The requested `SEO/google0dd277f225f2406a.html` exists locally
  with the expected verification body; another older token file also remains under `SEO/`.
- No root-level verification file exists in the repository. The local production Caddyfile serves
  `/static/*` directly and proxies other paths to Django; the live SEO handoff describes a separate
  exact-path Caddy handler on the VPS.
- Blocked before VPS changes: this task requires remote hosting access. Do not remove the current
  live verification until SSH access to `scentandstyle.pk` is available and the replacement is
  verified at its public URL. Do not touch `mps.scentandstyle.pk`.
- Read-only SSH inspection was attempted with BatchMode against `root@169.58.228.147` and rejected
  with `Permission denied (publickey,password)`. No remote files or Caddy configuration changed.
- The owner then entered the VPS password directly in the focused terminal. The access blocker was
  resolved, and the deployment completion is recorded in the following maintenance entry.

### 2026-10-03 — replace live Google Search Console verification

- Added `google0dd277f225f2406a.html` under the VPS SEO directory and changed only the
  `scentandstyle.pk` exact-path Caddy handler. Backed up the previous Caddyfile under
  `/root/scentandstyle-deploy-backups/20261003-google-gsc-*/Caddyfile.before`; Caddy validation and
  reload succeeded.
- Verified the new public URL returned HTTP 200 with the exact Google verification body, removed
  the old `googlea0804ef5f37cef71.html` file, and verified its URL returned HTTP 404. No changes
  were made to `mps.scentandstyle.pk`.
- Updated `SEO/CLAUDE_SEO_HANDOFF.md` to identify the new live token.

### 2026-10-02 — temporarily disable product reviews

- Set `PRODUCT_REVIEWS_ENABLED = False` by default. The product-page reviews/rating section and
  portal navigation link are hidden; public submission and both portal moderation endpoints return
  404 while disabled. Review models, migrations, data, and implementation remain intact for a later
  deliberate enablement by changing the setting to `True`.
- Added a regression test covering hidden display, blocked submission, and blocked moderation when
  disabled. `storefront/tests/test_reviews.py` — 6 passed. Strict `mypy .` and focused Ruff checks
  passed before deploy.
- Deployed review-off behavior to ScentAndStyle only; `scentandstyle.service` restarted. The PDP
  renders without the reviews section; direct review GET returns 404. No schema or database changes.

### 2026-09-29 — storefront brand discovery and product recommendations

- Added a home-page brand strip using published brands with at least one published product; brand
  links reuse the existing brand filter. After the merchant confirmed the suggestion, added `/brands/`
  for the complete published-brand directory and linked it from the home section. Added the
  Facebook page link in the shared storefront footer and referenced a multi-resolution
  `static/favicon.ico` generated from the page's public profile image.
- Added a product-detail “Trending products” rail ranked by quantities in confirmed-or-later orders
  from the previous 30 days. The current product and pending/cancelled/expired orders are excluded;
  the rail is omitted when there are no qualifying sales. No schema or migration changes.
- Replaced the mobile stacked filter rail with a native bottom-sheet dialog, active-filter count,
  and shared filter partial. Expanded brand imagery into square tiles with a centered ruled hover/
  focus overlay. Browser check at a mobile viewport confirmed the dialog opens; live hover check
  confirmed the overlay transitions to full opacity.
- Added optional structured product fields for top/heart/base notes, scent family, and occasion;
  concentration is read from an existing variant attribute. Added verified-order customer reviews:
  only delivered-order items can be reviewed, submissions are rate-limited and pending by default,
  and portal approval is required before public display. Review order/mobile inputs are redacted
  from Django exception reports.
- Added three additive migrations for fragrance fields, review rate-limit scope, and ProductReview.
  Full suite: 636 passed, 2 failed, 1 warning; total coverage 98%. The two failures are the existing
  Tailwind gold-token assertion and WhatsApp construction policy assertion. Storefront suite: 80
  passed before the final PII decorator, with all 7 directly affected tests passing afterward.
- `mypy .`, full `ruff check .`, `ruff format --check .`, and
  `makemigrations --check --dry-run` passed after removing the stale `noqa` in
  `core/context_processors.py`. VPS `manage.py check --deploy` passed with no issues.
- Deployed to ScentAndStyle only. Backups are under
  `/root/scentandstyle-deploy-backups/20260929-222953/` (`app-static-before.tgz` and the
  `ecommerce-before.dump` database dump). Three migrations applied; `collectstatic` copied two
  assets; only `scentandstyle.service` was restarted. Live home, `/brands/`, PDP, and CSS returned
  200. `mps.scentandstyle.pk` was not accessed or changed.
- No requirements or roadmap changes. The home page shows up to 12 brands; `/brands/` lists all
  published brands with published products.

### 2026-09-02 — PDP cart submission compatibility fix

- Replaced the product detail page's detached inputs and button-level HTMX selectors with one
  standard POST form, retaining the existing HTMX drawer swap. The form includes Django's CSRF
  token, so Edge can submit the selected variant and quantity through normal form semantics.
- Added `test_pdp_add_to_cart_uses_a_standard_post_form` to preserve that browser-compatible
  submission contract.
- Focused validation passed: `pytest
  storefront/tests/test_product_detail_view.py::test_pdp_add_to_cart_uses_a_standard_post_form
  cart/tests/test_views.py` — 21 passed.
- Full quality gate status: ruff, formatting, mypy, and `makemigrations --check --dry-run` pass;
  full pytest remains red on five unrelated pre-existing failures: four StoreSettings cache/test
  isolation assertions and the Tailwind gold-token assertion in `core/tests/test_css_build.py`.
- Deployed to the production VPS at `root@169.58.228.147` on 2026-09-02. The live checkout is
  `/root/scent-and-style-website`, where Gunicorn is directly bound to `127.0.0.1:8000` behind
  Caddy. Backed up the original template as
  `templates/storefront/product_detail.html.bak-20260902`, applied the exact local template
  change, and gracefully reloaded the Gunicorn master. Live verification confirmed the product
  page renders a POST form with `/cart/add/`, a CSRF token, `variant_id`, and submit button.
- `manage.py check --deploy` on the VPS completed but reported four pre-existing production
  security warnings: HSTS, SSL redirect, and secure session/CSRF cookies are not configured.

### 2026-08-25 — CI quality regression fix

- Investigated GitHub Actions run `32873827063` / job `97890328968`; the failure was narrowed to two
  regressions, both outside the data model:
  1. `core/tests/test_css_build.py` proved the storefront bundle no longer emitted the canonical
     gold token `#D8A448`.
  2. `tests/test_whatsapp_string_construction.py` found `templates/storefront/base.html` hardcoding
     a `wa.me` link outside `notifications/`, violating Stage 9's boundary.
- Fixed both on the working branch by restoring the canonical Tailwind gold aliases and replacing
  the footer's inline WhatsApp deep link with store-configured `tel:` / `mailto:` contact links
  (or neutral fallback copy when no contact fields are configured).
- Verification completed:
  - Targeted regressions green: `pytest core/tests/test_css_build.py tests/test_whatsapp_string_construction.py`
  - Lint/type/schema checks green locally: Tailwind build, `ruff check`, `ruff format --check`,
    `mypy`, `makemigrations --check --dry-run`, `manage.py check --deploy`
- Full `pytest --cov` could not be re-run in this sandbox because PostgreSQL is unreachable here
  (`localhost:5432` refused connections, no server binary available to start one). CI's failing job
  already isolated the only broken assertions, and both now pass locally.

---

## Environment

| Item | Value |
|---|---|
| Repo | `D:\ecommerce-store` |
| PostgreSQL | 18.4, localhost:5432 |
| Database | `ecommerce` |
| DB user (dev) | `postgres` |
| Python | 3.11 |
| Branch | `main` |
| Remote | not configured |

---

## Stage log

Append one block per completed stage. Do not delete earlier entries.

```
### Stage N — <name>
Completed: YYYY-MM-DD
Commits: <hash> <subject>
         <hash> <subject>
Acceptance gates: all passed | passed except <n> — see Deviations
Coverage: <module> <pct>
Notes: anything a future session needs that the code does not make obvious
```

### Stage 1 — Foundation
Completed: 2026-08-12
Commits: d06b7ce chore: initialise repo, gitignore, and tooling config
         142d712 feat(core): add TimeStampedModel, typed config, storage, money filter, healthz
         69fe748 feat(store): add StoreSettings singleton with cached load and admin
         a50eeeb feat(config): add settings package, urls, wsgi/asgi entry points
         0e5b6a3 feat(templates): add base/storefront/portal shells and styled error pages
         5502f0a chore(ci): add GitHub Actions workflow and setup_dev scripts
         3de96db docs: add README and TODO
Acceptance gates:
  1. PARTIAL — setup_dev.ps1 run twice, both times exit 0, confirming re-run idempotency and the
     "artifact already present" skip branches. Also re-tested after deleting tools/tailwindcss.exe
     and static/vendor/*.js to exercise the actual download branches (also passed). NOT tested:
     venv-creation-from-nothing and .env-generation-from-.env.example, since this machine already
     had .venv and .env from earlier interactive setup — re-testing those destructively (delete
     .env, which holds the real DB password) was judged not worth the risk for a re-run. First
     genuinely fresh clone should confirm this branch.
  2. PASSED — /healthz/ returns 200 {"status":"ok","database":true}, verified via pytest and via
     a live runserver + curl.
  3. PASSED — verified via pytest (store/tests/test_admin.py, test_models.py): singleton row,
     PKR/Asia-Karachi defaults, has_add_permission/has_delete_permission hard-False, add/delete
     URLs return 403 even for a superuser.
  4. PASSED — store/tests/test_context_processors.py renders a template through the request-bound
     context processor twice, editing StoreSettings.name between renders; the second render
     reflects the edit. core/tests/test_cache.py separately proves the database cache table isn't
     a silent no-op (set/get round-trip asserted, and django_cache_table's existence in
     test_ecommerce confirmed directly via psql).
  5. PASSED — verified via pytest (config.settings.test runs with DEBUG=False by design) AND live:
     started runserver with DEBUG=False against config.settings.dev, curled an unknown URL, got
     the styled 404.html, not Django's debug traceback page.
  6. SOURCE-LEVEL ONLY — core/tests/test_templates.py asserts base.html's rendered source contains
     "vendor/htmx.min.js"/"vendor/alpine.min.js" and none of unpkg.com/cdn.jsdelivr/cdnjs. No live
     page renders base.html yet (no storefront/portal view exists before Stage 3/6), so no actual
     browser network request was observed. Re-verify at the network level once Stage 6 renders a
     real page.
  7. PASSED — ruff check: all checks passed. ruff format --check: clean. mypy --strict: no issues
     (35 source files). makemigrations --check --dry-run: no changes detected. pytest: 34 passed.
     Coverage: core 100%, store 100% (floor 80%). manage.py check --deploy: 0 issues, both under
     config.settings.dev and config.settings.prod (prod checked with a real random SECRET_KEY,
     DEBUG=False, ALLOWED_HOSTS set, and placeholder R2 credentials).
Coverage: core 100%, store 100% (floor 80%)
Notes:
  - setup_dev.sh (the Linux/macOS counterpart) has never actually been executed — this is a
    Windows dev machine. Syntax-checked with `bash -n` only. Its Python-3.11 detection, `sed -i`,
    and .venv/bin/python paths are unverified. First Linux run (a contributor, or a manual
    workflow_dispatch) should confirm it.
  - django-stubs-ext is a *runtime* dependency in requirements/base.txt, not dev.txt — it's not
    just type stubs, `django_stubs_ext.monkeypatch()` in config/settings/base.py is what makes
    `admin.ModelAdmin[StoreSettings]` subscriptable at import time, in every environment.
  - Django admin mounted at /django-admin/ (not the default /admin/) to avoid any future confusion
    with the custom merchant portal at /admin-portal/ (§1) — see Open questions.
  - PASSWORD_HASHERS keeps Argon2 first in config.settings.test too (not swapped for a faster
    hasher), per CLAUDE.md's literal "Argon2 first in PASSWORD_HASHERS" with no test carve-out.
    Revisit if the test suite's runtime becomes a real problem later.

### Stage 2 — Catalog domain model
Completed: 2026-08-12
Commits: e07f249 feat(core): add slug generation and image-derivative helpers
         9b058b0 feat(catalog): add domain model (requirements §2)
         1ba9ebf feat(catalog): add create_product service and deferred invariant trigger
         7cd4873 test(catalog): add factories and full test suite
         15e4780 docs: update README/TODO for Stage 2, add catalog coverage floor to CI
         3d59bd5 fix(catalog): make default-variant invariant a deferred trigger, close gaps
Acceptance gates: all passed
  1. Every invariant has a test proving it's enforced, including the failure case — see
     catalog/tests/. Default-variant creation, Category two-level rejection, AttributeValue
     (definition, slug) uniqueness, duplicate variant attribute-set rejection, one-primary-image
     and one-default-variant constraints (with promotion-on-delete for the former) all covered.
  2. Saving a product with no variants produces exactly one default variant — via
     catalog.services.create_product(), not a Product.save() override (see Notes — the original
     on_commit-based design was replaced mid-stage; a caller that bypasses the service still gets
     exactly one violation at commit, from the deferred DB trigger, not a second default variant).
  3. Three-level category save raises ValidationError — catalog/tests/test_category.py.
  4. Two variants of one product with identical attribute sets raise IntegrityError —
     catalog/tests/test_product_variant.py, plus a dedicated numeric-vs-lexical sort regression
     test (AttributeValue pks 2 and 10 attached in high-then-low order; signature must be "2,10").
  5. display_price returns the minimum across active variants, ignoring inactive ones — as an
     annotated ProductQuerySet.with_pricing() method, not a @property (see Notes).
  6. Image upload produces three derivatives (200/600/1400px, WebP+JPEG) with correct dimensions —
     verified against a 2000x1000 Pillow-generated runtime image (2:1 aspect ratio preserved:
     200x100/600x300/1400x700). No binary fixtures committed.
  7. `grep -rn "FloatField" .` returns nothing outside migrations — automated as
     tests/test_no_float_fields.py rather than a one-off manual check.
  8. Quality gate green: ruff check clean, ruff format clean, mypy --strict clean (53 source
     files), makemigrations --check --dry-run clean, 94 tests passed. Coverage: catalog 95%
     (models.py 96%, services.py 86%; floor 85%), core 100% (floor 80%), store 100% (floor 80%).
     manage.py check --deploy clean under both config.settings.dev and config.settings.prod.
Coverage: catalog 95%, core 100%, store 100% (floors 85%/80%/80%)
Notes:
  - **Mid-stage design correction, recorded because it's the most consequential thing that
    happened this stage.** The first implementation enforced "every product has >=1 variant" via
    `transaction.on_commit()` scheduled from `Product.save()`. This is broken for testing:
    `on_commit` callbacks only fire on a real COMMIT, and pytest-django's default `django_db`
    fixture wraps each test in a transaction that's rolled back, never committed — so the entire
    safety net was silently inert under the test suite the whole time it existed, and every test
    that appeared to exercise it was actually passing for the wrong reason (nothing had run at
    all). Caught before any test suite was written against it, not after. Replaced with
    `catalog.services.create_product()` (product + default variant, one transaction, synchronous —
    no commit-hook indirection) as the sanctioned creation path, plus a Postgres
    `CONSTRAINT TRIGGER ... DEFERRABLE INITIALLY DEFERRED` pair (migration 0002) as the backstop
    for anything that bypasses the service. Deferred triggers have the same testability trap in
    reverse — they only fire at commit too — so the three tests that exercise the backstop
    directly use `@pytest.mark.django_db(transaction=True)` to force a real commit.
  - `display_price`/`has_price_range` (Product) and `available_quantity` (ProductVariant) were
    originally `@property`. Changed to annotated QuerySet methods
    (`Product.objects.with_pricing()`, `ProductVariant.objects.with_available_quantity()`) before
    any view code could depend on the property form — a property re-queries per instance, which
    would have failed Stage 6's `assertNumQueries` gate on the first list view that used it.
    `is_in_stock`/`is_low_stock` stayed as properties reading `stock_quantity` directly; Stage 4
    revisits them once reservations make availability differ from on-hand stock.
  - `attribute_signature` sorts via Python `sorted()` on the actual int `value_id`s (not SQL
    `order_by`, which — while already numeric on an integer column — made the guarantee implicit
    rather than obvious at the call site). Test proves it with ids 2 and 10 attached in an order
    that would expose a lexical-sort bug.
  - `catalog/admin.py` deliberately does not exist yet — roadmap Stage 2 says "models only, no
    portal UI." Stage 3 builds the real merchant-facing interface; Django admin was never intended
    to be that.
  - Every `ProductVariant.low_stock_threshold` starts at `core.config.DEFAULT_LOW_STOCK_THRESHOLD`
    (5) — a row default a merchant can change per variant immediately, not a StoreSettings field,
    since it isn't a single store-wide value.
  - **Post-stage review pass (before Stage 3 started) found three more gaps; two fixed, one
    recorded below as an open question.** First: `variant_one_default_per_product` was a partial
    `UniqueConstraint` (`condition=Q(is_default=True))`. Postgres/Django forbid combining a unique
    constraint's `condition` with `deferrable=True`, so it was immediate — meaning every
    default-variant swap had to unset the old default *before* setting the new one, in that exact
    statement order, to avoid a transient two-defaults state raising mid-transaction. Stage 3's
    variant formset can't guarantee that order (form-save order isn't "old default first"), so
    this is now a deferred `CONSTRAINT TRIGGER` (migration 0003), same mechanism and same reasoning
    as the "at least one variant" trigger from migration 0002. Second and third: the invariant
    coverage claimed complete under gate 1 had two real gaps — deleting a product's *only* image
    was never tested (the promotion path's `.first()` returning `None` was correct but
    unverified, and nothing would have caught a future refactor that assumed a next image always
    exists), and `ProductVariant.image`'s `SET_NULL` behavior on the referenced `ProductImage`
    being deleted was never exercised at all. Both now have tests
    (`catalog/tests/test_product_image.py`). Lesson for later stages: a `manage.py shell` smoke
    test runs in autocommit, where `on_commit` and deferred constraints both fire normally — it
    will not reproduce pytest's default rolled-back-transaction semantics, so "I checked it in the
    shell" is not evidence a commit-time mechanism works under the test suite. Stage 4's
    reservation concurrency tests hit the same trap.

### Stage 3 — Merchant portal: catalog management
Completed: 2026-08-12
Commits: 029f20b fix(catalog) default-variant promotion
         e419e76 feat(accounts,portal) auth + portal shell + catalog CRUD
         9a5a15e feat(design) design system
         57407b9 fix(catalog) deferred attribute-signature constraint + default-promotion guard
         56ce9d1 feat(portal) product create/edit views and variant formset
         ae024fc docs: record product formset lessons in CLAUDE.md and state.md
         e8ea571 fix(catalog) deferred one-primary-image constraint + promotion guard
         091ee05 feat(portal) product image management
         d8f2081 docs: record image management gate 3 and fixes in state.md
         4dffa39 test(portal) assert on message level, not escaped wording
         475fddd docs: correct mypy scope claim, record SECRET_KEY deploy-check trap
         c28114a feat(portal) add product publish/unpublish/feature/unfeature/archive
Acceptance gates: all passed
  1. A merchant can create a product with three variants across two attributes and publish it,
     without touching Django admin — `portal/tests/test_product_form.py::test_gate1_...`. Two
     publish paths exist and both satisfy this gate: `ProductForm`'s own `status` field (used by
     the gate-1 test, set directly on create) and the dedicated `ProductPublishView` quick action
     added this pass (`portal/tests/test_product_actions.py`), which is what a merchant actually
     clicks from the product list row. The form field is canonical for "set status while editing
     everything else"; the action view is canonical for the one-click case the roadmap lists
     separately. Recording which is which so a future session doesn't have to guess.
  2. Deleting a variant that is the last remaining variant is refused with a clear message —
     `test_gate2_...`; the formset's own `clean()`, not the DB trigger, is what the merchant sees.
  3. Reordering images persists and survives a reload —
     `portal/tests/test_image_management.py::test_gate3_reordering_persists_and_survives_a_reload`.
  4. A staff user is blocked (403, not a hidden link) from store settings and user management —
     `portal/tests/test_permissions.py`, tested against `/django-admin/` (the portal has no
     store-settings/user-management page of its own yet — Stage 17's job).
  5. `assertNumQueries` stays flat as the fixture count grows from 5 to 50 on the product list —
     `test_query_count_stays_flat_as_fixture_count_grows_from_5_to_50`. Re-verified after this
     pass added four `{% include %}`s and five `{% url %}` resolutions per row for the new quick
     actions: flat at **8 queries at both 5 and 50 products** — URL reversal and template includes
     cost no queries, so the row actions didn't move this number.
  5b. Same technique, for the variant formset's own N+1 (roadmap's named trap for this deliverable,
      not the acceptance-gate list, but tested the same way) —
      `test_edit_page_query_count_stays_flat_as_variant_count_grows`, flat at 12 queries from 1 to
      5 variants.
  5c. Same technique, for the image formset's N+1 (same named trap) —
      `test_edit_page_query_count_stays_flat_as_image_count_grows`, flat at 14 queries from 1 to 5
      images.
  6. Quality gate green, coverage floor 80% on `portal` — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (90 files). `mypy .` (whole tree — CLAUDE.md's definition of done and CI both run it
unscoped; an earlier draft of this entry reported a `mypy portal/ catalog/` scoped run instead,
which was wrong and is corrected here rather than carried forward, since scoping mypy to only the
apps a pass touched is exactly how an error in an untouched file would reach CI unnoticed) — no
issues in 82 source files. `makemigrations --check --dry-run` — no changes detected. `pytest
--create-db` — 187 passed. Coverage: `portal` 97% (floor 80%), `catalog` 96% (floor 85%).
`manage.py check --deploy` clean under `config.settings.prod` (DEBUG=False, ALLOWED_HOSTS set, a
real random `SECRET_KEY` via `get_random_secret_key()` — see Notes below, placeholder R2
credentials). `manage.py check` clean under `config.settings.dev`.
Coverage: portal 97%, catalog 96% (floors 80%/85%)
Notes:

**The Staff-group flush bug — a three-layer diagnosis, worth the full chain for Stage 4 and
Stage 17, both of which will hit adjacent traps:**
1. *Migration-timing layer.* A data migration that queries `Permission.objects.filter(
   content_type__app_label="catalog")` can run **before** those Permission rows exist. Django
   creates each app's default permissions via `post_migrate`, which fires once, only after *every*
   migration in the current run has already applied — a `RunPython` operation runs *during* that
   sequence. On a database that's been migrated incrementally over many separate `migrate` calls
   (this project's dev DB, built up stage by stage) the permissions already exist from earlier
   runs, masking the bug; on a database migrated fresh in one shot (CI, a new clone, pytest's
   `--create-db`) they don't yet exist at that point, and the migration silently creates a group
   with zero permissions. Fixed by calling Django's own `create_permissions()` against the real
   (non-historical) app registry before querying, inside the migration.
2. *Flush layer.* Even with (1) fixed, a `@pytest.mark.django_db(transaction=True)` test's
   teardown calls Django's `flush` command, which truncates every table (including `auth_group`)
   and then re-fires `post_migrate` to restore baseline data — restoring Django's own default
   Permissions (`create_permissions` is itself a `post_migrate` receiver) but *not* anything a
   migration's `RunPython` did, since that's not signal-driven. Confirmed empirically: one
   `transaction=True` test running anywhere in the suite permanently wiped the Staff group for the
   rest of that physical database's life (verified by querying the test DB directly via `psql`
   after a fully-green pytest run). Fixed by adding a `post_migrate` receiver in
   `accounts/apps.py` that reasserts group membership every time migrations settle — `post_migrate`
   fires after both a normal `migrate` *and* a `flush`, which is exactly the coverage the one-time
   migration was missing.
3. *Silent-skip layer — the one that actually explains why (2)'s fix didn't work on the first
   try.* Django's `emit_post_migrate_signal` skips any app whose `AppConfig.models_module` is
   `None` — which is exactly what happens when an app has no `models.py` at all. `accounts` had no
   models (no models needed — it only adds Group/Permission wiring to Django's own `auth`
   models), so its `post_migrate` signal was **never being sent**, meaning the layer-2 receiver
   silently never fired, for either a fresh `migrate` or a `flush`. The fix was adding an empty
   `accounts/models.py` purely so Django's app-loading sets `models_module` to a truthy value.
   This is a real trap, not an edge case: **any future app built without a `models.py` — a
   pure-service app, a pure-views app — that ever needs a `post_migrate` receiver will hit the
   exact same silent failure**, and it will look like the receiver's logic is wrong when the
   receiver is actually just never being called at all. Stage 4's inventory sweeper and Stage 17's
   granular-permissions work are the most likely places this recurs.
- **Open question.** `accounts.apps._sync_staff_group` reasserts the *exact* same permission set
  on every `post_migrate` (both a real `migrate` and a `flush`). That means it also **reverts any
  manual permission change** made through `/django-admin/auth/group/` — if the Owner hand-edits
  the Staff group's permissions outside this code, the next migrate or flush silently takes the
  edit back. Acceptable for Stage 3 (nobody has a reason to hand-edit this group yet, since it's
  catalog-only and freshly seeded). Stage 17 ("staff role and granular permissions") replaces this
  blunt sync-to-a-fixed-set behavior with real permission management and needs to account for this
  — either by making the sync additive-only (never revoke), or by dropping the post_migrate
  resync entirely once there's a portal UI that's the actual source of truth for group membership.
- Gate 4's "store settings and user management" is tested against `/django-admin/`, not a new
  portal view — confirmed empirically that a plain `is_staff=False` user gets redirected (302) by
  django-admin's own login gate rather than denied (403), so the gate-4 test fixture is
  `is_staff=True` (can reach the django-admin login) with Staff-group catalog permissions only (no
  `store`/`auth` permissions) — matching what a real deploy would look like for a trusted employee
  who's never been granted those two permissions specifically.
- Design system (`docs/design.md`) established project-wide, not portal-only — Stage 6's
  storefront inherits the same Tailwind tokens and self-hosted IBM Plex Sans/Mono, diverging in
  layout and voice only, per requirements §1's two-interface split.
- No standalone variant-delete endpoint exists. `portal/product_views.py` is the only place a
  `ProductVariant` is created, edited, or deleted from the portal; deletion happens exclusively
  through the formset's own submission (`formset.deleted_forms`, gated by
  `BaseProductVariantFormSet.clean()`), so it can't bypass that validation. If a future stage ever
  adds a per-row "quick delete" button outside the full form, it needs that same ≥1-variant check
  threaded through explicitly — don't add one without it.

**Product create/edit + variant formset (this pass) — built after an advisor design review per
the human's explicit instruction, which caught two real gaps before any code was written:**
`portal/product_forms.py` (`ProductForm`, `ProductVariantForm`, `BaseProductVariantFormSet`),
`portal/product_views.py` (`ProductCreateView`/`ProductUpdateView`, sharing `_ProductFormsetView`),
`templates/portal/product_form.html`. Gates 1 and 2 now provable; see Gate status below.
- **A third invariant hit the same deferrable-with-condition wall as migration 0003's default
  variant, so it got the same fix.** `variant_unique_attribute_set_per_product` was a partial
  `UniqueConstraint` (`condition=~Q(attribute_signature="")`) — immediate, since Postgres/Django
  forbid combining a unique constraint's `condition` with `deferrable=True`. That breaks two edits
  the formset must support in one transaction: swapping two variants' attribute sets, and deleting
  one variant while reassigning its attributes to a survivor — both legitimately hold a transient
  duplicate signature mid-transaction. Migration 0004 replaces it with a deferred `CONSTRAINT
  TRIGGER`, same mechanism as 0002/0003. Two new tests
  (`catalog/tests/test_product_variant.py`) prove both previously-impossible edits now succeed.
- **`ProductVariant.delete()`'s promotion-on-delete had a real, previously undetected bug: the
  guard condition described in the class docstring was never actually written into the method
  body.** `test_deleting_old_default_after_explicit_reassignment_leaves_the_new_default_alone`
  (written before the fix, per CLAUDE.md's "tests alongside the code") failed against the
  unguarded version, confirming the bug empirically rather than by inspection. Fixed:
  `if was_default and not product.variants.filter(is_default=True).exists():`. This is what makes
  the formset's "save survivors, then delete removed variants" order safe — an explicitly
  reassigned default is already in place by the time the old default is deleted, so the guard
  correctly no-ops instead of racing a second promotion onto a third, unrelated variant.
- **The formset never calls `.save()`.** `BaseModelFormSet.save_existing_objects()` only saves a
  form when `form.has_changed()` — computed from raw submitted data vs. initial, not
  `cleaned_data` — so a default that `clean()` auto-promotes on an otherwise-untouched form would
  be silently skipped by Django's own save path. The view iterates every surviving form and saves
  it unconditionally instead, and reads deletions from `formset.deleted_forms` (available without
  calling `save()`) rather than `formset.deleted_objects` (only populated by `save()` — using it
  here would have silently deleted nothing).
- **`ProductVariantForm.attribute_values`'s `initial` must come from `VariantAttributeValue` rows,
  or editing a product would silently clear every unmodified variant's attributes** — its value
  isn't a model field (the relation is a through table), so `ModelForm` never populates it
  automatically. Verified two ways: a direct unit test on the form's `initial`, and an HTTP-level
  test where an "untouched" variant's row is resubmitted exactly as the browser would echo it back
  (existing `attribute_values`, unchanged) while a second variant is edited to collide with it —
  proving the collision is caught by `clean()` rather than surfacing as an `IntegrityError` from
  `sync_attribute_signature()` once one variant's row is genuinely untouched by the merchant.
- **N+1 in the edit page's variant formset — roadmap Stage 3's own named trap, caught by a
  `CaptureQueriesContext` test before commit, not after.** Two independent sources, both fixed:
  (1) `ProductVariantForm.__init__` read each existing variant's attributes via
  `.values_list("value_id", flat=True)` — always issues its own fresh query regardless of
  prefetching, since only `.all()` with no further queryset method reads a prefetch cache. Fixed
  by prefetching `variant_attribute_values` on the formset's queryset (passed in from the view)
  and reading via `.all()` instead. (2) Every form's `attribute_values` field carries its own
  deep-copied `ModelMultipleChoiceField.queryset` (`BaseForm.__init__` deep-copies every field per
  form instance), and `ModelChoiceIterator.__iter__` re-iterates that queryset on every render —
  one query per variant just to build the `<option>` list, independent of (1). Sharing the same
  queryset *object* across forms doesn't fix this: `_set_queryset` clones via `.all()` on every
  assignment, and `ModelChoiceIterator` calls `.iterator()` (which never touches `_result_cache`)
  unless the queryset carries a `prefetch_related` lookup — confirmed against Django's own source
  comment on that branch. The actual fix: evaluate the choices queryset once in
  `BaseProductVariantFormSet.add_fields()` and assign a materialised `list[(pk, label)]` to
  `field.choices` directly, bypassing `ModelChoiceIterator` for rendering entirely (`field.queryset`
  is untouched and still does its own, unavoidable, POST-only validation query). Measured before
  and after with the same `CaptureQueriesContext` technique gate 5 already uses: 13→21 queries
  (1→5 variants) before either fix, 13→17 after prefetching alone, 12→12 after the materialised-
  choices fix — flat, and the *absolute* count dropped rather than just flattened.
  `portal/tests/test_product_form.py::test_edit_page_query_count_stays_flat_as_variant_count_grows`
  is the permanent regression test.
- `pyproject.toml`'s `[tool.ruff.lint.per-file-ignores]` `"**/forms.py"` pattern (RUF012/ANN401 —
  Django `Meta.fields` lists and `__init__(*args, **kwargs)` passthrough) widened to
  `"**/*forms.py"` to also cover `portal/product_forms.py`, which exists as its own module rather
  than living in `portal/forms.py` only because the formset logic is substantial. Recorded here
  per the comment already in that file demanding it.
- The Stage 2 open question about `catalog.services.create_product()` not calling
  `validate_unique()` (a duplicate `slug` would surface as a raw `IntegrityError`) turns out not to
  apply to this form: `slug` is excluded from `ProductForm.Meta.fields` entirely (auto-generated in
  `Product.save()`), and `core/slugs.py`'s `unique_slugify()` already appends `-2`, `-3`, ... on
  collision rather than raising — verified by reading it, not assumed. Marked resolved *for this
  specific caller* in Open questions below; the underlying question still applies to any future
  caller that passes an explicit `slug`.

**Product image management (this pass).** `portal/image_forms.py` (`ProductImageUploadForm`,
`ProductImageReplaceForm`), `portal/image_views.py` (`ProductImageUploadView`,
`ProductImageReorderView`, `ProductImageDeleteView`, `ProductImageReplaceView`), the Images section
of `templates/portal/product_form.html` (SortableJS drag-reorder, per-row primary radio, replace
and delete as hidden sibling `<form>`s referenced via the file input's `form="replace-form-N"`
HTML5 attribute so they don't nest inside the reorder `<form>`). Gate 3 now provable; see Gate
status above.

- **The fourth instance of the deferrable-with-condition trap**, same as the default-variant and
  attribute-signature constraints before it: `productimage_one_primary_per_product` was a partial
  `UniqueConstraint` (`condition=Q(is_primary=True)`), immediate because Postgres/Django forbid
  combining a unique constraint's `condition` with `deferrable=True`. That breaks a combined
  reorder+re-primary submit, which briefly holds two (or momentarily zero) primary images
  mid-transaction depending on statement order. Confirmed the constraint's shape by reading
  `catalog/models.py` directly *before* writing the reorder handler, per the human's explicit
  instruction, rather than discovering it after a handler failed. Migration 0005 replaces it with a
  deferred `CONSTRAINT TRIGGER`, same mechanism as 0002/0003/0004. Two tests
  (`catalog/tests/test_product_image.py`) prove the swap-primary and delete-and-reassign-primary
  cases both now succeed, mirroring the variant precedent exactly.
- **`ProductImage.delete()`'s promotion-on-delete had the same latent bug as
  `ProductVariant.delete()`** — a guard described in the docstring but never written into the
  method body. `test_deleting_old_primary_after_explicit_reassignment_leaves_the_new_primary_alone`
  written first, confirmed it failed against the unguarded code, then fixed:
  `if was_primary and not product.images.filter(is_primary=True).exists():`.
- **N+1 in the image formset, same shape as the variant formset's own named trap, caught by a
  `CaptureQueriesContext` test written before the feature existed** (trivially green with zero
  images at the time; the real measurement came after the feature was built). Each image row's
  "hero image for: SKU" note reads `ProductVariant.image`'s reverse accessor
  (`related_name="variants"`) — without prefetching, one query per image. Fixed by
  `product.images.prefetch_related("variants")` in `_ProductFormsetView._render()`. Flat at 14
  queries from 1 to 5 images.
- **Permission separation is a real endpoint split, not a shared view with a branch.** Upload and
  reorder need `catalog.add_productimage`/`catalog.change_productimage`; delete needs
  `catalog.delete_productimage`. The seeded Staff group (`accounts/permissions.py`) has the first
  two but never delete, on any app — so `ProductImageDeleteView` is its own endpoint specifically
  so a staff user can add, reorder, and replace images but never remove one. Tested directly
  (`test_staff_without_delete_permission_cannot_delete_an_image`, expects 403).
- **Two real bugs an advisor review caught before this pass was reported done, both fixed and
  regression-tested — worth recording since neither was visible from the passing test suite that
  existed at the time:**
  1. The reorder handler's `enumerate(order)` assigned dense positions `0..N-1` over only the
     *submitted* ids. If a submit ever omits an image (a stale page after another tab deleted one,
     a partial submit), the omitted image kept its old position — which now collides with whatever
     the submitted images were just reassigned to, and `Meta.ordering = ["position", "id"]` breaks
     the tie silently rather than raising. Existing tests all submitted every image, so this passed
     clean. Fixed by applying the submitted order first, then appending any unsubmitted images
     after in their existing relative order, so positions stay dense and distinct regardless of
     whether the submit is complete. Regression test:
     `test_reorder_with_an_omitted_image_does_not_collide_positions`.
  2. `test_deleting_an_image_nulls_the_variant_fk_and_warns_the_merchant` claimed to mirror Stage
     2's direct-delete test but didn't test the case that actually matters: both tests deleted the
     *only* image, exercising only the `next_image is None` branch of the promotion guard. Neither
     exercised deleting a referenced image while a second image survives — the case where the
     promotion guard and the variant's `SET_NULL` fire in the same `delete()` call. Rewrote the
     test to add a second, non-primary image before deleting the primary one, and assert both
     `variant.image_id is None` and that exactly one image is primary afterward.
- **A separate, later review (the human's own, not the advisor's) caught an access-control gap
  before any of this was reported done: the reorder handler accepted any submitted image id without
  checking it belonged to the product in the URL.** `ProductImageDeleteView`/`ProductImageReplaceView`
  already scoped their `get_object_or_404` lookups with `product=product`, but the reorder handler
  only silently skipped (`images.get(id)` → `None` → `continue`) ids that weren't in the current
  product's image set — meaning a crafted `order` or `primary_image` referencing another product's
  image id would be silently dropped rather than rejected, which is the wrong failure mode for a
  request that shouldn't have been accepted at all. Fixed: the view now returns `400` if any
  submitted id in `order` or `primary_image` doesn't belong to the product. Regression tests:
  `test_reorder_rejects_an_image_id_belonging_to_another_product`,
  `test_reorder_rejects_a_primary_selection_belonging_to_another_product`,
  `test_delete_under_the_wrong_product_pk_returns_404`,
  `test_replace_under_the_wrong_product_pk_returns_404` (the latter two proving the existing
  delete/replace scoping, which was already correct).
- **The replace file input's `form="replace-form-N"` HTML5 attribute — the mechanism that lets a
  file input inside the reorder `<form>` submit to a separate, hidden `<form>` elsewhere in the
  DOM — cannot be exercised by the Django test client at all**, since there's no DOM/JS engine
  behind it; every existing replace test POSTs directly to the endpoint, bypassing the HTML
  association entirely. Verified live instead: started the dev server, logged in via Chrome
  automation, uploaded a file to a row's `<input form="replace-form-N">`, clicked that row's
  Replace button, and confirmed via the dev server's own access log that the request landed on
  `POST /admin-portal/products/<id>/images/<id>/replace/` (not the reorder endpoint) and that the
  image's stored file, position, and `is_primary` changed exactly as the replace endpoint alone
  would produce — confirmed directly against the dev database. Temporary superuser, product, and
  uploaded file all removed afterward; nothing from this check is in the dev database or repo.
- Confirmed SortableJS is committed at `static/vendor/sortable.min.js` (1.15.6, pinned — same
  "vendored means committed" reasoning as HTMX/Alpine's Stage 1 amendment) and loaded via
  `{% static %}` in `templates/portal/base.html`, not a CDN; `extra_body` is a real block on that
  template, so `templates/portal/product_form.html`'s `{{ block.super }}` renders the vendored
  `<script>` tag before its own inline `Sortable(...)` init runs.
- `test_upload_with_an_invalid_file_shows_an_error_and_adds_nothing` originally asserted the
  HTML-escaped literal `Couldn&#x27;t add that image` in the response body — brittle against any
  rewording or punctuation change to the message text. Fixed to assert on
  `django.contrib.messages.get_messages(response.wsgi_request)`'s `level_tag == "error"` instead,
  which survives a reword entirely.
- **`manage.py check --deploy` under `config.settings.prod` needs a genuinely random
  `SECRET_KEY`, not just any 50+-character string.** Django's `security.W009` check
  (`django.core.checks.security.base`) rejects a key that has fewer than 5 unique characters or is
  prefixed `django-insecure-`, in addition to the length floor — a hand-typed placeholder like
  `"deploy-check-<timestamp>-random-secret-key-value"` passes the length check but still fails
  `W009` on the uniqueness heuristic. The working invocation generates one properly:
  `SECRET=$(python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")`,
  then passes it via the environment alongside `DEBUG=False`, `ALLOWED_HOSTS`, and placeholder
  `AWS_*` values (`.env`'s own `DEBUG=True` is picked up by `environ.Env.read_env()` on import and
  is *not* overridden by a same-named shell environment variable set after the fact in the same
  command line — the override must be set before Django's settings module is imported, which an
  inline `VAR=value command` prefix satisfies and a `.env` edit does not). Recording this so the
  next session that needs to re-run this check doesn't rediscover it by trial.

**Publish/unpublish/feature/unfeature/archive (final pass, closing out Stage 3).**
`portal/product_actions.py` (`ProductPublishView`, `ProductUnpublishView`, `ProductArchiveView`,
`ProductFeatureView`, `ProductUnfeatureView`), row action buttons on
`templates/portal/product_list.html` via a new shared partial
(`templates/portal/_row_action_button.html` — the button shape repeats up to four times per row,
so it's a partial rather than four copies of the same inline Tailwind class string, per CLAUDE.md's
"one partial per reusable unit"). This closes the last gap in Stage 3 — every acceptance gate is
now provable; see Acceptance gates above.
- **Same endpoint-per-action shape as the image management split, and the same reasoning
  restated for a case where it produces a *different* answer.** Each action is its own view,
  POST-only (no `get()` defined, so Django's `View.dispatch()` 405s anything else), each declaring
  its own `permission_required`. Unlike the image split, all five resolve to the *same* Django
  permission (`catalog.change_product`) rather than different ones — Django's built-in codenames
  don't distinguish "publish" from "archive"; both are a change to an existing `Product` row, not a
  create or delete. The seeded Staff group already holds `change_product`, so Staff can use all
  five actions, same as it can already edit a product through the full form.
- **No transition is blocked by current status, deliberately.** Publish works from any status,
  including reversing an archive — there is no separate "unarchive" action because the roadmap's
  five-action list doesn't include one and publish already covers that transition. Requirements
  specifies an explicit allowed-transition map for *orders* (§25) but says nothing of the kind for
  product status, so adding one here would be an invented constraint, not a spec requirement.
  Archiving a featured product leaves `is_featured` untouched — unfeaturing is a separate,
  deliberate action a merchant fires on its own, not an implicit side effect of archiving.
- **The archive decision, checked before writing any code and recorded here (not only in
  `product_actions.py`'s module docstring) since this is what Stage 6 will need to read.** Grepped
  the whole repo for anything that references a product by status before deciding what archive
  should do: only `portal.views.ProductListView` (the status filter) and
  `portal.product_forms.ProductForm` (the status field) do, and neither is affected by what archive
  itself does — no `cart`, `orders`, `inventory`, `search`, or `storefront` app exists yet
  (roadmap Stages 4/6/7/8), so nothing in this codebase today holds a reference to a product by
  status that archiving could break. Decision, for those stages to honor once built: **archive is
  a pure status transition** — `Product.status = ARCHIVED` and nothing else, no variant
  deactivated, no image touched, nothing deleted. Two obligations this creates downstream:
  (1) Stage 6's storefront browse/search/PDP must filter on `status=PUBLISHED` (the same field the
  portal list already filters on) to hide archived and draft products from customers; (2) archiving
  must stay non-destructive specifically because a future `OrderItem` is already specified as an
  immutable snapshot that never reads back through the variant FK for display (CLAUDE.md's locked
  decision) — that snapshot's FK must keep resolving even after the product it snapshotted is later
  archived. A variant's own `is_active` flag stays a separate, independent lever a merchant can
  still set regardless of the product's status; archive does not touch it.
- Advisor review before this pass was reported done caught two things, both fixed: a test
  (`test_archive_...does_not_touch_variants`) asserted `variant.stock_quantity == product.variants.
  get().stock_quantity` — both sides re-read the same freshly-saved row, so the comparison was
  tautological and would have passed regardless of what archive did to stock. Fixed to capture the
  value before the POST and compare against that. Also flagged that gate 5 hadn't been re-run since
  the template it measures changed; re-run explicitly and reported above (flat at 8, unchanged).

### Stage 4 — Inventory and stock reservation
Completed: 2026-08-13
Commits: a275730 feat(inventory,store) StockReservation/InventoryAdjustment models
         27d89fc fix(catalog) available_quantity as a Subquery annotation
         93c1a76 feat(inventory) reservation service layer + concurrency tests
         79c841f feat(inventory) release_expired_reservations sweeper command
         0a6cafc feat(portal) merchant inventory page
         091cce8 chore: inventory coverage floor in CI, fifth ANN401 pattern
Acceptance gates: all passed
  1. Reserve then confirm decrements on-hand and clears the reservation —
     `inventory/tests/test_services.py::test_gate1_reserve_then_confirm_decrements_stock_and_clears_reservation`.
  2. Reserve then expire releases the reservation and leaves on-hand untouched —
     `test_gate2_reserve_then_expire_releases_and_leaves_stock_untouched`.
  3. Reserve then cancel releases without touching on-hand —
     `test_gate3_reserve_then_cancel_releases_without_touching_stock`.
  4. Restore after a post-confirmation cancellation increments on-hand —
     `test_gate4_restore_after_post_confirmation_cancellation_increments_stock`.
  5. **Concurrency test** — two simultaneous reservations for the last unit, exactly one succeeds,
     the other fails with `InsufficientStockError`. Real threads, real separate database
     connections, `transaction=True` (`inventory/tests/test_concurrency.py::
     test_two_concurrent_reservations_for_the_last_unit_exactly_one_succeeds`). Verified, not
     assumed, to have teeth: run once against a build of `reserve()` with `select_for_update()`
     removed, 104/200 iterations (52%) oversold; restored, 0/200. That verification script is not
     committed (it required editing `services.py` to prove a negative); the permanent, deterministic
     guard is `test_reserve_locks_the_variant_row_with_select_for_update`, which asserts `FOR UPDATE`
     actually appears in the captured SQL rather than relying on timing.
  6. The sweeper is safe to run twice concurrently — `test_gate6_sweeper_is_safe_to_run_twice_concurrently`
     (two real threads, both call `release_expired_reservations()`, total released across both
     equals the fixture count exactly once). True by construction, not just by test: a bulk
     `DELETE ... WHERE expires_at <= now()` needs no lock at all — see Notes.
  7. Every adjustment writes an `InventoryAdjustment` row —
     `test_gate7_manual_adjustment_writes_an_inventory_adjustment_row`, plus `commit_reservation`
     and `restore` each have their own dedicated assertion on the audit row they write.
  8. Quality gate green. Coverage floor 90% on `inventory` — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (105 files). `mypy .` (whole tree, unscoped) — no issues in 97 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 224 passed.
Coverage: `inventory` 98% (`services.py` 100%, `models.py` 90% — only two untested `__str__`
methods; floor 90%). `manage.py check --deploy` clean under `config.settings.prod` (DEBUG=False,
ALLOWED_HOSTS set, a real random `SECRET_KEY` via `get_random_secret_key()`, placeholder R2
credentials). `manage.py check` clean under `config.settings.dev`.
Coverage: inventory 98% (floor 90%)
Notes:

**Design was printed and reviewed by advisor before any code was written, per the human's explicit
instruction — the review caught three real issues, all fixed before implementation:**
1. `is_low_stock` was originally going to derive from `available_quantity`, same as `is_in_stock`.
   Advisor caught that this conflates two different questions: `is_in_stock` is customer-facing
   ("can this be bought right now" → availability), `is_low_stock` is merchant-facing ("I have 3
   left on the shelf, reorder" → on-hand). Basing low-stock on availability would make it flicker
   on and off as unrelated reservations are created and expire against the same physical stock,
   telling a merchant to reorder when they have plenty on the shelf. Fixed: `is_low_stock` derives
   from `stock_quantity`, `is_in_stock` from `available_quantity` — different expressions,
   documented in `with_available_quantity()`'s own docstring so a future reader doesn't "fix" the
   inconsistency back.
2. The three places that decide "is this reservation still active" (`reserve()`'s own check, the
   `with_available_quantity()` annotation, the sweeper's bulk delete) originally mixed Python's
   `timezone.now()` and the database's `Now()`. Advisor flagged this as a real inconsistency, not
   theoretical — three call sites deciding the same predicate from two different clocks. Fixed: all
   three compare against `Now()` (`django.db.models.functions`), never `timezone.now()`, except for
   the one place that must produce an actual Python value to store (`expires_at`'s own write).
3. The original concurrency test (barrier-synchronised threads only) could pass even with
   `select_for_update()` removed — the oversell window is microseconds wide and a barrier alone
   doesn't force it. Verified empirically before trusting gate 5 (see gate 5 above for the numbers)
   and added a second, deterministic test that asserts the lock is actually issued
   (`test_reserve_locks_the_variant_row_with_select_for_update`), rather than relying on timing
   alone to occasionally expose its absence.
4. (Naming, not a design issue) `adjust()`'s quantity parameter was originally `new_quantity`;
   advisor flagged that `restore(quantity=...)` is a delta and `adjust(new_quantity=...)` is
   absolute — same-looking argument, two different meanings, one call away from silently corrupting
   stock. Renamed to `absolute_quantity`.

**A second, independent review — the user's own, mid-implementation, before the portal page was
built — caught a real fan-out bug that both the design print and the advisor review missed:**
`with_available_quantity()`'s first implementation used `Sum("reservations__quantity", filter=
Q(reservations__expires_at__gt=Now()))` — a join-based aggregate, the same idiom
`ProductQuerySet.with_pricing()` already uses safely for `display_price`. The difference: that
method is on `Product`, which has no *second* to-many relation routinely joined alongside its own
aggregate. This one is on `ProductVariant`, which already has `variant_attribute_values` (another
to-many reverse relation) — and the moment a caller's queryset joins *that* relation too (Stage 3's
attribute filtering does this routinely; Stage 6's listing page is expected to combine variant
availability with other per-variant joins), two to-many tables joined into one query multiply rows
before `GROUP BY` collapses them back down, so the sum silently overcounts by whatever multiplier
the other join contributed. Verified, not assumed: temporarily reverted to the join-based form and
ran `inventory/tests/test_available_quantity_fan_out.py` — both tests failed exactly as the
mechanism predicts (2 reservations × 2 attribute values read as `reserved_quantity=10`, not 5; a
second scenario with 3×3 read as 9, not 3). Restored a `Subquery`/`OuterRef` form (evaluated
independently per outer row, immune to whatever else the caller's queryset joins) and reran — both
tests pass. `reserved_quantity` is now its own named annotation (not just embedded inside
`available_quantity`'s expression) so the portal inventory page can display it directly, and so
`is_in_stock`/`is_low_stock` reference it/`stock_quantity` rather than re-deriving it. A third test
(`test_the_safe_pattern_for_combining_with_pricing_and_with_available_quantity`) documents the
actually-safe way to combine `with_pricing()` and `with_available_quantity()` for Stage 6:
`Prefetch()`, which runs as its own query and can never fan out against a JOIN-based annotation on
a different queryset.
- `with_available_quantity()` resolves `StockReservation` via `django.apps.apps.get_model(
  "inventory", "StockReservation")` rather than a top-level `from inventory.models import
  StockReservation` — catalog must not import from an app that depends on it (the same direction
  CLAUDE.md states for catalog/orders). This is the Django-idiomatic way to build a real `Subquery`
  queryset from app B inside app A's queryset method without a static import creating that
  dependency at the Python import-graph level.
- **`StockReservation` has no `order` FK yet — a real technical blocker, not a style choice,
  resolved before writing any code.** The roadmap's Stage 4 deliverable line says "order FK nullable
  until stage 8," but `orders.Order` doesn't exist until Stage 8 builds it, and Django cannot define
  a `ForeignKey` to a model in an app that isn't installed (`manage.py check` would fail with E300).
  Read "nullable until stage 8" as describing the field's eventual shape, not something Stage 4
  could literally build now; the field will be added via `AddField` when Stage 8 creates
  `orders.Order`. Recorded under Proposed spec amendments below.
- **`InventoryAdjustment.reason` is always caller-determined or hardcoded, never a free-choice
  parameter for the merchant.** `adjust()` (manual) always writes `Reason.MANUAL` — no ambiguity,
  that path is only ever taken for manual counts. `commit_reservation()` always writes
  `Reason.ORDER_CONFIRMED` — same reasoning. `restore()` takes `reason` as a required parameter
  because the caller (Stage 8/10's order workflow) is the one who knows whether this is a
  cancellation or a return; that distinction doesn't belong to the inventory service layer.
- **The portal inventory page is Owner-only, not Staff — a permission decision already made by a
  prior stage, not a fresh one.** `accounts/permissions.py`'s `_STAFF_PERMISSION_APP_LABELS =
  ("catalog",)` docstring already says "requirements §32's fuller orders/inventory/customers scope
  arrives in roadmap Stage 17, which extends `_STAFF_PERMISSION_APP_LABELS`" — Staff is deliberately
  meant to have zero `inventory` app permissions until then. `InventoryListView`/`InventoryAdjustView`
  are gated on `inventory.view_stockreservation`/`inventory.add_inventoryadjustment` rather than any
  `catalog.*` permission specifically so this holds without special-casing — Staff has no grant on
  those codenames, so `PortalPermissionRequiredMixin` blocks them (403) automatically. Tested
  directly (`portal/tests/test_inventory.py::test_staff_cannot_view_the_inventory_page`,
  `test_staff_cannot_post_an_adjustment`).
- **Open question, not fixed this stage.** Stage 3's `ProductVariantForm` (the product edit page's
  variant formset) still includes `stock_quantity` as a directly-editable field — set on the roadmap
  itself ("variant inline formset (SKU, price, compare-at, stock, ...)"), and edits through it write
  straight to the row via `variant.save()`, bypassing `inventory.services.adjust()` entirely and
  writing no `InventoryAdjustment` row. This is a real gap in the audit-completeness gate 7 claims
  to guarantee, but removing the field would contradict Stage 3's own explicit, already-shipped
  roadmap deliverable and break its existing gate-1 test. Left as-is, consistent with how this
  codebase already treats Django admin bypassing service-layer validation (`catalog/services.py`'s
  own docstring: "the deferred constraint trigger... is the backstop for anything that bypasses it
  \[the service\] (Django admin, a raw script)") — a DB-level backstop rather than a hard guarantee
  every write path is audited. Revisit if audit completeness ever needs to be airtight (the future
  `audit.AuditLog` app, or Stage 17's fuller inventory permissions).
- Fifth `[tool.ruff.lint.per-file-ignores]` `ANN401` pattern added:
  `"**/management/commands/*.py"` — a management command's `handle(*args, **options)` must match
  Django's own `BaseCommand` signature, same reasoning as the existing CBV/form overrides. Generic
  across apps (not `inventory`-specific) since Stage 13's backup job will be another one. The
  section's own comment says a fifth pattern must be recorded here rather than just appended silently
  — this is that record.
- `release_expired_reservations`'s idempotency and concurrency-safety are true by construction, not
  just by test: a bulk `DELETE ... WHERE expires_at <= now()` needs no `select_for_update()` at all
  — two sweepers racing each other simply both issue the same statement; whichever commits first
  deletes the matching rows, the other matches zero of them and returns 0. No lock contention beyond
  what Postgres already does for any `DELETE`, no double-processing, no error path. Cron entry (every
  10 minutes) documented in `README.md`.
- Portal inventory page verified live in a browser (not just the Django test client): logged in,
  confirmed on-hand/reserved/available/status render correctly for a variant with an active
  reservation, set a new stock count via the inline adjustment form and confirmed the success
  message and recalculated available quantity, and confirmed the low-stock filter correctly
  excludes a variant once its stock is raised above the threshold. Temporary superuser and fixture
  product removed afterward; nothing from this check is in the dev database or repo.

### Stage 5 — Search
Completed: 2026-08-13
Commits: b392d6f feat(catalog) search_text denormalisation and rebuild signals
         ba017f9 feat(search) PostgresSearchBackend covering all six §15.1 cases
         6d1bb86 feat(search) rebuild_search_index command and type-ahead endpoint
         8375053 fix(catalog) disable GIN fastupdate on search indexes
         0ed4469 fix(search) use contains not icontains for suggest()'s trigram match
         48c686e fix(search) blend TrigramWordSimilarity into search() ranking
Acceptance gates: all passed
  1. **§15.1 table written as tests first, watched fail, then implemented.** All six cases —
     `search/tests/test_backend.py`, one fixture per case (`afnan 9pm`, `9pm`, `AFNAN`, `afnn`,
     `9PM afnan`, partial SKU `EDP-9PM-100` against a longer stored SKU), plus decoys that must
     *not* match and an unpublished-product exclusion check. The test file was written and run
     against a nonexistent `search.backends` module first — confirmed
     `ModuleNotFoundError: No module named 'search.backends'` — before `PostgresSearchBackend` was
     written.
  2. Renaming a product updates `search_text` without a manual command —
     `catalog/tests/test_search_indexing.py::test_renaming_a_product_updates_search_text_without_a_manual_command`.
  3. `rebuild_search_index` is idempotent and reports a count —
     `search/tests/test_rebuild_search_index_command.py` (reports total and recomputed-count
     separately since a fresh product's `search_text` is already correct via the live signal, so
     "recomputed" is legitimately 0 right after creation; a raw-`.update()`-bypassed-the-signal
     scenario proves the count is real, not always zero; a second consecutive run recomputes
     nothing).
  4. **1,000-product fixture, timed, EXPLAIN-verified index usage** —
     `search/tests/test_performance.py`. This gate surfaced a real bug; see Notes below — it does
     not pass by asserting a weaker claim than the roadmap asks for.
  5. No view imports `PostgresSearchBackend` directly — `search/tests/test_views.py::
     test_no_view_module_imports_postgressearchbackend_directly`, an AST-parsed check (not a
     substring grep — a substring check false-positived on `backends.py`'s own docstring
     mentioning the class by name) across every `*views.py` file in the repo.
  6. Quality gate green. Coverage floor 90% on `search` — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (121 files). `mypy .` (whole tree, unscoped) — no issues in 113 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 257 passed.
Coverage: `search` 100% (all files), `catalog/search_indexing.py` 100%, `catalog/signals.py` 100%.
`manage.py check --deploy` clean under `config.settings.prod` (DEBUG=False, ALLOWED_HOSTS set, a
real random `SECRET_KEY`, placeholder R2 credentials). `manage.py check` clean under
`config.settings.dev`.
Notes:

**A second advisor review, after the stage otherwise looked complete, caught that the roadmap's
"ranking blending `ts_rank` with `word_similarity`" deliverable was only half-shipped.**
`TrigramWordSimilarity` had never actually been used — the printed design's `.order_by("-rank",
"-word_sim")` had quietly become `.order_by("-rank", "-created_at")` during implementation, and
nothing caught it: `search()` used `%>` for *matching* but the similarity score was never computed
for *ranking*, so every typo-only or partial-SKU-only match (no tsvector lexeme overlap at all)
ties at `rank=0` and silently falls back to creation order. Gate 1's assertions are membership
(`product in results`), which passes regardless of position — this is exactly the kind of gap a
membership-only test can't see. Confirmed both ways before and after the fix: three products
differing only in edit-distance from the query, deliberately created in the *opposite* of quality
order, returned worst-match-first before adding `TrigramWordSimilarity` to `order_by()` and
best-match-first after — recorded permanently as
`search/tests/test_backend.py::test_results_are_ordered_by_relevance_not_just_creation_order`. Gate
4's EXPLAIN was re-run with the new annotation present (it lives in SELECT/ORDER BY, not WHERE, so
shouldn't affect the plan the way `rank__gt=0` did) — confirmed still index-backed, unaffected.

**Gate 4 (EXPLAIN proves index usage) failed for a real reason three times before it passed for
the right one — GIN's `fastupdate` pending list, not row count.** First attempt used a 1,000-row
fixture and got a plain `Seq Scan`; assumed the table was just too physically small (21 pages) for
the GIN index to look cheaper than a sequential scan regardless of selectivity, and grew the
fixture to 3,000, then 5,000, then 10,000 rows — all still `Seq Scan`, cost scaling linearly with
row count the whole time, which is itself evidence the *index* side of the cost comparison wasn't
moving, only the table side was. Advisor caught the actual mechanism on the first pass: GIN indexes
default to `fastupdate=on`, so entries from a bulk insert land in an unordered "pending list" that
only `VACUUM` flushes — not `ANALYZE`. Until flushed, `gincostestimate` prices every index scan for
scanning that whole pending list, so the planner correctly (from its own, stale, perspective)
prefers the sequential scan. **This is a fourth "looks verified but isn't" trap in the family
CLAUDE.md already documents three of** (the three deferred-constraint-trigger cases, and
`manage.py shell`'s autocommit): a direct diagnostic — `SELECT reltuples, relpages FROM pg_class`
right after `ANALYZE` — showed perfectly accurate table statistics (1000.0 / 21, matching the real
count exactly) while the query plan stayed wrong, because `ANALYZE` updates table-level statistics,
not the GIN index's own internal pending-list state. Checking the table's stats proved nothing
about the index's.

Confirmed the mechanism directly rather than trusting the diagnosis: `VACUUM ANALYZE` (not
`ANALYZE`) flipped the plan to `BitmapOr` across both GIN indexes at the same 1,000-row fixture.
Rather than accept a test that depends on autovacuum's timing (which would also mean *production*
search silently degrades to a sequential scan after every catalog import, with no error, until
autovacuum happens to run — a real risk for a single merchant whose edits are infrequent bursts
against constant search read traffic), both GIN indexes are now declared with `fastupdate=False`
(`catalog/models.py`, migration `catalog/0007_search_indexes_fastupdate_off`). Confirmed this
removes the dependency on `VACUUM` entirely: a plain `ANALYZE` after a fresh bulk insert is now
enough for the planner to choose `BitmapOr` correctly, and the gate 4 test runs as a normal
`@pytest.mark.django_db` fixture (rolled back, not committed) rather than needing
`transaction=True` plus a manual teardown. **Migration 0007 drops and recreates both GIN indexes on
`catalog_product` — relevant to whoever runs the deploy; on a table with real production data this
is a rebuild, not a free schema change.** `GATE_4_FIXTURE_SIZE` is 1,000, matching the roadmap
literally — the earlier 3,000+ fixture sizes were a documented-then-discarded wrong turn, not a
real deviation, and nothing about that path survived into the committed test.

**A second, separate index-usability bug, advisor-caught in a post-implementation review (not
caught by the six-case tests, since none of them go through `suggest()`):** `suggest()`'s original
`search_text__icontains=normalized` compiles to `UPPER(search_text) LIKE UPPER('%...%')` on
Postgres — the `UPPER()` wrapper on the indexed column makes `product_search_trgm_gin`
structurally unusable, confirmed with `SET enable_seqscan = off`: `icontains` still couldn't reach
the index at all (fell back to the `status` index plus a residual per-row filter), while `contains`
used `product_search_trgm_gin` via a `Bitmap Index Scan`. Fixed by switching to `search_text__contains`
— since `search_text` is stored pre-lowercased and the query is `.lower()`'d before use, this is
semantically identical, not a correctness-for-speed trade-off; it also makes true a claim
`compute_search_text()`'s own docstring was already making about why pre-lowering matters. Not a
separate gate 4 requirement (gate 4 covers `search()`, not `suggest()`), so no dedicated EXPLAIN
test exists for this path — recorded here instead.

**Query shape matters for gate 4, and was verified against real Postgres before being written into
`search/backends.py`, not assumed from the ORM API:** filtering on a `SearchRank` annotation
(`.filter(rank__gt=0)`) forces `ts_rank` evaluation into the WHERE clause, which the planner cannot
satisfy from the GIN index — confirmed via `.explain()` that this form is *always* a `Seq Scan`,
independent of the pending-list issue above. The index-usable form annotates the vector and filters
`.filter(search=ts_query)` (Django's `@@` translation); `SearchRank` is used for `order_by` only.
`GinIndex(SearchVector(...), ...)` itself (the tsvector index's expression) was also verified before
use: Django generates the two-argument `to_tsvector('simple'::regconfig, COALESCE(search_text, ''))`
form with an explicit `::regconfig` cast, which is genuinely immutable and Postgres accepts directly
— no raw-SQL `RunSQL` fallback was needed, unlike what the pre-implementation design review flagged
as a real possibility.

**A real, unrelated migration-dependency bug found while verifying the above, fixed before it ever
reached a fresh `--create-db` run:** the autogenerated `catalog/migrations/0006_search_indexes.py`
only declared a dependency on `catalog/0005`, not on `core/0001_enable_pg_trgm` — Django has no way
to infer that dependency from a `GinIndex(..., opclasses=["gin_trgm_ops"])` declaration, since it's
an opclass reference, not an FK. Without it, migration order between the two apps is unconstrained,
and a fresh `migrate` failed with `operator class "gin_trgm_ops" does not exist for access method
"gin"` the first time this was tested end-to-end (it had been silently working locally only because
`core/0001` happened to already be applied from Stage 1, long before this session). Fixed by adding
the dependency explicitly, with a comment explaining why `makemigrations` can't generate it itself.

**Test-database staleness across separate `pytest` invocations, not a Stage 5 regression, but
repeatedly hit while iterating on this stage and worth recording precisely so the next session
doesn't lose an hour to it too.** Running `pytest -q` (no `--create-db`) partway through this stage
produced `store.models.StoreSettings.DoesNotExist` failures in tests that have nothing to do with
search — reproduced even running `pytest store/` in complete isolation. Cause: Stage 4's
`inventory/tests/test_concurrency.py` uses `@pytest.mark.django_db(transaction=True)`, which commits
for real rather than rolling back; those commits persist in the physical `test_ecommerce` database
across separate `pytest` process invocations (each a new process, same on-disk test database) unless
`--create-db` rebuilds it fresh. Confirmed directly: `pytest store/ -q` failed, `pytest store/ -q
--create-db` passed cleanly. **Every quality-gate number recorded in this file's Stage 4 and Stage 5
entries was captured with `--create-db`** — CI always builds a genuinely fresh Postgres service
container per run, so this can't occur there, but a local session reusing the test database across
many separate `pytest` calls (as happens naturally over a long session) will eventually hit it
again. Not fixed — recorded as the correct way to get a trustworthy number, not a bug to patch.

- Sixth `[tool.ruff.lint.per-file-ignores]` `ANN401` pattern added: `"**/signals.py"` — a signal
  receiver's `**kwargs`, and the sender-instance argument on an `m2m_changed` receiver specifically
  (untyped since the same receiver fires for either side of the relation), must match Django's own
  dispatch signature, same reasoning as the existing CBV/form/command-override patterns. First (and,
  per CLAUDE.md, only sanctioned) use is `catalog/signals.py`. The section's own comment says a new
  pattern must be recorded here rather than just appended silently — this is that record.
- **No `storefront` app exists yet, and Stage 5's HTMX type-ahead endpoint needed a URL/view home
  now, not later — unlike Stage 4's `order` FK, this wasn't a hard Django blocker, so nothing was
  deferred.** `search/views.py` + `search/urls.py`, mounted directly at `/search/` in
  `config/urls.py` (same pattern as `/healthz/`), rather than waiting for Stage 6 to stand up
  `storefront/`. `templates/search/_search_input.html` (the `hx-trigger="keyup changed
  delay:200ms, search"` debounced box) exists but is **not rendered by anything yet** — no view,
  template, or test includes it, so its `{% url 'search:suggest' %}` tag has never actually been
  evaluated; a URL-name rename would break it silently right now. It isn't `{% include %}`'d into
  `templates/storefront/base.html`'s pre-existing `storefront_search` block yet — there is no
  storefront page to host it in until Stage 6 builds one. Verify this partial actually renders as
  part of whatever Stage 6 page first includes it; don't assume it from this stage.
- **Deploy step for any environment with pre-existing product data: `search_text` is not
  retroactively populated.** The column has existed since Stage 2 (`default=""`), and
  `catalog/signals.py`'s rebuild only fires on a save/delete *after* this stage's code is live — a
  product that already existed and hasn't been touched since stays invisible to search until
  `python manage.py rebuild_search_index` runs once. Ran it against the dev database as part of
  this stage: `Rebuilt search_text for 0 of 0 product(s)` — the dev database currently has no
  products at all (every manual verification fixture this stage was cleaned up after use), so
  nothing was actually stale locally. Relevant the moment real catalog data exists in any
  environment before this code does — a first deploy, or a staging database seeded ahead of this
  stage landing.
- `catalog/signals.py`'s `_on_product_tags_changed` receiver only handles `Product.tags`'s two real
  call directions (`product.tags.add(...)`, `reverse=False`, `instance` is the `Product`; and
  `tag.products.add(...)`, `reverse=True`, `instance` is the `Tag`, `pk_set` holds affected product
  ids) — both are tested directly, including the less-common reverse direction
  (`test_adding_a_tag_from_the_reverse_side_updates_search_text`).
- `search_text` is pre-lowercased at write time (`compute_search_text()`), deliberately, so neither
  GIN index expression nor any query needs its own `lower()`/`UPPER()` wrapping — the `icontains`
  bug above is exactly what happens when that discipline slips at one call site.
- `pg_trgm.word_similarity_threshold` is set to `0.6` via `core/migrations/0003` — the same value
  as Postgres's own compiled-in default, locked in explicitly per CLAUDE.md's trap note rather than
  left implicit. Not a guess: verified the `ALTER DATABASE ... SET` mechanism itself actually takes
  effect on new connections (not just coincidentally already matching the default) by round-tripping
  it to `0.45` and back on a live connection before trusting it; verified `0.6` is sufficient for the
  binding cases (`afnn`/`Afnan` typo, `EDP-9PM-100` as a genuine substring of a longer stored SKU)
  against real Postgres data before writing it into `core/config.py`.

### Stage 6 — Storefront: browse, filter, sort
Completed: 2026-08-13
Commits: 2a3dc60 feat(storefront): add product listing, PDP, and home page
         64aeb41 feat(storefront): wire search, add new arrivals, lightbox, and skeleton loaders
Acceptance gates: all passed
  1. Filters compose (category + brand + price range + an attribute facet) with correct facet
     counts that reflect the *other* active filters — `storefront/tests/test_filtering.py` (389
     lines, one fixture per composition case). Verified live in a browser too: applying a filter,
     reloading via the URL alone, reproduced the identical filtered state (see gate 2).
  2. Filter state survives a reload and the back button — true by construction, not by a specific
     mechanism that could regress: every filter round-trips through the query string
     (`storefront/filtering.py`'s `ListingFilters`), there is no session state to lose. Confirmed
     live in a browser during the original pass (recorded in the commit this builds on).
  3. Selecting a variant on the PDP updates price, availability, and gallery hero without a reload —
     Alpine `x-data` driven off `variants_data`/`gallery_images` (`json_script`-embedded, not
     interpolated into an HTML attribute — see Notes, this was a real bug caught and fixed in the
     original pass). `storefront/tests/test_product_detail_view.py`.
  4. An out-of-stock variant cannot be added to the cart and the PDP names it specifically — the Add
     to Cart button's `:disabled` binds to `variant.available_quantity <= 0`, and the button's own
     label switches to "Out of Stock"; the availability line reads "Out of stock — this option is
     currently unavailable.", not a generic message.
     `test_pdp_exposes_every_variant_with_price_and_availability_for_the_selector`.
  5. `assertNumQueries` bounded and flat as fixture count grows, on **all three** storefront list/
     detail views — the listing page and the home page (`test_query_count_stays_flat_as_fixture_
     count_grows_from_5_to_50` in both `storefront/tests/test_product_list_view.py` and
     `storefront/tests/test_home_view.py`, 5→50 products, home page's featured+new-arrivals rails
     included). The PDP has no fixture-count axis to grow against (one product per request), so its
     query-count guard is a flat assertion instead. The home-page guard did not exist before this
     pass — see Notes, "What the prior session's undocumented commit actually left unbuilt".
  6. Every list and detail view has a defined empty state and a skeleton loader. Empty states:
     product listing ("No products match these filters", with a clear-filters link) and the home
     page's featured/new-arrivals sections ("No featured products yet" / "No products yet") existed
     from the original pass. Skeleton loaders did not exist anywhere in the codebase before this
     pass — added this pass to product cards (shared by listing, home-featured, and home-new-
     arrivals via `_product_card.html`) and the PDP gallery hero. Mechanism: each image sits in an
     `x-data="{ loaded: false }"` wrapper with a `bg-border-subtle animate-pulse` placeholder shown
     via `x-show="!loaded"` and the real `<img>` shown via `x-show="loaded"`, set by
     `x-init="loaded = $el.complete"` (handles the already-cached case, where the browser's `load`
     event would otherwise never fire after Alpine attaches its listener) and `@load="loaded = true"`
     otherwise. Custom, storefront-styled 404/500 pages (error states) already existed project-wide
     since Stage 1 — `templates/404.html`/`500.html`, "Back to the store" CTA, no Django debug
     traceback — re-verified applicable here, not rebuilt.
  7. Quality gate green — see numbers below.

Quality gate, final numbers (this pass): `ruff check` — all checks passed. `ruff format --check` —
all files formatted. `mypy .` (whole tree, unscoped) — no issues in 123 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 297 passed.
Coverage: `storefront` 100%, `search` 100% (both floor 80%/90%). `manage.py check --deploy` clean
under `config.settings.prod` (DEBUG=False, ALLOWED_HOSTS set, a real random `SECRET_KEY` via
`get_random_secret_key()`, placeholder R2 credentials). `manage.py check` clean under
`config.settings.dev`.
Coverage: storefront 100%, search 100% (floors 80%/90%)
Notes:

**Process failure this stage exists to document, not just the feature gaps it caused — this is
what `specs/state.md` exists to prevent, and it happened anyway.** A prior session committed
`2a3dc60 feat(storefront): add product listing, PDP, and home page` — the home page, category and
listing pages, the PDP with its variant selector, and `storefront/filtering.py` — directly onto
`main`, with a real, substantive commit message describing live-browser-verified gates 1-4. But it
never updated this file's **Current position** section (which still read "Stage 6 — not started,"
"No `storefront` app exists yet" for an entire session after the app had shipped) and never wrote
this stage-log entry. The only trace of Stage 6 having started at all was one `[Stage 6]` bullet
added to *Proposed spec amendments* (the roadmap's `§11-18` numbering mismatch) — everything else
about that commit's own scope was undocumented. This was caught at the start of this session by
reading `git log` against `specs/state.md` and finding they disagreed, not because state.md said
anything was wrong.

**What that drift concretely cost: two roadmap deliverables were effectively marked done (by
omission — nothing flagged them as missing) while genuinely unbuilt, and one Stage 5 loose end
was never picked up.**
- **Skeleton loaders** (named explicitly in gate 6, and in roadmap Stage 6's own deliverable list)
  did not exist anywhere in the codebase — confirmed by `grep -rn "skeleton" .` returning zero
  matches outside `roadmap.md` itself before this pass started.
- **The lightbox** (named explicitly in the PDP's deliverable list — "gallery ... lightbox") did not
  exist. The gallery's thumbnail row swapped the hero `<img>`'s `src` via a plain inline `onclick`;
  clicking the hero image itself did nothing. There was no enlarged/full-screen view at all.
- **Stage 5's search box was never wired into a page.** `templates/search/_search_input.html`'s own
  comment already said "Stage 6 includes this into `storefront/base.html`'s `storefront_search`
  block" — that block existed, empty, and stayed empty through all of `2a3dc60`. A customer visiting
  the live Stage-6 storefront had no way to search at all. `templates/search/_suggestions.html`'s
  own comment also already flagged that its rows had no `<a href>` to a PDP "until Stage 6 builds
  that page" — Stage 6 built the page and still never added the link.

None of this was a hard blocker anyone hit and deferred — the code that would have caught it
(`grep -rn "skeleton"`, opening `templates/storefront/base.html` and reading its own
`storefront_search` block) was never run against the finished work before it was declared done via
silence (an unstated "current position," not an explicit claim of completion). Fixed this pass; see
gate 6 above for the skeleton mechanism, and "Search wiring" below for the search fix.

**What this pass actually built, on top of `2a3dc60`:**
- **Search wiring.** `templates/storefront/base.html`'s `storefront_search` block now
  `{% include %}`s `search/_search_input.html` (rendered on every storefront page, header
  reflowed with `flex-wrap` so it doesn't break mobile layout). `search/_suggestions.html`'s rows
  are now `<a href="{% url 'storefront:product_detail' ... %}">`-wrapped. Both partials' own
  comments (quoted above) rewritten to stop describing themselves as not-yet-wired.
- **New Arrivals**, named separately from "Featured" in roadmap Stage 6's own deliverable list and
  genuinely absent (`HomeView` only ever queried `is_featured=True`). Added as its own `HomeView`
  context key (`new_arrivals`, latest 8 published products by `-created_at`, deliberately not
  deduplicated against `featured_products` — "featured" and "newest" are independent curations, a
  product can legitimately be both) and its own home-page section with its own empty state.
- **Lightbox**, hand-rolled in Alpine rather than vendoring Alpine's official Focus plugin (would
  have meant a new frontend dependency for one modal, and CLAUDE.md's intervention rule 3 flags
  "a dependency outside the approved list" as a stop-and-ask case — the vanilla-JS trap below is
  ~15 lines and avoids that question entirely). Opens on clicking the hero image, closes on
  Escape/click-outside/close button, Previous/Next cycle through every image. **Ships with a real
  keyboard focus trap and focus restoration — added only after the human flagged mid-pass that the
  first version didn't have one and §37 requires keyboard navigability.** Mechanism: `openLightbox()`
  records `document.activeElement` before opening and moves focus to the close button;
  `closeLightbox()` restores it; a `@keydown.tab` handler on the dialog wraps focus between the
  dialog's first and last focusable `<button>` (computed live via `querySelectorAll`, so it
  automatically excludes Previous/Next when there's only one image, since `x-show` removes them from
  the tab order rather than just hiding them visually).
- **Skeleton loaders** — mechanism described under gate 6 above. Applied to `_product_card.html`
  (one partial, so listing/home-featured/home-new-arrivals all inherit it for free — CLAUDE.md's "one
  partial per reusable unit") and the PDP hero image.
- **`assertNumQueries` on the home page** — didn't exist before this pass (the human flagged this
  too: "two rails, two prefetches... currently has no query-count guard"). Same 5→50 technique as
  the listing page's own gate-5 test. Flat, confirmed.

**Everything above was verified live in a real browser, not just asserted by a passing test suite
— the human's explicit instruction after the first pass's skeleton/lightbox tests turned out to
assert source strings (`b"animate-pulse" in response.content`, `b'x-init="..." ' in response.content`)
that would pass whether the feature actually worked or not.** What was actually checked, and how:
- **Skeleton toggling against Alpine's real `loaded` state**, not just the presence of the CSS
  class: read `Alpine.$data(el)` directly via the browser's own JS console (through the automation
  tool's `javascript_exec`), forced `loaded` false then true on both the PDP hero and a product
  card, and asserted `getComputedStyle(...).display` on the skeleton div and the `<img>` flipped
  correctly each time — confirmed on a fresh page load for both. **One real false alarm during this
  check, worth recording so nobody re-investigates it:** the very first attempt on the product-card
  skeleton showed the image staying hidden after `loaded` was set `true`; re-run immediately after
  with a fresh page navigation (rather than reusing state from a script that had run moments after
  a `navigate` call, before Alpine had necessarily finished attaching) came back clean, and every
  subsequent repeat was clean. Treated as a test-script timing artifact, not a product defect — no
  code changed as a result, and the mechanism itself (`x-show` bound directly to a plain reactive
  boolean) has no code path that could reproduce a stuck skeleton.
- **The lightbox's focus trap, in both directions, with real keyboard events**, not synthetic
  clicks: opened the lightbox (focus landed on Close, confirmed via `document.activeElement`),
  pressed Shift+Tab from Close and confirmed focus wrapped to Next (the last focusable), pressed Tab
  from Next and confirmed it wrapped back to Close, then Tab again and confirmed it advanced
  normally to Previous. Pressed Escape and confirmed both `lightboxOpen` went false *and*
  `document.activeElement` returned to the hero button that opened it (focus restoration, not just
  visual close). Separately confirmed click-outside (`@click.self`) also closes and restores focus
  the same way. Previous/Next were confirmed to cycle correctly including wrap-around
  (0 → next → 1 → prev → 0 → prev → 2, the last index).
- **The search suggestion linking to the PDP**: typed a product name into the header search box on
  a real page, watched the HTMX-swapped dropdown render the matching product, clicked it, and
  confirmed the browser navigated to `/product/<slug>/`.
- Coordinate-based and element-ref-based clicks through the browser automation tool's own
  `computer`/`find` tools did not reliably register against the gallery's Alpine `@click` handlers
  during this session (state didn't change after the click); dispatching the same click via
  `element.click()` through the automation tool's JS-execution capability worked every time and is
  indistinguishable from a real click as far as Alpine's event listener is concerned. Real keyboard
  input (Tab/Shift+Tab/Escape) through the automation tool worked correctly throughout — the
  keyboard-driven focus-trap verification above did not need this workaround. Recorded in case a
  future session hits the same tooling quirk and wonders whether it's the app or the tool.
- Given the source-string tests turned out to be weak evidence on their own, they were trimmed to
  one minimal smoke assertion each (`b"animate-pulse"`, `b'role="dialog"'`) with a docstring pointing
  here for the real evidence, rather than deleted outright — they still catch "the markup vanished
  entirely," which a live check run once in one session does not keep catching on every future
  change.
- Home page hero is a plain text banner (store name + "Shop All Products" CTA), not an image-based
  marketing hero — roadmap's own `§13` citation for the home page doesn't exist in
  `REQUIREMENTS.md` (same numbering-mismatch class already recorded under *Proposed spec
  amendments*, Stage 1's `requirements.md`/`REQUIREMENTS.md` casing entry), so there is no spec text
  describing what a hero should contain. Left minimal rather than invented; Stage 12 (SEO and
  performance pass) is the more natural place to add real marketing imagery once the merchant has
  any to provide.
- The dev database (not the test database) was found holding leftover fixture data from earlier
  stages' live-verification passes that had never been cleaned up — 5 generic products
  ("Product 0"-"Product 4"), roughly 90 orphaned "Category N" rows, and `StoreSettings.name`
  overwritten to "Updated Name" (default `"My Store"`). Only the 3 `ProductImage` rows this
  session's own verification created were removed — the human's explicit instruction was to leave
  everything not created this session alone, since it might be data the human is using rather than
  debris. Not cleaned up; flagged here for whoever eventually does.

### Stage 7 — Cart
Completed: 2026-08-13
Commits: 95870d1 feat(cart): add Cart/CartItem, session-keyed cart with HTMX badge and drawer
Acceptance gates: all passed
  1. Adding beyond `available_quantity` is refused with the actual available number in the message
     — `cart/tests/test_services.py::test_add_item_refuses_beyond_available_quantity_with_the_real_number`
     and the same at the HTTP layer in `cart/tests/test_views.py`, plus the increment endpoint
     specifically (`test_increment_beyond_available_quantity_is_refused_with_the_real_number`).
     Verified live: incrementing a 3-in-stock line to a 4th unit left the quantity at 3 and rendered
     "Only 3 left in stock." both in the drawer and, via the PDP's `#pdp-add-error` OOB slot, next to
     the Add to Cart button.
  2. A cart item whose variant goes out of stock between add and view is flagged, not silently
     dropped — `test_cart_lines_flags_a_variant_that_went_out_of_stock_after_adding` and
     `test_a_cart_item_that_goes_out_of_stock_after_add_is_flagged_not_dropped`. The stored
     `CartItem.quantity` is never auto-reduced; only the *rendered* purchasable portion and the
     subtotal reflect the shortfall, so the customer's original request stays visible.
  3. A variant deactivated after being added is handled without a 500 — covered at both the service
     and view layer, and taken one step further than the roadmap's own wording: **a variant
     *deleted* after being added is handled the same way**, since `CartItem.variant` is
     `on_delete=SET_NULL`, not `CASCADE` (the human's explicit instruction for this stage). Both
     cases collapse into the same `purchasable_quantity = 0` / "no longer available" handling in
     `cart.services.cart_lines()` — one condition with two causes, not two special cases. Verified
     live in a browser for both: deactivating the sole variant in a cart (via direct DB edit, no
     portal UI change involved) and then triggering any mutation re-rendered the line as flagged,
     no 500, quantity preserved, subtotal recalculated to exclude it; deleting a variant after
     giving its product a second one (a product must always have ≥1 variant — unrelated invariant,
     had to route around it in both the live check and the automated tests) produced the same
     flagged rendering with "Item unavailable" in place of the product name. The PDP's own
     `Add to Cart` button does not currently grey out for a deactivated (not out-of-stock) variant —
     the server still correctly refuses it ("That item is no longer available.", confirmed live) —
     recorded as an open question below since fixing the PDP display is a Stage 6 concern this
     stage didn't set out to reopen.
  4. No page reload on any cart mutation — every endpoint returns a fragment (200), never a
     redirect; `test_increment_decrement_remove_clear_never_500_and_never_redirect` asserts
     `response.get("Location") is None` on all four. Verified live: the cart drawer's `x-data="{
     cartOpen }"` lives on a wrapper that's never itself swapped (only
     `#cart-drawer-content` inside it is, via `hx-target`), so incrementing a line with the drawer
     open left it open afterward — screenshotted before and after to confirm, not just asserted from
     reading the markup.
  5. Quality gate green. Coverage floor 85% on `cart` — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (143 files). `mypy .` (whole tree, unscoped) — no issues in 135 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 340 passed.
Coverage: `cart` 100% (`models.py`/`services.py`/`views.py`/`context_processors.py` all 100%; floor
85%). `manage.py check --deploy` clean under `config.settings.prod` (DEBUG=False, ALLOWED_HOSTS set,
a real random `SECRET_KEY`, placeholder R2 credentials). `manage.py check` clean under
`config.settings.dev`.
Coverage: cart 100% (floor 85%)
Notes:

**Design directive from the human, given before any code was written, both points followed
literally rather than reinterpreted:** (1) `CartItem` FKs to `ProductVariant`, never `Product`, and
every availability check goes through `ProductVariant.objects.with_available_quantity()` (Stage 4's
annotation) rather than reading `stock_quantity` directly — `cart.services` never touches
`stock_quantity` at all, only ever reads the annotated `available_quantity`. (2) Gate 3 covers both
deactivation *and* deletion, with `on_delete=SET_NULL` (nullable) rather than `CASCADE` — see gate 3
above for how both collapse into one code path.

**Adding to a cart never creates a `StockReservation`, deliberately, per CLAUDE.md's locked
decision that stock is reserved at *order* creation.** `cart.services`'s docstring states this
explicitly since it's the kind of thing a future session could "fix" by wiring `inventory.services.
reserve()` into `add_item()`, which would be wrong — that would reserve stock the moment something
enters a cart, long before a customer commits to buying it, defeating the whole reason CLAUDE.md's
table separates "reserved at order creation" from "decremented at confirmation." Every availability
check here is advisory (a plain `with_available_quantity()` read, no row lock), re-validated
authoritatively under `select_for_update()` at Stage 8's checkout — this layer's job is keeping the
cart's *displayed* state honest between now and then, not guaranteeing a unit survives to checkout.

**Cart rows are created lazily.** `services.get_cart()` (read-only, used by the globally-registered
context processor on every page render) never touches the session or the database if no session
key exists yet; `services.get_or_create_cart()` (mutation views only) is the only path that creates
a session and a `Cart` row, so browsing the storefront doesn't write a row per anonymous visitor who
never adds anything. This split is covered directly
(`test_get_cart_returns_none_without_creating_anything`,
`test_get_or_create_cart_creates_a_session_and_a_cart_row_once`).
- **A real bug this design caught before it shipped, not after:** two pre-existing tests
  (`core/tests/test_templates.py`, `store/tests/test_context_processors.py`) render a template
  directly through a bare `RequestFactory` request that never passed through `SessionMiddleware` —
  a legitimate, narrow pattern for unit-testing template rendering in isolation. The newly-global
  `cart` context processor runs on *every* template render, including theirs, and `get_cart()`'s
  first version assumed `request.session` always exists (true for every real request —
  `SessionMiddleware` is unconditional in `MIDDLEWARE` — but not for a request built by hand).
  Caught by running the full suite, not just `cart/`'s own tests, before considering this stage
  done. Fixed with `getattr(request, "session", None)` rather than assuming the attribute exists.

**`cart_lines()` is two queries total regardless of item count** — the cart's own items, then every
referenced variant's availability in one `with_available_quantity()` query, joined in Python via a
dict keyed by variant id. Verified two ways, both directly asserting query counts rather than
inferring flatness from reading the code: `cart/tests/test_services.py::
test_cart_lines_query_count_stays_flat_as_item_count_grows_from_1_to_5` (1→5 items, service layer)
and `cart/tests/test_views.py::test_query_count_stays_flat_as_item_count_grows_from_2_to_20`
(2→20 items, through a full page render, since `cart_lines()` now runs on every storefront page via
the context processor — a regression here costs the whole site, not just the drawer, which is why
this gets the same flat-growth treatment as the storefront listing page's own gate 5 test even
though Stage 7's own gate list doesn't name `assertNumQueries` explicitly).

**HTMX POST is new to this project — search's endpoint (Stage 5) is GET-only, portal's mutations
(Stage 3) are plain `<form method="post">` submits, so no CSRF-for-HTMX precedent existed yet.**
Added a global `htmx:configRequest` listener in `templates/base.html` (root shell, shared by both
`storefront/base.html` and `portal/base.html`) that reads the `csrftoken` cookie and sets
`X-CSRFToken` on every HTMX request, rather than requiring each new HTMX-triggering element to carry
its own `{% csrf_token %}`. **This is a global change to a template `portal` also extends, made
while building a storefront-only feature — flagged explicitly since portal currently has zero HTMX
POST usage of its own and would otherwise have no reason to reveal this in its own test suite.**
Confirmed harmless there today (nothing in `portal` triggers an `htmx:configRequest` event, since
none of its POSTs go through HTMX), and correct for the day something in `portal` does. Verified
directly, not just reasoned about: `cart/tests/test_views.py::test_csrf_is_enforced_on_the_add_endpoint`
uses `Client(enforce_csrf_checks=True)` (the Django test client's default silently *disables* CSRF
enforcement, which would have hidden a broken listener) and asserts a request with no token still
gets a `403` — proving CSRF protection is genuinely still active on this endpoint, not bypassed by
the fix. Live-browser verification (a real request going through the JS listener) is the same
add/increment/etc. flow already covered above, all of which required a valid CSRF header to succeed
at all.
- `test_add_with_a_non_numeric_variant_id_is_refused_without_a_500` originally asserted the escaped
  *or* unescaped form of "Couldn't add that item." — passed regardless of which actually rendered,
  proving nothing about the real output (the human caught this directly). `{{ error }}` is
  auto-escaped (no `|safe`), so the apostrophe always renders as `&#x27;`; fixed to assert only that
  form, confirmed against the real response before trusting it.
- Deployment note for whoever runs this stage's migration for the first time on a non-fresh
  database: this session's own dev database needed an explicit `manage.py migrate` before the cart
  widget would render at all (`ProgrammingError: relation "cart_cart" does not exist`) — caught only
  because live verification actually loaded a page, not from `makemigrations --check` or the test
  suite, both of which operate against their own always-fresh databases and would never have
  surfaced this. Not a defect in this stage's migration itself, just a reminder that `--check` proves
  the migration *file* is correct, never that it's been *applied* anywhere real.

### Stage 8 — Checkout and order creation
Completed: 2026-08-13
Commits: 9640d3f fix(catalog): guard product_must_have_variant trigger against same-transaction delete
         343fb38 feat(orders): add checkout and order creation — Stage 8
Acceptance gates: all passed
  1. **Snapshot test:** create an order, then change the product's price and name, then delete the
     product — the order still displays the original name, SKU, and unit price.
     `orders/tests/test_services.py::test_gate1_snapshot_survives_a_price_change_a_rename_and_a_product_deletion`.
     Verified live in a browser too, not just asserted: placed a real order, renamed and repriced
     the product via the shell, then `product.delete()`'d it, reloaded the confirmation page — it
     still showed the original name and Rs. 750.00, no 500, `item.variant_id` correctly `None`.
  2. Every displayed order value comes from the snapshot — `tests/test_order_snapshot_leakage.py`
     greps every template under `templates/orders/` (except `checkout.html`, which legitimately
     renders live *cart* data pre-purchase, not an `OrderItem` snapshot — documented in the test's
     own docstring so a future reader doesn't "fix" the exclusion away) for `.variant.price` and
     `.variant.product.name`. Verified to have teeth, not just pass by construction: temporarily
     injected `{{ item.variant.price }}` into `order_confirmation.html`, confirmed the test failed
     with the exact offending line named, then removed it and confirmed green again.
  3. A failure mid-creation rolls back completely: no orphan order, no orphan reservation —
     `test_gate3_a_failure_mid_creation_rolls_back_completely` (one insufficient-stock line among
     two rolls back both, including the line that would have succeeded alone; the cart itself
     survives the rollback too, still holding both items).
  4. Availability changing between cart view and submit produces a per-line error naming the
     product — `test_gate4_availability_changed_since_add_produces_a_per_line_error_naming_the_product`
     (service layer) and `test_checkout_post_with_a_stock_shortfall_shows_the_per_line_error_and_creates_nothing`
     (HTTP layer, asserting the actual rendered page).
  5. Order numbers are unique under a concurrent-creation test —
     `test_gate5_concurrent_order_creation_for_the_last_unit_exactly_one_succeeds`: two real threads,
     two different carts, one shared last-unit variant, `transaction=True`, real separate
     connections — same methodology as Stage 4's `reserve()` concurrency test, applied here through
     the *whole* `create_order()` transaction rather than just `reserve()` in isolation. Exactly one
     order created, exactly one reservation, and the two order numbers (had both somehow succeeded)
     are asserted distinct as a second, independent check.
  6. Each of the three delivery strategies calculates correctly, including the free-delivery
     threshold combined with city rates — `shipping/tests/test_calculators.py`, one test per
     strategy plus the combined-with-a-city-rate case
     (`test_city_based_calculator_waives_the_zone_rate_above_its_own_threshold`) and the
     factory (`get_delivery_calculator()`) building the right concrete strategy from
     `StoreSettings` for all three, including the "threshold strategy selected but no threshold
     configured" misconfiguration case (falls back to flat-rate charging, not silently free).
  7. Quality gate green. Coverage floor 90% on `orders` — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (179 files). `mypy .` (whole tree, unscoped) — no issues in 171 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 395 passed.
Coverage: `orders` 99% (`forms.py`/`services.py`/`urls.py`/`views.py` all 100%, `models.py` 97% —
only the two `__str__` methods, same accepted precedent as Stage 4's `inventory` models; floor
90%), `customers` 97%, `shipping` 99%, `payments` (no floor — `protocols.py`'s `Protocol` body is
by definition unexecuted, same reasoning as "UI-only code exempt"), `catalog` 97% (floor 85%,
unaffected by the trigger fix). `manage.py check --deploy` clean under `config.settings.prod`
(DEBUG=False, ALLOWED_HOSTS set, a real random `SECRET_KEY`, placeholder R2 credentials).
`manage.py check` clean under `config.settings.dev`.
Coverage: orders 99% (floor 90%), customers 97%, shipping 99% (no roadmap-stated floor; used 80%
in CI), payments not floor-checked
Notes:

**Design was printed and reviewed by an independent advisor before any code was written, per the
human's explicit instruction — two review passes, both substantive, the first only after a failed
retry.** The first advisor call failed mid-run on an API connection error before producing any
findings (the human chose to retry rather than proceed without it). Before the retry, the human's
own review of the printed design caught four real issues, all folded into the design the advisor
then reviewed a second time:
1. The original design proposed combining `select_for_update()` with
   `with_available_quantity()`'s `Subquery`-based annotation in one query to lock variants and read
   availability together. This either errors or locks only the outer `ProductVariant` rows while
   leaving the `StockReservation` rows the subquery aggregates over completely unlocked — silently
   checking less than it looks like it checks. Split into two queries: a plain
   `select_for_update()` lock, then a separate unlocked `with_available_quantity()` read while the
   lock is held.
2. That locking query needed `.order_by("pk")` — locking several variant rows with no deterministic
   order deadlocks when two carts share the same variants in different orders.
3. The original design claimed `reserve()`'s own re-check (inside the per-line reservation-creation
   loop) was "redundant" given the upfront pre-check. Dropped that claim: it's only redundant if the
   pre-check's lock actually covers what it needs to, which point 1 put in doubt for the *original*
   design. Even after the fix, the safer and more accurate framing (used in the final code and
   comments) is that `reserve()`'s own lock+check is the actual, sole, provably-race-safe mechanism
   (Stage 4's own proven guarantee), and the pre-check exists only to produce a good multi-line error
   message before committing to anything — not to be the safety net itself.
4. The original design claimed locking the `Cart` row at the top of the transaction prevented a
   double-submit (two rapid clicks creating two orders). It doesn't, fully: two requests from one
   session can still resolve to two different `Cart` rows, or race `Cart` creation itself. The lock
   is kept (still a partial, real guard for the common case), but double-submit is recorded below as
   an open question, not claimed solved.

**The second advisor pass (after the corrected design, this time completing successfully) caught
one more real issue the human's own review and the first four corrections had missed:** the
corrected design still didn't say explicitly which read `subtotal` should use. `cart.services.
cart_lines()` (step 1, unlocked, taken before the transaction's own lock) and the locked
`with_available_quantity()` read (step 3/4) are two independent reads of the same variant's price;
using the first for `subtotal` and the second for each `OrderItem.unit_price` would let a
mid-checkout reprice produce an `Order` whose `subtotal` doesn't equal the sum of its own
`OrderItem.line_total`s — silently, and exactly the "two call sites answering the same question
from two different reads" class of bug this project's reviews have caught before (Stage 4's
`available_quantity` fan-out, Stage 4's Python-clock-vs-DB-clock inconsistency). Fixed:
`create_order()` never touches `cart_lines()`'s own price read at all — it reads `cart.items.all()`
directly for quantities/variant-ids only, and every price (`subtotal` and every
`OrderItem.unit_price`) comes from `variant_by_item_pk`, populated once during the same validation
pass that already locked and read availability.

The second pass also caught two smaller, real bugs: the order-number alphabet
(`23456789ABCDEFGHJKMNPQRSTUVWXYZ`) still contained `L` despite §22's explicit "no 0/O, no 1/I/l" —
fixed (31 characters, `31³ = 29,791` combinations, the number already cited when explaining why
rate-limiting rather than the alphabet is the real security control); and `DeliveryZone.city` was
`unique=True` on the raw string while `CityBasedCalculator` matches `city__iexact` — Django admin
(the only CRUD surface this stage) could have created both `"Lahore"` and `"lahore"` as separate,
individually-valid rows, making the case-insensitive lookup non-deterministic between them — fixed
with a `UniqueConstraint(Upper("city"), ...)`.

**A real, unrelated bug in Stage 2's own trigger code was found and fixed mid-stage, not
worked around in the test that found it.** Gate 1's snapshot test is the first test in this
codebase to create a product and then fully delete it (product row and its variant both) within
one transaction — every prior stage's tests that delete a product do so against a fixture that was
created and committed in an earlier, separate transaction. `catalog_product_must_have_variant()`
(migration 0002, the `AFTER INSERT ON catalog_product` deferred trigger) queued its "does this
product have a variant" check from the original `INSERT`, with no guard for the product itself
having also been deleted by the time the deferred check actually fires (at commit, or at
`pytest-django`'s teardown `SET CONSTRAINTS ALL IMMEDIATE`) — so a product created and fully deleted
in the same transaction incorrectly raised "must have at least one variant" for a product that no
longer existed at all. `catalog_variant_delete_leaves_product_with_variant` (the `AFTER DELETE`
sibling trigger, same migration) already guarded against exactly this shape of problem (`IF EXISTS
(SELECT 1 FROM catalog_product WHERE id = OLD.product_id) AND ...`); migration 0008 brings the
`INSERT`-side trigger in line with it. Confirmed both the failure and the fix directly (a standalone
script reproducing the bug against a real Postgres connection, not just trusting the pytest
traceback), and added a permanent regression test
(`catalog/tests/test_product.py::test_deleting_a_freshly_created_product_in_the_same_transaction_is_allowed`,
`transaction=True` — the same deferred-constraint trap CLAUDE.md's Traps section already documents
three instances of; a fourth, this one on the INSERT side rather than a partial-unique-index
conversion). Unlikely to matter in real production usage (creating and fully deleting the same
product in one request is rare), but it's a real gap in an invariant this project otherwise treats
as load-bearing everywhere, so it's fixed rather than left as a test-only workaround.

**`inventory.services.reserve()` now requires `order: Order` as a keyword argument (breaking
change, decided after the human weighed required-vs-optional explicitly).** Every real caller after
this stage has an order — cart never calls `reserve()` (Stage 7's own design), so `create_order()`
is `reserve()`'s first real production caller — and a reservation with no order is meaningless
after this stage ships. The ~14 existing call sites in `inventory/tests/test_services.py` and
`test_concurrency.py` (Stage 4) were updated to pass `order=OrderFactory()` (a new
`orders/factories.py`, itself a new test-only dependency from `inventory`'s tests onto `orders` —
consistent with the schema-level dependency `StockReservation.order` already creates). The two
concurrency tests needed their `Order`s created **before** spawning worker threads (main-thread
`orders = {"t0": OrderFactory(), "t1": OrderFactory()}`, committed under `transaction=True` same as
`variant`), not inside each thread's own `attempt()` — creating them per-thread would have raced
factory-boy's sequence counters across threads on top of the reservation race the test already
exists to exercise, muddying what's actually being tested.

**`ProductVariant.display_label`** — `storefront/views.py`'s private `_variant_label()` (Stage 6)
moved to a plain property on the model, since `OrderItem.variant_label`'s snapshot needs the exact
same "Red / 50ml" logic and two independent copies of it is exactly the kind of drift this project
avoids elsewhere (`display_price`, `available_quantity`, ...). N+1-safe only when
`variant_attribute_values__value` is prefetched — true both at the PDP (already prefetched, Stage
6) and in `create_order()`'s own locked variant query (prefetch added there specifically because
the advisor's second pass caught its absence — see below).

**A second, independent finding from the advisor's second pass, folded in during implementation:
the locked variant query in `create_order()` needed `.prefetch_related("variant_attribute_values__
value")` for `display_label` to actually be N+1-safe there** — `with_available_quantity().select_related("product")`
alone doesn't cover it, and Stage 8's own acceptance gates don't include an explicit
`assertNumQueries` check for checkout the way Stages 3/6/7 do for their own list views, so nothing
would have caught this by accident. Added, and a query-count test
(`test_query_count_stays_flat_as_line_count_grows_from_1_to_5`) added anyway, even though it's not
a named gate — measured the real per-line cost directly via `CaptureQueriesContext` (5 queries/line:
one `OrderItem` insert plus `reserve()`'s own fixed four) rather than guessing a budget, so the
assertion has real headroom above genuine cost instead of being either too tight (flaking on
`reserve()`'s own legitimate cost) or too loose (missing a real regression).

**Customer race handling — a design point the advisor's second pass corrected after checking
Django 5.2's actual source, not just its documented behaviour.** `Customer.phone` is `unique=True`,
so two concurrent first orders from the same brand-new phone number race. The human's original
instruction was "use `update_or_create` and handle `IntegrityError`"; the advisor verified directly
against the installed `django.db.models.query` source that Django 5.2's `update_or_create()`
already takes `select_for_update()` on both its initial lookup *and* its post-`IntegrityError`
retry — meaning the loser of the race blocks on the winner's lock and returns the winner's row, and
never re-raises past `get_or_create_customer()` for the scenario being guarded against. The explicit
`except IntegrityError: Customer.objects.get(phone=phone)` fallback was **dropped**, not kept as
defensive belt-and-suspenders — it was unreachable under every scenario this codebase can actually
produce (nothing ever deletes a `Customer` mid-race), and unreachable code is a real coverage-floor
problem at this project's 90% floor on `orders`/`customers`, not just clutter. Recorded in the
function's own docstring so a future session doesn't "fix" the missing except block back in.

**Stage 8's own scope boundary against Stage 9, checked against the roadmap before writing any
checkout view code, not assumed.** Stage 9 ("WhatsApp handoff") owns the *entire* WhatsApp
message/redirect experience, including — per the roadmap's own Stage 9 deliverables line — "the
confirmation page always showing the order number, a copy-order-details button, and a
re-open-WhatsApp link". Stage 8 builds a genuinely minimal confirmation page (order number, line
items, totals, delivery address) that Stage 9 will extend with the WhatsApp-specific chrome, not
because the roadmap explicitly assigns Stage 8 a confirmation page at all, but because checkout
structurally needs *somewhere* to redirect to once an order exists, and building nothing would leave
checkout non-functional. `OrderConfirmationView` deliberately does not attempt any WhatsApp-related
behaviour.

**Checkout's `city` field is a required free-text `CharField`, not the `<select>` §20 literally
describes ("city — drives delivery charge")** — deviation, decided during design and confirmed by
the advisor, not silently made. Sourcing the select's options from `DeliveryZone` would make
checkout unsubmittable for any flat-rate/free-threshold merchant with zero configured zones (no
portal CRUD exists yet to populate them either — see the open question below). Recorded here and
under Deviations.

**`OrderConfirmationView`'s session-scoping is a deliberate security boundary, not an
afterthought.** `order_number` alone is only ~30,000 combinations wide (§22's own stated ceiling)
and Stage 11's actual rate-limited public tracking page doesn't exist yet — so the confirmation view
is scoped to `request.session["last_order_id"]`, set only by a successful `create_order()` call
immediately before redirect, and 404s for any `order_number` in the URL that isn't the exact order
this session just placed (tested directly:
`test_confirmation_404s_for_the_wrong_order_number_even_with_a_valid_session`). Verified live too:
navigating to a fabricated order number in the same browser session that had just placed a real
order still 404'd.

- The dev database needed an explicit `manage.py migrate` again before live verification could run
  (`customers`/`payments`(no migration)/`shipping`/`orders` migrations, plus `inventory`'s
  `AddField` and `catalog`'s trigger fix) — same reminder as Stage 7's entry: `makemigrations
  --check` proves the migration file is correct, never that it's been applied anywhere real. Applied
  before this session's live checkout run.
- CI gap fixed while adding this stage's own coverage-floor lines: `cart`'s Stage 7 floor (85%) was
  never actually added to `.github/workflows/ci.yml`, meaning CI was never actually enforcing it —
  confirmed the floor genuinely passes (100%) before adding the line, not just adding the line and
  hoping.
- Live-verified end to end in a browser: added an item to cart, opened checkout, confirmed the
  "same as mobile" checkbox correctly hides/shows the WhatsApp field (Alpine, `x-model`/`x-show`),
  submitted with a real Pakistani mobile number, landed on the confirmation page with a genuinely
  generated `ORD-10000-MSC` number, correct subtotal/delivery/total math against the configured
  flat-rate strategy, and cart badge reset to 0. Then (gate 1 above) renamed, repriced, and deleted
  the underlying product via the shell and reloaded the confirmation page to confirm the snapshot
  held. All fixture rows (order, customer, cart, category — the product/variant were already gone
  from the gate-1 check) removed by explicit primary key afterward, nothing left in the dev database.

### Stage 9 — WhatsApp handoff
Completed: 2026-08-13
Commits: 384842e feat(notifications): add WhatsApp handoff — Stage 9
         4ac3c7a docs: complete Stage 9 log entry in state.md
Acceptance gates: all passed
  1. A 30-item order produces a message within the budget, with the truncation notice and a
     working tracking URL —
     `notifications/tests/test_message_builder.py::test_gate1_a_30_item_order_truncates_within_budget_with_notice_and_tracking_url`
     (30 real `OrderItem` rows, `whatsapp_message_max_chars=500`, asserts `len(message) <= 500`,
     the "…and N more items" notice present, the tracking URL present, and that the
     totals/delivery/tracking tail always survives truncation regardless of how many items got
     cut). A second test proves the *inverse* — a generous budget truncates nothing, all 30 items
     present. **`WHATSAPP_MESSAGE_MAX_CHARS` (`StoreSettings.whatsapp_message_max_chars`,
     default 1000) is an unverified, deliberately conservative placeholder, explicitly not
     recorded as a measured limit anywhere** — the human's own instruction for this stage was
     specific: don't guess at a number and call it verified. See `docs/whatsapp-limits.md`
     (created this stage, currently all blanks) and the *Human tasks* entry below.
  2. The order exists and is visible in the portal whether or not the customer ever sends the
     message — structurally true since Stage 8 (`create_order()` commits before any WhatsApp
     string is even built) and re-asserted directly this stage:
     `test_gate2_the_order_exists_before_and_independent_of_any_whatsapp_interaction` proves the
     order is queryable immediately after checkout's POST returns, before
     `OrderConfirmationView` — the only place that calls `message_builder` — has been requested at
     all. No portal order list/detail exists yet to literally check "visible in the portal"
     through (Stage 10's job); this is the structural guarantee that gate actually rests on.
  3. No module outside `notifications/` constructs a WhatsApp string —
     `tests/test_whatsapp_string_construction.py`, a repo-wide grep for the forbidden domain
     substring across every `.py`/`.html` file outside `notifications/`. Verified to have teeth,
     not just pass by construction: injected the substring into `orders/urls.py`, confirmed the
     test failed naming that exact file, removed it, confirmed green again. Two real false
     positives surfaced and fixed *before* trusting the test — see Notes.
  4. **The confirmation page renders fully with JavaScript disabled — the redirect is an
     enhancement, not the mechanism.** The order number, the full message text, and (when a
     merchant WhatsApp number is configured) the `wa.me` link are all in the server-rendered HTML
     itself: `test_confirmation_page_always_has_the_order_details_message_in_the_rendered_html`
     asserts on the response body from the Django test client, which never executes JavaScript at
     all — this is already a genuine no-JS proof for content presence, not a stand-in for one.
     Confirmed live too, via `fetch()` against the running dev server from a same-origin tab
     (retrieves raw HTML without executing any of the page's own `<script>` tags, so this is
     exactly the no-JS case): order number, `id="whatsapp-link"` with the correct `href`,
     `id="whatsapp-message-text"` containing the full message, and the copy button were all
     present in the response body before any script ran. **What this session could *not* do:
     visually confirm the rendered page in a real browser with JavaScript actually toggled off** —
     the Chrome extension this session's browser automation runs through can only reach page
     content, not `chrome://` settings or DevTools, which is a genuine capability limit, not
     something worth spending more time routing around (confirmed by trying three approaches — a
     direct `chrome://settings/content/javascript` navigation, F12, and Ctrl+Shift+I — before the
     human explicitly said to stop). Recorded as a human task below, not silently marked done.
  5. Quality gate green — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (190 files). `mypy .` (whole tree, unscoped) — no issues in 181 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 416 passed.
Coverage: `notifications` 96% (`message_builder.py`/`channel.py` both 100%; `protocols.py` 0% —
the `Protocol` body is by definition unexecuted, same accepted precedent as `payments/protocols.py`;
floor 90%), `orders` 99%, `store` 100%. `manage.py check --deploy` clean under
`config.settings.prod` (DEBUG=False, ALLOWED_HOSTS set, a real random `SECRET_KEY`, placeholder R2
credentials). `manage.py check` clean under `config.settings.dev`. One transient run without
`--create-db` showed 4 unrelated `store` test failures — confirmed as the already-documented
test-database-staleness artifact (a `transaction=True` test committing for real across separate
`pytest` process invocations, same mechanism Stage 5's notes already describe), not a real
regression; re-ran with `--create-db` and it was clean, matching every other stage's own numbers
in this file.
Coverage: notifications 96% (protocols.py excluded from the floor check, matching payments/'s
precedent), orders 99%, store 100% (floors 90%/90%/80%)
Notes:

**`WHATSAPP_MESSAGE_MAX_CHARS`'s placement and value, decided against the human's explicit
instruction not to fabricate a verified number.** Lives on `StoreSettings` (`whatsapp_message_max_chars`,
merchant-configurable, per the roadmap's own "conservative default in StoreSettings" wording), not
a `core/config.py` constant — this is exactly the kind of value CLAUDE.md's own rule already
covers ("if a merchant might change it, it is a StoreSettings field"). Default is **1000**
characters of raw message text, chosen only as a deliberately conservative placeholder — smaller
than every publicly-documented `wa.me` URL-length concern this session could find without a real
device, at the cost of triggering truncation more eagerly than a verified number might need to.
`docs/whatsapp-limits.md` states this explicitly at the top ("Status: not yet measured") with a
table for the human to fill in per §21's own instruction (Android Chrome, iOS Safari, WhatsApp
Web), rather than silently treating a guess as done. A `MinValueValidator(200)` floor on the field
stops a merchant from fat-fingering an unusably tiny number; the truncation algorithm's own
degenerate case (a budget too small even for a zero-item order's header+footer) is handled by
returning the full over-budget message honestly rather than crashing — covered directly by
`test_a_budget_too_small_even_for_a_zero_item_order_degrades_without_crashing`, which also proved
a coverage gap (a branch that looked untested) was a real, reachable path, not dead code.

**The truncation algorithm adds item lines one at a time, re-checking the full candidate (items so
far + the "…and N more" notice + the totals/delivery/tracking footer) against the budget on every
step**, rather than computing a byte budget for the item section in isolation — this is what
guarantees the totals/delivery/tracking tail is never itself the thing that gets cut off, matching
what a merchant or customer would actually need from a truncated message (item detail is the part
that's safe to summarise; the total a customer owes and the tracking link are not). Verified this
tail survives truncation directly, not just assumed:
`test_gate1_a_30_item_order_truncates_within_budget_with_notice_and_tracking_url` asserts
"Subtotal"/"Total"/"Deliver to" are all still present in the truncated output.

**Two real false positives in the gate-3 grep test, found before trusting it, both from the same
root cause: prose that *names* the forbidden substring without *constructing* one.** Stage 2's
own no-float-on-money-fields grep (`tests/test_no_float_fields.py`) only excludes *itself* from
its scan — it has no mechanism for a *different* file's docstring to safely discuss the term it's
checking for in prose. This stage's first draft of both the FloatField-adjacent comment in this
new grep test's own docstring, and two unrelated comments in `orders/views.py`/`orders/tests/
test_views.py` explaining *why* a blank merchant WhatsApp number degrades a certain way, tripped
their respective greps for exactly this reason. Fixed by rewording the prose to avoid the literal
trigger substrings rather than weakening either grep's precision — matches this project's existing
preference (Stage 2, Stage 5) for simple, blunt, reliable checks over clever ones that could miss
a real violation.

**Two real bugs caught by the human mid-implementation, both fixed before the first live-verification
pass, not after:**
1. The original "copy order details" button called `navigator.clipboard.writeText()`
   unconditionally and set the button's "Copied!" state regardless of whether that call actually
   succeeded. `navigator.clipboard` is a secure-context API — unavailable on a plain `http://`
   deployment outside `localhost` — so on real production traffic (this project has no HTTPS
   requirement recorded anywhere yet) the copy would silently fail while the button claimed
   success. Fixed: the message text is now always rendered in a visible, selectable
   `<textarea readonly>` (not hidden inside a JS-only-reachable `json_script` blob, which the
   first draft used) — recoverable by the customer even if every JS path on the page fails, which
   `test_confirmation_page_always_has_the_order_details_message_in_the_rendered_html` asserts
   directly. The copy button itself now only reports success after a real `writeText()` resolution,
   falling back to `textarea.select()` + `document.execCommand('copy')` (deprecated but still
   broadly supported) when the Clipboard API isn't available, and simply leaves the text selected
   for a manual Ctrl/Cmd+C if even that fails.
2. `StoreSettings.whatsapp_number` defaults to blank, and the original design let
   `WhatsAppLinkChannel.build_url(phone="", ...)` degrade to a real, documented WhatsApp behaviour
   (a link that opens the message ready to send to *any* contact the person picks) — correct in
   general, but wrong for this specific call site, since the whole point of the confirmation
   page's WhatsApp button is reaching *the merchant specifically*. Fixed: `OrderConfirmationView`
   now checks `StoreSettings.whatsapp_number` before building a URL at all, and omits the "Open
   WhatsApp" button entirely (not a broken/unaddressed one) when it isn't configured — the order
   number and the copyable message text remain regardless.
   `test_confirmation_page_omits_the_whatsapp_button_when_the_merchant_number_is_unconfigured`
   covers it; confirmed live too (cleared `whatsapp_number`, fetched the confirmation page, saw the
   link genuinely absent while the order number and textarea stayed present).

**Live-verified the full checkout-to-WhatsApp handoff against real WhatsApp infrastructure, not a
mock.** Placed a real order, and the confirmation page's JS auto-redirect (same-tab
`window.location.href`, 1.2s delay, reading the href already rendered on `#whatsapp-link` rather
than building a second copy of the URL) actually landed on `api.whatsapp.com`'s own "Chat on
WhatsApp with +92 300 1112222" page, showing the exact pre-composed message — order number, item,
subtotal/delivery/total, delivery address, and tracking URL, all correctly formatted — ready to
send. This is the strongest evidence available that the message format and the link-building logic
are actually correct against the real service, short of the device-level truncation measurement
that's still a human task.

**Stage 9/10 scope boundary, checked against the roadmap before writing any code, matching the
same discipline Stage 8 applied to the Stage 8/9 boundary.** §26's "merchant-initiated status-update
messages from the order detail page" names a portal page (order detail) that doesn't exist until
Stage 10. Built and tested `build_status_update_message()` fully in isolation this stage — six
status templates on `StoreSettings`, editable, each rendering correctly with a real order plus a
documented, tested graceful-degradation path for an unrecognised placeholder — but no portal button
calls it yet, since there's no portal order detail page to put one on. Recorded here explicitly,
same pattern as Stage 5's search endpoint existing before Stage 6 wired it into a page, so Stage 10
knows this exists and is ready to be wired in rather than rediscovering it.

**The `/track/` tracking URL Stage 9's messages already reference does not resolve to anything
yet — a deliberate forward reference, not an oversight.** Building even a minimal stub tracking
view now was considered and rejected: Stage 11 ("Public order tracking") owns real
security-sensitive scope for this exact page (rate limiting by IP, phone-match verification,
identical responses for "not found" vs. "phone doesn't match"), and a "harmless" placeholder now
risks either blurring that scope or needing to be thrown away. `_tracking_url()`
(`notifications/whatsapp/message_builder.py`) only ever includes the link when
`StoreSettings.site_url` is configured (blank by default — no example.com placeholder is ever sent
to a real customer), and the path constant `TRACKING_URL_PATH = "/track/"` is the contract Stage 11
must satisfy. Until then, a customer who clicks it gets a 404 — the honest state, not a silently
broken feature.

### Stage 10 — Order management and editing
Completed: 2026-08-13
Commits: d1cc37e feat(orders,inventory,portal): add order management and editing — Stage 10
         b4369bf docs: complete Stage 10 log entry in state.md
Acceptance gates: all passed
  1. Every allowed transition succeeds; every disallowed one is rejected with a 4xx —
     `orders/tests/test_state_machine.py::test_gate1_every_entry_in_the_allowed_transition_map_actually_succeeds`
     (walks every edge in `ALLOWED_TRANSITIONS` independently) and
     `test_gate1_a_disallowed_transition_raises` at the service layer;
     `portal/tests/test_order_views.py::test_gate1_a_valid_status_transition_succeeds` and
     `test_gate1_an_invalid_status_transition_is_rejected_with_a_4xx` at the HTTP layer (asserts
     `response.status_code == 400` specifically, not just "not 200"). Live-verified: the portal's
     status dropdown only ever offers the current status's legal next steps (confirmed at Pending
     Confirmation, Confirmed, and Processing), which is itself proof `allowed_transitions` renders
     correctly — the illegal-transition 400 path itself was exercised via the test client, not
     manually, since the UI structurally can't submit one.
  2. Editing a line quantity upward reserves the delta; downward releases it —
     `orders/tests/test_editing.py::test_gate2_a_quantity_increase_while_pending_reserves_the_delta`
     /`test_gate2_a_quantity_decrease_while_pending_releases_the_delta`, asserting the actual
     `StockReservation` row quantities, not just the `OrderItem`. Live-verified: raised a real
     order's quantity 3 -> 5 through the portal UI, confirmed via a direct DB query that the delta
     (not the whole new quantity) was reflected correctly and `stock_quantity` stayed untouched
     while still Pending Confirmation.
  3. A line-price override changes the total and writes an audit row showing both values —
     `test_gate3_a_price_override_changes_the_total_and_writes_an_audit_row_with_both_values`,
     which calls `event.refresh_from_db()` before asserting on `before`/`after` specifically to
     prove the `JSONField(encoder=DjangoJSONEncoder)` round-trip, not just the in-memory dict.
     Live-verified: overrode a line's price 750 -> 600 through the portal UI, watched subtotal/total
     recalculate and the Edit history panel render "Price overridden — ... " with the actor and
     timestamp.
  4. Editing a dispatched order is refused — `test_gate4_editing_a_dispatched_order_is_refused`
     (all four edit actions) and, at the HTTP layer,
     `test_gate4_editing_a_dispatched_order_via_http_is_refused_with_a_4xx`. Live-verified: walked
     a real order from Confirmed through Processing and watched the detail page's item rows lose
     every Set/Remove/Add-line control, replaced with "This order is processing and can no longer
     be edited." — confirming editing locks out starting at Processing, not just Dispatched, per
     the literal two-status whitelist (see Open questions).
  5. Cancel-after-confirm restores exactly the confirmed quantity —
     `test_gate5_cancel_after_confirm_restores_exactly_the_confirmed_quantity`. A real bug in the
     first draft of `transition_status()` was caught here before any of this was reported done: it
     only special-cased the `Confirmed -> Cancelled` edge specifically, but the transition map also
     legally allows cancelling from `Processing`, `Ready to Dispatch`, and `Failed Delivery` — every
     one of which already ran `commit_all_for_order()` at the Confirmed step and has no reservation
     left, so cancelling from any of them with the narrower condition would have silently left stock
     decremented forever with no order left to ever use it. Fixed to `to_status == CANCELLED`
     without the `from_status == CONFIRMED` qualifier — self-caught while writing
     `test_gate1_every_entry_in_the_allowed_transition_map_actually_succeeds`, not by a review pass.
  6. The timeline renders every transition in order with actor and timestamp —
     `test_gate6_timeline_lists_every_transition_in_order_with_actor_and_timestamp`, which also
     proves the very first row (`from_status=""`, `actor=None`) is the order's own creation event,
     written by `create_order()` itself — the timeline is never empty for a freshly-placed order.
     Live-verified: the status timeline panel rendered "pending_confirmation — Order placed by
     customer / Customer" as its first row before any merchant action, then each subsequent
     transition with `stage10owner` and a real timestamp.
  7. Quality gate green — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (203 files). `mypy .` (whole tree, unscoped) — no issues in 189 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 491 passed.
Coverage: `orders` 95% (`editing.py`/`state_machine.py`/`status.py` all 100%; `models.py` 96%, the
only gaps two more untested `__str__` methods, same accepted pattern as every prior stage; floor
90%), `inventory` 97% (`services.py` 99%; floor 90%), `portal` 93% (`order_forms.py`/`order_views.py`
both 100%; floor 80%). `manage.py check --deploy` clean under `config.settings.prod` (DEBUG=False,
ALLOWED_HOSTS set, a real random `SECRET_KEY`, placeholder R2 credentials). `manage.py check` clean
under `config.settings.dev`.
Coverage: orders 95%, inventory 97%, portal 93% (floors 90%/90%/80%)
Notes:

**The two things flagged before implementation started were both real design forks, not just
reminders — worth recording why each landed where it did.**

1. *`build_status_update_message()` had to be wired in without rebuilding it, and the recipient
   turns out to be the opposite number from Stage 9's confirmation page.* Stage 9 built and fully
   tested the function and all six status templates but had no caller — `OrderDetailView`'s context
   now calls it directly (a cheap string-format call, no reason for a separate HTTP round-trip) and
   builds the `wa.me` link via `WhatsAppLinkChannel().build_url(phone=order.
   customer_whatsapp_number, ...)`. The confirmation page (Stage 9) addresses the merchant — the
   customer is telling the merchant a new order exists. This page addresses the customer — the
   merchant is telling them their order's status changed. Getting this backwards (addressing
   `StoreSettings.whatsapp_number` here, matching the confirmation page's pattern by habit) would
   have silently sent every status update to the merchant's own number instead of the customer's;
   caught while designing, not after, by re-reading §26's own sentence ("a pre-composed `wa.me` link
   opens addressed to the customer") rather than assuming the prior stage's pattern generalized.
2. *Every reservation/stock change from an edit or a status transition routes through named
   `inventory.services` functions — `orders/` never imports or constructs a `StockReservation`.*
   This required two genuinely new functions (`release_reserved()`, the partial-quantity
   counterpart `reserve()` never needed until now; `consume()`, a direct decrement with `reserve()`'s
   own availability check but no reservation row, for editing an already-`Confirmed` order) and
   three bulk per-order wrappers (`commit_all_for_order`/`release_all_for_order`/
   `restore_all_for_order`) so `orders/state_machine.py` and `orders/editing.py` only ever say
   "commit/release/restore/consume this order's stock" in one call, never enumerate
   `StockReservation` rows themselves. The alternative — reading `StockReservation.objects.filter(
   order=order)` directly from `orders/` to get IDs to hand to the existing per-reservation
   functions — was considered and rejected before writing any code, since it would have made the
   boundary a convention ("orders/ doesn't *write* StockReservation, but does read it") rather than
   a fact ("orders/ never imports the model at all") — the latter is what the instruction actually
   asked for and what a future `grep -rn StockReservation orders/` can verify mechanically.

**A second bug an early test-writing pass caught, independent of the gate-5 bug above.** The
original `transition_status()` also missed that `Failed Delivery -> Cancelled` is a legal edge in
`ALLOWED_TRANSITIONS` (a delivery attempt failed, the merchant gives up and cancels) — same fix as
gate 5's, since both are instances of the same underlying rule ("cancelling from anywhere past
Confirmed must restore stock, not just from Confirmed itself").

**`OrderEditEvent` is a new model the spec doesn't name explicitly** — §23 says only "writes an
audit row capturing before and after values," and roadmap Stage 10 says the same. Recorded under
Deviations below, not as a problem: `audit.AuditLog` (§33) is P1/Stage 15 and doesn't exist yet, so
this is scoped narrowly to order edits the same way `InventoryAdjustment` (Stage 4) is scoped to
stock changes rather than waiting on a general audit app. `before`/`after` are `JSONField(null=True,
encoder=DjangoJSONEncoder)` rather than typed columns, since the shape genuinely differs by
`edit_type` (quantity+price for a quantity change; a full item snapshot, with one side legitimately
`None`, for add/remove) — `null=True` specifically so "there was nothing here yet" (add/remove's
missing side) round-trips as SQL `NULL`, not an empty dict indistinguishable from a real empty
value.

**Order editing's actual availability arithmetic depends on which side of the Confirmed transition
the order is on, and the two sides use genuinely different mechanisms — this is the load-bearing
design fact for this whole stage, not an implementation detail.** While `Pending Confirmation`,
stock is only ever *reserved* (Stage 4's `StockReservation`, never touching `stock_quantity`); an
edit there calls `reserve()`/`release_reserved()`. The moment an order becomes `Confirmed`,
`commit_all_for_order()` (this stage's own new wiring — see below) permanently decrements
`stock_quantity` and deletes every reservation the order held, so there is nothing left to adjust a
delta against; an edit there instead calls `consume()`/`restore()` directly against
`stock_quantity`, under the same variant-row lock `reserve()` already uses. Both branches live in
`orders/editing.py`'s own `if locked_order.status == PENDING_CONFIRMATION: ... else: ...` — reading
either function without keeping this fork in mind makes half of it look redundant with the other
half; it isn't.

**Stage 4's `reserve()`/`commit_reservation()` had never actually been wired to a real order
lifecycle before this stage — `transition_status()`'s `Pending Confirmation -> Confirmed` edge is
the first real caller of `commit_reservation()` (via the new `commit_all_for_order()` wrapper)
anywhere in the codebase.** Grepped for existing callers before writing any code, per the pattern
this session's prior stages already established (Stage 3's archive-decision grep, Stage 9's
tracking-URL forward-reference check) — confirmed `commit_reservation()` was tested in isolation
since Stage 4 but never invoked by application code, meaning no order had ever actually had its
stock permanently decremented at confirmation before this stage's status-transition view existed.

**The status-transition map reads the requirements' arrow chain as strictly sequential — no
skip-ahead — which is a genuine design choice, not the only reasonable reading.** `orders/status.py`
requires `Confirmed -> Processing -> Ready to Dispatch -> Dispatched` in that literal order; a
merchant who never uses "Ready to Dispatch" as a distinct step can't jump `Processing -> Dispatched`
directly. Requirements doesn't say either way. Recorded as an open question below rather than
silently picked, since a real merchant workflow might want to skip steps and this map would refuse
it with a 400.

**Live-verified end to end against the running dev server**, not just the test suite: created a
real order via the actual checkout flow (cart -> `create_order()`), logged into the portal as a
temporary superuser, and walked quantity edit, price override, add-line by SKU, and a
`Pending Confirmation -> Confirmed -> Processing` status transition — each one checked directly
against the database (not just the rendered page) to rule out a stale-render false positive after
one screenshot appeared not to reflect an edit (it was a browser rendering artifact of the
screenshot tool, not a real bug — confirmed by querying the DB directly and by reloading the page,
both showing the edit had in fact applied). The `wa.me` link on the Confirmed status's "Notify
customer" panel was read directly via the page's accessibility tree (not just eyeballed) and
confirmed addressed to `923005551234` (the fixture's customer WhatsApp number), never
`923001112222` (the fixture's `StoreSettings.whatsapp_number`). Temporary superuser, category,
products, and order all removed afterward via a scratch script that was itself deleted; nothing
from this check is in the dev database or repo. The invalid-status-transition 400 path could not be
triggered through the live UI (the status dropdown structurally only ever offers legal next steps,
which is itself the correct behavior) — that path's HTTP-level proof is the Django test client
assertion in gate 1, not a live click.

### Stage 11 — Public order tracking
Completed: 2026-08-13
Commits: 8154d7e feat(orders): add public order tracking with rate limiting — Stage 11
         32ac1a2 docs: complete Stage 11 log entry in state.md
Acceptance gates: all passed
  1. "Order not found" and "phone does not match" return byte-identical responses —
     `orders/tests/test_tracking_views.py::test_gate1_not_found_and_phone_mismatch_return_byte_identical_responses`
     and `test_gate1_an_unparseable_phone_also_matches_the_same_response_byte_for_byte`, both
     asserting `response_a.content == response_b.content` directly (full-body comparison, not two
     separate "looks generic" checks, per the human's explicit instruction). This is true by
     construction: `orders.tracking.lookup_order()` collapses every non-match (no such order, wrong
     phone, an unparseable phone) into one `None` return, so `OrderTrackingView.post()` has exactly
     one failure branch to render — there are not two templates that happen to agree today and
     could silently drift apart later. **Proving this gate live surfaced a real, previously-
     undetected, project-wide bug unrelated to any of this stage's own code** — see Notes.
  2. Rate limiting triggers at the configured threshold and the lockout applies —
     `orders/tests/test_tracking.py::test_gate2_check_rate_limit_triggers_at_the_configured_threshold`
     and `test_gate2_lockout_applies_after_repeated_failures` at the service layer;
     `orders/tests/test_tracking_views.py::test_gate2_the_short_window_rate_limit_triggers_at_the_configured_threshold`
     and `test_gate2_the_lockout_applies_after_repeated_failures` at the HTTP layer (the latter
     proves a *correct* lookup is still refused once locked out — the whole point of that tier).
     `test_a_locked_out_request_never_queries_for_the_order` proves the rate check runs strictly
     before any lookup — no new `OrderTrackingAttempt` row for a request rejected at the gate.
     Live-verified against the running dev server via `curl`: five identical POSTs succeeded (200),
     the sixth returned 429 — exactly `TRACKING_RATE_LIMIT_MAX_ATTEMPTS`, not off by one in either
     direction.
  3. The response contains no email, no full address, no merchant notes, no internal IDs —
     `test_gate3_the_response_never_leaks_email_address_notes_or_internal_ids` asserts on
     `response.content.decode()` directly (not the view's context dict) against an order built with
     a distinctive email, delivery address, customer note, merchant note, and a status-transition
     note containing an internal comment about the customer, all deliberately chosen to be
     impossible to appear on the page by accident. A second test,
     `test_status_timeline_shows_the_status_but_never_the_actor_username`, proves the timeline
     never renders which staff member made a change. Internal IDs are proven structurally, not by a
     runtime substring match against `order.pk` (a small integer that can coincidentally match
     unrelated numbers elsewhere on the page — an HTMX debounce delay, a quantity — a real false
     positive this stage hit and fixed before trusting the test; see Notes): `test_gate3_the_
     template_source_never_references_an_internal_pk` greps `templates/orders/order_tracking.html`
     for `order.pk`/`order.id`/`customer_id`/`customer.pk`/`customer.id`, the same technique
     Stage 8's own snapshot-leakage gate already uses.
  4. Quality gate green — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (206 files). `mypy .` (whole tree, unscoped) — no issues in 193 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 519 passed.
Coverage: `orders` 99% (`tracking.py`/`tracking_config.py` both 100%; `models.py` 94%, the only gaps
untested `__str__` methods, same accepted pattern as every prior stage; floor 90%). `manage.py
check --deploy` clean under `config.settings.prod` (DEBUG=False, ALLOWED_HOSTS set, a real random
`SECRET_KEY`, placeholder R2 credentials). `manage.py check` clean under `config.settings.dev`.
Coverage: orders 99% (floor 90%)
Notes:

**Rate limiting was built first, per the human's explicit instruction — `orders.tracking.
check_rate_limit()` exists and is called before `orders.tracking.lookup_order()` was even
written, not layered on after the lookup worked.** The actual mechanism was a real design
decision, not an obvious default: Django's database cache backend (this project's only cache — no
Redis, per CLAUDE.md) implements `cache.incr()` as a plain get-then-set with **no row lock**
(confirmed by reading `django/core/cache/backends/base.py` directly, not assumed) — genuinely
racy under two concurrent requests from the same IP. That imprecision is accepted elsewhere in
this codebase (`catalog.services._generate_unique_sku()`'s check-then-create race, Stage 2) but
was rejected here specifically, since the human's framing — "the rate limiter is the actual
security control" — makes correctness the point, not an afterthought. Both tiers are windowed
`COUNT` queries against a new `OrderTrackingAttempt` model instead: a short window over every
attempt (regardless of outcome) and a longer window over failed attempts only, which self-expires
as old failures age out of the window with no separate lockout flag or duration to track or clear.
The same check-then-insert race exists in principle for a `COUNT`-then-`INSERT` pair, but the
actual window for two requests from one IP landing in the same instant is far narrower in practice
than a cache `get`-then-`set` pair (which additionally does two separate cache round-trips), and
the consequence — a few extra guesses let through on rare timing — is bounded and non-catastrophic,
unlike Stage 4's stock-oversell scenario. Recorded here so a future stage doesn't "simplify" this
back to `cache.incr()` without re-deriving why it wasn't used.

**A real, previously-undetected, project-wide bug surfaced only because this stage was the first
to ever compare two full response bodies byte-for-byte.** `templates/base.html`'s HTMX
CSRF-header script has a documentation comment reading "...rather than a per-page `{% csrf_token
%}` value" — meant as prose describing a rejected alternative, inside a JavaScript `//` comment.
Django's template engine has no concept of "this text is inside a JS comment"; it sees the literal
`{% csrf_token %}` tag syntax anywhere in the file and renders a real, randomly-rotating hidden
`<input>` right there, on **every single page in the entire project**, every single render, since
Stage 1. Completely harmless in practice (invisible, never read by anything, inside a `<script>`
block's comment) — which is exactly why nothing caught it for ten stages: nothing had ever needed
two page renders to be identical before. Found by directly diffing two `client.post()` response
bodies during this stage's own test-writing (not a code review), at byte offset ~4199 of a ~4700-
byte page, the diff landing squarely inside that JS comment's rendered token value. Fixed by
rewording the comment to avoid literal template-tag syntax; `git grep -n "csrf_token %}"` across
`templates/` confirms this was the only occurrence outside `_form.html`-style partials that
legitimately render one inside an actual `<form>`. Worth a general lesson for future stages: any
prose anywhere in a template that needs to *describe* Django template syntax should avoid writing
the literal `{% %}`/`{{ }}` delimiters, the same discipline already established for grep-test
prose accidentally tripping its own check (Stage 9's WhatsApp/FloatField wording fixes) — this is
the same failure shape one level down, at the template-engine layer instead of a grep's.

**A second, smaller false positive caught before trusting gate 3: a runtime `str(order.pk) not in
body` assertion failed on an order whose primary key happened to be a two-digit number that
collided with an unrelated `"200ms"` HTMX debounce-delay attribute elsewhere on the page.** This
is a structural flaw in that style of assertion, not a one-off — any small integer PK has real
odds of coincidentally appearing in unrelated numeric page content (prices, quantities, delays,
dimensions), so a runtime substring check against one is unreliable *by design*, not just unlucky
this once. Replaced with a template-source grep (see gate 3 above) — the only fully reliable way to
prove a specific Python attribute is never referenced, matching Stage 8's own precedent for the
snapshot-leakage gate.

**§25's own two named things to display — "status" and "delivery status" — are read as the same
underlying field** (`Order.get_status_display()`, shown once), not two parallel displays; nothing
in the domain model distinguishes a "delivery status" from the order's own status enum, and
inventing a second parallel status field with no other spec support would be exactly the kind of
unrequested abstraction CLAUDE.md warns against. Tracking number and courier name are shown
separately, satisfying that half of the same sentence literally.

**The public timeline shows only `to_status` and the timestamp per event — never `from_status`'s
sibling fields `actor` or `note`.** `OrderStatusEvent.note` is merchant-entered free text at the
point of a status transition (Stage 10's portal "Note (optional)" field) — there is no reliable way
to know from a note's contents alone whether it's customer-safe ("handed to courier") or explicitly
not ("customer was rude, flag account" — a real string this stage's own gate-3 test uses precisely
because a merchant could plausibly type it). §25 already bars "merchant notes" for the Order's own
`merchant_notes` field; the same reasoning extends to a per-event note with no spec text needed to
justify it. This does mean the timeline loses the friendly "Order placed by customer." text
`create_order()` writes into the very first event's own `note` — an accepted, minor UX cost of the
blanket exclusion being simpler and safer than trying to auto-classify which notes are "safe."

**Scope boundary, checked against §41 before writing any code.** §41 lists "rate limiting on
login, checkout, tracking, and search" together. Only tracking's rate limiter is built this stage —
the other three remain Stage 13 (Hardening)'s explicit deliverable, per the roadmap's own Stage 13
entry repeating that exact same sentence. Stage 11's own acceptance gate 2 is scoped to tracking
specifically ("Rate limited by IP... Failed attempts are logged"), so building the other three now
would be scope creep the roadmap doesn't ask for, however easy it would be to justify given they
share the "why."

**No merchant-facing UI for reviewing `OrderTrackingAttempt` rows was built.** §33's general audit
trail UI is explicitly P1 (Stage 15); this model exists purely as the rate limiter's own source of
truth plus an application-log warning on each failure (`orders.tracking.record_attempt()`), which is
what "failed attempts are logged" literally asks for. A merchant-visible abuse-monitoring page
would be a real, defensible feature but isn't in this stage's deliverable list.

Live-verified against the running dev server, working around a now-documented browser-automation
quirk (Stage 10's notes already recorded that screenshots taken immediately after a form submit can
show stale content — confirmed harmless there via a direct DB query; the same artifact reappeared
here as a screenshot that still showed submitted form values instead of the "not found" message).
Rather than fight the same rendering-lag issue twice, this stage's HTTP-level live checks were run
directly via `curl` against the real running server instead of the browser tool for the failure-
path and rate-limit checks specifically, alongside a full browser walkthrough for the successful-
lookup case (which rendered correctly on the first screenshot: order number, status, items,
subtotal/delivery/total, delivery city, and the three-event status timeline with timestamps, no
email/address/notes/actor anywhere). A leftover `Cart` row from Stage 10's own live-verification
pass (created that session, never deleted — `create_order()` clears cart *items* but not the `Cart`
row itself) was discovered and removed as part of this stage's fixture setup; recorded here since
it means Stage 10's "fixtures cleaned up" claim was incomplete, not because Stage 11 owns that gap.

### Stage 12 — SEO and performance pass
Completed: 2026-08-14
Commits: (feature commit follows this entry — see this stage's own note below)
Acceptance gates: all passed
  1. JSON-LD validates against a schema validator for a product with and without a price range —
     `storefront/tests/test_seo.py::test_gate1_product_json_ld_validates_for_a_product_without_a_price_range`
     and `test_gate1_product_json_ld_validates_for_a_product_with_a_price_range`, both checked
     against schema.org's own documented `Product`/`Offer` requirements (every required property
     present and correctly typed) plus a real `json.loads()` round-trip through this project's own
     `ld_json` escaping filter. No offline schema.org/JSON-LD validator library is in this project's
     approved dependency list, and a real external validator (Google's Rich Results Test,
     schema.org's own validator) needs a publicly reachable URL this dev environment doesn't have —
     the same class of check §35 already treats as a live, human task ("verify against Facebook's
     sharing debugger"). Recorded under *Human tasks* below, not silently skipped.
  2. `sitemap.xml` includes every published product and category, and excludes drafts —
     `storefront/tests/test_sitemap_and_robots.py`, four dedicated gate-2 tests (published/draft
     products, published/unpublished categories) plus one confirming the static pages (`/products/`,
     `/track/`) are present.
  3. Renaming a product 301-redirects the old slug — `storefront/tests/test_product_detail_view.py::
     test_gate3_renaming_a_products_slug_301_redirects_the_old_one` and three companions (the
     redirect target renders normally; an old slug for a since-unpublished product 404s instead of
     leaking that the product still exists; a slug that was never real 404s). Model-level behaviour
     (redirect capture, idempotency, the twice-renamed-product FK-resolution case, the auto-slugify
     collision guard) is `catalog/tests/test_product_slug_redirect.py`, 8 tests. See Notes for the
     design this required — a new model, per the human's explicit instruction to design it before
     building the redirect.
  4. `assertNumQueries` bounded on home, listing, PDP, cart, and order list — re-run, not just
     present, per the human's explicit instruction. Re-running the Stage 6 home/listing guards
     immediately after wiring in this stage's own JSON-LD work caught a real regression (5→24 and
     16→35 queries as fixture count grew) before it was ever reported done — see Notes. Cart's two
     existing guards (`cart/tests/test_services.py`, `cart/tests/test_views.py`) were re-run
     unchanged (nothing in this stage touched cart templates) and stayed flat. Two guards that had
     never existed at all were added: `storefront/tests/test_product_detail_view.py::
     test_gate4_query_count_stays_flat_as_the_products_own_variant_and_image_count_grows` (Stage 6's
     own gate 5 named the PDP but no test ever measured it) and `portal/tests/test_order_views.py::
     test_gate4_order_list_query_count_stays_flat_as_fixture_count_grows_from_5_to_50` (Stage 10
     shipped the portal order list with no flat-query guard at all).
  5. No image renders without width and height attributes — `tests/test_image_dimensions.py`,
     scanning every `<img>` tag in `templates/` (portal and storefront alike) for missing
     `width`/`height`. A permanent, repo-wide grep test, not a one-time manual sweep — matches this
     project's own established pattern (Stage 8's snapshot-leakage grep, Stage 10's internal-ID
     grep). Verified to have teeth: temporarily stripped `width`/`height` from a real template,
     confirmed the test failed naming that exact file and line, restored it. Found and fixed three
     real, pre-existing violations before this stage added any new images of its own: the search
     type-ahead dropdown's thumbnail, the portal product list's thumbnail, and the portal product
     edit page's image-management thumbnail.
  6. A keyboard-only pass reaches every interactive element on the PDP and checkout — live, in a
     real browser, not asserted by any test (the same class of check as the lightbox focus trap,
     per the human's explicit instruction). See Notes for exactly what was walked and what a
     browser-automation quirk this session hit along the way.
  7. Quality gate green — see numbers below.

Quality gate, final numbers: `ruff check` — all checks passed. `ruff format --check` — all files
formatted (212 files). `mypy .` (whole tree, unscoped) — no issues in 203 source files.
`makemigrations --check --dry-run` — no changes detected. `pytest --create-db` — 554 passed, run
alone (see Notes — two earlier coverage runs raced each other's `--create-db` against the same
physical test database and produced spurious failures; re-run cleanly, sequentially, confirmed
554/554 with zero failures). Coverage: `core` 100% (floor 80%), `catalog` 97% (floor 85%), `portal`
97% (floor 80%), `storefront` 99% (floor 80%), `orders` 99% (floor 90%) — every floor already
existed in `ci.yml` from prior stages; no new app, no new floor needed. `manage.py check --deploy`
clean under `config.settings.prod` (DEBUG=False, ALLOWED_HOSTS set, a real random `SECRET_KEY`,
placeholder R2 credentials). `manage.py check` clean under `config.settings.dev`.
Coverage: core 100%, catalog 97%, portal 97%, storefront 99%, orders 99% (floors 80/85/80/80/90%)
Notes:

**Both of the human's two explicit design/process instructions for this stage caught real problems
before they shipped — recorded here in the order they were given, not the order the underlying
bugs were found.**

1. *"Old-slug 301 redirects need somewhere to store old slugs... design it before building the
   redirect."* `catalog.models.ProductSlugRedirect` — an FK to the live `Product`, not a
   snapshotted "current slug" string, specifically so a product renamed twice still resolves its
   *first* old slug in one hop: the redirect lookup reads `product.slug` live at request time,
   which is always wherever the slug is *now*, regardless of how many renames happened since this
   row was written. `Product.save()` captures the old value automatically whenever an *existing*
   product's slug actually changes (compared against a fresh DB read at the top of `save()`, not
   an in-memory "original value" tracked via `from_db`/`__init__` overrides — simpler, one extra
   `SELECT` per update-save, and this project's own stated preference for simple/blunt over clever)
   — so a slug change made through the sanctioned portal edit path can't happen without a matching
   redirect. `unique_slugify()` gained an `extra_taken_slugs` callable parameter so a brand-new
   product's *auto-generated* slug also avoids colliding with an existing redirect target — a real,
   if narrow, correctness gap this design closes: without it, a second product's auto-slug could
   silently claim a slug that's still promised to redirect an old link to a *different* product,
   and the direct-lookup-first resolution order would then send that old link to the wrong page.
   Two follow-up corrections from the human, both applied before this entry: `old_slug`'s
   `max_length=220` was confirmed to actually match `Product.slug`'s own `max_length` (not just
   asserted by eye) with a dedicated round-trip test using a 220-character slug, and a redundant
   `db_index=True` was removed (`unique=True` alone already creates the index — the same choice
   `Product.slug` itself makes, now matched instead of quietly duplicating it). The redirect lookup
   adds one extra, bounded, indexed query to *every* 404 on the PDP now, including ones a scanner
   generates — documented directly in `ProductDetailView.get()`'s own docstring as a known,
   accepted cost with no rate limiting of its own; if 404 traffic here is ever heavy enough to
   matter, it needs Stage 11's `orders.tracking` treatment, not a micro-optimisation of this one
   lookup. `Category` does not get the same redirect treatment — gate 3's own wording names
   "a product" specifically; recorded as an open question below, not silently extended or
   silently skipped. `ProductForm` (portal) now exposes `slug` as an opt-in field (blank = keep
   auto-generating from the name, unchanged from Stage 2) — without this, there was no way for a
   merchant to ever trigger the scenario gate 3 tests at all.

2. *"Re-run every existing `assertNumQueries` guard as you change templates... the guards only work
   if they're re-run against the changed templates, not just present."* Re-running Stage 6's
   home/listing guards immediately after wiring per-card `Product` JSON-LD into `_product_card.html`
   caught a real regression before this stage was ever reported done: home went 18→24 queries and
   listing went 16→35 as the fixture count grew from 5 to 50, both previously flat. The mechanism
   was not the one named in the warning (`product.default_variant` was already N+1-safe — every
   caller already prefetches `variants` via `with_available_quantity()`) but a different one with
   the identical shape: `storefront.seo.product_json_ld()`'s first draft called
   `StoreSettings.load()` internally to read `priceCurrency`, once per product. This project's
   cache is the *database* cache backend (no Redis, per CLAUDE.md) — `cache.get()` is a real SQL
   query against `django_cache_table`, not a free in-process hit, so calling `.load()` inside a
   per-card loop reintroduced exactly the "N+1 hiding behind something that looks cached" bug the
   warning predicted, just one call deeper than the obvious suspect. Fixed by making `currency` an
   explicit parameter `product_json_ld()` takes rather than loads, with the caller
   (`storefront.views._attach_json_ld()`, and `ProductDetailView.get_context_data()` for the PDP)
   loading `StoreSettings` exactly once per request and passing the value through. Re-ran the
   guards again after the fix: both flat. The home page's own `_with_primary_image()` queryset also
   gained a `variants` prefetch it didn't have before (needed for `default_variant` on the featured
   and new-arrivals rails, which didn't carry per-card JSON-LD before this stage) — otherwise the
   two rails on the home page would have gotten Product JSON-LD on the listing page but not on
   themselves, an inconsistent, silently-incomplete rollout of the same feature. Two guards that
   had never existed at all — despite roadmap gate 4 naming exactly this list of five pages, and
   Stage 6/Stage 10 each shipping one of them with no such test — were added this stage: the PDP's
   own flat-query guard (scaled by *the product's own* variant/image count, since a detail page has
   no catalog-size fixture to grow) and the portal order list's. Both pass cleanly on the code as it
   already stood — the two-stages-old gap was in test coverage, not in a real N+1.

**A real, previously-shipped accessibility gap, found and fixed while wiring §37's
`aria-describedby` requirement, not scope creep from it.** `orders.forms.CheckoutForm` and
`OrderTrackingForm` (Stage 8, Stage 11) were plain `forms.Form` subclasses with no widget styling
at all — every field rendered as a bare, unstyled browser default input, well under the 44px
touch-target floor §37 requires, and with no visible focus ring beyond whatever the browser
supplies by default. `core/forms.py` now holds two mixins every form in the project can use:
`StyledFieldMixin` (the `min-h-11`/`focus-visible:ring-2` styling `portal.forms._StyledModelForm`
already had, extracted rather than duplicated) and `AriaDescribedByMixin` (new — sets
`aria-describedby="<field id>-error"` unconditionally on every field, paired with a template change
so the error element it points to is *always* rendered, empty when there's no error, rather than
conditionally — avoiding a dangling `aria-describedby` reference on any render where a
previously-erroring field no longer does). Both mixins now apply to `CheckoutForm`,
`OrderTrackingForm`, and — via `_StyledModelForm` — every portal `ModelForm` (category, brand,
attribute, product, variant) uniformly. Portal's smaller, hand-coded inline forms (the order-editing
quick actions in `portal/order_forms.py` — quantity/price/add-line) were *not* given this treatment;
recorded as an open question below, not silently claimed done, since accessibility compliance isn't
gate-tested for the portal the way it is for the PDP/checkout specifically.

**Gate 6's live keyboard pass — what was actually walked, and a real browser-automation quirk this
session worked through rather than around.** PDP: skip-link → header nav (store name, search, cart)
→ breadcrumbs → gallery hero (opened via `Enter`, focus moved to the dialog's Close button, `Tab`
cycled Close→Previous→Next→wraps to Close confirming the trap, `Escape` closed it and restored
focus to the trigger button exactly as Stage 6's own focus-trap design intended) → both thumbnails
→ variant `<select>` (changed via arrow key, price updated live from Rs. 750 to Rs. 900 confirming
gate 3's client-side reactivity works via keyboard too, not just mouse) → quantity input → Add to
Cart (activated via `Enter`, a real HTMX round-trip updated the cart badge from 0 to 1). Checkout:
skip-link → header nav → Name → Mobile number → "Same as mobile" checkbox (toggled via `Space`,
correctly revealed the conditional WhatsApp field through Alpine's own reactivity) → WhatsApp
number → Email → Address → City → Postal code → Instructions → Notes → Place Order — every field
reached in the correct, logical order. Every state check here was read directly from
`document.activeElement` via the browser's own JavaScript console, not inferred from a screenshot —
this session's screenshot tool has an already-documented rendering-lag artifact (Stage 10/11 notes)
that also turned out to affect real-time focus-ring visibility, not just post-submit page content.
**A second, new browser-automation quirk surfaced and was worked around, not silently hit and
ignored:** a synthetic `Tab` keypress sent to a page immediately after a click on empty page
background (no focusable element under the cursor) intermittently failed to advance focus at all —
reproduced on two separate tabs, ruling out one-off flakiness — while a `Tab` sent after clicking
*directly into* a real focusable element (and, for inputs, typing into it) worked reliably every
time. Switched to that technique partway through the checkout walkthrough and completed it
cleanly. Recorded here as a technique note for whichever future stage next needs a live keyboard
pass, not as a defect in this project's own pages — the DOM tab-order itself (queried directly,
independent of whether synthetic keypresses were landing) was correct throughout.

**§36's "aggressive HTTP caching on static assets and images" is only half delivered, and the other
half is honestly out of reach this stage, not silently skipped.** `core.storage.R2MediaStorage` now
sets `Cache-Control: max-age=31536000, immutable` on every object at upload time — safe for a full
year because `file_overwrite=False` plus `ProductImage.save()`'s own change-detection mean a given
media URL's bytes never change after that URL first exists. The *static* half (CSS/JS/fonts) is
Stage 13's `Caddyfile` to configure — no Caddyfile exists yet, and Django itself doesn't serve
static assets in production (Caddy does), so there's nothing this stage can attach a `Cache-Control`
header to for that half. Recorded as a scope boundary, not a gap in what got built.

**Live-verified the SEO surface end to end against the running dev server**, not just pytest:
a real product's PDP rendered the breadcrumb `<nav>`, the `Product` and `BreadcrumbList` JSON-LD
`<script>` tags, and canonical/OG/Twitter meta tags with real content (checked via the page's own
`document.activeElement`/DOM queries during the same session as the keyboard pass, not a separate
pass). `/sitemap.xml` and `/robots.txt` were not separately live-checked beyond the pytest suite —
both are simple, fully server-rendered XML/text responses with no client-side behaviour to verify,
unlike the PDP/checkout's interactive elements.

---

### Stage 13 — Hardening and go-live readiness
Completed: 2026-08-14
Commits: (this stage's commits — see the two-commit-per-stage pattern below)
Acceptance gates: all passed — see per-gate detail below (done vs. blocked-on-infrastructure,
literally, not just asserted)
Coverage: core 99% · store 100% · catalog 97% · accounts 100% · portal 97% · inventory 97% ·
search 100% · storefront 99% · cart 100% · customers 97% · shipping 99% · orders 99% ·
notifications 100% — every CI floor (`.github/workflows/ci.yml`) cleared with margin. 597 tests
passed, 0 failed, full sequential run with `--create-db`.
Notes:

**Before any design work, the human was asked explicitly which Stage 13 gates need
infrastructure not yet provided (R2 credentials, hosting, domain, SMTP) — confirmed empty in
`.env` — and which are fully buildable/verifiable against local Postgres alone. Answer, and what
actually happened:**

1. **`manage.py check --deploy` clean with production settings and a realistic env — DONE, shown.**
   Run with `DJANGO_SETTINGS_MODULE=config.settings.prod` and ephemeral, non-persisted fake env
   values (a properly-generated-but-throwaway `SECRET_KEY`, placeholder R2 values) — nothing
   written to any file. Result: `System check identified no issues (0 silenced)`. Fixed two real
   gaps this same check surfaced indirectly (see below): `SECURE_PROXY_SSL_HEADER` and
   `TRUST_X_FORWARDED_FOR` were both missing from `config/settings/prod.py` before this stage.
   `tests/test_prod_settings.py` (subprocess-based, pre-existing from Stage 1) extended with a test
   asserting both are actually set; `manage.py check --deploy` re-run clean after every change.

2. **A dump is taken and restored into a scratch database, and the restored data verifies — DONE,
   shown, for real, per the human's explicit instruction that this gate could not be a
   script-that-would-work.** `pg_dump -Fc` of the live local `ecommerce` database (5 products, 1
   admin user, real schema including every deferred constraint trigger and `pg_trgm`), restored via
   `pg_restore` into a scratch database (`ecommerce_restore_verify`) created for this purpose.
   Verification was two-layer, not just "the restore command exited 0": table row counts compared
   identical across both databases (`catalog_product`, `catalog_productvariant`, `orders_order`,
   `auth_user`, etc.), **and** an md5 checksum over every product row's `id‖slug‖name` matched
   byte-for-byte between source and restored database
   (`383b1998c78331b4002d7ae3c519f7f8` both times), **and** a live Django ORM connection to the
   restored database read back the real product rows directly. Scratch database and the local dump
   file were both dropped/deleted immediately after — nothing from this verification persists.
   `core/backup.py`'s `dump_database()`/`apply_local_dump_retention()`/`upload_dump_to_r2()`/
   `apply_r2_dump_retention()`/`sync_media_backup_mirror()` (the nightly-job service layer this
   proof mirrors) are separately unit-tested (`core/tests/test_backup.py`, 13 tests) using
   `MagicMock(spec=S3Boto3Storage)` for the R2 branches — real content-bearing logic tested, no
   live R2 credentials involved or needed, since none exist yet. **Media sync to real R2 is not
   executed** — no credentials to execute it with; this is the one honest gap, recorded as a Human
   task.

3. **Every rate limit has a test — DONE.** Login, checkout, and search were unrated before this
   stage; only order tracking (Stage 11) had one, its own dedicated mechanism. Generalised Stage
   11's DB-backed sliding-window design into `core.ratelimit` (`RateLimitPolicy`, `RateLimitAttempt`
   — a new shared model, `core/migrations/0004`) rather than writing three more one-off trackers.
   `orders.tracking` deliberately keeps its own separate `OrderTrackingAttempt` table rather than
   migrating onto the shared one — already shipped, already tested, and rewriting working Stage 11
   code one stage later would be churn nobody asked for; its `client_ip()` now delegates to
   `core.ratelimit.client_ip()` since that function grew real logic (see gate 1's proxy-header fix)
   worth sharing rather than duplicating a second time. `LOGIN_RATE_LIMIT_POLICY` (5/min, lockout
   after 10 failed/hour), `CHECKOUT_RATE_LIMIT_POLICY` (10/min, lockout after 20 failed/hour),
   `SEARCH_RATE_LIMIT_POLICY` (30/min, **no lockout tier** — a search has no meaningful notion of
   "failed," so the policy omits that tier rather than faking it with an arbitrarily high
   threshold). Tests: `core/tests/test_ratelimit.py` (10, including scope/IP isolation and the new
   `client_ip()` trusted-proxy behaviour), plus scope-specific HTTP-level tests in
   `accounts/tests/test_views.py`, `orders/tests/test_views.py`, `search/tests/test_views.py`
   (rate-limited response, lockout response, and outcome-recording for each of the three).

4. **A file with a `.jpg` extension but a non-image payload is rejected — DONE, and the mechanism
   was already partly there.** Investigated `ProductImageUploadForm` before writing anything: Django's
   own `forms.ImageField` (auto-derived by every `ModelForm` exposing an `ImageField`) already opens
   an upload with Pillow and calls `.verify()` — a real content/magic-byte check, not an extension
   check — and already rejected a fake `.jpg` cleanly, before this stage. What was missing: a size
   cap (nothing capped how large a *genuinely valid* image could be, risking memory/CPU exhaustion
   during `core/images.py`'s synchronous derivative generation) and an explicit test proving the
   fake-extension case, since nothing exercised it. Added `core.validators.validate_image_upload_size`
   (`MAX_IMAGE_UPLOAD_BYTES = 8 MB`, `core/config.py`), applied via `validators=[...]` to
   `Brand.logo`, `Category.image`, `ProductImage.image` (`catalog/migrations/0010` — Django *does*
   serialise a plain top-level validator function into a migration by dotted path; confirmed by
   reading the generated file, not assumed). Filename sanitisation is Django's own
   `Storage.get_valid_name()` (strips path separators/unsafe characters) — verified with a direct
   test (`core/tests/test_validators.py`) rather than reimplemented. `portal/tests/test_image_management.py`
   gained two gate-4 tests: a `.jpg`-named plain-text payload rejected end-to-end through the real
   upload view (0 images created), and an oversized-but-otherwise-valid image rejected — the latter
   tested directly against `ProductImageUploadForm` rather than through the HTTP test client, because
   the Django test client re-serialises an uploaded file to real multipart bytes and the server
   re-derives `.size` from that wire content, so a client-side `.size` override (the standard trick
   for this) has no effect through a full HTTP round-trip.

5. **No secret, credential, or customer PII appears in any log line or error page — DONE, and this
   stage's own new work introduced a real risk here that was caught and fixed before it shipped.**
   Audited every `logger.*` call site in the project (`grep` across every non-test `.py` file) —
   none log phone numbers, emails, addresses, or credentials; `orders.tracking`/`core.ratelimit`'s
   own failed-attempt logging was already deliberately IP-and-scope-only (documented since Stage 11).
   `templates/404.html`/`500.html` are static, render zero request context, confirmed by reading
   both. **The actual finding:** wiring up gate-1's/§41's "error monitoring hook" (below) means an
   unhandled 500 now emails a full exception report to `ADMINS` — and Django's default POST-parameter
   redaction only strips fields matching `API|AUTH|TOKEN|KEY|SECRET|PASS|SIGNATURE` by name, which
   does **not** cover `name`, `mobile_number`, `email`, or `address` — meaning a 500 mid-checkout
   would, without a fix, have emailed a merchant's own inbox a customer's full PII from the POST
   body. Fixed by applying `@method_decorator(sensitive_post_parameters())` to `CheckoutView.post`
   and `OrderTrackingView.post` (`orders/views.py`) — this strips *all* POST values from any
   exception report for those two views specifically. **Proven, not just applied:** a new test
   (`test_gate5_a_checkout_error_report_does_not_leak_customer_pii`) forces an unhandled exception
   mid-checkout with `Client(raise_request_exception=False)`, asserts a 500 and exactly one admin
   email were produced, and asserts the customer's real name/phone/email/address are absent from
   the email body. `config/settings/test.py` gained `EMAIL_BACKEND = "...locmem.EmailBackend"` so
   this (and any future email-sending test) can never attempt a real SMTP connection.

6. **Quality gate green across the whole project — DONE, shown.** `ruff check .`: all checks
   passed. `ruff format --check .`: 223 files already formatted. `mypy --strict` (project-wide,
   213 source files): no issues. `manage.py makemigrations --check --dry-run`: no changes detected.
   `pytest --create-db --cov`: 597 passed, 0 failed. Every per-app coverage floor from
   `.github/workflows/ci.yml` re-run individually and cleared (see the header above).

**Other Stage 13 deliverables, beyond the six numbered gates:**

- **`deploy/create_app_role.sql`** — a least-privilege Postgres role (`ecommerce_app`) for the
  running application, separate from whatever owner role runs `manage.py migrate`. **Executed for
  real against local Postgres, not just written**: created the role, granted DML-only privileges
  (`SELECT/INSERT/UPDATE/DELETE` on every table, `USAGE/SELECT` on every sequence,
  `ALTER DEFAULT PRIVILEGES` so future migrations' tables are covered automatically), then connected
  Django to the database *as that role* and proved, live: `Product.objects.count()` (read),
  creating/updating/deleting a scratch `Category` row (write), `StoreSettings.load()` (the
  DB-cache-backed singleton read), and both `search.backends.get_search_backend().search()` and
  `.suggest()` (the `pg_trgm`-dependent code path) all worked correctly under the restricted role —
  and a direct `CREATE TABLE` attempt failed with `permission denied for schema public`, proving the
  restriction is real, not just declared. Role, its grants, and the scratch row were all
  reverted/dropped afterward; the dev database was confirmed back to its exact prior state.
- **`core/backup.py` + `core/management/commands/backup.py`** — nightly `pg_dump` (custom format),
  local 30-day retention, upload to R2 under `backups/db/` with matching R2-side retention, and a
  media mirror (`backups/media-mirror/`, or a dedicated `AWS_BACKUP_BUCKET_NAME` bucket if
  configured — optional, since Stage 12 already made media off-box via R2; a second bucket adds
  protection against corrupting the *live* bucket specifically, not against having no off-box copy
  at all). 13 unit tests, all logic exercised except the parts that need real R2 credentials (the
  actual network call inside `boto3`'s own client, which is Amazon/Cloudflare's code to test, not
  this project's).
- **§41's "error monitoring hook"** — Django's own built-in `mail_admins`, deliberately not a new
  dependency (Sentry etc. aren't in the approved list). Found and fixed a real, pre-existing bug in
  the process: `django.utils.log.DEFAULT_LOGGING` already wires the `"django"` logger to a
  `mail_admins` `AdminEmailHandler` out of the box, but `config/settings/base.py`'s own `LOGGING`
  dict was redefining the `"django"` logger's handler list without re-listing `"mail_admins"` —
  silently dropping it, confirmed via `logging.getLogger("django").handlers` showing only a
  console `StreamHandler` before the fix, on every settings module including prod. Fixed by
  re-declaring the `mail_admins` handler and its `require_debug_false` filter explicitly, with a
  regression test (`tests/test_logging.py`) asserting the handler is actually attached. `ADMINS`
  defaults to empty (no real recipients configured — nothing sends until a human fills in real
  SMTP credentials, a Human task below); an empty `ADMINS` list makes `AdminEmailHandler` a no-op,
  not an error, confirmed by reading Django's own source before relying on it.
- **The Stage 11 open question about a trusted `X-Forwarded-For` — resolved.** `core.ratelimit.client_ip()`
  now honours the last hop of `X-Forwarded-For` when `settings.TRUST_X_FORWARDED_FOR` is `True`
  (set only by `config.settings.prod`), safe specifically because `docs/deploy.md`'s gunicorn is
  bound to a unix socket Caddy alone reaches — a single trusted hop, not an arbitrary spoofable
  chain. Outside that setting (dev, test), `REMOTE_ADDR` alone is used, exactly as before. Tested
  directly (`core/tests/test_ratelimit.py`).
- **`deploy/Caddyfile` + `docs/deploy.md`** — written with the human's explicit instruction to use
  "obvious placeholders that fail loudly rather than values that look configured": the Caddyfile's
  domain is the literal string `example.com` (Caddy will refuse to obtain a TLS certificate for it,
  a loud failure), and every credential-shaped value in `docs/deploy.md`'s example `.env` block is
  an angle-bracketed placeholder (`<R2_ACCESS_KEY>`, `<SMTP_PASSWORD>`, ...), never a fake value
  that looks real. The Caddyfile sets `X-Forwarded-Proto: https` explicitly (pairs with
  `SECURE_PROXY_SSL_HEADER`, gate 1) and serves `/static/*` directly from disk with a one-year
  `Cache-Control` — the static-asset half of §36 that Stage 12 explicitly deferred to "Stage 13's
  Caddyfile, which doesn't exist yet." It exists now; §36 is fully delivered as of this stage (media
  half: Stage 12's `R2MediaStorage`; static half: this Caddyfile).
- **`.env.example`** completed with every new var this stage introduces (`AWS_BACKUP_BUCKET_NAME`,
  `BACKUP_DIR`, `BACKUP_PG_DUMP_PATH`, `ECOMMERCE_APP_DB_PASSWORD`, `ADMINS`/`SERVER_EMAIL`/
  `EMAIL_*`) — all blank or safe defaults, none a real value.

**What is genuinely blocked on infrastructure the human hasn't provided, honestly recorded rather
than stubbed or faked — see Human tasks below for the full list:**
- Actually running `core/backup.py`'s media sync / dump upload against real R2 (credentials are
  empty in `.env` — confirmed before starting, not assumed).
- Actually deploying via Caddy on a real domain/server (`deploy/Caddyfile`'s placeholder domain is
  not real; nothing to deploy to yet).
- Actually delivering a `mail_admins` email anywhere (no real SMTP host configured — `ADMINS`/
  `EMAIL_HOST` are blank).
- Running the restore drill against a *production* backup specifically (§55's own wording) — the
  local proof (gate 2 above) is real and thorough, but is not a substitute for the same drill
  against whatever the production host actually produces, once one exists.

---

## Deviations from spec

Anything built differently from `requirements.md` or `roadmap.md`, with the reason. An empty
section here after several stages means either the work went perfectly or deviations are not
being recorded. The second is far more likely.

```
- [Stage N] <what differs> — <why> — <reversible? what would it cost to align>
```

- [Owner request 2026-12-04] Visitor counting and an abandoned-cart view were built although
  roadmap P2 lists "abandoned cart" and §39 rules out a full events table — the owner asked for
  both directly. Kept small: per-visitor-per-day rows and per-day counters, not an event log;
  abandoned carts are a read-only report (no reminders, no contact capture). Reversible by
  removing the middleware line and the two portal URLs.
- [Stage 1] StoreSettings only has identity/contact/currency/timezone fields, not the full §40
  list (delivery strategy and rates, order settings/reservation TTL, notification templates, SEO
  defaults, social links) — those fields are added by the stages that first need them (4, 8, 9,
  12) rather than all at once now. Reversible; costs nothing to align since it's purely additive
  migrations later.
- [Stage 1] mypy strict has scoped `ignore_errors = true` overrides for `*.migrations.*` and
  `*.tests.*`/`conftest`, beyond what the roadmap spells out. Migrations are Django-generated/
  framework-shaped; pytest-django's injected fixtures (client, rf, django_user_model, ...) have no
  precise stubs, so strict annotation requirements there add noise without catching real bugs.
  Tests still must pass — only typing rigor on test code is relaxed. Reversible; would just mean
  annotating every test function's fixture parameters.
- [Stage 8] Checkout's `city` field is a required free-text `CharField`, not the `<select>` §20
  literally describes ("city — drives delivery charge"). Sourcing a select's options from
  `DeliveryZone` would make checkout unsubmittable for any flat-rate/free-threshold merchant with
  zero configured zones, and no portal CRUD exists yet to populate them (Django admin only this
  stage). Reversible; the natural fix is a portal `DeliveryZone` CRUD (no roadmap stage currently
  assigns one — see Proposed spec amendments) followed by switching this field to a
  `ModelChoiceField`/dynamic select once one exists.
- [Stage 10] `OrderEditEvent` is a model neither `requirements.md` nor `roadmap.md` names —
  both say only "writes an audit row capturing before and after values." Added a small,
  purpose-scoped model (order FK, actor, edit_type, description, before/after JSON) rather than
  waiting on `audit.AuditLog` (§33, P1/Stage 15, doesn't exist yet), the same reasoning
  `InventoryAdjustment` (Stage 4) already established for stock-change audit rows. Reversible;
  once Stage 15 builds a general audit app, `OrderEditEvent` rows could be migrated into it or left
  as a specialised sibling — not decided here.
- [Stage 11] `OrderTrackingAttempt` is likewise a model neither spec file names — §25 says only
  "failed attempts are logged." Same reasoning as `OrderEditEvent` (Stage 10): a small,
  purpose-scoped model rather than waiting on the P1 audit app, doubling as the rate limiter's own
  source of truth rather than a separate cache-based counter (see the Stage 11 Notes for why a
  cache counter was rejected specifically). Reversible.
- [Stage 12] `ProductSlugRedirect` is a model neither spec file names — gate 3 says only "changing
  a product's slug creates a 301 redirect from the old slug," which needs somewhere to persist the
  old slug to be true after the request that changed it ends. Small, purpose-scoped model (product
  FK CASCADE, unique `old_slug`), same class of addition as `OrderEditEvent`/`OrderTrackingAttempt`
  above rather than a field bolted onto `Product` itself (which has no history mechanism today).
  Reversible; the FK-based one-hop design (redirect always resolves to `product.slug` live, never a
  frozen string) means no migration would be needed even if a future stage wants to generalize this
  into a shared redirect model for other slugged types.

---

## Proposed spec amendments

Where the spec appears wrong, incomplete, or self-contradicting. **Do not edit
`requirements.md` or `roadmap.md`.** Record the proposal here, implement what the spec currently
says, and continue. The human resolves these.

```
- [Stage N] §<section> — <what the spec says> — <why it seems wrong> — <proposed change>
```

- [Stage 1] File naming — `CLAUDE.md` and `specs/roadmap.md` both reference `specs/requirements.md`
  (lowercase); the actual file is `specs/REQUIREMENTS.md` (uppercase). Invisible on this Windows
  checkout (case-insensitive filesystem) but will break any lowercase path reference on the Linux
  CI runner or a Linux/macOS contributor's machine. Proposed change: rename to
  `specs/requirements.md` — cosmetic, no content change, but I can't make it myself (read-only).
- [Stage 1] Tailwind binary location — `requirements.md` §A1 doesn't specify, but the general
  stack description plus common convention suggests "checked into `tools/`"; `roadmap.md` Stage 1
  explicitly says "download the Tailwind standalone binary to `tools/`" as part of setup_dev. I
  followed the roadmap: `tools/` is gitignored, setup_dev.ps1/.sh download the binary idempotently.
  Flagging in case the intent was actually to commit it (avoids a network dependency at setup
  time, at the cost of a ~40MB binary in every clone).
- [Stage 1] HTMX/Alpine "vendored" — initially implemented as a setup-time download into a
  gitignored `static/vendor/` (same pattern as the ~40MB Tailwind binary), then reconsidered:
  "vendored" more naturally means committed, and unlike the Tailwind binary these are two ~50KB
  files, cheap to track. Committed them directly instead — a fresh clone now has working
  HTMX/Alpine with zero network access; setup_dev.ps1/.sh still contain the download step (now
  effectively a no-op "already present" skip) so a version bump only requires deleting the file
  and re-running setup_dev. No longer flagging this as open; noting the reasoning for the record.
- [Stage 2] §2.1 — `Product.tags` is specified as an M2M field, but no `Tag` model appears in
  roadmap Stage 2's explicit model list ("Brand, Category, AttributeDefinition, AttributeValue,
  Product, ProductVariant, ProductAttributeValue, VariantAttributeValue, ProductImage"). An M2M
  field needs a target model, so I added a minimal `Tag(name, slug)` — not treating this as a real
  deviation since it's a necessary structural implication of a field the spec already asks for,
  but flagging in case a fuller Tag model (e.g. `is_published`, per-tag SEO fields) was intended
  and just not spelled out.
- [Stage 4] Roadmap's Stage 4 deliverable line — `StockReservation (variant, order FK nullable
  until stage 8, quantity, expires_at indexed)` — describes a field Stage 4 cannot literally build:
  `orders.Order` doesn't exist until Stage 8 creates it, and Django cannot define a `ForeignKey` to
  a model in an uninstalled app (`manage.py check` would fail with E300, a real, checked error, not
  a style concern). Read as describing the field's eventual shape rather than a literal Stage 4
  instruction. Proposed change: `StockReservation` ships without `order` in Stage 4; Stage 8 adds it
  via `AddField` once `orders.Order` exists, starting nullable as the roadmap already says.
- [Stage 6] Roadmap's Stage 6 goal line says "§11–§18, mobile-first," but `REQUIREMENTS.md` has no
  headings numbered §11–15 or §18 — its actual sections in that range are "§16–17. Filtering and
  sorting" and, further down, "§34–38. Storefront quality requirements" (SEO, social sharing,
  performance, accessibility, mobile), plus §42 (DB indexes) and §44–46 (errors/empty/loading).
  Between them these cover every deliverable Stage 6's own list names, so nothing is actually
  missing — the roadmap's section numbers just don't match the requirements doc's own numbering
  scheme, the same class of drift as the `requirements.md`/`REQUIREMENTS.md` casing mismatch
  already recorded above. Not a blocker: built against the roadmap's explicit deliverable/gate list
  plus §16–17, §34–38, §42, §44–46's actual content. Proposed change: renumber the roadmap's Stage 6
  goal line to cite the sections that actually exist.
- [Stage 8] §24 lists `payment_method` among fields that are "all nullable — §28", but §28 itself
  says "`payment_method` defaults to `whatsapp_pending`" — a field that always has a real default
  is never actually null in practice, and the two sentences are in tension for this one field only
  (every other payment field in the same list genuinely is nullable and unused in MVP). Resolved in
  favour of §28's more specific instruction: `payment_method` is `CharField(default="whatsapp_pending")`,
  not nullable. Proposed change: correct §24's grouping to exclude `payment_method` from the
  "all nullable" list, or correct §28 if a nullable `payment_method` was actually intended.
- [Stage 8] §29 describes derived `total_orders`/`total_spent`/`last_order_at` on `Customer` and a
  customer-profile-with-order-history page, but no roadmap stage — checked end to end — ever
  assigns a page to build that profile view (same gap class as Stage 1's Django-admin-mount-path
  question: a real product surface with no stage owning it). Not built speculatively this stage;
  `Customer` itself ships with just the fields explicitly named (`name`, `phone`,
  `whatsapp_number`, `email`). Proposed change: add an explicit "Customers" deliverable to some
  stage (Stage 10's order-management work is the most natural fit, since it already builds portal
  order list/detail UI) rather than leaving it unassigned. **Not resolved by Stage 10** — that
  stage's roadmap entry doesn't list a customer-profile page among its own deliverables/gates, so
  none was built; still open.

---

- [Maintenance 2026-10-13] §0 C2 / CLAUDE.md "REST API: None" — the spec strikes any REST API layer
  ("no consumer exists"). The owner explicitly requested the Noor integration, which is a real
  consumer: four read endpoints and a small sync API, implemented as plain Django JSON views (no
  DRF). Proposed change: amend C2 to "no REST API layer *for the storefront*; `noor/` exposes a
  fixed, documented JSON surface for the Noor app" and add `noor` to the CLAUDE.md app list.
- [Maintenance 2026-10-13] `core.models.RateLimitScope` — a new surface needs a new enum member,
  which generates a `core` migration (choices are migration state). `noor` avoids that by passing
  the scope string `"kiosk_sync"` through a cast. Proposed change: add `KIOSK_SYNC` to the enum the
  next time `core` is migrated for another reason, then drop the cast in `noor/config.py`.

## Open questions

Questions that did not block progress but need an answer eventually.

```
- [Stage N] <question> — <what was assumed in the meantime>
```

- [Stage 1] Django's built-in admin mount path — neither spec file says where `django.contrib.
  admin` should live (only that the *custom* merchant portal is `/admin-portal/`, §1). Mounted it
  at `/django-admin/` to avoid any visual/URL confusion with the portal once Stage 3 builds it out.
  Assumed in the meantime: Django admin stays a thin StoreSettings-only surface (and whatever
  else warrants it) rather than becoming the merchant's primary interface — the portal is.
- [Stage 2] **Resolved for `portal.product_forms.ProductForm` specifically (Stage 3, this pass) —
  still open for any other caller.** `catalog.services.create_product()` calls `Product.save()`,
  which runs `self.clean()` but never `validate_unique()` — a duplicate explicit `slug` (or any
  other `unique=True` field) surfaces as a raw Postgres `IntegrityError`, not a Django
  `ValidationError`. This doesn't affect `ProductForm`: `slug` is excluded from
  `ProductForm.Meta.fields` entirely (it's auto-generated in `Product.save()`), and
  `core/slugs.py`'s `unique_slugify()` already appends `-2`, `-3`, ... on collision rather than
  raising — read directly, not assumed. Still applies to any future caller that passes an explicit
  `slug` value (a management command, a CSV import row with a pre-set slug) — that caller would
  still need its own `validate_unique()`/uniqueness pre-check.
- [Stage 3] `accounts.apps._sync_staff_group` reasserts the exact same fixed permission set on
  every `post_migrate` (a real `migrate` *and* a `flush`), which means it also reverts any manual
  permission edit made through `/django-admin/auth/group/` on the Staff group. Full diagnosis and
  the Stage 17 implication are in this file's Stage 3 notes, above. Assumed in the meantime:
  nobody hand-edits this group before Stage 17 replaces the sync mechanism.
- [Stage 2] `catalog.services._generate_unique_sku()` (and `core.slugs.unique_slugify()`) have a
  check-then-create race: `filter(...).exists()` then `create()`, two statements, no locking
  between them. Two concurrent product creations can pick the same candidate SKU/slug; the
  `unique=True` constraint still catches it as an `IntegrityError` (no silent duplicate), so the
  failure mode is safe, just not graceful. Assumed in the meantime: acceptable for a single-
  merchant admin-driven catalog where concurrent creates are rare. Stage 4 establishes
  `select_for_update()` discipline for real concurrency (stock reservations) — revisit whether
  the same pattern is worth applying here at that point, rather than fixing it in isolation now.
- [Stage 4] Stage 3's `ProductVariantForm` still edits `stock_quantity` directly (a roadmap-mandated
  field on that formset), bypassing `inventory.services.adjust()` and writing no
  `InventoryAdjustment` audit row. Full reasoning in this file's Stage 4 notes, above. Assumed in
  the meantime: acceptable, matching how this codebase already treats Django admin bypassing
  service-layer validation elsewhere (a documented gap, not a silent one). Revisit when audit
  completeness needs to be airtight (the future `audit.AuditLog` app, or Stage 17).
- [Stage 7] The PDP's `Add to Cart` button (Stage 6) only ever greys out for `available_quantity <=
  0` — it does not currently account for `is_active`, so a variant deactivated while a customer is
  looking at its PDP still shows "In stock" / an enabled button. The server-side refusal is
  authoritative and already correct (`cart.services.add_item()` checks `is_active` and returns
  `CartMutationError(available_quantity=0)`, rendering "That item is no longer available." on
  click — confirmed live), so this is a UX gap, not a correctness one. Assumed in the meantime:
  acceptable, since the roadmap's Stage 6 gate 4 ("an out-of-stock variant cannot be added ... and
  the PDP says so specifically") only names out-of-stock, not deactivation, and fixing it means
  threading `is_active` into `ProductDetailView`'s `variants_data`/Alpine state — a Stage 6 template
  this stage didn't set out to reopen. Revisit alongside any future PDP work, or Stage 12's quality
  pass.
- [Stage 8] Double-submit at checkout (two rapid clicks, or two tabs, creating two orders from the
  same cart) is not fully solved. `create_order()` locks the `Cart` row at the start of the
  transaction, which serializes two requests that both resolve to the *same, already-existing* Cart
  row — but two requests can still resolve to two different `Cart` rows, or race `Cart` creation
  itself, neither of which the lock touches. The advisor's second review confirmed this explicitly
  (a correction to the original design's claim that the lock solved it). Assumed in the meantime:
  low real-world frequency (checkout is a full-page POST, not a repeatable HTMX action like cart's
  own mutations), and the actual failure mode if it does happen is "two legitimate orders" — not
  data corruption, not overselling (each order still independently re-validates and reserves stock
  under `reserve()`'s own lock). Revisit if it turns out to matter in practice — an idempotency
  token on the checkout form, or disabling the submit button client-side, are the two obvious
  fixes, neither implemented here since neither is spec-required.
- [Stage 10] `EDITABLE_STATUSES` is read as the literal two-status whitelist from §23's operative
  sentence ("While an order is Pending Confirmation or Confirmed, the merchant may...") rather than
  the looser "blocked from Dispatched onward" restatement in the same section — meaning editing is
  refused for `Processing` and `Ready to Dispatch` too, not just `Dispatched` and beyond. Assumed
  in the meantime: the narrower, more literal reading is safer to ship than the more permissive
  one, and easy to widen later (add two statuses to a frozenset) if the intent was actually
  broader. Revisit if a merchant workflow needs to negotiate a discount or quantity change after
  an order has moved into active processing.
- [Stage 10] `orders/status.py`'s `ALLOWED_TRANSITIONS` requires the main pipeline
  (`Confirmed -> Processing -> Ready to Dispatch -> Dispatched`) to proceed strictly in order, with
  no skip-ahead — a merchant who doesn't use "Ready to Dispatch" as a distinct step can't jump
  `Processing -> Dispatched` directly; the attempt is refused with a 400 like any other disallowed
  transition. Requirements doesn't specify either way. Assumed in the meantime: strict sequencing,
  since it's the literal reading of the arrow chain and the safer of two guesses. Revisit if a real
  merchant workflow needs to skip a step.
- [Stage 10] `release_expired_reservations()` (Stage 4's sweeper) still only deletes lapsed
  `StockReservation` rows — it does not transition the owning `Order` to `Expired`, even though
  that status exists specifically for "reservation lapsed" (§23) and Stage 10 now has the
  `transition_status()` machinery that could drive it. A `Pending Confirmation` order whose
  reservation the sweeper releases is left stuck at `Pending Confirmation` with no stock actually
  held, and `Expired` is reachable today only via a merchant manually selecting it in the portal.
  Not wired this stage — the roadmap's Stage 10 deliverables list doesn't mention the sweeper, and
  inventing an automatic order-status side effect on a background job wasn't asked for. Revisit
  either as a small Stage 10 follow-up or explicitly assigned to a future stage.
- [Stage 11] **Resolved by Stage 13.** `orders.tracking.client_ip()` (now delegating to
  `core.ratelimit.client_ip()`) reads only `REMOTE_ADDR` by default — it does not honour
  `X-Forwarded-For` or any other proxy header. Behind this project's actual front door (Caddy,
  per CLAUDE.md), every request in production will arrive from Caddy's own address unless Caddy is
  explicitly configured to forward the real client IP and Django is explicitly configured to trust
  it, which hasn't happened yet (that's Stage 13 hardening's job). Until then, the rate limiter in
  production would see one IP (Caddy's) for every visitor, either rate-limiting all customers
  together or none of them meaningfully. Assumed in the meantime: fine for dev/test, where
  `REMOTE_ADDR` is the real client; must be revisited as part of Stage 13's own deployment
  configuration, not silently assumed to already work. **Stage 13:** `TRUST_X_FORWARDED_FOR`
  (`config/settings/prod.py`, `True` only there) makes `client_ip()` honour the last hop of
  `X-Forwarded-For`, safe specifically because `deploy/Caddyfile` binds gunicorn to a unix socket
  Caddy alone reaches — a single trusted hop. Tested in `core/tests/test_ratelimit.py`.
- [Stage 11] The public status timeline never renders `OrderStatusEvent.note`, including the
  friendly "Order placed by customer." text `create_order()` itself writes into the very first
  event — a blanket exclusion (see the Stage 11 Notes above for why) that trades away a small
  amount of nice copy for not having to auto-classify which merchant-entered notes are
  customer-safe. Revisit if a curated, explicitly-customer-facing note field is ever wanted
  alongside the existing merchant-only one — a real feature, not a bug fix.
- [Stage 12] `ProductSlugRedirect` covers `Product` only, not `Category`, matching gate 3's literal
  wording ("changing a product's slug"). `Category.save()` regenerates its slug on a name change
  the same way `Product.save()` did before this stage, with no redirect captured — a category
  rename today 404s its old URL with no 301. Assumed in the meantime: acceptable since no gate
  names `Category`; revisit if category URLs turn out to get external links/bookmarks the way
  product URLs do.
- [Stage 12] `AriaDescribedByMixin`/`StyledFieldMixin` (this stage's `core/forms.py`) were applied
  to `CheckoutForm`, `OrderTrackingForm`, and `_StyledModelForm` (portal's main product/order/
  category forms) but not to portal's ad-hoc quick-action forms (`portal/order_forms.py`'s
  quantity/price/add-line forms), which remain plain `forms.Form` with no styling or
  `aria-describedby` wiring. Assumed in the meantime: acceptable since those forms render inline
  within an already-authenticated merchant's own portal, not the accessibility gate's actual scope
  (PDP/checkout, both customer-facing). Revisit if a future portal accessibility pass widens scope
  to merchant-side forms.

---

## Human tasks

Work only the human can do: real-device testing, credentials, hosting, domains, business
decisions. Not blockers unless a stage's acceptance gate depends on one.

```
- [ ] Measure the real wa.me payload ceiling on Android Chrome, iOS Safari, and WhatsApp Web;
      record in docs/whatsapp-limits.md and set WHATSAPP_MESSAGE_MAX_CHARS (stage 9)
- [ ] Visually confirm the order confirmation page (stage 9) with JavaScript actually disabled in
      a real browser. What's already verified without this: the Django test client (which never
      executes JavaScript) asserts the order number, the full WhatsApp message text, and the
      wa.me link are all present in the server-rendered HTML; a same-origin fetch() against the
      live dev server confirmed the same thing against real server output before any script runs.
      What's not verified: the actual rendered appearance/usability with a real browser's JS
      engine switched off — the Chrome extension this agent's browser automation runs through
      cannot reach chrome://settings or DevTools to toggle that (a capability limit, confirmed by
      trying three approaches before giving up, not skipped)
- [ ] Merchant's real WhatsApp Business number for store settings
- [ ] Decide whether existing product data needs migrating — affects whether CSV import (stage 16)
      moves earlier
- [ ] Validate a live product page's JSON-LD against Google's Rich Results Test and schema.org's
      own validator (stage 12) — needs a publicly reachable URL this dev environment doesn't have.
      What's already verified without this: a thorough structural check against schema.org's own
      documented Product/Offer/BreadcrumbList requirements, for a product with and without a price
      range, including a real JSON round-trip through this project's escaping filter (see the
      Stage 12 log entry). What's not verified: acceptance by the actual external validators.
- [ ] Provide real Cloudflare R2 credentials (stage 13) — confirmed empty in .env before this stage
      started. What's already verified without them: core/backup.py's R2 upload/retention/mirror
      logic against MagicMock(spec=S3Boto3Storage) (13 tests, core/tests/test_backup.py); the
      dump/restore/verify cycle itself against real local Postgres (see the Stage 13 log entry for
      the actual commands and output). What's not verified: an actual dump or media object landing
      in a real R2 bucket.
- [ ] Provision a real server + domain and deploy per docs/deploy.md (stage 13) — deploy/Caddyfile's
      domain is the literal placeholder "example.com"; nothing has been deployed anywhere.
- [ ] Provide real SMTP credentials for ADMINS/EMAIL_* (stage 13) — the mail_admins error-monitoring
      hook is wired and proven to redact customer PII correctly (see the Stage 13 log entry), but
      with no real SMTP host configured it currently sends nothing.
- [ ] Run the restore drill (docs/deploy.md §8) against the real production backup at least once,
      per §55's explicit wording — the local proof this stage produced (real commands, real
      checksums, see the Stage 13 log entry) is necessary but §55 asks for it against the thing
      that actually ships.
- [ ] Deploy the Noor integration (2026-10-13 maintenance entry): follow "Deploying to the live
      VPS" in docs/noor-integration.md — back up and verify the database, set a real
      `SCENT_SYNC_TOKEN` (≥ 32 chars) in the server's `.env`, `migrate noor`, reload only
      `scentandstyle.service`, smoke-test, and give Noor's team the token over a private channel.
- [ ] POS sync go-live (branch `pos-sync`, `docs/pos-sync.md`): deploy with a verified backup, set a
      real `SCENT_POS_TOKEN` (different from `SCENT_SYNC_TOKEN`), upload the POS product CSV, map
      products, **review the web-order cut-off**, then point the POS at `/api/pos/sync/`. Decide how
      staff record web orders in the POS and who acknowledges them.
- [ ] Once `https://scentiq.scentandstyle.pk` is live: set `NOOR_PUBLIC_LINKS=true` in the server's
      `.env` and send `scentandstyle.service` a HUP (no ExecReload; see docs/pos-sync.md) to show the
      "Ask ScentIQ" and "Find similar" buttons.
```

---

## Blockers

Only populated when execution has actually stopped. Each entry states what was tried, why it
failed, and precisely what is needed to unblock. Clear the entry when resolved.

```
- [Stage N] <blocker> — tried: <what> — need: <what exactly>
```

## Product detail page follow-up (2026-10-09)

- Replaced the customer-facing trending rail label with “You may also like”; recommendations now
  show up to five products, preferring curated/recent sellers and then matching category/brand.
- Added centered shipping/payment guidance below the add-to-cart controls and bottom links to Home
  and All Products. Merchant approved the checkout copy as written.
- Pushed the feature and CI fixes to GitHub `main`; CI passed on commit `f0c1355`.
- Deployed `f0c1355` to `scentandstyle.pk` on 2026-10-09. CSS rebuilt, Django checks/migrations
  completed (no migrations pending), static files collected, and the production service restarted.
  The home page, product list, and product detail page returned HTTP 200 over HTTPS; the detail
  page's new copy and navigation were also confirmed in the live response.
- Deployment caveats: `check --deploy` reported four HTTPS/cookie security warnings that remain
  follow-up work. A database dump was saved on the VPS, but its optional R2 upload was skipped.
  Existing server-side changes were preserved in a named Git stash.

### 2026-10-09 — storefront UX pass (readability, checkout clarity)

- Owner reported the confirmation page's order number and total were unreadable. Cause: `text-sf-cream`
  (`#F0E6DB`, a background sand tone) used as text on the `#FFF7EE` page. Replaced with `text-sf-fg` on
  confirmation, tracking, cart line totals, and search-suggestion prices.
- Defined storefront tokens templates used but `tailwind.config.js` never declared, so they compiled to
  nothing: `sf-whatsapp` (confirmation CTA had no background), `sf-danger` (checkout/cart errors and
  "Out of stock" had no color), `sf-ok`, `sf-surface-raised`. Danger/ok use darker shades readable on cream.
- PDP price now uses the shared `money` formatter (`Rs. 16,000.00`, was `Rs. 16000.00`) and is
  server-rendered. "Tap to enlarge" overlay given a dark pill so it reads on dark photos.
- Cart drawer no longer shows the internal SKU for attribute-less variants; `cart_lines` prefetches
  variant attributes so the label stays query-flat.
- Merchant-approved shipping/payment copy extracted to `storefront/_shipping_payment_info.html` and also
  shown on checkout above "Place order". Confirmation gains a three-step "What happens next" built from
  the same approved facts (needs owner sign-off on wording).
- Floating WhatsApp button suppressed on checkout and confirmation (`whatsapp_fab` block): on phones it
  covered "Place order" and the totals.
- Scroll reveal brought back to `docs/design.md` motion spec: 700ms (was 1400ms), 80ms stagger counted
  per sibling group and capped (was page-wide, delaying lower home-page cards by ~2.4s). Reveal JS is
  now cache-busted with `static_asset_version`.
- Not changed, recorded for the owner: gold `#D8A448` eyebrow/link text measures ~2.1:1 on cream, below
  WCAG AA for small text. It is the canonical brand gold, so darkening it is a brand decision.
- Gate: ruff, format, mypy, `makemigrations --check` clean; pytest 647 passed, 98% coverage; the four
  known local-only `store/tests` StoreSettings cache failures remain (fail in isolation, untouched).
- Pushed by the owner; CI run `37957860824` passed on `d4dac55`. The owner ran the deploy on the VPS
  (auto-mode blocked Claude from deploying): backup `ecommerce_20261009_162018.dump` (R2 upload skipped),
  fast-forward to `d4dac55`, CSS rebuilt, no planned migrations, `check` clean, 3 static files collected,
  `scentandstyle.service` active. Live check on a 390px viewport: PDP price `Rs. 16,000.00`, versioned
  `app.css`/reveal JS served, reveal 0.7s, `.bg-sf-whatsapp` present, checkout shows payment info with
  no floating WhatsApp button, home still has it. No test order was placed on production.

### 2026-10-09 — production settings and scheduled-job audit

- The four `check --deploy` HTTPS/cookie warnings were a false alarm: `manage.py` defaults to
  `config.settings.dev` and the VPS `.env` has no `DJANGO_SETTINGS_MODULE`, so the check ran under dev
  settings. Gunicorn uses `config/wsgi.py` → `config.settings.prod`. Under prod settings
  `check --deploy` reports no issues; live responses carry HSTS (1y, preload), nosniff, DENY,
  same-origin referrer, HTTP→HTTPS 308, and `Secure` cookies.
- Human task: root has no crontab and no store timers, so neither docs/deploy.md §7 job runs.
  Customer availability is unaffected (it counts only unexpired reservations), but expired rows are
  never swept and there is no nightly backup. Any server-side `manage.py` command must set
  `DJANGO_SETTINGS_MODULE=config.settings.prod`. Claude was blocked from installing the crontab.
- Copied backup `ecommerce_20261009_162018.dump` off the VPS to the owner's machine (outside the repo);
  SHA-256 matched the server copy.

### 2026-10-14 — POS mapping page: better suggestions and bulk actions (local only)

- **Matching** (`possync/matching.py`): gift sets only match gift sets (hard gate, both directions);
  spacing and spelling are ignored in names ("Nightout" = "Night Out", "9pm" = "9 PM", "Al Majeed" =
  "Al Majed"); a brand repeated at the start of the POS name is stripped (display and scoring); both
  sizes travel on each `Suggestion` and the row shows a red "Size differs: POS says 100ml, website
  says 50ml" warning. Scores are unchanged apart from these rules.
- **Bulk review** (`/admin-portal/pos/bulk-review/`): GET previews every unmapped POS row whose best
  match scores ≥ 0.90 (`BULK_CONFIRM_MIN_SCORE`) with both prices; POST maps only the ticked pairs.
  Rows with a tie at the threshold, a size mismatch, or a variant proposed by two POS rows are left
  out and counted, so they stay a one-by-one decision. Boxes start unticked; "Tick all" is a GET link.
- **Bulk "not sold online"**: row checkboxes (attached with `form=`, no nested forms), one submit.
  Categories containing watch / sunglass / eyewear / accessor are hinted, and "Tick the N suggested"
  is a link — never applied automatically. Keywords live in `possync/config.py`.
- Performance: tokenisation and similarity ratios memoised, exact words matched before fuzzy, and a
  brand-based upper bound skips hopeless candidates. 400 POS rows × 400 variants: 66 s → 1.9 s.
- No migration, no settings change, nothing deployed or pushed.
- Gate: ruff, format, mypy (possync), `makemigrations --check`, `manage.py check` clean; pytest 1002
  passed, 97% coverage; the same four local-only `store/tests` StoreSettings failures (fail in
  isolation, untouched).
- Not done / for the owner: `box` is not in the not-online keyword list (gift boxes may be sold
  online); Tailwind CSS was not rebuilt, so run the CSS build before deploying if the new
  checkbox/warning classes are not already in `app.css`.

### 2026-10-14 — Order on request, WhatsApp number fix, stricter bulk review (local only)

- **WhatsApp links** (`notifications/whatsapp/channel.py`): the store number is saved as
  `0334 1172222`, so the live link was `wa.me/03341172222` (no country code) and may not open a
  chat. `build_url` now converts a recognisable Pakistani mobile (`03…`, `3…`, `+92…`, `92…`) to
  `92…` via `core.phone.normalize_pk_mobile`; any other number is passed digits-only as before. This
  fixes the contact link, the checkout hand-off and the portal status links in one place.
  **Owner: tap the WhatsApp button on the live shop from a phone before and after deploy.**
- **Order on request (D-079 in the app repo)**: a perfume with nothing available is no longer a
  dead end. New `StoreSettings.order_lead_days_default` (default 1) and nullable
  `ProductVariant.order_lead_days` (e.g. 7 for short-supply items; editable on the variant form and,
  for the default, in the Django admin). Product page: when `available_quantity <= 0` it shows "Not
  on the shelf right now — we can order it for you. Usually N day(s); we confirm the exact day on
  WhatsApp." and an "Order on request on WhatsApp" button (pre-filled with product, size, lead time
  and link). Nothing is added to the cart, reserved or charged; the cart gate is untouched. With no
  WhatsApp number configured the old "unavailable" text stays. Built in
  `notifications/whatsapp/order_request.py` + `message_builder.build_order_request_message`.
- **Feeds**: `catalog.json` and `products.json` gain `orderLeadDays` (variant override, else store
  default). `inStock` is unchanged and stock counts are still never public.
- **Bulk review**: rows where either the POS size or the website size is unknown are now left out
  (`Suggestion.size_unknown`) so a 50 ml bottle cannot be bulk-confirmed against a variant whose size
  cannot be read; they stay on the one-by-one page and are counted as left out.
- Migrations: `catalog/0014_order_on_request`, `store/0007_order_on_request` (two nullable/default
  columns, no data change). Deploy: migrate, then HUP.
- Gate: ruff, format, mypy, `makemigrations --check`, `manage.py check` clean; pytest 1016 passed,
  97% coverage on a freshly created test DB (`--create-db`). Note: with `--reuse-db` a stale test DB
  fails with "Save with update_fields did not affect any rows"; the four `store/tests` failures
  recorded above were that, and pass on a fresh DB. Tailwind builds cleanly; `static/css/app.css` is
  gitignored and is built on the server (`docs/pos-sync.md`).
- Proposed (not applied): show "On request" instead of a red "Out of stock" on listing cards and in
  the portal inventory list — see the prompt in the app repo; not part of this change.

### 2026-10-14 (evening) — POS mapping: guided steps, size-unknown rows back in the bulk review

Found on the LIVE data after the first deploy: only 2 of 163 website variants state a size anywhere
in their label or SKU, so the stricter "leave out unknown sizes" rule from earlier today hid **every**
one of the 104 clear-cut matches (56 with no size on either side, 48 where only the POS states one).
Owner decided (2026-10-14): include them and make the size visible. This **replaces** the earlier
bulk-review rule (and its test `test_review_leaves_out_a_row_when_either_size_is_unknown`, now
`test_review_includes_rows_whose_size_is_not_stated_and_says_so`); a known, different size is still
never proposed.

- `possync.services.bulk_match_proposals`: only a known size mismatch / tie / duplicate leaves a row
  out. `BulkProposal.size_note` ("POS: 100ml · website: not stated" / "No size stated on either
  side") and `.check_size` (POS size other than `USUAL_BOTTLE_ML` = 100 while the website states
  none). Rows are never pre-ticked.
- New page **Hide watches, sunglasses and accessories** (`possync:not_online_review`,
  `hide-non-perfume/`): every unlinked, still-online POS row whose category matches the keyword list,
  all ticked, one button posting to the existing bulk "not sold online" action. GET changes nothing.
- Mapping page: a "Do it in this order" panel (upload → hide → confirm clear matches → decide the
  rest → price differences) with live counts and a button per step, and a hint on the Mapped / Not
  online / All lists that the tick boxes only exist on **Unmapped** (that was why the bulk buttons
  "were missing").
- No migration. Counts on real data (local copy of the live catalogue): 104 clear matches, 11 with
  "check size", 134 watches/sunglasses to hide.
- Gate: ruff, format, mypy, `makemigrations --check` clean; pytest 1024 passed, 97% coverage on a
  fresh DB (`--create-db`). New Tailwind utility classes are not expected, but rebuild + copy
  `static/css/app.css` as before.

### 2026-10-14 (night) — POS mapping: "probable matches" tier, junk suggestions hidden, price-gap warning

After the first 102 clear matches were confirmed on the live site, the remaining 173 were mostly POS
items that are not on the website at all, plus ~20 real pairs whose names differ by a word or two
(POS "Club Bling" vs website "Club de Nuit Bling"; "Pride Eternal Oud" vs "Eternal Oud").

- `possync.services.probable_match_proposals()` + `bulk-review/?level=probable`: best candidate scores
  0.70–0.89 and beats the runner-up by 0.05; ties, size mismatches and a variant proposed twice are left
  out (one POS SKU maps to one variant, so e.g. one "Ibraq Tobacco 100ml" for nine web flavours ties).
  Same page, nothing pre-ticked. `BulkProposal.same_price` (green hint) and `.price_gap` (>25 %
  apart: red "Price differs a lot", e.g. a body spray vs a perfume) are evidence cues only.
- Mapping page no longer shows suggestions below 0.50 unless they carry a size warning
  (`SUGGESTION_DISPLAY_MIN_SCORE`); at 0.35 a body spray was being offered a perfume with a Map button.
- The steps panel links to the probable list when it has rows.
- Known traps the owner must read (they pass the score test): Blue vs Black, Body Spray vs perfume.
- No migration. Gate: ruff, format, mypy clean; pytest 1030 passed, 97% coverage on a fresh DB.
