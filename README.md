<div align="center">

<br/>

<img src="https://img.shields.io/badge/-%F0%9F%9B%92%20MY%20SUPERMARKET-7f1d1d?style=for-the-badge&labelColor=991b1b&color=b91c1c&logoColor=white" alt="MySupermarket" height="52"/>

<h3>Full-Stack E-Commerce &amp; POS Platform</h3>

<p>
  One Django app that runs the in-store register <strong>and</strong> the online shop on the same inventory,<br/>
  with end-to-end idempotent checkout, customer analytics and a role-aware AI assistant.
</p>

[![Live Demo](https://img.shields.io/badge/🌐_Live_Demo-my--supermarket--6l71.onrender.com-b91c1c?style=for-the-badge&labelColor=7f1d1d)](https://my-supermarket-6l71.onrender.com)

[![CI](https://github.com/Kadir011/Sistema-de-Ventas-Supermercado/actions/workflows/ci.yml/badge.svg)](https://github.com/Kadir011/Sistema-de-Ventas-Supermercado/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white&labelColor=0d1117)](https://python.org/)
[![Django](https://img.shields.io/badge/Django-5.2_LTS-092E20?style=flat-square&logo=django&logoColor=white&labelColor=0d1117)](https://djangoproject.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-3ECF8E?style=flat-square&logo=supabase&logoColor=white&labelColor=0d1117)](https://supabase.com/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.x-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white&labelColor=0d1117)](https://tailwindcss.com/)
[![Gemini AI](https://img.shields.io/badge/Gemini-Flash-4285F4?style=flat-square&logo=google&logoColor=white&labelColor=0d1117)](https://ai.google.dev/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white&labelColor=0d1117)](https://docker.com/)

![Tests](https://img.shields.io/badge/tests-34_passing-22c55e?style=flat-square&labelColor=0d1117)
![pip-audit](https://img.shields.io/badge/pip--audit-0_known_vulns-22c55e?style=flat-square&labelColor=0d1117)
![SOLID](https://img.shields.io/badge/SOLID-6366f1?style=flat-square&labelColor=0d1117)
![Patterns](https://img.shields.io/badge/Strategy_·_Singleton_·_Builder-f59e0b?style=flat-square&labelColor=0d1117)
![Idempotency](https://img.shields.io/badge/End--to--end_idempotency-0ea5e9?style=flat-square&labelColor=0d1117)

</div>

---

## Overview

Small supermarkets that sell both in-store and online usually stitch together two systems — a POS for the register and a bolted-on web shop — that don't share stock or customer data in real time. The result is overselling, inconsistent prices and no single source of truth.

**MySupermarket** runs both channels from one database: the same product, stock and pricing logic powers the register and the storefront. On top of that it solves problems most tutorials skip:

| | What | How |
|---|---|---|
| 🧾 | A double-clicked **Pay** never creates two sales | UUID idempotency key with a `UNIQUE` constraint — enforced by the database, not the UI |
| 📦 | Concurrent buyers never push stock below zero | `select_for_update()` row locks + atomic `F()` updates + `CHECK (stock >= 0)` |
| 🏷️ | Personal discounts expire on their own | `Customer.has_active_discount()` is the single source of truth |
| 🤖 | The assistant knows live inventory, not a static FAQ | Role-specific context built per request (admin / customer / guest) |
| 📈 | The store knows who is about to churn and what to restock | RFM segmentation, market-basket analysis and repurchase reminders |
| 🔒 | Security is tested, not assumed | Server-side controls covered by unit tests and a CI pipeline that blocks vulnerable dependencies |

<details>
<summary><strong>📑 Table of contents</strong></summary>

- [Overview](#overview)
- [🌐 Live demo](#-live-demo)
- [✨ Features](#-features)
- [🏗️ Architecture](#️-architecture)
- [🧠 Engineering decisions](#-engineering-decisions)
  - [SOLID in practice](#solid-in-practice)
  - [Design patterns](#design-patterns)
  - [Idempotency and concurrency](#idempotency-and-concurrency)
  - [Discounts with expiry](#discounts-with-expiry)
  - [Role-aware AI assistant](#role-aware-ai-assistant)
- [📈 Customer analytics](#-customer-analytics)
- [🔒 Security](#-security)
- [🗄️ Data model](#️-data-model)
- [🧰 Tech stack](#-tech-stack)
- [🚀 Getting started](#-getting-started)
  - [Local setup](#local-setup)
  - [Docker](#docker)
  - [Environment variables](#environment-variables)
  - [Management commands](#management-commands)
- [✅ Testing and CI](#-testing-and-ci)
- [☁️ Deployment](#️-deployment)
- [📁 Project structure](#-project-structure)
- [🎨 Frontend notes](#-frontend-notes)
- [📝 Changelog](#-changelog)
  - [v1.5.0 — Security audit and platform upgrade](#v150--security-audit-and-platform-upgrade)
- [👤 Developer](#-developer)

</details>

---

## 🌐 Live demo

> Hosted on **Render** · PostgreSQL on **Supabase** · media on **Supabase Storage (S3)** · static files via **WhiteNoise**

**[my-supermarket-6l71.onrender.com](https://my-supermarket-6l71.onrender.com)** — the free tier sleeps when idle, so the first request can take ~30 s.

| Path | Who | Description |
|---|---|---|
| `/` | Everyone | Public homepage |
| `/security/login/` · `/security/register/` | Everyone | Login (customer / admin tabs) and sign-up |
| `/tienda/` | Everyone | Storefront with filters and search |
| `/carrito/` → `/carrito/checkout/` | Customer | Cart and checkout |
| `/scan_barcode/` | Logged-in users | EAN-13 camera scanner |
| `/admin/menu/` | Admin | Admin dashboard |
| `/admin/reportes/` | Admin | Reports and Excel export |

---

## ✨ Features

| Module | For | Highlights |
|---|---|---|
| 🛒 **Storefront** | Customers | Category / brand / text filters · cart with live stock validation · invoice type (*Consumidor Final* or personal data) · automatic discounts · cash, card and transfer flows · order history with PDF invoices |
| ⚙️ **Admin panel** | Staff | CRUD for products, categories, brands, customers, sellers and users · POS-style sale registry · sale detail modal · PDF invoices with masked card/account numbers · 24 h sales badge |
| 📊 **Reports** | Staff | Revenue, sales count, average ticket and discounts · daily revenue chart · payment-method split · top 15 products · revenue by category · top sellers and customers · 5-sheet Excel export with the same filters |
| 📈 **Customer analytics** | Staff | RFM segments with discount suggestions · "bought together" product affinities · repurchase predictions and reminders → [details](#-customer-analytics) |
| 🤖 **AI assistant** | Everyone | Gemini Flash with role-specific live context · web widget with per-user history · WhatsApp channel through Meta's Cloud API |
| 📷 **EAN-13 scanner** | Logged-in users | QuaggaJS camera reader · 3-vote consensus before accepting a code · check-digit validation · Safari iOS and Firefox fallbacks |
| 👤 **Profiles** | Everyone | Edit personal data, avatar (validated upload) and password |
| ⚖️ **Legal pages** | Everyone | Privacy policy, terms of service, data deletion and refund policy |

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Client["🌐 Browser"]
        UI["Django templates · Tailwind CSS<br/>JS ES6+ · Chart.js · QuaggaJS"]
    end

    subgraph App["🐍 Django 5.2 — Render · Gunicorn · WhiteNoise"]
        direction TB
        MW["Middleware<br/>CSRF · sessions · auth · rate limiting"]
        V["Thin views<br/>shop · cart · sales · reports · chatbot · webhook"]
        S["Service layer<br/>CheckoutService · PaymentProcessor · IdempotencyService<br/>ChatContextDirector · AIClient · analytics services"]
        M["ORM models<br/>CHECK and UNIQUE constraints"]
        MW --> V --> S --> M
    end

    subgraph Ext["☁️ External services"]
        DB[("PostgreSQL<br/>Supabase · Session Pooler")]
        ST[("Supabase Storage<br/>S3-compatible media")]
        AI["Google Gemini API"]
        WA["WhatsApp Cloud API"]
        MAIL["Gmail SMTP"]
    end

    UI -- "HTTPS" --> MW
    M --> DB
    S -- "images" --> ST
    S -- "prompts" --> AI
    S -- "messages" --> WA
    V -- "contact form" --> MAIL
    WA -- "signed webhook" --> MW
```

Views stay thin: they parse the request, call a service and render. Business rules — totals, discounts, payment handling, idempotency and AI context — live in `core/super/services/`, where they can be tested without HTTP.

---

## 🧠 Engineering decisions

### SOLID in practice

| Principle | Where | What it prevents |
|---|---|---|
| **S** — Single responsibility | `CheckoutService`, the context builders, `ChatContextDirector` | 200-line views mixing HTTP handling with business rules |
| **O** — Open/closed | `PaymentProcessor` + `PAYMENT_PROCESSORS` registry | Editing checkout code to add a payment method |
| **L** — Liskov substitution | `CashPaymentProcessor`, `CardPaymentProcessor`, `TransferPaymentProcessor` | Runtime surprises when swapping processors |
| **I** — Interface segregation | `AIClient` exposes only `generate()` | Clients forced to implement methods they don't need |
| **D** — Dependency inversion | `ChatbotProxyView` depends on `AIClient`, not on `GeminiAIClient` | Rewriting the view to change AI provider |

### Design patterns

```mermaid
classDiagram
    direction LR
    class PaymentProcessor {
        <<abstract>>
        +calculate_received_and_change(total, post_data)
    }
    class CashPaymentProcessor
    class CardPaymentProcessor
    class TransferPaymentProcessor
    PaymentProcessor <|-- CashPaymentProcessor
    PaymentProcessor <|-- CardPaymentProcessor
    PaymentProcessor <|-- TransferPaymentProcessor

    class AIClient {
        <<abstract>>
        +generate(system_prompt, history, user_message)
    }
    class GeminiAIClient {
        retries with exponential backoff
    }
    AIClient <|-- GeminiAIClient

    class ChatContextDirector {
        +build_for_role(role, user)
    }
    class StoreContextBuilder
    class SalesContextBuilder
    class CustomerContextBuilder
    ChatContextDirector o-- StoreContextBuilder
    ChatContextDirector o-- SalesContextBuilder
    ChatContextDirector o-- CustomerContextBuilder

    class IdempotencyService {
        <<singleton>>
        +find_existing(key)
    }
```

| Pattern | Where | Why it earns its place |
|---|---|---|
| **Strategy** | `payment_processors.py` | A new payment method is one class plus one registry line; checkout never changes |
| **Singleton** | `idempotency_service.py` | One shared instance with the same UUID parsing and lookup logic everywhere |
| **Builder / Director** | `chat_context.py` | The AI payload differs completely by role; the view only calls `build_for_role()` |
| **Dependency inversion** | `ai_client.py` | Swapping Gemini for another provider means writing one new `AIClient` subclass |

```python
# Strategy: adding a payment method is one class and one registration
class WalletPaymentProcessor(PaymentProcessor):
    def calculate_received_and_change(self, total, post_data):
        return total, Decimal('0.00')

PAYMENT_PROCESSORS['billetera electrónica'] = WalletPaymentProcessor()
```

### Idempotency and concurrency

**The problem:** a customer double-clicks **Pay**. Two POST requests arrive milliseconds apart, both read the same cart and both pass validation. Without protection you get two sales, double stock deduction and two invoices.

**The fix is defense in depth — every layer helps, the database guarantees:**

```mermaid
sequenceDiagram
    autonumber
    actor C as Customer
    participant B as Browser
    participant V as CheckoutView
    participant I as IdempotencyService
    participant S as CheckoutService
    participant DB as PostgreSQL

    C->>B: Open checkout
    B->>V: GET /carrito/checkout/
    V-->>B: Form + hidden idempotency_key (UUID)
    C->>B: Click "Pay" (twice)
    Note over B: Button disabled after the first click
    B->>V: POST with idempotency_key
    V->>I: find_existing(key)
    alt Sale with this key already exists
        I-->>V: existing sale
        V-->>B: Redirect to that order (no new sale)
    else New key
        V->>S: validate cart, totals and discount
        S->>DB: BEGIN · SELECT … FOR UPDATE on products
        S->>DB: INSERT sale (UNIQUE idempotency_key)
        S->>DB: UPDATE stock = stock - qty
        DB-->>S: COMMIT
        Note over DB: A racing duplicate fails with<br/>IntegrityError and is redirected
        V-->>B: Redirect to the new order
    end
```

Cart updates avoid read-modify-write races with a single atomic `UPDATE`:

```python
# Instead of: item.quantity += 1; item.save()
CartItem.objects.filter(pk=cart_item.pk).update(quantity=F('quantity') + 1)
```

Stock is locked for the duration of the sale transaction:

```python
with transaction.atomic():
    product = Product.objects.select_for_update().get(pk=product_id)
    Product.objects.filter(pk=product.pk).update(stock=F('stock') - quantity)
```

### Discounts with expiry

Admins assign a `discount_percentage` and a `discount_expiry` per customer. One model method decides whether the discount applies; checkout, the chatbot and the admin list all call it.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> NoDiscount
    NoDiscount --> Active: admin sets % and a future expiry
    Active --> Expired: expiry date passes
    Active --> NoDiscount: admin removes it
    Expired --> Active: admin extends expiry
    Expired --> NoDiscount: admin removes it
    note right of Active
        has_active_discount() is True
        Applied at checkout
    end note
```

| Invoice type | Payment method | Discount applied? |
|---|---|:---:|
| Personal data | Cash or card | ✅ |
| Personal data | Bank transfer | ❌ |
| Consumidor Final | Any | ❌ |
| Any | Expiry date empty or in the past | ❌ |

### Role-aware AI assistant

Each request builds a different system prompt from live data. The role is decided on the server, and the assistant has **no tools**: it can only read the context it is given, never change data.

| Role | What the model receives |
|---|---|
| **Admin** | Full inventory · sales summary (24 h / 7 d / 30 d) · average ticket · top 5 products · low-stock alerts (≤ 5 units) · last 10 transactions |
| **Customer** | Available catalog · their last 5 purchases · active discount (percentage and expiry) · payment methods |
| **Guest** | Catalog totals · payment methods · invitation to register |

Transient Gemini errors are retried with exponential backoff before the user sees an error. The same assistant answers on WhatsApp: Meta's webhook is verified with an HMAC signature, and the sender's phone number selects the context.

---

## 📈 Customer analytics

Three services turn sales history into actions. They run on demand with `python manage.py recalculate_insights`.

```mermaid
flowchart LR
    H[("Sale and SaleDetail<br/>history")] --> R["RFMSegmentationService"]
    H --> MB["MarketBasketService"]
    H --> RP["RepurchasePredictionService"]
    R --> CI[("CustomerInsight<br/>segment")]
    MB --> PA[("ProductAffinity<br/>A → B confidence")]
    RP --> PT[("RepurchasePattern<br/>is_due")]
    CI --> D["Discount suggestions<br/>for at-risk customers"]
    PA --> X["“Bought together”<br/>recommendations"]
    PT --> N["Restock reminders<br/>notify_repurchase_due"]
```

**RFM segmentation** — each customer lands in one segment based on recency and purchase frequency:

| Segment | Rule | Suggested action |
|---|---|---|
| 🏆 Champion | Last purchase ≤ 15 days ago and ≥ 3 purchases in 30 days | Keep them happy |
| 💚 Loyal | Last purchase ≤ 20 days ago and ≥ 1 purchase in 30 days | Keep them engaged |
| ⚠️ At risk | Last purchase 21–45 days ago | Suggested discount: 15 % |
| 💤 Lost | Last purchase more than 45 days ago | Suggested discount: 20 % |
| 🆕 New | No purchases yet | Welcome |

**Market basket** — counts how often two products appear in the same sale. A pair is kept only if it appears together at least **3** times with a confidence of at least **30 %** (*confidence(A→B) = sales with A and B ÷ sales with A*). No machine learning — just co-occurrence, the idea behind "people who bought this also bought…".

**Repurchase prediction** — for each customer and product bought at least **3** times, it computes the average interval between purchases and marks the product as *due* once **90 %** of that interval has passed.

---

## 🔒 Security

The app went through a security audit covering access control, payments, input handling, secrets and dependencies. Each control below runs **on the server** and most are covered by unit tests.

| Area | Control |
|---|---|
| Access control | Admin views check `is_superuser` on the server · carts, orders and invoices are filtered by the logged-in user · customer records can't be taken over by changing an email address |
| Pricing and stock | Prices and totals are always recalculated from the database · quantities must be integers from 1 to 1000 · discounts are validated server-side |
| Payments | Payments are simulated (demo store, clearly labelled at checkout) · only masked card/account numbers are stored |
| Brute force | Login is rate-limited per IP and per account · registration, contact form, chatbot and webhook are rate-limited · the real client IP is read behind Render/Cloudflare |
| CSRF | Every state-changing endpoint requires POST + CSRF token · the only exemption is the WhatsApp webhook, which verifies Meta's HMAC signature instead |
| XSS and injection | Templates auto-escape · AI replies are HTML-escaped before rendering · contact emails escape user input · ORM only, no raw SQL |
| Uploads | Images only (JPG, PNG, WEBP) · max 2 MB · verified by Pillow · stored in S3, never executed |
| Errors | Users see generic messages; details go to the server log |
| Secrets | All keys come from environment variables · `.env` is ignored by Git and Docker · Supabase tables have Row Level Security enabled |
| Dependencies | `pip-audit` runs in CI and fails the build if a known vulnerability appears |

> Found a vulnerability? Please email the developer (see [Developer](#-developer)) instead of opening a public issue.

---

## 🗄️ Data model

**Sales and inventory**

```mermaid
erDiagram
    USER ||--o{ SALE : places
    USER ||--|| CART : owns
    CART ||--o{ CART_ITEM : contains
    PRODUCT ||--o{ CART_ITEM : in
    CATEGORY ||--o{ PRODUCT : groups
    BRAND ||--o{ PRODUCT : makes
    CUSTOMER ||--o{ SALE : billed
    SELLER ||--o{ SALE : registers
    PAYMENT_METHOD ||--o{ SALE : pays
    SALE ||--|{ SALE_DETAIL : has
    PRODUCT ||--o{ SALE_DETAIL : sold

    USER {
        string username
        string email UK
        string user_type
    }
    PRODUCT {
        string name
        decimal price
        int stock
        string barcode UK
        date expiration_date
        bool state
    }
    SALE {
        uuid idempotency_key UK
        datetime sale_date
        decimal subtotal
        decimal iva
        decimal discount
        decimal total
        string card_number_masked
    }
    SALE_DETAIL {
        int quantity
        decimal price
        decimal subtotal
    }
    CUSTOMER {
        string dni UK
        string email UK
        decimal discount_percentage
        date discount_expiry
    }
    CART_ITEM {
        int quantity
    }
```

**Customer analytics**

```mermaid
erDiagram
    CUSTOMER ||--o| CUSTOMER_INSIGHT : segment
    CUSTOMER ||--o{ REPURCHASE_PATTERN : has
    PRODUCT ||--o{ REPURCHASE_PATTERN : tracked
    PRODUCT ||--o{ PRODUCT_AFFINITY : pairs

    CUSTOMER_INSIGHT {
        int recency_days
        int frequency_30d
        decimal avg_ticket
        string segment
    }
    REPURCHASE_PATTERN {
        float avg_interval_days
        date last_purchase_date
        bool is_due
    }
    PRODUCT_AFFINITY {
        int co_occurrence_count
        float confidence
    }
```

**Database constraints** — real PostgreSQL rules, so invalid data is rejected even if application code has a bug:

| Table | Constraint |
|---|---|
| `Product` | `price > 0` · `stock >= 0` · `barcode` unique |
| `Sale` | `subtotal`, `iva`, `discount`, `total` `>= 0` · `idempotency_key` unique |
| `SaleDetail` | `quantity >= 1` · `price >= 0` · `subtotal >= 0` |
| `CartItem` | one row per (`cart`, `product`) |
| `RepurchasePattern` · `ProductAffinity` | one row per (`customer`, `product`) · per (`product_a`, `product_b`) |
| `Customer` · `User` | `dni` and `email` unique |


---

## 🧰 Tech stack

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| Language | Python | 3.12 | Runtime |
| Framework | Django | 5.2 LTS | Web framework |
| Database | PostgreSQL on Supabase | 15+ | Relational data over SSL (Session Pooler) |
| Media | Supabase Storage | S3 API | Product images and avatars (`django-storages` + `boto3`) |
| AI | Google Gemini Flash | `google-genai` | Role-aware assistant |
| Messaging | WhatsApp Cloud API | Meta | Assistant over WhatsApp |
| Static files | WhiteNoise | 6.8 | Static files without a CDN |
| Server | Gunicorn on Render | — | Production hosting (Docker) |
| UI | Tailwind CSS · Chart.js · QuaggaJS | 3.x · — · 0.12 | Styling · charts · barcode scanning |
| Documents | xhtml2pdf · openpyxl | 0.2 · 3.1 | PDF invoices · Excel reports |
| Security | django-ratelimit · pip-audit | 4.1 · — | Rate limiting · dependency auditing |
| CI | GitHub Actions · ruff | — | Checks, tests and audit on every push |

---

## 🚀 Getting started

**Prerequisites:** Python **3.12**, Git and a PostgreSQL database (local PostgreSQL or a free Supabase project). Optional: a Gemini API key, a Gmail App Password and Docker.

### Local setup

```bash
git clone https://github.com/Kadir011/Sistema-de-Ventas-Supermercado.git
cd Sistema-de-Ventas-Supermercado

python -m venv env
source env/Scripts/activate     # Windows (Git Bash)
# env\Scripts\activate          # Windows (CMD / PowerShell)
# source env/bin/activate       # Linux / macOS

pip install -r requirements.txt
cp .env.example .env            # fill in your values (see below)

python manage.py migrate
python manage.py initial_data   # categories, brands and payment methods
python manage.py createsuperuser
python manage.py runserver
```

Open <http://127.0.0.1:8000>. With a local PostgreSQL you can instead run `./setup.sh`, which creates the database, applies migrations and loads the seed data.

> **Windows tip:** if `python3.12` points to an old or broken install, create the virtual environment with the interpreter's full path, or use [`uv`](https://docs.astral.sh/uv/): `uv python install 3.12`.

### Docker

```bash
cp .env.example .env            # the container reads every setting from .env
docker compose up --build
```

`docker-compose.yml` starts **only the web service** — the database is whatever `.env` points to (for example Supabase). On start it runs `collectstatic`, `migrate` and `runserver` on port **8000**.

```bash
docker compose exec web python manage.py initial_data
docker compose exec web python manage.py createsuperuser
docker compose logs -f web      # follow the logs
```

The source folder is mounted as a volume, so code changes apply without rebuilding. Only changes to `requirements.txt` or the `Dockerfile` need `--build`.

### Environment variables

Copy `.env.example` to `.env`. **Never commit `.env`** — it is ignored by Git and Docker.

| Variable | Required | Description |
|---|:---:|---|
| `SECRET_KEY` | ✅ | Django secret key — long and random, different per environment |
| `DEBUG` | ✅ | `True` only for local development; always `False` in production |
| `ALLOWED_HOSTS` | ✅ | Comma-separated hosts, e.g. `localhost,127.0.0.1` or your Render domain |
| `DB_ENGINE` | ✅ | `django.db.backends.postgresql` |
| `DB_DATABASE` · `DB_USERNAME` · `DB_PASSWORD` | ✅ | Database name and credentials |
| `DB_SOCKET` · `DB_PORT` | ✅ | Database host and port |
| `GEMINI_API_KEY` | ⚪ | Enables the AI assistant |
| `EMAIL_HOST_USER` · `EMAIL_HOST_PASSWORD` · `DEFAULT_FROM_EMAIL` | ⚪ | Gmail SMTP for the contact form (use an App Password) |
| `SUPABASE_S3_BUCKET` · `SUPABASE_S3_KEY_ID` · `SUPABASE_S3_SECRET` · `SUPABASE_S3_URL` · `SUPABASE_S3_REGION` | ⚪ | Media storage on Supabase (S3 API) |
| `WHATSAPP_TOKEN` · `WHATSAPP_PHONE_NUMBER_ID` · `WHATSAPP_VERIFY_TOKEN` · `WHATSAPP_APP_SECRET` | ⚪ | WhatsApp channel; the app secret validates webhook signatures |

✅ required · ⚪ optional (the feature is disabled or limited without it)

### Management commands

| Command | What it does |
|---|---|
| `python manage.py initial_data` | Loads categories, brands and payment methods |
| `python manage.py recalculate_insights` | Recomputes RFM segments, repurchase patterns and product affinities |
| `python manage.py notify_repurchase_due` | Sends restock reminders to customers with products due |
| `python manage.py seed_test_sales` | Creates dated test sales to try the analytics (`--help` shows how to remove them) |

---

## ✅ Testing and CI

```bash
python manage.py test core
```

Tests always use a temporary **SQLite** database, so they never touch your real data. The 34 tests cover payment processors and idempotency, access control, server-side pricing and quantity limits, CSRF and POST-only endpoints, rate limiting, upload validation, the contact form, error messages and the WhatsApp webhook signature.

Every push and pull request to `main` runs [GitHub Actions](.github/workflows/ci.yml):

```mermaid
flowchart LR
    P(["push or PR to main"])
    P --> A["Install dependencies"]
    A --> B["Lint and Django checks"]
    B --> C["Run 34 tests"]
    P --> G["pip-audit"]
    C --> M(["Ready to merge"])
    G --> M
```

| Job | Steps |
|---|---|
| **Checks and tests** | Install dependencies + `libcairo` · `ruff` (syntax errors) · `manage.py check` · missing-migration check · `check --deploy` · 34 tests |
| **Dependencies** | `pip-audit` on `requirements.txt` — fails if any known vulnerability is found |

CI uses fake values for every secret: it never connects to Supabase, Gemini or WhatsApp.

---

## ☁️ Deployment

Production runs on **Render** from the `Dockerfile` (`python:3.12-slim-bookworm` + Gunicorn).

| Step | Detail |
|---|---|
| Environment | Set every variable from the [table above](#environment-variables) in Render → *Environment*, with `DEBUG=False` and `ALLOWED_HOSTS` set to your domain |
| Database | Supabase Postgres through the **Session Pooler** · Row Level Security enabled on all `public` tables (Django connects as the table owner, so it isn't affected) |
| Media | Supabase Storage bucket used through the S3 API |
| Static files | Collected at build time and served by WhiteNoise |
| Checks | Keep the CI badge green before deploying; after deploying, try login, a purchase, a PDF invoice and an Excel export |

---

## 📁 Project structure

```text
.
├── .github/workflows/ci.yml     # checks, tests and pip-audit
├── config/
│   ├── settings.py              # environment-driven settings, storage, security
│   └── urls.py
├── core/
│   ├── security/                # custom User (user_type), login, register, rate limiting
│   │   ├── client_ip.py         # real client IP behind Render/Cloudflare
│   │   ├── validators.py        # password and image upload validation
│   │   └── views/
│   └── super/
│       ├── models.py            # domain models + DB constraints
│       ├── services/            # business logic
│       │   ├── checkout_service.py      # totals, discounts, quantities
│       │   ├── payment_processors.py    # Strategy
│       │   ├── idempotency_service.py   # Singleton
│       │   ├── chat_context.py          # Builder / Director
│       │   ├── ai_client.py             # AIClient + GeminiAIClient
│       │   ├── rfm_service.py           # RFM segments + discount suggestions
│       │   ├── market_basket_service.py # product affinities
│       │   ├── repurchase_service.py    # repurchase predictions
│       │   └── notification_service.py · whatsapp_service.py
│       ├── views/               # thin views
│       ├── management/commands/ # initial_data, recalculate_insights, …
│       └── tests.py
├── templates/                   # components · errors · security · super
├── static/                      # per-module CSS · JS (checkout, sale, scanner, chatbot)
├── Dockerfile · docker-compose.yml
├── requirements.txt
└── setup.sh                     # local PostgreSQL bootstrap
```

---

## 🎨 Frontend notes

<details>
<summary><strong>Design system</strong></summary>

**Typography:** Plus Jakarta Sans (UI) · Syne (headings) · DM Sans (body)

| Module | Accent |
|---|---|
| Customers | Green `#16a34a` |
| Sellers | Blue `#2563eb` |
| Products | Purple `#7c3aed` |
| Sales | Cyan `#0ea5e9` |
| Deletions | Red `#dc2626` |
| Store navbar | Dark green `#14532d` |
| Admin navbar | Dark red `#991b1b` |

Styles are scoped per module, so one form's accent never leaks into another.

</details>

<details>
<summary><strong>Cross-browser audit (Chrome, Firefox, Safari, Edge)</strong></summary>

| Severity | Issue | Fix |
|---|---|---|
| 🔴 | `navigator.hardwareConcurrency` undefined on Safari iOS | Fallback `\|\| 2` |
| 🔴 | Advanced camera constraints crash on iOS | Moved to `applyConstraints()` in `try/catch` |
| 🔴 | `OverconstrainedError` when there is no rear camera | Fall back to the front camera |
| 🔴 | Django template tags inside a static JS file | Values passed through `data-*` attributes |
| 🟡 | `position: sticky` broken on Safari < 13 | `-webkit-sticky` prefix |
| 🟡 | `backdrop-filter` unsupported on Firefox < 103 | `-webkit-` prefix + alpha fallback |
| 🟡 | Spin buttons on read-only number inputs in Safari | Hidden with `-webkit-appearance: none` |
| 🔵 | No `prefers-reduced-motion` support | Media query disables animations |
| 🔵 | Missing standard `line-clamp` | Added next to the WebKit version |

</details>

---

## 📝 Changelog

### v1.5.0 — Security audit and platform upgrade
- **Security:** fixed customer-record takeover via email change · HTML-escaped AI replies · server-side prices, totals and quantity limits in admin sales · per-account login throttling and real client IP behind the proxy · image upload limits · POST-only cart endpoints and CSRF on the chatbot · rate-limited, escaped contact form · generic error messages · webhook signature hardening · simulated-payment notice and masked payment data
- **Platform:** Python 3.10 → **3.12**, Django 5.1 → **5.2 LTS**, 20 dependencies updated (262 → 0 known vulnerabilities)
- **Quality:** 34 unit tests · GitHub Actions CI with ruff, Django checks, migration check, tests and `pip-audit` · tests run on SQLite

<details>
<summary><strong>Earlier versions</strong></summary>

**v1.4.0 — Customer analytics, WhatsApp and Supabase**
- RFM segmentation, market-basket affinities and repurchase reminders
- WhatsApp channel for the assistant · legal pages · user profiles
- Database moved from Neon to Supabase Postgres (Session Pooler); media moved from Cloudinary to Supabase Storage (S3 API)

**v1.3.0 — Discounts with expiry + contextual chatbot**
- `discount_expiry` on `Customer` · `has_active_discount()` as the single source of truth
- Discount preview at checkout · discount state included in the chatbot context
- Admin customer list shows active / expired / no-expiry states

**v1.2.0 — Design system + cross-browser audit**
- Unified typography and per-module palette · navbar redesign
- QuaggaJS iOS fallbacks · Gemini retries with exponential backoff
- Reports module with charts and 5-sheet Excel export

**v1.1.0 — SOLID architecture + idempotency**
- UUID `idempotency_key` with a `UNIQUE` constraint · `select_for_update()` + `F()` expressions
- Service layer: `CheckoutService`, `PaymentProcessor`, `IdempotencyService`, `ChatContextDirector`

**v1.0.0 — Initial release**

</details>

---

## 👤 Developer

<div align="center">

**Kadir Barquet Bravo**

Full-Stack Developer — Guayaquil, Ecuador · *Open to remote opportunities*

[![LinkedIn](https://img.shields.io/badge/LinkedIn-kadir--barquet--bravo-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/kadir-barquet-bravo/)
[![GitHub](https://img.shields.io/badge/GitHub-Kadir011-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Kadir011)
[![Email](https://img.shields.io/badge/Email-barquetbravokadir%40gmail.com-EA4335?style=for-the-badge&logo=gmail&logoColor=white)](mailto:barquetbravokadir@gmail.com)

<sub>Django 5.2 LTS · Python 3.12 · PostgreSQL (Supabase) · Supabase Storage · Render · v1.5.0</sub>

</div>
