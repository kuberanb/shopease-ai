"""Fill a development database with demo data, to try the whole shop by hand.

It talks to the RUNNING API, like a browser does, so every rule is applied: stock, prices, order
totals, status history and payments are made by the API and are not written by hand.

It makes categories, products with pictures and, for one customer, addresses, orders in every
status and a cart. It creates NO accounts and holds no passwords: it asks for the login of an
admin and of a customer that already exist (register the customer on the website first).

Run it with the API started:  uv run python -m scripts.seed_demo
Another API address:           uv run python -m scripts.seed_demo http://localhost:8000

Running it again is safe: what exists is skipped. Never run it against a real shop.
"""

import io
import json
import logging
import sys
import uuid
from getpass import getpass
from typing import Any
from urllib import error, request

from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger("seed")

# name, slug, active
CATEGORIES = [
    ("Electronics", "electronics", True),
    ("Clothing", "clothing", True),
    ("Home & Kitchen", "home-kitchen", True),
    ("Books", "books", True),
    ("Sports & Outdoors", "sports-outdoors", True),
    ("Beauty", "beauty", True),
    ("Seasonal (archived)", "seasonal-archived", False),
]

# Colors of the pictures, per category: (dark, light)
PALETTES = {
    "electronics": ((30, 41, 59), (99, 102, 241)),
    "clothing": ((131, 24, 67), (244, 114, 182)),
    "home-kitchen": ((120, 53, 15), (251, 191, 36)),
    "books": ((22, 78, 99), (56, 189, 248)),
    "sports-outdoors": ((20, 83, 45), (74, 222, 128)),
    "beauty": ((88, 28, 135), (192, 132, 252)),
    "seasonal-archived": ((51, 65, 85), (148, 163, 184)),
}

# name, sku, category slug, price, stock, active, description
PRODUCTS = [
    (
        "Wireless Headphones",
        "DEMO-EL-001",
        "electronics",
        "3999.00",
        40,
        True,
        "Over-ear Bluetooth headphones with 30 hours of battery and a soft carrying case.",
    ),
    (
        "USB-C Fast Charger 65W",
        "DEMO-EL-002",
        "electronics",
        "1499.00",
        120,
        True,
        "Compact charger for phones, tablets and laptops.",
    ),
    (
        "Mechanical Keyboard",
        "DEMO-EL-003",
        "electronics",
        "5499.00",
        25,
        True,
        "Hot-swappable keys, white backlight, aluminium frame.",
    ),
    (
        "Portable Speaker",
        "DEMO-EL-004",
        "electronics",
        "2799.50",
        3,
        True,
        "Water resistant speaker with deep bass. Only a few left.",
    ),
    (
        "Smart Watch Lite",
        "DEMO-EL-005",
        "electronics",
        "6999.00",
        0,
        True,
        "Heart rate, sleep tracking and 7 days of battery. Out of stock.",
    ),
    (
        "Cotton T-Shirt",
        "DEMO-CL-001",
        "clothing",
        "499.90",
        200,
        True,
        "Soft 100% cotton t-shirt with a relaxed fit.",
    ),
    (
        "Denim Jacket",
        "DEMO-CL-002",
        "clothing",
        "2499.00",
        18,
        True,
        "Classic blue denim jacket with a warm lining.",
    ),
    (
        "Running Shoes",
        "DEMO-CL-003",
        "clothing",
        "3299.00",
        60,
        True,
        "Light and breathable shoes for daily runs.",
    ),
    (
        "Wool Scarf",
        "DEMO-CL-004",
        "clothing",
        "799.00",
        45,
        True,
        "Warm merino wool scarf in a classic check.",
    ),
    (
        "Ceramic Coffee Mug",
        "DEMO-HK-001",
        "home-kitchen",
        "349.50",
        150,
        True,
        "Hand-glazed 350 ml mug, dishwasher safe.",
    ),
    (
        "Non-stick Frying Pan",
        "DEMO-HK-002",
        "home-kitchen",
        "1199.00",
        35,
        True,
        "26 cm pan with a cool-touch handle.",
    ),
    (
        "Bamboo Cutting Board",
        "DEMO-HK-003",
        "home-kitchen",
        "649.00",
        70,
        True,
        "Large board with a juice groove.",
    ),
    (
        "LED Desk Lamp",
        "DEMO-HK-004",
        "home-kitchen",
        "1299.00",
        0,
        True,
        "Adjustable lamp with three light modes. Out of stock.",
    ),
    (
        "Stainless Water Bottle",
        "DEMO-HK-005",
        "home-kitchen",
        "699.00",
        90,
        True,
        "Keeps drinks cold for 24 hours or hot for 12.",
    ),
    (
        "The Art of Programming",
        "DEMO-BK-001",
        "books",
        "899.00",
        55,
        True,
        "A friendly guide to thinking like a programmer.",
    ),
    (
        "Mindful Mornings",
        "DEMO-BK-002",
        "books",
        "349.00",
        80,
        True,
        "Short daily practices for a calmer start to the day.",
    ),
    (
        "World Cuisine Cookbook",
        "DEMO-BK-003",
        "books",
        "1199.00",
        22,
        True,
        "120 recipes from 30 countries, with photos.",
    ),
    (
        "Yoga Mat Pro",
        "DEMO-SP-001",
        "sports-outdoors",
        "1299.00",
        65,
        True,
        "6 mm non-slip mat with a carrying strap.",
    ),
    (
        "Adjustable Dumbbell Set",
        "DEMO-SP-002",
        "sports-outdoors",
        "4999.00",
        12,
        True,
        "Two dumbbells from 2 to 12 kg.",
    ),
    (
        "Camping Tent 2P",
        "DEMO-SP-003",
        "sports-outdoors",
        "5999.00",
        9,
        True,
        "Two-person tent, sets up in five minutes.",
    ),
    (
        "Vitamin C Face Serum",
        "DEMO-BT-001",
        "beauty",
        "749.00",
        110,
        True,
        "Brightening serum for every skin type.",
    ),
    (
        "Herbal Shampoo",
        "DEMO-BT-002",
        "beauty",
        "399.00",
        140,
        True,
        "Gentle shampoo with neem and aloe.",
    ),
    (
        "Matte Lipstick Set",
        "DEMO-BT-003",
        "beauty",
        "999.00",
        48,
        True,
        "Set of four long-lasting shades.",
    ),
    (
        "Old Holiday Lights",
        "DEMO-SE-001",
        "seasonal-archived",
        "299.00",
        15,
        False,
        "Hidden product in a hidden category, to test the admin filters.",
    ),
]

# The customer's address book. The first one is the default.
ADDRESSES = [
    (
        "Demo Customer",
        "+91 98765 43210",
        "12 Park Street",
        "Flat 4B",
        "Kolkata",
        "West Bengal",
        "700016",
        "IN",
        True,
    ),
    (
        "Demo Customer",
        "+91 98765 43210",
        "88 Salt Lake Sector V",
        None,
        "Kolkata",
        "West Bengal",
        "700091",
        "IN",
        False,
    ),
]

# address index, items [(sku, quantity)], what happens to the order afterwards
ORDERS = [
    (0, [("DEMO-EL-001", 1), ("DEMO-HK-001", 2)], ["confirmed", "shipped", "delivered"]),
    (1, [("DEMO-CL-003", 1)], ["confirmed", "shipped"]),
    (0, [("DEMO-BK-001", 2), ("DEMO-BK-002", 1)], ["confirmed"]),
    (0, [("DEMO-SP-001", 1)], ["customer-cancel"]),
    (0, [("DEMO-BT-001", 2), ("DEMO-BT-003", 1)], []),
    (1, [("DEMO-CL-002", 1)], ["admin-cancel"]),
    (0, [("DEMO-EL-003", 1), ("DEMO-EL-002", 1)], ["confirmed", "shipped", "delivered"]),
    (0, [("DEMO-HK-002", 1), ("DEMO-HK-005", 3)], []),
]

# Left in the cart on purpose.
CART = [("DEMO-CL-001", 2), ("DEMO-SP-003", 1)]


class Api:
    """A very small client for the API. It keeps a token, like the website does."""

    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/") + "/api/v1"
        self.token: str | None = None
        # Login is limited to 20 a minute, so each user logs in once and the token is reused.
        self._tokens: dict[str, str] = {}

    def call(
        self,
        method: str,
        path: str,
        body: Any = None,
        *,
        headers: dict[str, str] | None = None,
        raw: tuple[bytes, str] | None = None,
        allow: tuple[int, ...] = (),
    ) -> tuple[int, Any]:
        """Returns (status, data). A status that is not 2xx and not in `allow` stops the script."""
        head = dict(headers or {})
        if self.token:
            head["Authorization"] = f"Bearer {self.token}"
        data = None
        if raw is not None:
            data, head["Content-Type"] = raw
        elif body is not None:
            data = json.dumps(body).encode()
            head["Content-Type"] = "application/json"
        req = request.Request(self.base + path, data=data, method=method, headers=head)  # noqa: S310
        try:
            with request.urlopen(req) as response:  # noqa: S310
                status, text = response.status, response.read()
        except error.HTTPError as exc:
            status, text = exc.code, exc.read()
        except error.URLError as exc:
            sys.exit(f"Cannot reach the API at {self.base}: {exc.reason}. Is it running?")
        payload = json.loads(text) if text else {}
        if not 200 <= status < 300 and status not in allow:
            message = payload.get("message") if isinstance(payload, dict) else payload
            sys.exit(f"{method} {path} gave {status}: {message}")
        return status, payload.get("data") if isinstance(payload, dict) else None

    def login(self, email: str, password: str) -> None:
        if email not in self._tokens:
            self.token = None
            _, data = self.call("POST", "/auth/login", {"email": email, "password": password})
            self._tokens[email] = data["access_token"]
        self.token = self._tokens[email]


def make_image(title: str, slug: str, variant: int, fmt: str) -> bytes:
    """A clean 800 x 800 picture in the colors of the category, with the product name."""
    dark, light = PALETTES[slug]
    size = 800
    image = Image.new("RGB", (size, size), dark)
    draw = ImageDraw.Draw(image)
    # A soft diagonal gradient.
    for y in range(size):
        mix = y / size
        color = tuple(int(dark[i] * (1 - mix) + light[i] * mix) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color)
    # Shapes that differ by variant, so the pictures of one product are not the same.
    shapes = [
        lambda: draw.ellipse((420, 80, 760, 420), fill=(*light, 255), outline=None),
        lambda: draw.rounded_rectangle((90, 90, 400, 400), 40, fill=(255, 255, 255)),
        lambda: draw.polygon([(400, 90), (740, 420), (60, 420)], fill=(255, 255, 255)),
    ]
    shapes[variant % 3]()
    try:
        font = ImageFont.truetype("arial.ttf", 56)
        small = ImageFont.truetype("arial.ttf", 30)
    except OSError:
        font = ImageFont.load_default(size=56)
        small = ImageFont.load_default(size=30)
    words, lines, line = title.split(), [], ""
    for word in words:
        if len(line + " " + word) > 16 and line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    lines.append(line)
    top = 480
    for text in lines[:3]:
        draw.text((60, top), text, font=font, fill=(255, 255, 255))
        top += 70
    draw.text((60, 730), f"ShopEase demo - view {variant + 1}", font=small, fill=(255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, fmt, quality=88)
    return buffer.getvalue()


def multipart(
    fields: dict[str, str], file_name: str, content_type: str, content: bytes
) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    body = b""
    for name, value in fields.items():
        head = f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
        body += f"{head}{value}\r\n".encode()
    body += (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="{file_name}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode()
        + content
        + f"\r\n--{boundary}--\r\n".encode()
    )
    return body, f"multipart/form-data; boundary={boundary}"


def seed_catalog(api: Api, admin: tuple[str, str]) -> dict[str, dict[str, Any]]:
    """Categories, products and images. Returns the products by sku."""
    api.login(*admin)
    categories: dict[str, str] = {}
    _, page = api.call("GET", "/admin/categories?page_size=100")
    for item in page["items"]:
        categories[item["slug"]] = item["id"]
    for name, slug, active in CATEGORIES:
        if slug not in categories:
            _, created = api.call(
                "POST", "/admin/categories", {"name": name, "slug": slug, "is_active": active}
            )
            categories[slug] = created["id"]
            logger.info("category %s created", name)

    existing: dict[str, dict[str, Any]] = {}
    page_number = 1
    while True:
        _, page = api.call("GET", f"/admin/products?page_size=100&page={page_number}")
        for item in page["items"]:
            existing[item["sku"]] = item
            existing[item["slug"]] = item  # a product made by hand may use the same slug
        if page_number * page["page_size"] >= page["total"]:
            break
        page_number += 1

    formats = [
        ("JPEG", "image/jpeg", "jpg"),
        ("PNG", "image/png", "png"),
        ("WEBP", "image/webp", "webp"),
    ]
    products: dict[str, dict[str, Any]] = {}
    for index, (name, sku, slug_cat, price, stock, active, description) in enumerate(PRODUCTS):
        slug = name.lower().replace("&", "and")
        slug = "-".join("".join(c if c.isalnum() else " " for c in slug).split())
        if sku in existing or slug in existing:
            products[sku] = existing.get(sku) or existing[slug]
            continue
        _, product = api.call(
            "POST",
            "/admin/products",
            {
                "category_id": categories[slug_cat],
                "name": name,
                "slug": slug,
                "sku": sku,
                "description": description,
                "price": price,
                "stock": stock,
                "is_active": active,
            },
        )
        # One to three pictures. Each product uses a different count and format.
        for view in range(1 + index % 3):
            fmt, content_type, extension = formats[(index + view) % 3]
            content = make_image(name, slug_cat, view, fmt)
            body, header = multipart(
                {"alt_text": f"{name}, view {view + 1}"},
                f"{slug}-{view + 1}.{extension}",
                content_type,
                content,
            )
            api.call("POST", f"/admin/products/{product['id']}/images", raw=(body, header))
        products[sku] = product
        logger.info("product %-28s %s", name, "(hidden)" if not active else "")
    return products


def seed_shopping(
    api: Api, customer: tuple[str, str], products: dict[str, dict[str, Any]]
) -> list[tuple[str, list[str]]]:
    """Addresses, orders and a cart of one customer. Returns the orders the admin must move on."""
    api.login(*customer)
    _, current = api.call("GET", "/addresses")
    address_ids = [item["id"] for item in current["items"]]
    if not address_ids:
        for full_name, phone, line1, line2, city, state, postal, country, default in ADDRESSES:
            body = {
                "full_name": full_name, "phone": phone, "line1": line1, "city": city,
                "state": state, "postal_code": postal, "country": country, "is_default": default,
            }  # fmt: skip
            if line2:
                body["line2"] = line2
            _, created = api.call("POST", "/addresses", body)
            address_ids.append(created["id"])
        logger.info("addresses: %d", len(ADDRESSES))

    pending_admin_steps: list[tuple[str, list[str]]] = []
    _, mine = api.call("GET", "/orders?page_size=1")
    if mine["total"] == 0:
        for address_index, items, steps in ORDERS:
            for sku, quantity in items:
                api.call("PUT", f"/cart/items/{products[sku]['id']}", {"quantity": quantity})
            _, order = api.call(
                "POST",
                "/orders",
                {"address_id": address_ids[min(address_index, len(address_ids) - 1)]},
                headers={"Idempotency-Key": str(uuid.uuid4())},
            )
            logger.info("order %s", order["order_number"])
            if steps == ["customer-cancel"]:
                api.call("POST", f"/orders/{order['id']}/cancel")
            elif steps:
                pending_admin_steps.append((order["id"], steps))

    for sku, quantity in CART:
        api.call("PUT", f"/cart/items/{products[sku]['id']}", {"quantity": quantity})
    logger.info("cart: %d products", len(CART))
    return pending_admin_steps


def run_admin_steps(
    api: Api, admin: tuple[str, str], steps_by_order: list[tuple[str, list[str]]]
) -> None:
    api.login(*admin)
    for order_id, steps in steps_by_order:
        for step in steps:
            status = "cancelled" if step == "admin-cancel" else step
            note = {
                "confirmed": "Payment on delivery confirmed by phone.",
                "shipped": "Handed to the courier.",
                "delivered": "Delivered and paid in cash.",
                "cancelled": "Cancelled at the customer's request.",
            }[status]
            api.call("PATCH", f"/admin/orders/{order_id}/status", {"status": status, "note": note})
        logger.info("order %s moved through: %s", order_id[:8], ", ".join(steps))


def ask_login(role: str, *, optional: bool = False) -> tuple[str, str] | None:
    """Asks for an existing account. The password is not shown and is never saved."""
    suffix = " (press Enter to skip)" if optional else ""
    email = input(f"{role} email{suffix}: ").strip()
    if not email and optional:
        return None
    return email, getpass(f"{role} password (it stays hidden): ")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    api = Api(base)
    admin = ask_login("Admin")
    customer = ask_login("Customer, for addresses, orders and a cart", optional=True)
    assert admin is not None  # noqa: S101 - ask_login only returns None when optional

    products = seed_catalog(api, admin)
    if customer is not None:
        # Orders are made first and moved on by the admin afterwards, so that stock is used and
        # returned exactly as in the real shop.
        run_admin_steps(api, admin, seed_shopping(api, customer, products))
    logger.info("Done. Log in on the website and look around.")


if __name__ == "__main__":
    main()
