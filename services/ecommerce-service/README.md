# ShopEase ecommerce service

The backend API of the ShopEase store: accounts, catalog with product images, cart, orders with cash on delivery, and admin endpoints. It is built with Python 3.12, FastAPI, PostgreSQL and Redis.

The design and the coding rules are in [CLAUDE.md](CLAUDE.md).

## Run it on your computer

You need [uv](https://docs.astral.sh/uv/) and Docker. Run every command from this folder.

1. Install the packages:

   ```
   uv sync
   ```

2. Check that this folder has a `.env` file. Git does not store it, because it contains secrets, so a new copy of the project starts without one. In that case, create it with these settings:

   ```
   ENVIRONMENT=development
   DATABASE_URL=postgresql://shopease:password@127.0.0.1:5434/shopease
   REDIS_URL=redis://127.0.0.1:6380/0
   JWT_SECRET=
   CORS_ORIGINS=["http://localhost:3000"]
   COOKIE_SECURE=false
   CURRENCY=INR
   SHIPPING_FEE=50.00
   MEDIA_ROOT=../../frontend/public/media
   MEDIA_BASE_URL=http://localhost:8000/media
   ```

   `MEDIA_ROOT` is where product images are saved: inside the frontend folder, ignored by Git. In `production.env` it stays `media`, the folder of the Docker volume.

   Create a secret with this command and paste it after `JWT_SECRET=`:

   ```
   uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

3. Start PostgreSQL (port 5434) and Redis (port 6380):

   ```
   docker compose up -d --wait
   ```

4. Create the tables and the first admin:

   ```
   uv run python -m scripts.migrate
   uv run python -m scripts.create_admin
   ```

5. Start the API:

   ```
   uv run uvicorn src.main:app --reload --reload-dir src
   ```

### Demo data (development only)

With the API running, fill the database with categories, products with pictures and, for one customer, addresses, orders in every status and a cart, so you can try the whole shop:

```
uv run python -m scripts.seed_demo
```

It makes **no accounts and holds no passwords**. It asks for the email and password of an admin (made with `create_admin`) and of a customer (register one on the website first), and the password is not shown. Press Enter at the customer question to add only the catalog.

It uses the API like a browser does, so stock, totals, status history and payments follow the real rules. The orders are `pending`, `confirmed`, `shipped`, `delivered` and `cancelled`, and two products stay in the cart. Running it again skips what exists. **Never run it against a real shop.**

`--reload-dir src` restarts the API only when code in `src/` changes. Without it, saving a file in `scripts/` also restarts the API, and two saves in a row can print a long `KeyboardInterrupt` error during the restart. The API still works.

Open http://localhost:8000/docs to see and try every endpoint. For endpoints that need a login, send `POST /api/v1/auth/login`, copy the `access_token` from the answer, choose **Authorize** and paste it.

`docker compose down` stops PostgreSQL and Redis and keeps your data. Run the migrate command again whenever there is a new file in `migrations/`.

## Check a change

```
uv run ruff check .
uv run ruff format .
```

## Deploy

Build the image, update the tables, then start the new version:

```
docker build -t shopease-api .
docker run --rm --env-file production.env -e DATABASE_URL="<URL of the database owner>" shopease-api python -m scripts.migrate
docker run -d --name shopease-api --restart unless-stopped --env-file production.env -v shopease_media:/app/media -p 127.0.0.1:8000:8000 shopease-api
```

Before the first launch:

- [ ] **Settings.** `production.env` has the same settings as `.env`, with `ENVIRONMENT=production`, `COOKIE_SECURE=true`, `https://` addresses and its own `JWT_SECRET`. The app does not start without a safe cookie setting and `https://` origins. Git ignores this file, so keep a safe copy of it somewhere else.
- [ ] **HTTPS.** Put a proxy such as Caddy or nginx in front of the API. It must send the `X-Forwarded-For` and `X-Forwarded-Proto` headers and accept requests of 6 MB, because image uploads can be that large. nginx allows only 1 MB unless you set `client_max_body_size`.
- [ ] **Proxy address.** Set `FORWARDED_ALLOW_IPS` in `production.env` to the address that the proxy's requests come from. Without it, all customers seem to have the same IP address and share one rate limit.
- [ ] **Database user.** The API does not need to own the tables. Connect as the user that runs the migrations and run this once. Then use `shopease_app` in the `DATABASE_URL` of `production.env`:

  ```sql
  CREATE ROLE shopease_app LOGIN PASSWORD '<a long random password>';
  GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO shopease_app;
  ALTER DEFAULT PRIVILEGES IN SCHEMA public
      GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO shopease_app;
  ```

  The first `GRANT` covers the tables that exist now, and `ALTER DEFAULT PRIVILEGES` covers the tables that later migrations create.

- [ ] **Private network.** Only the API can reach PostgreSQL and Redis.
- [ ] **Backups.** Back up PostgreSQL and the `shopease_media` volume every day, and try once to restore them.
- [ ] **Daily cleanup.** Run these two commands once a day, for example with cron:

  ```
  docker exec shopease-api python -m scripts.clean_sessions
  docker exec shopease-api python -m scripts.clean_media
  ```

- [ ] **Monitoring.** Watch `/health/ready`. It returns 503 when the database is down.
- [ ] **Known gaps.** Customers cannot reset a forgotten password yet. Read [what is missing in version 1](CLAUDE.md#assumptions-and-known-gaps) before you open the shop to the public.
