# ShopEase website

The website of the ShopEase store, built with Next.js. Customers browse, shop and follow their orders. Admins manage products, stock, images, categories, orders and users. Everything comes from the API in [services/ecommerce-service](../services/ecommerce-service/README.md): **this website has no business rules of its own**. Prices, stock, permissions and order rules all live in the API.

This file explains how to run the website and how the code works, for someone who has never seen it. The rules for changing the code are in [CLAUDE.md](CLAUDE.md).

- [Quick start](#quick-start)
- [What you can do on the website](#what-you-can-do-on-the-website)
- [How the code is organized](#how-the-code-is-organized)
- [How the main flows work](#how-the-main-flows-work)
- [Security](#security)
- [Performance](#performance)
- [Design system](#design-system)
- [Coding standards](#coding-standards)
- [Production](#production)
- [Problems and answers](#problems-and-answers)

## Quick start

You need Node.js 22 or newer and the API running.

1. **Start the API.** Follow the [API README](../services/ecommerce-service/README.md): PostgreSQL, Redis, `uv run python -m scripts.migrate`, then `uv run uvicorn src.main:app --port 8000`. Check that http://localhost:8000/health/ready answers.
2. **Create the settings file** from the template (Git ignores `.env`). The values work as they are for development:

   ```
   cd frontend
   cp .env.example .env
   ```

3. **Install and start:**

   ```
   npm ci
   npm run dev
   ```

4. Open **http://localhost:3000**. Always use `localhost`, never `127.0.0.1`: the API's CORS list and the login cookie only accept `localhost`.
5. **Make an admin** (customers register on the website; admins cannot): `uv run python -m scripts.create_admin` in the API folder. Then log in at `/login`. An admin lands on `/admin`.
6. **Add demo data** so the shop has something to show: with the API running, `uv run python -m scripts.seed_demo` in the API folder makes categories, products with pictures and, for one customer, orders and a cart. It asks for your own admin and customer logins. Or add products by hand in `/admin/products`.

### Settings

| Setting | Example | Used by | Notes |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | the browser | Public: everybody can read it. Fixed when the website is built |
| `NEXT_PUBLIC_AI_API_URL` | `http://localhost:8001` | the browser, on `/admin/documents` and in the support chat | The [AI service](../services/ai-service/README.md). Its `CORS_ORIGINS` must contain the address of this site |
| `API_INTERNAL_URL` | `http://127.0.0.1:8000` | the Next.js server only | `localhost` is slow on Windows, so the server uses the IP |
| `NEXT_PUBLIC_SITE_URL` | `http://localhost:3000` | sitemap, canonical addresses | |
| `NEXT_PUBLIC_CURRENCY` | `INR` | product prices | Must equal `CURRENCY` of the API. Carts and orders bring their own currency |

Only [src/lib/config.ts](src/lib/config.ts) reads these (the one exception is `next.config.ts`, which runs before the app exists). It checks them and stops with a clear message if one is missing. Never put a secret in a `NEXT_PUBLIC_` value.

### Commands

| Task | Command |
|---|---|
| Start for development | `npm run dev` |
| Build for production | `npm run build` |
| Start the production build | `npm start` (prints a note about `standalone`; it works) |
| Check code | `npm run lint` |
| Check types | `npm run typecheck` |
| Format code | `npm run format` (`npm run format:check` only checks) |

A change is finished when lint, typecheck, format check and build all pass, and you tried the changed page in a browser, at phone and desktop width.

## What you can do on the website

| Who | Pages |
|---|---|
| **Guest** (not logged in) | Home, product list with search and filters, category, product page, register, login. "Add to cart" asks them to log in and then adds the product |
| **Customer** (role `user`) | Everything a guest sees, plus cart, checkout (cash on delivery), account (profile, password, addresses), orders with cancel, and the **support chat**, answered by the AI service |
| **Admin** (role `admin`) | Everything under `/admin`: dashboard, products (details, stock, images), categories, orders (status changes), users (role and active). An admin can also shop. **No support chat** |

| | Guest | Customer | Admin |
|---|---|---|---|
| Header menu | Log in, Sign up | My account, My orders, Addresses, Log out | the same, plus Admin dashboard |
| After login goes to | `next` address, or home | `next` address, or home | `next` address, or `/admin` |
| Opens `/admin` | login page | "not found" page | the admin area |
| Opens `/cart`, `/account` | login page | the page | the page |
| Support chat | no | yes | no |

These rules only save people from pages they cannot use. **The API is the real protection**: it checks the login and role on every request.

## How the code is organized

```
frontend/
├── CLAUDE.md  README.md         # the rules, and this guide
├── next.config.ts               # security headers, image addresses, Cache Components
├── Dockerfile  .dockerignore    # production image
├── eslint.config.mjs  .prettierrc.json
└── src/
    ├── app/          # routes. Thin: a page reads parameters and shows a feature
    ├── features/     # one folder per area of the shop. The real code
    ├── components/   # shared building blocks: ui/ (Button, Dialog...) and layout/ (Header...)
    ├── store/        # Redux store and the one API connection (with token refresh)
    ├── lib/          # small helpers: config, money, dates, safe redirect, validation
    └── types/        # the API's data types
```

**The one rule about imports:** they go one way, `app` → `features` → `components`, `store`, `lib`, `types`. Shared code never imports a feature, except for the login: `store/` uses the auth and chat slices, and the header's account menu, phone menu and cart link use `auth` and `cart` hooks. Customer code never imports `features/admin`, so customers never download admin code.

### `src/app`: the routes

Next.js makes a page for each folder with a `page.tsx`. A folder in brackets, such as `(store)`, only groups pages that share a layout and is not part of the address.

| Folder | Pages | Layout |
|---|---|---|
| `(store)` | home, `products`, `products/[slug]`, `categories/[slug]`, `cart`, `checkout`, `account/...` | header, footer, support chat |
| `(auth)` | `login`, `register` | centered card |
| `admin` | `/admin`, `products`, `products/new`, `products/[id]`, `categories`, `orders`, `orders/[id]`, `users`, `documents` | admin navigation, and the admin guard |

Also in `app`: `layout.tsx` (font, store, messages), `globals.css` (**all design values**), `error.tsx`, `not-found.tsx`, `robots.ts`, `sitemap.ts`, `icon.svg`.

### `src/features`: one folder per area

| Folder | What it does |
|---|---|
| `auth` | Register, login, logout, session status, guards, the token refresh listener, tab sync |
| `catalog` | Product cards, gallery, search and filters, "Add to cart" button, JSON-LD for search engines |
| `cart` | Cart view, quantity changes, the "add after login" memory |
| `checkout` | Address choice, placing the order with its idempotency key |
| `orders` | Order list, order detail, status badge |
| `addresses` | Address book and the address form |
| `profile` | Profile form, change password, log out everywhere |
| `support-chat` | The chat window. `useSupportChat` turns the event stream of the AI service into messages |
| `admin/products` `categories` `orders` `users` `documents` `dashboard` | The admin screens |

A feature uses only the files it needs: `api.ts` (calls to the API), `slice.ts` (state that is not from the API), `schemas.ts` (form rules), `hooks/`, `components/`.

### `src/store`: the connection to the API

| File | Job |
|---|---|
| `store.ts` | Creates the Redux store (`makeStore`). Two slices only: `auth` and `supportChat` |
| `provider.tsx` | Makes one store per page load and gives it to the components |
| `hooks.ts` | Typed `useAppDispatch` and `useAppSelector`. Always use these |
| `api.ts` | The single RTK Query API. Features add their endpoints to it |
| `base-query.ts` | Every request goes through this: adds the token, unwraps the answer, turns errors into one type, refreshes after a 401 |
| `refresh.ts` | The only code that refreshes a login |
| `auth-lock.ts` | A lock that makes login, refresh and logout take turns, also between tabs |

### Where data lives

| Kind | Where | Why |
|---|---|---|
| Data from the API (products, cart, orders) | RTK Query cache | It refreshes itself and clears at logout. Never copy it into a slice |
| Access token, login status | `auth` slice | In memory only |
| Search, filters, sorting, page | the address (`?search=...&page=2`) | Pages can be shared, back button works |
| Form input | `react-hook-form` | |
| Open chat | `supportChat` slice | Closed at logout |
| Chat messages | `useState` in `useSupportChat` | Gone at logout and after a reload |
| Anything one component needs | `useState` | |

## How the main flows work

### The API answer, and errors

Every API answer is `{ status, message, data, error }`. `base-query.ts` unwraps it, so a component only sees `data`. A failure becomes one `ApiError` ([src/types/api.ts](src/types/api.ts)) with `status`, a safe `message`, per-field messages `fields` (from a 422), `retryAfter` (from a 429) and a `requestId`. Forms put `fields` under the matching inputs with `applyApiErrors()` ([src/lib/forms.ts](src/lib/forms.ts)).

Money is text (`"499.90"`). `formatMoney()` shows it exactly. The website **never adds prices**: totals come from the API.

### Login, tokens and refresh

This is the most delicate part. Read it before touching `features/auth` or `store`.

**Two tokens**

| | Access token | Refresh token |
|---|---|---|
| Lifetime | 15 minutes | 7 days, renewed on every refresh |
| Where | JavaScript memory (the `auth` slice) | An `HttpOnly` cookie of the API. Our code can never read it |
| Sent | `Authorization: Bearer ...` | By the browser, only to `/api/v1/auth/*` |
| Lost when | the page reloads | the user logs out |

So a stolen script cannot read either token from storage. After a reload the access token is gone, and the website gets a new one with the cookie: that is a *refresh*. Because a guest has no cookie, the website keeps one harmless flag in `localStorage` (`shopease:was-logged-in` = `1`). Without the flag it does not even try.

**Page load**

```
AuthBootstrap (features/auth/components/auth-bootstrap.tsx)
  ├─ flag missing  → status "guest"   (no request)
  └─ flag present  → refreshSession() → new access token → GET /users/me → status "loggedIn"
```

The status is `checking`, `guest` or `authenticated`. While it is `checking`, protected pages show a skeleton. **`checking` is never treated as `guest`**, or every reload would send customers to the login page. `useSession()` turns it into `checking`, `guest`, `unavailable` (logged in, but the profile could not be loaded) or `loggedIn` (with the user and role).

**A request after the token expired**

```
request → 401 → refreshSession() once → repeat the request once
                                  └─ still 401 → the login is over → sessionEnded
```

Code: `base-query.ts` and `refresh.ts`. Details that matter:

- **One refresh at a time.** The API ends the whole login when an old refresh token is used again after 10 seconds (it may be stolen). So ten requests that fail together must cause one refresh. `refresh.ts` keeps one running promise that all of them wait for, and `navigator.locks` does the same between tabs.
- **A refresh result is one of four:** `ok`; `ended` (401: the login is over); `unavailable` (429, 503, network, 500: **keep the login**, show a message, try again later); `stale` (the user logged out or in again while it ran: drop the result). A short outage must never throw customers out.
- **409** means another tab just refreshed. Wait half a second and try again, at most twice.
- **An epoch counter** goes up on every login and logout. A late answer from an old login is recognised and dropped, so it cannot bring back a login that was just ended, and an action of one user cannot run for another.
- **No loop:** login, refresh and logout themselves never trigger a refresh. A wrong password (401) shows a message and nothing else.
- **Proactive refresh:** one minute before the token expires, and when a sleeping tab wakes up, so users rarely hit a 401 at all.

**Logout (and every other way a login ends)**

`sessionEnded` is one Redux action, and [session-listener.ts](src/features/auth/session-listener.ts) does the clean-up for all of them (logout, a refused refresh, another tab logging out):

1. forget the token, status `guest`;
2. remove the flag, the pending product and the checkout key from the browser;
3. close the support chat and delete its messages;
4. clear the whole API cache (cart, orders, profile), so the next user sees nothing of the old one;
5. tell the other tabs (`BroadcastChannel`), which do the same.

If `POST /auth/logout` fails, the website says so and offers to try again, because the cookie would still be valid. It does not pretend to be logged out.

**Several tabs.** A tab that logs out tells the others. A tab opened later restores its login from the same cookie. Four tabs opened at once cause one refresh, not four.

**Register** is `POST /auth/register`, then a login with the same details. A `role` is never sent.

### Add to cart as a guest

1. A guest presses "Add to cart". The product is saved in `sessionStorage` ([features/cart/pending.ts](src/features/cart/pending.ts)) and the guest goes to `/login?next=<this page>`.
2. After login or register, `PendingCartHandler` takes the product out of the storage **first** and then adds it. Taking it first means it is added exactly once, even if the page renders twice. The stored value is checked, because anybody can edit it.
3. The user returns to the page they came from (`next`, checked by `safePath()`).

The API's `PUT /cart/items/{id}` *sets* the quantity. "Add" therefore means "current quantity + new quantity, at most 99" (`nextQuantity()`).

### Checkout

1. The customer picks (or adds) an address. Payment is cash on delivery.
2. The website makes an `Idempotency-Key` (a random UUID) for this attempt and keeps it in `sessionStorage` ([features/checkout/checkout-key.ts](src/features/checkout/checkout-key.ts)).
3. `POST /orders` with that key. If the answer is lost (network, 500, 503), the retry uses **the same key**, and the API returns the order it already made. No double orders, even after a reload or a double click.
4. A changed address or cart gets **a new key**. With the old key the API would return the earlier order.
5. A 409 lists unavailable items (`requested` and `available`). They are shown beside the products, and the cart is loaded again.
6. After success the key is deleted and the customer goes to `/account/orders/<id>?placed=1`.

### Browsing products

The home, category and product pages are drawn on the server, from public data, cached for about a minute ([src/lib/catalog.ts](src/lib/catalog.ts), `"use cache"`), so they are fast and search engines can read them. Search, filters and further pages run in the browser through RTK Query, because they are personal to each visitor, and each customer then uses their own rate limit of the API. Filters live in the address and are checked (`filtersFromParams`), because the API answers 422 to an unknown or empty parameter.

On `/products`, the server draws the plain first page. The client component `ProductBrowser` shows it as it is, and only when the address has filters or a page number does it switch to RTK Query. The page buttons (`ProductPages`) are the same in both cases.

### Roles in the code

- `useSession()` gives `isAdmin` and `isCustomer`. The role comes from `GET /users/me`, never from the token, and is loaded again after any 403.
- `RequireUser` guards cart, checkout and account. `RequireAdmin` guards the whole admin area from `app/admin/layout.tsx`, so a new admin page cannot be left open by mistake.
- `SupportChat` is the one place that decides who sees the chat: only `loggedIn` with role `user`. It loads the chat code on demand, so guests and admins never download it.

## Security

| Topic | What is done |
|---|---|
| Tokens | Access token in memory only. Refresh token in the API's `HttpOnly`, `SameSite=Strict` cookie. Neither is ever in `localStorage`, a URL or a log |
| Roles | Guards are for convenience only. The API decides. Admin buttons are not permission checks |
| Redirects | The `next` address goes through `safePath()`: it refuses `https://...`, `//...`, `/\...`, `javascript:`, control characters and the login pages |
| XSS | React escapes all text. Product text is shown as plain text. `dangerouslySetInnerHTML` is forbidden by lint, with one exception: product JSON-LD, where every `<` becomes `\u003c` |
| Headers | Set in `next.config.ts`: a Content Security Policy (own site and the API only), `X-Frame-Options: DENY`, `nosniff`, referrer policy, permissions policy, HSTS in production. No `X-Powered-By` |
| Forms | `method="post"` (a password can never land in the URL), `autocomplete` set, paste allowed (password managers), checks repeat the API's rules, and the API decides |
| Browser storage | Only: a login flag (`1`), a pending product, a checkout key. See [session-data.ts](src/lib/session-data.ts). All removed at logout. No `redux-persist` |
| Redux DevTools | Off in production, because they would show the token |
| Rate limits | Requests go from the browser to the API, never through a Next.js proxy, so each customer has their own limit. A 429 shows how long to wait and is never retried |
| Uploads | The admin form checks type and size (5 MB, JPEG/PNG/WebP, 8 images). The API checks again, inside the file |
| Logs | Nothing personal is ever logged. `console` is forbidden by lint |
| Packages | `npm audit` in CI. Add a package only when needed |
| Search engines | `robots.ts` keeps them away from private pages. That is not protection |

Known limit: the Content Security Policy allows inline scripts, because Next.js needs them and a stricter policy with nonces would turn off static pages. So the defense is to never insert HTML and to add no scripts from other sites.

## Performance

- **Server Components by default.** `"use client"` is only on the smallest part that needs state or events.
- **Cache Components** (`cacheComponents: true`): the page frame is static, and catalog data streams in inside `<Suspense>`. Catalog functions use `"use cache"` with about one minute of life, and the build does not need the API to run.
- **Images:** `next/image` with `sizes` and a fixed ratio (no jumping), only the main image is high priority, a placeholder when a product has none.
- **Loaded on demand:** the chat window, the admin image manager, dialogs. Admin code stays in the admin routes.
- **Search** waits 300 ms after typing, and ignores the result of an older search.
- **Pages of 20.** Nothing loads everything. `page_size=100` is only for categories.
- **Fonts** through `next/font` (no extra request to another site).
- Targets on a normal phone: LCP under 2.5 s, INP under 200 ms, CLS under 0.1.

### Two Cache Components rules you will meet

A build can fail with these. They are the reason for some odd-looking code:

1. **No randomness while a page is prerendered.** Redux makes random ids when it combines reducers, and RTK's listener middleware does too. So `store.ts` combines the reducers once when the file loads, and `session-listener.ts` is a plain middleware, not `createListenerMiddleware`.
2. **`usePathname()` outside `<Suspense>` blocks prerendering** of dynamic routes. Code that needs the current path in an event or effect reads `window.location` instead.

Also: `StoreProvider` passes `serverState` to Redux. Parts of a page can hydrate later than the rest, and without it they would see a login status that is newer than the server's HTML and report a hydration mismatch.

## Design system

- Every color, font, radius and shadow is defined **once**, in `@theme` in [src/app/globals.css](src/app/globals.css). Tailwind's own palette is switched off, so `bg-blue-500` does nothing, and lint refuses hex values in class names (`bg-[#fff]`).
- Main color is **indigo**, with slate grays and an amber accent. Tokens: `primary`, `primary-hover`, `primary-soft`, `accent`, `background`, `surface`, `muted`, `foreground`, `foreground-muted`, `border`, `border-strong`, `ring`, and `success`, `warning`, `danger` with `-soft` versions. To change the brand, change that file only.
- Pages use `components/ui` (Button, TextField, SelectField, Badge, Dialog, Drawer, ConfirmDialog, ResponsiveTable, Pagination, Skeleton, Alert...). Never build a second button or input. A missing variant is added to the shared one.
- **Order status colors** live in one place: [order-status-badge.tsx](src/features/orders/components/order-status-badge.tsx). The text is always shown too, never the color alone.
- **Mobile first.** Write the phone layout, then add `sm:`, `md:`, `lg:`. Checked at 360, 768, 1024 and 1440 px, with no sideways scrolling. Product grid: 2, 3, 4 columns. Filters: a drawer on phones. Admin tables become cards on phones.
- **Every page has four states:** loading (a skeleton), empty (with a next step), error (with "Try again"), success.
- **Loading is shown in four places:** `loading.tsx` in `(store)`, `(auth)` and `admin` (a skeleton the moment a link is clicked), skeletons inside lists and forms while their data loads, the `loading` prop of `Button` (a spinner and disabled while a request runs, including logout in the header menu), and a thin bar at the top of the page (`TopProgress`) while any request to the API is running longer than 0.3 seconds.
- **Accessibility (WCAG AA):** contrast, keyboard use, visible focus, labels on every field, errors linked with `aria-describedby`, touch targets of 44 px, reduced motion respected. Dialogs, drawers and menus use Radix, which handles focus.

## Coding standards

- TypeScript `strict`. No `any`, no `@ts-ignore` (lint refuses both). Use `unknown` and check it.
- API types are written by hand in `types/`, with the same field names as the API (`full_name`, not `fullName`). Money is a `string`.
- Named exports, except where Next.js needs a default one. Files are `kebab-case.tsx`, components `PascalCase`, hooks `useSomething`.
- A component does one thing. Around 150 lines is the time to split it.
- **No data loading in `useEffect`.** Use RTK Query, or the server for catalog pages.
- Components that use `useSearchParams` or `useUrlParams` are inside `<Suspense>`.
- Handle every error. No empty `catch`, no `console.log`. Do not build JSX inside `try`/`catch` (React cannot catch it there, and lint says so): catch only the request.
- Use the helpers instead of writing a second version: `formatMoney()`, `formatDate()`, `cn()`, `safePath()`, `buildQueryString()`, `applyApiErrors()`.
- Comments explain **why**, not what.
- Prettier formats everything (with the Tailwind plugin sorting classes). Lint, typecheck and format must pass before a change is done.

### Adding a page, step by step

1. Add the API call to the feature's `api.ts`: `api.injectEndpoints({ endpoints: (build) => ({ ... }) })`, with `providesTags` for queries and `invalidatesTags` for mutations (see the tag table in [CLAUDE.md](CLAUDE.md)).
2. Write the component in the feature's `components/`. Handle loading, empty, error and success.
3. Add `src/app/.../page.tsx`: set `metadata`, read parameters, show the component. No logic. Admin pages go under `app/admin` (the layout already guards them); pages for customers are wrapped in `RequireUser`.
4. Use only `components/ui` and theme colors.
5. Run `npm run lint && npm run typecheck && npm run build`, and try it in a browser against the API.

## Checking a change

There are no automated tests. After a change, try these by hand against the API: register, login, reload, add to cart as a guest, checkout, cancel, logout, several tabs, and every admin page.

## Production

- `npm run build` makes the optimized site. It needs the five settings, but **not** a running API.
- The [Dockerfile](Dockerfile) builds a small image (standalone output, not running as root). The `NEXT_PUBLIC_` values are build arguments, because they are written into the browser code: another API address needs another image. `API_INTERNAL_URL` is read when the server starts (`docker run -e API_INTERNAL_URL=...`).

  ```
  docker build -t shopease-web \
    --build-arg NEXT_PUBLIC_API_URL=https://api.example.com \
    --build-arg NEXT_PUBLIC_AI_API_URL=https://ai.example.com \
    --build-arg NEXT_PUBLIC_SITE_URL=https://shop.example.com \
    --build-arg API_INTERNAL_URL=http://api:8000 .
  docker run -p 3000:3000 -e API_INTERNAL_URL=http://api:8000 shopease-web
  ```

- **HTTPS and one parent domain.** The refresh cookie is `SameSite=Strict` and `Secure` in production, so the site and the API must share a parent domain, such as `shop.example.com` and `api.example.com`. Add the site's address to the API's `CORS_ORIGINS`.
- Next.js refuses images from local addresses. That is allowed only in development, or when the API address is `localhost`. A real API has a public host name, so production never gets the exception.
- The [CI workflow](../.github/workflows/frontend.yml) runs install, lint, typecheck, format check, `npm audit`, the build and the Docker build for every change in `frontend/`.
- Before a public launch, give the website server its own rate limit in the API: every server-side catalog request comes from one IP address and shares the API's general limit (the one-minute cache keeps this low).

## Problems and answers

| Problem | Answer |
|---|---|
| The page shows an error or no products | Is the API running? Open http://localhost:8000/health/ready |
| A request fails with a CORS error in the browser console | Open the site as `http://localhost:3000`, not `127.0.0.1` and not another port |
| Logged in, but a reload logs out | Same cause: the refresh cookie only works when the site and the API are both on `localhost` |
| Images do not load | The API address must match `NEXT_PUBLIC_API_URL`, and the image must come from `/media/products/` |
| A 422 on a product list | An unknown or empty parameter reached the API. Build queries with `buildQueryString()` and only known filters |
| The build says "Math.random()" or "usePathname" | See [two Cache Components rules](#two-cache-components-rules-you-will-meet) |
| Product changes appear after a minute | The catalog pages are cached for about a minute. The cart and checkout always use live prices |
| `npm run lint` prints a note that ESLint 9 is end of life | Known. ESLint 10 is not yet supported by the React plugins. We move when they do |

### Not built, because the API does not have it

Password reset, email verification, online payment, refunds, reviews, wishlists, coupons. There is no "Forgot password" link, because it would lead nowhere.
