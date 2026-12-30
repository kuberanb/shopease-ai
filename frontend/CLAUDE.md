# ShopEase Website

The website of the ShopEase store: the shop for customers and the admin area, in one Next.js app.

- **Scope:** website only. All business rules, prices, stock and permissions belong to the API in [services/ecommerce-service](../services/ecommerce-service/CLAUDE.md).
- **Roles:** guests browse the catalog, a `user` (customer) shops, an `admin` manages the store.
- **Current state:** all seven phases of the [build order](#build-order) are built and were tried in a browser against the API. [README.md](README.md) explains the code and the flows for people new to the project; this file holds the rules.

This file is the agreed design. When a change affects a page, rule, token or setting described here, update this file (and the README, if a flow changed) in the same change. When the API changes, its own `CLAUDE.md` is right and this file must follow.

Points that were open at the start have been tried since, and their result is written where they appear.

## Stack

| Part | Choice | Notes |
|---|---|---|
| Framework | Next.js 16.5, React 19.3 | App Router with `cacheComponents: true` |
| Runtime | Node 22, npm | commit `package-lock.json` |
| Language | TypeScript 6.0, `strict` | not 7: `typescript-eslint`, which Next's lint setup uses, needs a version below 6.1 |
| Lint and format | ESLint 9, Prettier with its Tailwind plugin | not ESLint 10: the React, import and accessibility plugins do not support it yet. `npm run lint` may print a note that ESLint 9 is end of life: known, and harmless |
| State | Redux Toolkit 2 with RTK Query | |
| Design | Tailwind CSS 4, `radix-ui`, `lucide-react`, `sonner` | Radix only for dialogs, drawers and menus, because keyboard and focus handling is hard to get right |
| Forms | `react-hook-form` with `zod` | |

## Commands

Run everything from `frontend`. The API must run too, see its [README](../services/ecommerce-service/README.md).

| Task | Command |
|---|---|
| Install packages | `npm ci` |
| Start the website | `npm run dev`, then open http://localhost:3000 |
| Check code | `npm run lint` |
| Check types | `npm run typecheck` |
| Format code | `npm run format` |
| Production build | `npm run build` |

A change is finished only when lint, typecheck, format and build pass, and the changed pages were tried in a browser against the running API, at phone and desktop width.

`npm start` runs the production build. It prints a note that `output: "standalone"` needs `node .next/standalone/server.js`; `next start` still works for a local check. `package-lock.json` must stay in sync with `package.json`: after changing a dependency run `npm install`, and check with `npm ci --dry-run`, because CI and Docker use `npm ci`.

**Local set-up:** the API needs an admin to try `/admin`: `uv run python -m scripts.create_admin` in `services/ecommerce-service`. Demo data (products with pictures, and addresses, orders in every status and a cart for one customer) comes from `uv run python -m scripts.seed_demo` in the API folder, with the API running. It asks for an existing admin and customer login and creates no accounts.

## Folder structure

```
frontend/
├── CLAUDE.md
├── README.md                   # setup and deployment, for people
├── .env                        # settings of this computer, never committed
├── .env.example                # template for .env, committed
├── next.config.ts              # security headers, image addresses, Cache Components
├── public/
│   └── media/products/         # product images in development, saved by the API, never committed
└── src/
    ├── app/                    # routes only
    │   ├── layout.tsx          # fonts, StoreProvider, messages
    │   ├── globals.css         # the only place with design values
    │   ├── error.tsx  not-found.tsx  sitemap.ts  robots.ts  icon.svg
    │   ├── (store)/            # layout with header, footer and support chat
    │   │   ├── page.tsx        # home
    │   │   ├── products/  products/[slug]/  categories/[slug]/
    │   │   ├── cart/  checkout/
    │   │   └── account/        # profile, security, addresses, orders, orders/[id]
    │   ├── (auth)/             # login, register
    │   └── admin/              # dashboard, products, categories, orders, users, documents (layout holds RequireAdmin)
    ├── features/
    │   ├── auth/  catalog/  cart/  checkout/  orders/
    │   ├── addresses/  profile/  support-chat/
    │   └── admin/              # products/  categories/  orders/  users/  documents/  dashboard/
    ├── components/
    │   ├── ui/                 # Button, Input, Field, Badge, Dialog, Drawer, Table, Pagination, Skeleton
    │   └── layout/             # Header, Footer, MobileMenu, AccountNav, AdminSidebar
    ├── store/
    │   ├── store.ts  provider.tsx  hooks.ts
    │   ├── api.ts              # the one base API and its cache tags
    │   ├── base-query.ts       # token, response format, errors, retry after a 401
    │   ├── refresh.ts          # the only code that refreshes a login
    │   └── auth-lock.ts        # the lock that login, refresh and logout share
    ├── lib/                    # config, catalog (server), api-client, money, dates, cn, safe-path,
    │                           # query-string, forms, validation, session-data, browser-storage,
    │                           # use-url-params, use-debounced-value
    └── types/                  # API types shared by several features
```

Each feature uses these files, and only the ones it needs:

| File | Job | Must not |
|---|---|---|
| `api.ts` | RTK Query endpoints, added with `injectEndpoints` | create a second `createApi` |
| `slice.ts` | State that does not come from the API | copy API data |
| `schemas.ts` | `zod` schemas of the forms | |
| `types.ts` | Types of this feature's API data | |
| `hooks/` | Logic shared by its components | return JSX |
| `components/` | What the user sees | call `fetch` |

- Imports go one way: `app` → `features` → `components`, `store`, `lib`, `types`. Shared code never imports from a feature, with two exceptions that belong to the login: `store/` uses the `auth` and `supportChat` slices and `session-listener.ts`, and the header parts in `components/layout` (`account-menu`, `mobile-menu`, `cart-link`) use hooks of `auth` and `cart`. Do not add others.
- One feature may use another feature's hooks, but not its inner components. Code that several features need moves to `components` or `lib`.
- Customer code never imports from `features/admin`, so customers never download it.
- A `page.tsx` reads the parameters, sets the metadata and shows one or a few feature components. It contains no logic.
- Code that two features need, such as turning address form values into API input, goes to a file the features may both import (`features/addresses/mappers.ts` is used by checkout), never into a component of the other feature.

## Pages

| Page | Route | Access | API, under `/api/v1` |
|---|---|---|---|
| Home | `/` | public | `GET /categories`, `GET /products` |
| Product list, search | `/products` | public | `GET /products`, `GET /categories` |
| Category | `/categories/[slug]` | public | `GET /products?category=`, `GET /categories` |
| Product | `/products/[slug]` | public | `GET /products/{slug}`, `PUT /cart/items/{product_id}` |
| Register | `/register` | guest | `POST /auth/register`, `POST /auth/login` |
| Login | `/login` | guest | `POST /auth/login`, `GET /users/me` |
| Cart | `/cart` | logged in | `GET, DELETE /cart`; `PUT, DELETE /cart/items/{product_id}` |
| Checkout | `/checkout` | logged in | `GET /cart`; `GET, POST /addresses`; `POST /orders` |
| Profile | `/account` | logged in | `GET, PATCH /users/me` |
| Security | `/account/security` | logged in | `POST /users/me/password`, `POST /auth/logout-all` |
| Addresses | `/account/addresses` | logged in | `GET, POST /addresses`; `PATCH, DELETE /addresses/{id}` |
| Orders | `/account/orders` | logged in | `GET /orders` |
| Order, confirmation | `/account/orders/[id]` | logged in | `GET /orders/{id}`, `POST /orders/{id}/cancel` |
| Dashboard | `/admin` | admin | `total` of `GET /admin/orders`, `/admin/products` and `/admin/users` |
| Products | `/admin/products` | admin | `GET /admin/products` |
| New product | `/admin/products/new` | admin | `POST /admin/products`, `GET /admin/categories` |
| Edit product | `/admin/products/[id]` | admin | `GET, PATCH /admin/products/{id}`; `POST /admin/products/{id}/stock`; `GET /admin/categories` |
| Images, on the same page | `/admin/products/[id]` | admin | `POST /admin/products/{id}/images`; `PUT /admin/products/{id}/images/order`; `PATCH, DELETE /admin/products/{id}/images/{image_id}` |
| Categories | `/admin/categories` | admin | `GET, POST /admin/categories`; `PATCH /admin/categories/{id}` |
| Orders | `/admin/orders` | admin | `GET /admin/orders` |
| Order | `/admin/orders/[id]` | admin | `GET /admin/orders/{id}`, `PATCH /admin/orders/{id}/status`, `GET /admin/users/{id}` |
| Users | `/admin/users` | admin | `GET /admin/users`, `PATCH /admin/users/{id}` |
| Documents | `/admin/documents` | admin | AI service: `GET /documents`, `POST /documents/upload`, `DELETE /documents/{id}`. The list loads again every 3 seconds while a document is waiting or processing |

- Used everywhere: `POST /auth/refresh` and `POST /auth/logout`. The header shows the search, categories, cart count and account menu.
- After checkout the customer goes to `/account/orders/[id]?placed=1`, which adds a thank-you message to the normal order page.
- "Logged in" includes admins, because the API lets an admin shop too. The support chat is the exception, see [support chat](#support-chat).

## Talking to the API

### Who calls what

| Caller | Calls | Why |
|---|---|---|
| Browser, with RTK Query | everything personal, everything for admins, and catalog search, filters and further pages | the API limits requests by IP, so each customer uses their own limit |
| Next.js server, in `lib/catalog.ts` | public catalog data for the home, category and product pages | fast first view, and search engines can read it |

- Never send browser requests through a Next.js route or rewrite. All customers would then share one IP address and one rate limit, and the login cookie would need extra handling.
- The server never fetches personal data and never has a token.

### Response format

The AI service answers with plain JSON and `{ detail }` for errors, so its endpoints pass `baseUrl: config.aiApiBase` and `plain: true`. For the store API, every response is `{ status, message, data, error }`. `base-query.ts` unwraps it once, so components receive only `data`. Every failure becomes the same type:

```ts
type ApiError = {
  status: number | "network";
  message: string;               // from the API, safe to show
  fields: Record<string, string>; // from data.errors of a 422
  data: unknown;                  // such as the missing items of a refused checkout
  retryAfter: number | null;      // seconds, from the Retry-After header
  requestId: string | null;       // from X-Request-ID, shown with a crash
};
```

| Status | What the website does |
|---|---|
| 401 | Refresh once and repeat, see [login](#login-and-roles) |
| 403 | Load `GET /users/me` again, because the role may have changed |
| 404 | "Not found" page, or a message inside a form |
| 409 | Show the API's message and load the affected data again |
| 413, 415 | Show the message at the upload field |
| 422 | Show each message under its field, any other one above the form |
| 429 | Show how long to wait. Never retry automatically |
| 500 | General message with the request id |
| 503, no network | Message with a "Try again" button |

Only `GET` requests may be repeated automatically, and only after a refresh or by the user. The one write that is safe to repeat is checkout, because of its key.

### Cache tags

| Tag | Set by | Refreshed after |
|---|---|---|
| `Me` | `GET /users/me` | profile update, 403 |
| `Cart` | `GET /cart` | every cart change, checkout, also when it was refused |
| `Address` | `GET /addresses` | every address change, because the default can move |
| `Order` | customer and admin orders | checkout, cancel, status change |
| `Product` | customer and admin products | product, stock and image changes, category changes, checkout, cancel, status change |
| `Category` | customer and admin categories | category changes |
| `User` | admin users | role or active changes |
| `Document` | documents of the AI service | upload, also a failed one, and delete |

`PUT /cart/items/{id}` returns the whole cart. The two `DELETE` calls return `null`, so the cart must be loaded again.

### API behavior to know

| Behavior | What to do |
|---|---|
| Unknown query parameters give a 422, and so do empty ones such as `min_price=` | Build the query from known filters only and leave out unused ones. Never pass on the page's own parameters, such as `utm_source` |
| `PUT /cart/items/{id}` sets the quantity, it does not add | "Add to cart" loads the cart first, then sends the current quantity plus the new one, at most 99 |
| `available: false` on a cart item | Mark the item and block checkout until it is removed or reduced |
| Money is text, such as `"499.90"` | Show it with `formatMoney()`. Never use `parseFloat`, and never calculate a total: use the one from the API |
| Product data has no currency | `NEXT_PUBLIC_CURRENCY` must match `CURRENCY` of the API. Carts and orders bring their own `currency`, use that one |
| There is no endpoint for one category | Find it by slug in `GET /categories?page_size=100` |
| Order items have no slug and no image | Show them as text, without a link |
| `order.history` shows who made a change and the note only to admins | Two types, not one with optional fields |
| Admin orders contain only a `user_id` | Load the customer on the order page, not for every row of the list |
| `GET /admin/users` finds only an exact email | Label the field "Exact email" |
| `date_to` is not included, and dates need a time zone | Send the start of the next day, as ISO time with `Z` |
| Stock changes by a difference, such as `{ "change": 25 }` | The form asks how many to add or remove, never the new total |
| In a `PATCH`, a left-out field stays and `null` clears it | Send only changed fields. Send `null` only for an emptied `phone` or `line2` |
| Users, categories and products cannot be deleted | Offer "Deactivate", not "Delete" |
| There is no statistics endpoint | The dashboard shows counts only, with `page_size=1`. No revenue |

### Checkout

1. The customer chooses or adds an address. The default one is chosen at first. Payment is cash on delivery only.
2. Create one `Idempotency-Key` with `crypto.randomUUID()` for this attempt. Keep it in `sessionStorage`, so it survives a reload.
3. A full-screen `LoadingOverlay` covers the page from the click until the order page is shown. `useTransition` keeps it on during the page change too: placing the order empties the cart, so the page would otherwise show "Your cart is empty" for a moment.
4. If the result is unknown (no network, 500, 503), repeat with **the same key**. The API then returns the order that was already placed.
5. A new address or a changed cart needs a **new key**. With the old one, the API could return an earlier order.
6. A 409 with `data.items` lists each product with `requested` and `available`. Show it next to the products and load the cart again.
7. After success, delete the key and go to the order page. If a later attempt says that the cart is empty, point to the orders page, because the first attempt may have worked.

## Login and roles

### Tokens

| | Access token | Refresh token |
|---|---|---|
| Lifetime | 15 minutes, from `expires_in` | 7 days, renewed on every refresh. A login lasts at most 30 days |
| Kept in | memory only, in the `auth` slice | an `HttpOnly`, `SameSite=Strict` cookie of the API, which our code cannot read |
| Sent as | `Authorization: Bearer` header | by the browser, only to `/api/v1/auth` |
| Never | in `localStorage`, `sessionStorage`, a cookie of ours, a URL or a log | read, copied or stored by our code |

- `login`, `refresh`, `logout` and `logout-all` use `credentials: "include"`. Without it, the browser ignores the cookie that the API sets or clears. All other requests leave it out.
- The `auth` slice holds only `accessToken`, `expiresAt` and `status`. The user comes from `GET /users/me` through RTK Query.

### Login status

| Status | Meaning | Protected pages show |
|---|---|---|
| `checking` | the page was just opened and the login is being restored | a skeleton |
| `guest` | not logged in | the login page, with `next` |
| `loggedIn` | token and user are loaded | the page |

Never treat `checking` as `guest`. Otherwise every reload sends a logged-in customer to the login page.

The `auth` slice stores `authenticated`, but `useSession()` is what components use, and it returns one of four states: `checking`, `guest`, `unavailable` (logged in, but `GET /users/me` failed: show "Try again", do not redirect and do not log out) and `loggedIn` (with `user`, `isAdmin`, `isCustomer`). The slice also keeps an `epoch` that goes up on every login and logout, so a late answer from an older login can be recognised and dropped.

### Flows

| Action | Steps |
|---|---|
| Register | Check the form → `POST /auth/register` → log in with the same details → continue as after a login. A used email (409) and a too common password (422) appear under their field. Never send a `role` |
| Login | `POST /auth/login` → keep the token → `GET /users/me` → go to `next`; without one, a user goes home and an admin to `/admin`. A wrong login (401) shows the API's one general message, and never triggers a refresh |
| Page load | With the `shopease:was-logged-in` flag in `localStorage`: refresh → `GET /users/me` → `loggedIn`. Without it: `guest`, and no request. The flag is only `1` and holds nothing personal. If the restore finds no login, the status becomes `guest`. If the server or network is down, the visitor is shown as `guest` with the message "We could not restore your login", but the flag stays, so a reload tries again |
| Refresh in time | One minute before `expiresAt`, and when a sleeping tab becomes visible with an old token |
| Refresh after a 401 | Refresh once, then repeat the request once. A second 401 ends the login |
| Logout | `POST /auth/logout` → clean up → home |
| Log out on all devices | Confirm → `POST /auth/logout-all` → clean up → login page |
| Change password | `POST /users/me/password` → stay logged in. The message says that other devices were logged out |

**Clean up** always means all of these, in one place: forget the token, `api.util.resetApiState()`, remove the flag, the pending product and the checkout key, close and empty the chat, and tell the other tabs. It is done by `sessionMiddleware` in `features/auth/session-listener.ts`, which reacts to the one action `sessionEnded`, so a logout, a refused refresh and a logout in another tab all clean up the same way.

If the logout request fails, say so and offer to try again. The cookie would still be valid, so pretending to be logged out would be wrong on a shared computer.

### What a refresh result means

| Result | Action |
|---|---|
| 200 | Replace the token |
| 401 | The login is over. Clean up. On a protected page go to `/login?next=...` with "Please log in again", on a public page simply become a guest |
| 409 | Another tab just refreshed. Wait half a second and try again, at most twice, now with the new cookie |
| 429, 503, no network | **Do not log out.** Keep the login and show "Try again". A short outage must not throw customers out |

### Only one refresh at a time

The API ends the whole login when an old refresh token is used again after 10 seconds, because it may be stolen. Parallel refreshes could therefore log customers out.

- Inside a tab, `refresh.ts` keeps one running promise, and every waiting request uses it.
- Between tabs, `navigator.locks` lets them take turns.
- Login and logout use the same lock, so a late refresh cannot bring back a login that was just ended. The lock is not reentrant: code that holds it must never call `refresh()`.
- Tabs inform each other of a login or logout through a `BroadcastChannel`. The receiving tab clears its data and checks its login again, but does not send a message itself.
- Before a request is repeated after a refresh, check that the same user is still logged in. Otherwise one user's action could run for another.

### Roles

- The role comes from `GET /users/me`, never from the token. The API checks it on every request, so a removed admin loses access immediately.

**What each role sees** (tried in a browser):

| | Guest | Customer (`user`) | Admin |
|---|---|---|---|
| Public pages (home, products, category, product) | yes | yes | yes |
| `/login`, `/register` | yes | sent on | sent on |
| `/cart`, `/checkout`, `/account/...` | login page, with `next` | yes | yes |
| `/admin/...` | login page, with `next` | "not found" page | yes |
| "Add to cart" | asks to log in, adds afterwards | adds | adds |
| Header menu | Log in, Sign up | My account, My orders, Addresses, Log out | those, plus Admin dashboard (from `accountLinks(role)`) |
| After login goes to | `next`, else home | `next`, else home | `next`, else `/admin` |
| Support chat | no | **yes** | no, on no page |

Only `accountLinks()` in `features/auth/nav-links.ts` decides the menu links, and only `SupportChat` decides the chat.
- `RequireUser` guards `account` and `checkout`, and the cart page. `RequireAdmin` guards everything in `admin`, from its layout, so a new admin page cannot be left open by mistake.
- A customer who opens `/admin` sees the "not found" page. A logged-in user who opens login or register is sent on.
- **These guards are only for convenience. The API is the real protection.** Next.js cannot check a login on its server, because the browser sends the refresh cookie only to `/api/v1/auth`. So there is no login check in `proxy.ts`, and HTML from the server never contains private data.
- Hiding a button is never a permission check. Expect a 403 from every admin request.

### Add to cart without a login

1. Save `{ productId, quantity }` in `sessionStorage` and go to `/login?next=<this page>`. The link to register keeps `next`.
2. After login or register, remove the saved product first and then add it, so it is added only once.
3. Return to the page and show "Added to cart", or the error.

### Form rules

These repeat the API's rules to give faster feedback. The API decides.

| Field | Rule |
|---|---|
| Password when registering, new password | 8 to 128 characters. No symbol rules. The API can also refuse a customer's common password, but this check is temporarily off |
| Password at login | 1 to 128 characters. Do not check more, or older passwords stop working |
| Name, address lines, city, state | 1 to 200 characters |
| Phone | optional `+`, then 7 to 20 digits, spaces, `(`, `)` or `-`, starting and ending with a digit |
| Postal code | 2 to 12 letters, digits, spaces or `-` |
| Country | two letters, chosen from a list |
| Slug | lower-case letters and digits with single `-`, at most 200. Suggested from the name |
| SKU | letters, digits, `.`, `_`, `-`, at most 64 |
| Price | 0 or more, at most 2 decimals, sent as text |
| Description, alt text, order note | at most 10,000, 300 and 500 characters |
| Search | at most 100 characters |
| Image | JPEG, PNG or WebP, at most 5 MB, at most 8 per product, one file per request |

Set `autocomplete` on login and address fields (`email`, `current-password`, `new-password`, `postal-code` and so on), and allow pasting, so password managers work.

Every password input uses `PasswordField` from `components/ui`. Its eye button shows or hides the text, and it starts hidden.

## State

| Kind of state | Where |
|---|---|
| Data from the API | RTK Query, never copied into a slice or `useState` |
| Token, login status, open chat | two small slices: `auth` and `supportChat` |
| Chat messages | `useState` in `useSupportChat`, gone when the chat disappears |
| Search, filters, sorting, page number | the URL, so a page can be shared and the back button works |
| Form input | `react-hook-form` |
| Something only one component needs | `useState` |

- `makeStore()` creates the store, and `StoreProvider` calls it once per page load. Never export a global store: on the server, it would share data between customers.
- Use the typed `useAppDispatch` and `useAppSelector` from `store/hooks.ts`.
- Do not use `redux-persist`. It would write personal data to the browser's storage.
- Update the cart optimistically only for quantity changes, and undo it when the request fails. Everything else waits for the API.

## Design

Every color, font, radius and shadow is defined once, in `@theme` in `app/globals.css`. Changing the brand color means changing that file only.

```css
@import "tailwindcss";

@theme {
  --color-*: initial; /* switches off Tailwind's own palette */
  --color-primary: #4f46e5;
  /* ... one line for each token below */
}
```

| Token | Value | Use |
|---|---|---|
| `primary` | `#4f46e5` | main buttons, links, selected items |
| `primary-hover` | `#4338ca` | hover and pressed |
| `primary-soft` | `#eef2ff` | quiet background, with `primary-hover` text |
| `primary-foreground` | `#ffffff` | text on `primary` and `danger` |
| `accent` | `#fbbf24` | small highlights such as "New", never text |
| `accent-foreground` | `#0f172a` | text on `accent` |
| `background` | `#f8fafc` | page |
| `surface` | `#ffffff` | cards, dialogs, header |
| `muted` | `#f1f5f9` | quiet areas, skeletons |
| `foreground` | `#0f172a` | text |
| `foreground-muted` | `#475569` | secondary text |
| `border` | `#e2e8f0` | cards and lines, decoration only |
| `border-strong` | `#64748b` | input fields, which must be easy to see |
| `ring` | `#4f46e5` | keyboard focus |
| `success`, `success-soft` | `#15803d`, `#f0fdf4` | in stock, delivered |
| `warning`, `warning-soft` | `#b45309`, `#fffbeb` | needs attention |
| `danger`, `danger-soft` | `#b91c1c`, `#fef2f2` | errors, cancel, deactivate |

- With the palette switched off, a class such as `bg-blue-500` has no effect. Values in brackets such as `bg-[#fff]` still work in Tailwind, so they are forbidden by this rule and must be refused in review.
- Pages use `components/ui`. Never build a second button, input, badge or dialog. A missing variant is added to the shared one.
- One font, Inter, through `next/font`. One radius for controls and one for cards. Spacing only from Tailwind's scale.
- Join classes with `cn()` from `lib/cn.ts`.
- Light theme only in version 1. The tokens allow a dark one later.

### Order status

`OrderStatusBadge` is the only place with these colors. The text is always shown, never the color alone.

| Status | Text on background |
|---|---|
| `pending` | `foreground-muted` on `muted` |
| `confirmed` | `primary-hover` on `primary-soft` |
| `shipped` | `warning` on `warning-soft` |
| `delivered` | `success` on `success-soft` |
| `cancelled` | `danger` on `danger-soft` |

### Responsive

Write the phone layout first and add `sm:`, `md:`, `lg:`, `xl:` for more space. Check 360, 768, 1024 and 1440 px. A page never scrolls sideways.

| Part | Phone | Tablet | Desktop |
|---|---|---|---|
| Product grid | 2 columns | 3 | 4 |
| Filters | drawer | drawer | sidebar |
| Header | menu button, search below | menu button, search | full navigation |
| Cart, checkout | summary below | summary below | summary beside, stays visible |
| Admin tables | one card per row | table | table |
| Admin navigation | drawer | drawer | sidebar |

### Every page and form

- Loading is shown at once: `loading.tsx` in `(store)`, `(auth)` and `admin`, skeletons inside lists, `Button loading` for every action that calls the API (also logout), and `TopProgress` (a bar at the top while any API request runs longer than 0.3 s). New routes under these groups get the first one for free; new actions must use `Button loading`.
- A failed request is not a missing page. Catalog pages show `ServerErrorState` (its "Try again" draws the page again on the server) when the API cannot be reached, and call `notFound()` only when the API answered that the item does not exist.
- Four states: loading (a skeleton in the final size), empty (with a next step, such as "Continue shopping"), error (with "Try again") and success.
- Accessibility at WCAG AA: 4.5:1 contrast for text and 3:1 for controls, everything works with the keyboard, focus is visible, every field has a label, errors are linked with `aria-describedby`, touch targets are at least 44 px, and `prefers-reduced-motion` is respected.
- Use real HTML elements: `<button>` for actions, `<a>` for links, one `<h1>` per page.
- Product images use `alt_text`, or the product name when it is empty. A product without images shows a neutral placeholder.
- Ask for confirmation before anything that is hard to undo: cancelling an order, deleting an image or address, emptying the cart, a role change or a deactivation.
- An admin cannot demote or deactivate themselves, so do not offer it on their own row.

## Support chat

The answers come from the [AI service](../services/ai-service/README.md), as a stream of events: `POST /ask/{conversation_id}`, and `POST /ask/{conversation_id}/approval` after a click on Approve or Reject.

| Who | Sees the chat |
|---|---|
| Customer, logged in with the role `user` | yes, on store and account pages |
| Guest | no |
| Admin | no, on no page, not even in the store |
| While the login is `checking` | no |

- The check is in one place: `SupportChat` shows nothing unless the status is `loggedIn` and `GET /users/me` returned the role `user`. It loads the rest with `next/dynamic` after that check, so guests and admins do not download it.
- A round button at the bottom right opens a panel. On phones the panel fills the screen. On larger screens it can be dragged by its title, always stays on the screen, and starts at the bottom right again after a reload. It must not cover the checkout button or the cart summary.
- The panel has a header, a welcome text, the message list and an input. Approve and Reject appear only while the AI service waits for them. The customer can also ask something else instead: then nothing is cancelled.
- The welcome text says that it is an AI assistant. Never show "online" signs or a typing animation. Customers would believe that a person is reading. The steps shown ("Looking up your order…") are real events.
- The request goes through `baseQuery` like every other one, so an expired login is refreshed. With `onEvent`, `callApi` passes on the events of a stream instead of returning JSON.
- `useSupportChat` holds the conversation and `ChatPanel` only shows it. The hook is used in `ChatWidget`, so closing the window keeps the chat.
- Logout closes the chat and deletes its messages. They are never stored in the browser. A reload starts a new conversation.
- The panel works as a dialog: focus moves into it, Escape closes it, and focus returns to the button.

## Security

- **Headers** are set in `next.config.ts` for every page:

  | Header | Value |
  |---|---|
  | `Content-Security-Policy` | see below |
  | `X-Content-Type-Options` | `nosniff` |
  | `X-Frame-Options` | `DENY` |
  | `Referrer-Policy` | `strict-origin-when-cross-origin` |
  | `Permissions-Policy` | camera, microphone and location off |
  | `Strict-Transport-Security` | `max-age=31536000`, in production only |

  Also set `poweredByHeader: false`.

- **Content Security Policy:** `default-src 'self'`; `script-src 'self' 'unsafe-inline'`; `style-src 'self' 'unsafe-inline'`; `img-src 'self' data: blob:` and the API; `connect-src 'self'`, the API and the AI service; `font-src 'self'`; `object-src 'none'`; `base-uri 'self'`; `form-action 'self'`; `frame-ancestors 'none'`. Development also needs `'unsafe-eval'` and the address for live reload. See [known gaps](#known-gaps) for why inline scripts are allowed.
- **Scripts from others:** none. No analytics or widgets without a decision recorded here.
- **Text from the API** is always shown as text. `dangerouslySetInnerHTML` is allowed only for the search engine data of a product, with every `<` replaced by `\u003c`.
- **The `next` address** goes through `safePath()`. It must resolve to our own origin and may not be login or register. Refuse `https://...`, `//...`, `/\...` and `javascript:`.
- **Secrets** do not belong in this app. Everything that starts with `NEXT_PUBLIC_` is readable by anyone.
- **Logs and error reports** never contain tokens, passwords, addresses or request bodies.
- Redux DevTools are off in production, because they show the token.
- Forms use `method="post"`, so a password can never land in the URL if JavaScript fails.
- `robots.ts` keeps search engines away from `/admin`, `/account`, `/cart`, `/checkout`, `/login` and `/register`. This is not protection.
- Run `npm audit` before a release. Add a package only when it is needed and maintained.

## Performance

- Components are Server Components. Add `"use client"` only to the smallest part that needs state or events, such as the "Add to cart" button and not the whole product page.
- `lib/catalog.ts` uses `"use cache"` with a `cacheLife` of about one minute. Failed requests are not cached.
- The page frame is static, and catalog data arrives inside `<Suspense>`. Call `await connection()` before loading it, so the build works without a running API. **Tried: the build works with the API stopped.**
- An unknown product or category shows the "not found" page, with `noindex`, but the HTTP status is **200**, not 404. **Tried: this cannot be changed here.** The status is sent before the data in a `<Suspense>` boundary is known, and loading the data before it would make the page wait for the API on every visit and need the API at build time. Search engines honor `noindex`, and `sitemap.ts` lists only real products, so this is accepted. Do not try to fix it by moving the lookup out of `<Suspense>`.
- Images use `next/image` with correct `sizes` and a fixed ratio, so nothing jumps. Only the main image of a page loads first, all others when needed.
- The chat, image manager and large dialogs load when opened. Admin code stays in the admin routes.
- Search waits 300 ms after typing and ignores the result of an older search.
- The plain product lists (`FirstPage`) come cached from the server. With filters, and from page 2 on, `ProductBrowser` loads them in the browser. Both use `ProductPages` for the page buttons.
- Lists use pages of 20. Never load everything. `page_size=100` is only for categories.
- Targets on a normal phone: LCP under 2.5 s, INP under 200 ms, CLS under 0.1.

### Cache Components rules found while building

A build fails for these, and they explain some code that looks odd. Keep to them:

1. **No randomness while a page is prerendered.** Redux makes a random action name when it combines reducers, and RTK's `createListenerMiddleware` makes random ids. So `store.ts` calls `combineReducers` once when the file loads (not inside `makeStore`), and `session-listener.ts` is a plain middleware.
2. **`usePathname()` outside `<Suspense>` blocks prerendering of dynamic routes.** In guards and click handlers, read `window.location.pathname` and `window.location.search` in the effect or handler instead. `useUrlParams` (which uses `usePathname`) must be inside `<Suspense>`: the page that uses a component with it wraps it.
3. **`StoreProvider` passes `serverState`** (the fresh state of the new store) to Redux. Parts of a page can hydrate later than the rest. Without it, they would see a login status that is newer than the server's HTML, and React reports a hydration mismatch (for example the account menu, which shows a skeleton while `checking`).
4. **Do not build JSX inside `try`/`catch`.** React cannot catch rendering errors there (lint rule `react-hooks/error-boundaries`). Put only the request in `try`, and return the error state after it.

**For search engines:** `generateMetadata` for product and category pages, a title, a description and a canonical address without filters on every public page, Open Graph tags for shared links, `Product` data as JSON-LD, and `sitemap.ts` with the active products and categories.

## Settings

Only `lib/config.ts` reads `process.env`, apart from `next.config.ts`, which runs before the app exists and reads the API address and `NODE_ENV` itself. `config.ts` checks the values with `zod`, and the app stops with a clear message if one is missing.

| Setting | Example | Notes |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | used by the browser |
| `NEXT_PUBLIC_AI_API_URL` | `http://localhost:8001` | the AI service, used by the browser |
| `API_INTERNAL_URL` | `http://127.0.0.1:8000` | used by the Next.js server only. `localhost` is slow on Windows |
| `NEXT_PUBLIC_SITE_URL` | `http://localhost:3000` | for canonical addresses and the sitemap |
| `NEXT_PUBLIC_CURRENCY` | `INR` | must match `CURRENCY` of the API |

- `NEXT_PUBLIC_` values are fixed at build time. Another environment needs another build.
- Open the site at `http://localhost:3000`, not `127.0.0.1`. The API accepts only the addresses in its `CORS_ORIGINS`, and the login cookie needs the same host name for both.
- In production, the site and API need HTTPS and a shared parent domain, such as `shop.example.com` and `api.example.com`. The refresh cookie depends on it.
- `next/image` accepts images only from the API's `/media/products/` address. Next.js 16 refuses local addresses, so `dangerouslyAllowLocalIP` is on in development, and when `NEXT_PUBLIC_API_URL` itself is `localhost` (a production build tried on this computer). A real API has a public host name, so a deployed site never gets it.
- `.env` is ignored by Git. `.env.example` is committed: a new setting goes there, in the README and in the table above.
- The [Dockerfile](Dockerfile) takes the five settings as build arguments (`NEXT_PUBLIC_` values are written into the browser code), and `API_INTERNAL_URL` is read again at start. `output: "standalone"` makes the small image.

## Coding standards

- No `any` and no `@ts-ignore`. Use `unknown` and check it.
- Write API types by hand in `types.ts`, with the same field names as the API (`full_name`, not `fullName`). Money is `string`.
- Named exports, except where Next.js needs a default one. Files are `kebab-case.tsx`, components `PascalCase`, hooks `useSomething`.
- A component does one thing. When it passes about 150 lines, split it.
- No data loading in `useEffect`. Use RTK Query, or the server for catalog pages.
- Components that use `useSearchParams` are inside `<Suspense>`.
- Handle every error. No empty `catch`, no `console.log`.
- Comments explain why, not what.
- Use the helpers: `formatMoney()`, `formatDate()`, `cn()`, `safePath()`. Do not write a second version.
- Dates come in UTC. Show them in the customer's time zone, in the browser only, because the server's zone would differ.

## What to check by hand

The project has no automated tests, as the owner decided. After a change to one of these parts, try its points in a browser, because a mistake here costs money or logs people out.

| Part | Must be true |
|---|---|
| Refresh | ten requests with a 401 cause one refresh; every row of [what a refresh result means](#what-a-refresh-result-means); no endless loop; a wrong login causes no refresh |
| Logout | everything in "clean up" is gone; a late refresh does not bring the login back; a failed logout is reported |
| Guards | `checking` never redirects; a customer cannot see admin pages; the chat appears only for the role `user` |
| Checkout | a retry uses the same key; a new address or a changed cart uses a new one |
| Add to cart | adds to the current quantity, stops at 99, and adds the pending product once |
| Helpers | `safePath()` refuses every address from [security](#security); `formatMoney()` keeps `"9999999999.99"` exact; `buildQueryString()` drops empty values; `filtersFromParams()` drops values the API would refuse |

## Build order

All phases are done. The list stays as a record of the order, and of what each phase holds. Each one ended with all checks passing and its pages tried in a browser.

| Phase | Delivers |
|---|---|
| 1. Foundation | Project setup, theme, shared UI components, layout, store, API client, settings, headers, and trying out the open points about Cache Components |
| 2. Auth | Register, login, token refresh, logout, logout on all devices, several tabs, guards for user and admin |
| 3. Catalog | Home, product list, search, filters, category and product pages, search engine data |
| 4. Cart and checkout | Cart, adding without a login, addresses, checkout, confirmation |
| 5. Account | Profile, password, orders with timeline and cancel, support chat interface |
| 6. Admin | Dashboard, products, stock, images, categories, orders, users |
| 7. Production | CI in `.github/workflows/frontend.yml`, Dockerfile, README, accessibility and speed check |

Notes:

- The project was made by hand, not with `create-next-app`, which would replace this file.
- `frontend/.gitignore` covers `next-env.d.ts`, `*.tsbuildinfo`, `coverage/` and `public/media/`. The `.gitignore` at the repository root covers `node_modules/`, `.next/` and `.env*`.
- CI is `.github/workflows/frontend.yml`: install, lint, typecheck, format check, `npm audit`, build, Docker build.
- Not tried: the proactive refresh and a refresh after a real 15-minute expiry in a browser (a reload does restore the login through the same refresh code), a screen reader, and a speed measurement with Lighthouse.

## Known gaps

- **Missing in the API, so there are no pages for it:** password reset, email verification, online payment, refunds, reviews, wishlists and coupons. Do not show a "Forgot password" link that leads nowhere.
- **The chat starts empty after a reload.** The AI service saves the messages, but has no endpoint to load them.
- **Inline scripts are allowed** by the Content Security Policy, because Next.js needs them. A stricter policy with nonces would turn off static pages and caching. So the defense against foreign scripts is to never insert HTML and to add no scripts from others.
- **One IP address for all server requests.** The Next.js server shares the API's general limit of 300 requests per minute. The cache keeps this low, but many different product pages at once, such as a search engine visit, could reach it. Give the website server its own limit in the API before a public launch.
- **Catalog pages can be about a minute old** after an admin changes a product. Cart and checkout always use the live price and stock.
