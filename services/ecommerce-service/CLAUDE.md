# ShopEase Ecommerce Service

Backend API for the ShopEase store, with two roles: `user` (customer) and `admin`.

- **Stack:** Python 3.12, FastAPI, PostgreSQL through asyncpg with plain SQL (no ORM), Redis for rate limits, pwdlib (argon2id) for passwords, PyJWT for tokens, Pillow for images.
- **Scope:** API only. Website code does not belong in this folder.
- **Current state:** all six phases of the [build order](#build-order) are built, tested, and checked on a running server in development and production mode. Setup and deployment steps for people are in [README.md](README.md).

This file is the agreed design. When a change affects a table, endpoint, limit or rule described here, update this file in the same change.

## Commands

Run everything from `services/ecommerce-service`. Imports start with `src.` and only work from this folder.

| Task | Command |
|---|---|
| Install packages | `uv sync` |
| Start PostgreSQL and Redis | `docker compose up -d --wait` |
| Apply migrations | `uv run python -m scripts.migrate` |
| Create an admin | `uv run python -m scripts.create_admin` |
| Fill a development database with demo data (API must be running; asks for an existing admin and customer login) | `uv run python -m scripts.seed_demo` |
| Start the API | `uv run uvicorn src.main:app --reload --reload-dir src` |
| Check code | `uv run ruff check .` |
| Format code | `uv run ruff format .` |
| Delete old sessions, once a day | `uv run python -m scripts.clean_sessions` |
| Delete unused image files, once a day | `uv run python -m scripts.clean_media` |

A change is finished only when ruff check and ruff format pass, and the changed endpoints were tried on a running server. CI runs the same checks and builds the Docker image, from `.github/workflows/ecommerce-service.yml` at the repository root.

## Folder structure

```
ecommerce-service/
├── CLAUDE.md
├── README.md               # setup and deployment, for people
├── .env                    # settings and secrets of this computer, never committed
├── docker-compose.yml      # PostgreSQL and Redis for local development
├── Dockerfile
├── migrations/             # 001_..., 002_... plain SQL, applied in order
├── scripts/
│   ├── migrate.py
│   ├── create_admin.py     # asks for the password at a prompt
│   ├── seed_demo.py        # demo data through the running API, asks for logins, development only, safe to repeat
│   ├── clean_sessions.py
│   └── clean_media.py
└── src/
    ├── main.py             # creates the app, startup and shutdown
    ├── api.py              # joins all routers under /api/v1
    ├── core/
    │   ├── config.py       # settings from the environment
    │   ├── database.py     # connection pool and borrow()
    │   ├── redis.py
    │   ├── security.py     # password hashing, tokens
    │   ├── common_passwords.txt
    │   ├── schemas.py      # RequestModel and shared field types
    │   ├── dependencies.py # Connection, CurrentUser, require_admin
    │   ├── rate_limit.py
    │   ├── responses.py    # ApiResponse, error_response
    │   ├── exceptions.py   # AppError, its subclasses and handle_error
    │   ├── middleware.py   # request id, security headers, crashes, body size
    │   ├── pagination.py
    │   ├── storage.py      # the only code that touches media/
    │   └── logging.py
    └── modules/
        ├── auth/  users/  addresses/
        ├── categories/  products/  cart/
        ├── orders/  health/
        └── payments/       # repository only; used by orders
```

Each module uses these files, and only the ones it needs:

| File | Job | Must not |
|---|---|---|
| `router.py` | Customer and public endpoints: read input, call one service function, return `ApiResponse` | contain SQL or business rules |
| `admin_router.py` | The same, for admin endpoints | be mounted outside `/admin` |
| `service.py` | Business rules, transactions, raising `AppError` | know about HTTP requests or responses |
| `repository.py` | SQL only, with the connection as first argument | open transactions or make decisions |
| `schemas.py` | Request and response models | |
| `images.py` | Products only: check and convert uploads | touch the disk |

- Calls go one way: router, service, repository.
- When work spans modules, as checkout does, the service passes its own connection to the other modules' functions so everything stays in one transaction.
- `api.py` mounts every admin router under one `/admin` parent that has the `require_admin` dependency. Protection comes from the parent, so a new admin endpoint cannot be left open by mistake.

## Response format

Every endpoint returns the same four keys, for success and for errors:

```json
{ "status": true, "message": "Login successful", "data": { "access_token": "..." }, "error": false }
{ "status": false, "message": "Invalid email or password", "data": null, "error": true }
```

| Key | Value |
|---|---|
| `status` | `true` if the request worked, otherwise `false` |
| `message` | Short text that is safe to show to the user |
| `data` | An object, or `null` when there is nothing to return |
| `error` | `true` if an error occurred, otherwise `false` |

```python
class ApiResponse[T](BaseModel):
    status: bool = True
    message: str
    data: T | None = None
    error: bool = False


@router.post("", status_code=201)
async def create_address(
    body: AddressCreate, user: CurrentUser, conn: Connection
) -> ApiResponse[AddressOut]:
    address = await service.create_address(conn, user.id, body)
    return ApiResponse(message="Address added", data=address)
```

- All four keys are always present. `error` is always the opposite of `status`.
- Keep real HTTP status codes. Never send a failed request as 200.
- Lists go inside `data` as `{ "items": [], "page": 1, "page_size": 20, "total": 0 }`. An empty list is an empty `items`, not `null`.
- Never use 204, because it cannot carry a body. Logout and delete return 200 with `data: null`.
- Every endpoint declares `ApiResponse[T]` as its return type, so `/docs` shows the real shape.
- Only image files and the API documentation pages are exempt.

## Errors

Services raise `AppError` subclasses such as `NotFoundError` or `ConflictError`. One function, `handle_error()` in `exceptions.py`, turns `AppError`, `RequestValidationError`, Starlette's `HTTPException` and known database errors into the format above. Anything else is a crash, which `handle_request()` in `middleware.py` turns into a 500. Both build the response with `error_response()`.

| Code | When |
|---|---|
| 401 | Missing, invalid or expired login |
| 403 | Logged in, but not an admin |
| 404 | Not found, or it belongs to another user |
| 409 | Conflicts with the current state: duplicate email, out of stock, status change not allowed |
| 413, 415 | Body too large, not a supported image |
| 422 | Invalid input |
| 429 | Rate limit reached; includes `Retry-After` |
| 500 | Crash; the message is general and the details go only to the log |
| 503 | Database or Redis unavailable, or a lock wait timed out |

- `data` is `null` unless it helps the caller fix the problem: `{ "errors": [{ "field": "password", "message": "..." }] }` for invalid input, or the list of out-of-stock products at checkout.
- A field that only the service can check, such as a wrong current password, raises `InvalidInputError(field, message)`. It gives the same 422 as any other invalid field.
- A duplicate rejected by a unique index becomes a 409. `DUPLICATES` in `exceptions.py` maps the index name to the message.
- Never return the submitted value, SQL, file paths or stack traces.
- Every response carries an `X-Request-ID` header that matches the log lines.

## API

All paths are under `/api/v1`.

| Area | Endpoints | Access |
|---|---|---|
| Auth | `POST /auth/register`, `POST /auth/login` | public |
| Auth | `POST /auth/refresh`, `POST /auth/logout` | refresh cookie |
| Auth | `POST /auth/logout-all` | user |
| Profile | `GET, PATCH /users/me`; `POST /users/me/password` | user |
| Addresses | `GET, POST /addresses`; `PATCH, DELETE /addresses/{id}` | user |
| Catalog | `GET /categories`; `GET /products`; `GET /products/{slug}` | public |
| Cart | `GET, DELETE /cart`; `PUT, DELETE /cart/items/{product_id}` | user |
| Orders | `GET, POST /orders`; `GET /orders/{id}`; `POST /orders/{id}/cancel` | user |
| Admin users | `GET /admin/users`; `GET, PATCH /admin/users/{id}` | admin |
| Admin categories | `GET, POST /admin/categories`; `PATCH /admin/categories/{id}` | admin |
| Admin products | `GET, POST /admin/products`; `GET, PATCH /admin/products/{id}`; `POST /admin/products/{id}/stock` | admin |
| Admin images | `POST /admin/products/{id}/images`; `PUT /admin/products/{id}/images/order`; `PATCH, DELETE /admin/products/{id}/images/{image_id}` | admin |
| Admin orders | `GET /admin/orders`; `GET /admin/orders/{id}`; `PATCH /admin/orders/{id}/status` | admin |

Outside `/api/v1`: `GET /health/live`, `GET /health/ready` and `GET /media/products/{file_name}`.

- `GET /products` accepts `search`, `category` (a category slug), `min_price`, `max_price`, `in_stock`, `sort` (`newest`, `price_low`, `price_high` or `name`), `page` and `page_size` (at most 100). It returns only active products in active categories. `GET /admin/products` shows all products and also filters by `is_active`.
- Product lists are flat: each item has `category_name`, `category_slug`, and the main image as `image_url` and `image_alt_text`. The product page has all `images`.
- `PUT /cart/items/{product_id}` sets the quantity (1 to 99), so it both adds and updates. It returns the cart: `items`, each with `available` (false if checkout would refuse it), and `currency`, `subtotal`, `shipping_fee` and `total`.
- The first address of a user becomes the default.
- `GET /orders/{id}` and `GET /admin/orders/{id}` return the order with `payment_method`, `payment_status`, `paid_at`, `items` and `history`. Only admins see `changed_by` and `note` in the history.
- Order numbers look like `ORD-20261221-K7M2QX9P`: the date, then 8 characters without 0, O, 1 or I, so they are easy to read out on the phone.
- `GET /admin/users` filters by exact `email`, `role` and `is_active`. `GET /admin/orders` filters by `status`, `order_number`, `date_from` (included) and `date_to` (not included). Dates need a time zone, such as `2026-12-01T00:00:00Z`. Both lists show the newest first.
- `POST /admin/products/{id}/stock` takes a change such as `{ "change": 25 }`, never a new total, so a sale happening at the same time is not overwritten.
- In a `PATCH`, fields that are left out stay as they are. Sending `null` removes an optional value, such as `phone` or `line2`.
- `/health/ready` returns 503 if PostgreSQL is down. If only Redis is down it returns 200 and reports that in `data`, because browsing still works.

## Database

```
users ─┬─< sessions ──< refresh_tokens
       ├─< addresses
       ├─< cart_items >── products >── categories
       └─< orders ─┬─< order_items >── products ──< product_images
                   ├─< order_status_history
                   └─< payments
```

Every table also has `created_at` and `updated_at` (`TIMESTAMPTZ`, set by the database). Every table except `cart_items` has `id` (`UUID`) as its primary key. A column is required unless it is marked optional.

### Connections

Every link is one to many: one row of the second table has any number of rows in the first. The exception is `payments`, with exactly one payment per order.

| Column | Points to | Meaning | If the row it points to is deleted |
|---|---|---|---|
| `sessions.user_id` | `users.id` | a user has many logins | deleted too |
| `refresh_tokens.session_id` | `sessions.id` | a login has many refresh tokens, one after the other | deleted too |
| `addresses.user_id` | `users.id` | a user has many addresses | deleted too |
| `products.category_id` | `categories.id` | a category has many products | refused |
| `product_images.product_id` | `products.id` | a product has up to 8 images | deleted too |
| `cart_items.user_id` | `users.id` | a user has one cart with many products | deleted too |
| `cart_items.product_id` | `products.id` | a product can be in many carts | deleted too |
| `orders.user_id` | `users.id` | a user has many orders | refused |
| `order_items.order_id` | `orders.id` | an order has many products | deleted too |
| `order_items.product_id` | `products.id` | a product can be in many orders | refused |
| `order_status_history.order_id` | `orders.id` | an order has many status changes | deleted too |
| `order_status_history.changed_by` | `users.id` | the user or admin who made the change | refused |
| `payments.order_id` | `orders.id` | an order has one payment | refused |

`cart_items` joins users and products, and `order_items` joins orders and products. These are the two many-to-many connections. `orders` has no link to `addresses`, because it keeps a copy of the address.

### Tables

**`users`**: customers and admins

| Column | Type | Notes |
|---|---|---|
| `email` | `TEXT` | unique, lower-case |
| `password_hash` | `TEXT` | argon2id, never the password |
| `full_name` | `TEXT` | |
| `phone` | `TEXT` | optional |
| `role` | `TEXT` | `user` (default) or `admin` |
| `is_active` | `BOOLEAN` | default `true`; `false` blocks the login |

**`sessions`**: one row per login

| Column | Type | Notes |
|---|---|---|
| `user_id` | `UUID` | → `users` |
| `user_agent` | `TEXT` | optional; the browser or app |
| `ip_address` | `INET` | optional |
| `expires_at` | `TIMESTAMPTZ` | 30 days after the login |
| `revoked_at` | `TIMESTAMPTZ` | optional; set when the login is ended |

**`refresh_tokens`**: one row per refresh token of a login

| Column | Type | Notes |
|---|---|---|
| `session_id` | `UUID` | → `sessions` |
| `token_hash` | `BYTEA` | unique; SHA-256, never the token |
| `expires_at` | `TIMESTAMPTZ` | 7 days, but never after its session |
| `used_at` | `TIMESTAMPTZ` | optional; set when it is replaced |

**`addresses`**: the address book

| Column | Type | Notes |
|---|---|---|
| `user_id` | `UUID` | → `users` |
| `full_name` | `TEXT` | who receives the parcel |
| `phone` | `TEXT` | |
| `line1` | `TEXT` | |
| `line2` | `TEXT` | optional |
| `city` | `TEXT` | |
| `state` | `TEXT` | |
| `postal_code` | `TEXT` | |
| `country` | `CHAR(2)` | country code, such as `IN` |
| `is_default` | `BOOLEAN` | default `false`; one default per user, kept by the transaction that sets it |

**`categories`**

| Column | Type | Notes |
|---|---|---|
| `name` | `TEXT` | |
| `slug` | `TEXT` | unique; the name in the URL |
| `is_active` | `BOOLEAN` | default `true`; `false` hides its products |

**`products`**

| Column | Type | Notes |
|---|---|---|
| `category_id` | `UUID` | → `categories` |
| `name` | `TEXT` | |
| `slug` | `TEXT` | unique; the name in the URL |
| `sku` | `TEXT` | unique; the shop's own product code |
| `description` | `TEXT` | default empty |
| `price` | `NUMERIC(12,2)` | never below 0 |
| `stock` | `INTEGER` | default 0, never below 0 |
| `is_active` | `BOOLEAN` | default `true`; `false` hides it |
| `search_vector` | `TSVECTOR` | made by PostgreSQL from name and description |

**`product_images`**: the files are in `products/` inside `MEDIA_ROOT`

| Column | Type | Notes |
|---|---|---|
| `product_id` | `UUID` | → `products` |
| `file_name` | `TEXT` | a random name ending in `.webp` |
| `alt_text` | `TEXT` | default empty |
| `position` | `INTEGER` | from 1, the lowest is the main image; (product_id, position) is unique and `DEFERRABLE`, so images can swap positions |
| `width` | `INTEGER` | pixels |
| `height` | `INTEGER` | pixels |

**`cart_items`**: the primary key is (user_id, product_id), so a product is in a cart only once

| Column | Type | Notes |
|---|---|---|
| `user_id` | `UUID` | → `users` |
| `product_id` | `UUID` | → `products`, which has the price |
| `quantity` | `INTEGER` | above 0 |

**`orders`**

| Column | Type | Notes |
|---|---|---|
| `user_id` | `UUID` | → `users` |
| `order_number` | `TEXT` | unique, such as `ORD-20261221-K7M2QX9P` |
| `status` | `TEXT` | `pending` (default), `confirmed`, `shipped`, `delivered` or `cancelled` |
| `subtotal` | `NUMERIC(12,2)` | never below 0 |
| `shipping_fee` | `NUMERIC(12,2)` | never below 0 |
| `total` | `NUMERIC(12,2)` | always subtotal + shipping_fee |
| `currency` | `CHAR(3)` | such as `INR` |
| `shipping_address` | `JSONB` | copy of the address |
| `idempotency_key` | `UUID` | (user_id, idempotency_key) is unique, so a double click creates one order |

**`order_items`**: the products of an order; (order_id, product_id) is unique

| Column | Type | Notes |
|---|---|---|
| `order_id` | `UUID` | → `orders` |
| `product_id` | `UUID` | → `products` |
| `product_name` | `TEXT` | copy from the product |
| `sku` | `TEXT` | copy from the product |
| `unit_price` | `NUMERIC(12,2)` | copy from the product |
| `quantity` | `INTEGER` | above 0 |
| `line_total` | `NUMERIC(12,2)` | always unit_price × quantity |

**`order_status_history`**: one row per status change

| Column | Type | Notes |
|---|---|---|
| `order_id` | `UUID` | → `orders` |
| `from_status` | `TEXT` | optional; empty for a new order |
| `to_status` | `TEXT` | |
| `changed_by` | `UUID` | → `users` |
| `note` | `TEXT` | optional |

**`payments`**

| Column | Type | Notes |
|---|---|---|
| `order_id` | `UUID` | → `orders`, unique |
| `method` | `TEXT` | `cod` (cash on delivery) |
| `status` | `TEXT` | `pending` (default), `paid` or `cancelled` |
| `amount` | `NUMERIC(12,2)` | |
| `paid_at` | `TIMESTAMPTZ` | optional; set on delivery |

The migration runner has its own table, `schema_migrations`, with one row per applied file.

### Conventions

- Ids are `UUID DEFAULT gen_random_uuid()`, money is `NUMERIC(12,2)`, times are `TIMESTAMPTZ`.
- Every table has `created_at` and `updated_at`, including `schema_migrations`. A trigger sets `updated_at` whenever a row changes, so application code never sets it.
- Roles and statuses are `TEXT` with a `CHECK`, which is easier to change than a PostgreSQL enum.
- Users, categories and products are deactivated with `is_active`, never deleted. Foreign keys from orders use `ON DELETE RESTRICT`.
- Orders copy the product name, SKU, price and shipping address, so later edits never change a past order.

Every new table follows this pattern:

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ...
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

### Joins

- `JOIN` (an inner join) where the linked row must exist: product and category, order and payment, session and user, cart item and product.
- `LEFT JOIN LATERAL (... ORDER BY position LIMIT 1)` for the main image of each product in a list. A product without images still appears, with `image_url: null`.
- An order page uses three queries: the order joined with its payment, then its items, then its history. One join of both lists would repeat every item once for every status change.
- A count leaves out joins it does not need. Every order has exactly one payment, so the admin order count reads only `orders`. The public product count keeps its join, because the category must be active.

### Indexes

Only queries that run often have an index, plus a few rules that stop duplicates. Create each index in the same migration as its table:

```sql
-- 001_initial_schema.sql
CREATE UNIQUE INDEX idx_users_email_unique ON users (email);                           -- login, register
CREATE UNIQUE INDEX idx_refresh_tokens_token_hash_unique ON refresh_tokens (token_hash); -- every token refresh

-- 002_catalog.sql
CREATE UNIQUE INDEX idx_categories_slug_unique ON categories (slug);                   -- no duplicate slugs
CREATE UNIQUE INDEX idx_products_slug_unique ON products (slug);                       -- product page
CREATE UNIQUE INDEX idx_products_sku_unique ON products (sku);                         -- no duplicate SKUs
CREATE INDEX idx_products_category_created_at ON products (category_id, created_at, id); -- category page
CREATE INDEX idx_products_created_at ON products (created_at, id);                     -- product list, newest first
CREATE INDEX idx_products_price ON products (price, id);                               -- price filter and sort
CREATE INDEX idx_products_search ON products USING GIN (search_vector);                -- search

-- 003_addresses_cart.sql
CREATE INDEX idx_addresses_user_id ON addresses (user_id);                             -- addresses at checkout

-- 004_orders_payments.sql
CREATE UNIQUE INDEX idx_orders_order_number_unique ON orders (order_number);           -- no duplicate order numbers
CREATE UNIQUE INDEX idx_orders_user_idempotency_key_unique ON orders (user_id, idempotency_key); -- checkout, a customer's orders
CREATE INDEX idx_orders_created_at ON orders (created_at, id);                         -- admin order list
CREATE UNIQUE INDEX idx_order_items_order_product_unique ON order_items (order_id, product_id); -- order details
CREATE INDEX idx_order_status_history_order_id ON order_status_history (order_id);     -- order details
CREATE UNIQUE INDEX idx_payments_order_id_unique ON payments (order_id);               -- order details, one payment per order

-- 005_session_cleanup.sql
CREATE INDEX idx_refresh_tokens_session_id ON refresh_tokens (session_id);             -- deleting old sessions
```

- Keep this list short, because every index slows down inserts and updates. Add one only for a query that runs often or to stop duplicates, and add it here.
- Rare work runs without an index: the admin user list, sorting products by name, and ending all of a user's sessions.
- A foreign key gets an index only if a frequent query needs it. PostgreSQL does not create one by itself. This is safe here because users, categories and products are never deleted. The one exception is `idx_refresh_tokens_session_id`: without it, deleting a session scans every refresh token.
- Name every index `idx_<table>_<columns>`, ending in `_unique` if it is unique.
- Do not also write `UNIQUE` on a column that has a `CREATE UNIQUE INDEX`. That builds the same index twice.
- Primary keys need no index. PostgreSQL creates it, which covers lookups by `id` and a user's cart.
- Image positions are the one exception to `CREATE UNIQUE INDEX`, because only a constraint can be `DEFERRABLE`. Put this inside `CREATE TABLE product_images`: `CONSTRAINT idx_product_images_position_unique UNIQUE (product_id, position) DEFERRABLE`.
- When a duplicate is rejected, `UniqueViolationError.constraint_name` holds the index name. Use it to choose the message, such as `idx_users_email_unique` for "This email is already registered".
- In an index on several columns, put columns matched exactly first, then the sort column, then `id`. Lists always sort by `id` last, so pages never repeat or skip a row.

Measured on PostgreSQL 18 with 100,000 products, 500,000 orders and 1,000,000 refresh tokens. Every frequent query uses its index:

| Work | Time |
|---|---|
| Login check of every request, product page, cart, an order, a customer's orders | 2 to 7 ms |
| Product list by category, by price, or with a search | 9 to 30 ms |
| Checkout with 5 products | about 50 ms |
| Product list without filters, admin order list | 70 to 160 ms, mostly counting the total |
| Rare: all products sorted by name, page 3,000 of a list, the first cleanup of 100,000 old sessions | 0.5 s, 0.9 s, 13 s |

If a rare case becomes frequent, measure it again with realistic data before adding an index.

### SQL rules

- Pass values only as `$1`, `$2` parameters. Never build SQL from input with f-strings.
- SQL is static. An optional filter is written as `($1::text IS NULL OR email = $1)`. The pool sets `plan_cache_mode` to `force_custom_plan`, so PostgreSQL plans each query for its real values and still uses the indexes.
- Only fixed text from the code is put into a SQL string: a sort from the `SORTS` allow-list, or a `WHERE` constant shared by a list and its count. Mark it with `# noqa: S608` and the reason.
- A `PATCH` uses `coalesce($2, name)`, so a field that is left out keeps its value. For an optional column that can be cleared, also pass whether the field was sent: `CASE WHEN $3 THEN $4 ELSE phone END`, with `"phone" in body.model_fields_set`.
- Name the columns. Do not use `SELECT *`.
- Queries on a user's own data include `user_id` in the `WHERE`. A row that belongs to someone else gives 404.
- Search uses `search_vector @@ websearch_to_tsquery('english', $1)`, which accepts any text without raising a syntax error.

### Migrations

- Never edit a migration that has been applied. Add a new numbered file.
- `scripts/migrate.py` first creates `schema_migrations` and the trigger function `set_updated_at()`, which sets `NEW.updated_at = now()`, if they are missing.
- It runs each file in its own transaction, records it in `schema_migrations`, and holds an advisory lock so only one runner works at a time.
- It stores a checksum of each file and stops if an applied file has changed. Files are read with `read_text()`, which turns Windows line endings into `\n`, so Git's line ending changes do not alter the checksum.
- To add an index to a table that already holds live data, use `CREATE INDEX CONCURRENTLY`, so customers can keep ordering while it builds. It cannot run inside a transaction, so the runner skips the transaction for a file that starts with `-- no transaction`. Put only that one statement in the file.
- Migrations run as the owner of the tables. The API connects as a user that can only read and write rows. The SQL for that user is in the README.

## Transactions

Use a transaction when an operation writes several things that must agree, or reads a value and then writes based on it.

| Operation | Saved together | Rows locked |
|---|---|---|
| Login | new session, refresh token | user |
| Refresh | old token marked used and new token, or session ended on reuse | refresh token |
| Change password | new password hash, other sessions ended | user |
| Admin changes a user | role or active flag, sessions ended on deactivation | all active admins, then the user |
| Set a default address | old default cleared, new default saved | user |
| Add a product image | check of the 8-image limit, new image row | product |
| Reorder product images | all positions | product |
| Checkout | order, items, payment, status history, stock, cart | user, cart rows, products |
| Cancel an order | order, stock, payment, status history | order, products |
| Change order status | order, status history, payment when delivered | order |
| Run a migration file | schema changes, its `schema_migrations` row | one runner at a time |

Everything else is a single SQL statement, which PostgreSQL already applies completely or not at all.

- Only services open transactions, with `async with conn.transaction()`.
- Never hash a password, convert an image, or call Redis or the network inside a transaction. Login, register, change password and image upload receive the pool and borrow a connection only for their SQL, with `borrow(pool)`, so slow work does not use up the pool.
- Read and lock inside the transaction whatever the decision depends on. Login checks again that the user is active and the password hash has not changed. Admin changes check again that the acting admin is still an active admin.
- Lock with `FOR NO KEY UPDATE`. Use `FOR UPDATE` only for rows about to be deleted: on a product, it would also stop other shoppers adding that product to their cart.
- Always lock in this order: user, cart rows, order, products by id. This prevents deadlocks.
- Catch `UniqueViolationError` outside the block. After one failed statement, the rest of the transaction fails too.
- The pool sets `lock_timeout` to 5 seconds and `idle_in_transaction_session_timeout` to 30 seconds. A timeout returns 503 and saves nothing.
- Raising inside the block undoes everything in it. If a change must survive an error response, commit first and raise afterwards:

```python
async with conn.transaction():
    ...
    if reused:
        await repository.revoke_session(conn, session_id)
if reused:
    raise UnauthorizedError("Please log in again")
```

## Authentication and roles

| | Access token | Refresh token |
|---|---|---|
| What it is | JWT signed with HS256 | `secrets.token_urlsafe(32)` |
| Lifetime | 15 minutes | 7 days, within a session of at most 30 days |
| Sent as | `Authorization: Bearer` header | `HttpOnly`, `Secure`, `SameSite=Strict` cookie with path `/api/v1/auth` |
| Stored on the server | no | SHA-256 hash only |

- **Register** always creates a `user`. A `role` field in the request is rejected. The first admin comes from `scripts/create_admin.py`.
- **Passwords** have no symbol rules. They have 8 to 128 characters. A customer's must also not be on the list in `core/common_passwords.txt`, but this check is **temporarily off** (`CHECK_COMMON_PASSWORDS` in `core/security.py`). Turn it on before launch, after adding common passwords of 8 to 11 characters to the list. An admin's is never checked against the list. Hash with `PasswordHash.recommended()`.
- **Login** returns `access_token` and `expires_in` (seconds), and sets the refresh cookie. It returns the same message for a wrong email and a wrong password. For an unknown email, verify against a fixed dummy hash so both take the same time. Save the new hash when `verify_and_update` returns one.
- **Access tokens** carry `sub` (user id), `sid` (session id), `iss`, `aud`, `iat` and `exp`. Decode with `algorithms=["HS256"]`, and require all of them. The role is never in the token.
- **Every protected request** loads the session and user in one query. The session must not be ended or expired, and the user must be active. Logout, deactivation and role changes therefore work immediately.
- **Refresh** replaces the refresh token every time. Reusing an old one ends the session and returns 401. Within 10 seconds of replacement it returns 409 and keeps the session, so a second browser tab can retry with the new cookie.
- **Logout** uses the refresh cookie, so it works after the access token expires. It clears the cookie and returns 200 even if the session is already over. **Logout-all** ends every session.
- **Change password** asks for the current password and ends the user's other sessions.
- **Refresh and logout** are the only endpoints that use the cookie. They reject a request whose `Origin` header is not in `CORS_ORIGINS` or the API's own origin.
- **Admins** cannot demote or deactivate themselves.

## Rate limits

| Where | Name in config | Limit | Counted by | If Redis is down |
|---|---|---|---|---|
| Login | `login_ip` | 20 per minute | IP | refuse with 503 |
| Login | `login_email` | 10 per 15 minutes | email | refuse with 503 |
| Register | `register_ip` | 20 per hour | IP | refuse with 503 |
| Change password | `change_password_user` | 5 per 15 minutes | user | refuse with 503 |
| Refresh | `refresh_ip` | 60 per minute | IP | allow and log |
| Checkout | `checkout_user` | 10 per minute | user | allow and log |
| Image upload | `image_upload_user` | 30 per minute | user | allow and log |
| Every request in `/api/v1`, on top of the limits above | `general_ip` | 300 per minute | IP | allow and log |

- Limits live in config. The `RATE_LIMITS` setting changes only the limits it names, such as `{"login_ip": {"times": 30, "seconds": 60}}`. Many mobile customers can share one IP address, so keep the IP limits generous.
- Count in fixed windows. One Redis transaction increases the counter and sets its expiry (`EXPIRE ... NX`, Redis 7 or newer), so a counter can never stay forever. Keys look like `rl:{limit name}:{who}`, with emails hashed.
- Take the IP from `request.client.host`. Never read `X-Forwarded-For` in code. Behind a proxy, set uvicorn's `FORWARDED_ALLOW_IPS` to the proxy's address. Checked: a fake `X-Forwarded-For` from any other address is ignored.

## Product images

Admins upload one image per request as `multipart/form-data`, with `file` and an optional `alt_text` of at most 300 characters.

1. Check the admin role before reading the body. The endpoint takes `Request` and calls `request.form()` itself, with the file field described through `openapi_extra` so `/docs` still shows it.
2. Stop reading at 5 MB and return 413.
3. Open the file with `Image.open(..., formats=("JPEG", "PNG", "WEBP"))`, ignoring its name and declared type. Anything else returns 415, including SVG, which can contain scripts.
4. Return 422 if width × height is over 25 million pixels. Check this before decoding, because a small file can expand enough to fill memory.
5. Apply the rotation with `ImageOps.exif_transpose`, shrink to at most 1600 px on the long side, and save as a new WebP. This removes GPS location and any hidden content.
6. Save it as `{random uuid}.webp`. Never use the uploader's file name.
7. In a transaction, lock the product, check it has fewer than 8 images, and add the row. If this fails, delete the file.

- Run steps 3 to 5 in a worker thread, with a cap on how many run at once.
- The image at the first position is the main image. Reordering sends every image id of the product, in the new order.
- Files are not part of a database transaction. When deleting, remove the row first and the file second: a leftover file is harmless, but a row without its file is a broken image.
- `scripts/clean_media.py` deletes files that have no row and are older than 24 hours.
- Serve `/media` with a long `Cache-Control`, because a file name is never reused.

## Cart, checkout and orders

`POST /orders` takes an `address_id` and requires an `Idempotency-Key` header containing a UUID. It runs as one transaction, in this order:

1. Lock the user row, so one user's checkouts run one at a time.
2. If this key was already used, return that order with 200 and stop.
3. Lock the cart rows, then the products in id order.
4. If the cart is empty, or any product is inactive or short of stock, return 409 and save nothing. For missing stock, `data.items` lists each product with `product_id`, `name`, `requested` and `available`.
5. Create the order, items, payment and first status history row.
6. Reduce stock and remove the purchased items from the cart. Return 201.

Prices always come from the locked product rows, never from the request or the cart.

| From | To | Who | Also |
|---|---|---|---|
| `pending` | `confirmed` | admin | |
| `confirmed` | `shipped` | admin | |
| `shipped` | `delivered` | admin | payment becomes `paid` |
| `pending`, `confirmed` | `cancelled` | user or admin | stock restored, payment `cancelled` |
| `shipped` | `cancelled` | admin, when delivery is refused | stock restored, payment `cancelled` |

Any other change returns 409. Every change adds a row to `order_status_history`.

## Configuration

Read settings only through `core/config.py` (pydantic-settings). Never use `os.environ` elsewhere.

| Setting | Example | Notes |
|---|---|---|
| `ENVIRONMENT` | `development` | or `test`, `production` |
| `DATABASE_URL` | `postgresql://shopease:password@127.0.0.1:5434/shopease` | matches `docker-compose.yml` |
| `REDIS_URL` | `redis://127.0.0.1:6380/0` | matches `docker-compose.yml` |
| `JWT_SECRET` | none | at least 32 characters; a different one per environment |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | JSON list of exact origins |
| `COOKIE_SECURE` | `false` | must be `true` in production |
| `CURRENCY`, `SHIPPING_FEE` | `INR`, `50.00` | one currency, flat fee |
| `MEDIA_ROOT`, `MEDIA_BASE_URL` | `../../frontend/public/media`, `http://localhost:8000/media` | folder, and the public address of images. Development keeps the files in the frontend folder, ignored by Git. In the Docker image the folder is `media` |

- Use `127.0.0.1` in URLs, not `localhost`. See [library behaviour](#library-behaviour-to-know).
- The compose ports are 5434 and 6380, not the usual 5432 and 6379, so other projects on the same computer can keep those.
- Token lifetimes, `RATE_LIMITS`, the pool size and image limits are optional settings, with the values in this file as defaults. `core/config.py` lists them all.
- The app refuses to start if a required setting is missing, or if production has `COOKIE_SECURE=false` or a non-HTTPS origin. Origins are exact, so `*` is refused in every environment.
- `FORWARDED_ALLOW_IPS` is read by uvicorn, not by the app. See [rate limits](#rate-limits).

Set `hide_input_in_errors=True` on the settings class. Otherwise the startup error prints the rejected value, such as a `JWT_SECRET` that is too short.

## Security rules

- Request models use `extra="forbid"`. Response models list their fields, so `password_hash` can never leak.
- `.env` and `production.env` are never committed; `.gitignore` covers both. There is no `.env.example`: the README shows the settings for a new `.env`, without a real secret. A new required setting goes into the README and the table above.
- CORS allows only `CORS_ORIGINS`, with credentials, and exposes `X-Request-ID` and `Retry-After`.
- Every response sends `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: no-referrer`. Production adds `Strict-Transport-Security`. `/api/v1` responses send `Cache-Control: no-store`.
- `/docs`, `/redoc` and `/openapi.json` are off in production.
- Never log passwords, tokens, cookies, `Authorization` headers or request bodies. Checked on a running server: none of them appear in the log.
- Middleware from outermost to innermost: CORS, `handle_request` (request id, crashes, security headers, log line), `LimitBodySize`. CORS answers a browser's preflight `OPTIONS` request by itself, so that one has no request id, security headers or log line. `build_middleware()` lists them in this order, and `create_app()` passes the list to `FastAPI(middleware=...)`, which keeps the order.
- The Docker image runs as a normal user, who can write only to `/app/media`.

## Coding standards

- Type hints on every function, including the return type.
- `async def` for anything that uses the database, Redis or the network. CPU-heavy work goes to a worker thread.
- Use `Decimal` for money, never `float`. It appears in JSON as a string, such as `"499.90"`.
- Use timezone-aware times: `datetime.now(UTC)`.
- Short functions that do one thing, with names that say what they do. Comments explain why, not what.
- Catch specific exceptions. Never use a bare `except` or hide an error.
- Use `logging`, not `print`. Logs are JSON lines with the request id. `handle_request` writes one line per request with the method, path, status and time. Uvicorn's own access log is off, because it includes the query string.
- Ruff rules: `E, F, I, UP, B, S, ASYNC, SIM, RUF`.
- Add a package only when it is needed, with `uv add`, and commit `uv.lock`.

## Library behaviour to know

Checked on FastAPI 0.168.3, Starlette 1.11.2, PyJWT 2.15.1, asyncpg 0.32.0, redis-py 8.2.1, Pillow 13.0.0, uvicorn 0.58, PostgreSQL 18 and Python 3.12. Check again after a major upgrade.

| Behaviour | What to do |
|---|---|
| FastAPI's default 422 response repeats the submitted value, including passwords | Return only the field name and message |
| Unknown URLs and wrong methods raise Starlette's `HTTPException`, not FastAPI's | Register `handle_error` for Starlette's class |
| A handler for `Exception` runs outside the CORS middleware, so browsers on another origin cannot read the 500 response | Catch crashes in our own middleware, inside CORS |
| An extra `/` at the end of a URL returns an empty redirect | Create the app with `redirect_slashes=False` |
| `app.routes` does not list endpoints from included routers | Inspect `app.openapi()` instead |
| FastAPI reads a declared body before running dependencies | Read uploads by hand, after the admin check |
| Starlette does not limit the size of uploaded files or JSON bodies | Count bytes in `LimitBodySize`: 1 MB, or 5 MB plus 64 KB of form overhead for an image upload. The endpoint then checks that the file itself is at most 5 MB |
| FastAPI turns an ordinary exception raised while reading the body into a 400 | `LimitBodySize` raises FastAPI's `HTTPException(413)`, which is passed through |
| Code after `yield` in a dependency runs after the response is sent | Never commit there; services commit |
| One argon2 check takes about 120 ms and 64 MB | Run it in a worker thread, with a cap on how many run at once |
| PyJWT only warns about a short secret | Enforce the length in settings |
| Python 3.12 does not know `.webp`, so images are sent as generic binary data | Call `mimetypes.add_type("image/webp", ".webp")` at startup |
| `OAuth2PasswordBearer` expects a login response without our four keys | Use `HTTPBearer`, and paste an access token into `/docs` |
| On Windows, `localhost` tries IPv6 first and takes about 2 seconds, longer than the Redis timeout | Use `127.0.0.1` in URLs |
| redis-py retries 3 times with a backoff by default, so every request waits while Redis is down | `create_redis()` turns retries off and uses 1-second timeouts |
| After a lost connection inside a transaction, asyncpg has already given the connection back, so `conn.is_closed()` raises `InterfaceError` | `borrow()` treats that as a lost connection and returns 503 |
| `IntegrityConstraintViolationError.detail` repeats the refused row, which may contain personal data | `borrow()` clears it before it can reach the log |
| `Image.DecompressionBombError` is not an `OSError` | Catch it separately and return 422 |
| Pillow's WebP output has no EXIF, XMP or color profile unless they are passed in | Saving a new WebP removes the GPS location |
| Uvicorn's access log includes the query string | Turn it off; `handle_request` logs each request instead |
| Uvicorn trusts `X-Forwarded-For` only from `FORWARDED_ALLOW_IPS`, which defaults to `127.0.0.1` | Behind a proxy, set it to the proxy's address, or all customers share one rate limit |
| The `postgres:18` image keeps its data in `/var/lib/postgresql`, not `/var/lib/postgresql/data` | Mount the volume at `/var/lib/postgresql` |

## Build order

All six phases are finished. New work follows the same rules: a new numbered migration for any schema change, and this file updated in the same change.

| Phase | Delivers | Migration |
|---|---|---|
| 1. Foundation | Config, logging, response format, errors, database, Redis, migration runner, health checks | none |
| 2. Auth and users | Register, login, refresh, logout, profile, roles, rate limits, admin users, first admin | `001_initial_schema.sql` |
| 3. Catalog | Categories, products, search, image upload, admin APIs | `002_catalog.sql` |
| 4. Addresses and cart | Address book, cart | `003_addresses_cart.sql` |
| 5. Orders | Checkout, cash payments, cancel, admin order status | `004_orders_payments.sql` |
| 6. Production | Dockerfile, CI, cleanup of old sessions and unused images, README with the deployment checklist | `005_session_cleanup.sql` |

The deployment checklist in the README covers HTTPS, the proxy setting, a database user without owner rights, secrets from the environment, backups of both PostgreSQL and `media/`, and the daily cleanup.

## Assumptions and known gaps

Assumptions:

- The website and API share a parent domain, such as `shop.example.com` and `api.example.com`. The refresh cookie needs this.
- The API runs on one server whose disk is kept between deployments. With several servers, or a host that wipes the disk, move `core/storage.py` to cloud storage.
- Prices include tax. Customers must log in to order.

Not in version 1:

- **Automated tests.** The project has none, so check a change by hand. Add tests for checkout, stock and login before the shop is changed often.
- **Password reset and email verification.** Add these before public launch. Without them, a user who forgets their password cannot recover the account.
- **Hiding which emails are registered.** Registering with a used email returns 409. Fixing this needs email verification.
- Online payments, refunds, coupons, reviews and wishlists.
