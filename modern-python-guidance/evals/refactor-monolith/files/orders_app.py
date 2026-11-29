import argparse
import smtplib
import sqlite3
import sys
from datetime import datetime

DB = sqlite3.connect("orders.db")
DB.execute(
    "CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, customer TEXT, "
    "email TEXT, items TEXT, total REAL, created TEXT, status TEXT)"
)
CACHE = {}


def add_order(customer, email, items):
    # items: "sku:qty:price,sku:qty:price"
    total = 0
    for part in items.split(","):
        sku, qty, price = part.split(":")
        total += int(qty) * float(price)
    # discounts
    if total > 500:
        total = total * 0.9
    elif total > 100:
        total = total * 0.95
    if customer.lower().startswith("vip"):
        total = total * 0.97
    if datetime.now().weekday() == 5:  # saturday promo
        total = total - 5
    if total < 0:
        total = 0
    created = datetime.now().isoformat()
    cur = DB.execute(
        "INSERT INTO orders (customer, email, items, total, created, status) "
        "VALUES ('%s', '%s', '%s', %s, '%s', 'new')" % (customer, email, items, total, created)
    )
    DB.commit()
    CACHE.clear()
    try:
        s = smtplib.SMTP("localhost", 25)
        s.sendmail("shop@example.com", email, "Subject: Order\n\nThanks %s, total %.2f" % (customer, total))
        s.quit()
    except Exception:
        print("could not send email")
    print("order %d created, total %.2f" % (cur.lastrowid, total))
    return cur.lastrowid


def report(min_total=0):
    if min_total in CACHE:
        rows = CACHE[min_total]
    else:
        rows = DB.execute("SELECT customer, total FROM orders WHERE total >= %s" % min_total).fetchall()
        CACHE[min_total] = rows
    by = {}
    for c, t in rows:
        by[c] = by.get(c, 0) + t
    for c, t in sorted(by.items(), key=lambda x: -x[1]):
        print("%-20s %10.2f" % (c, t))
    return by


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")
    a = sub.add_parser("add")
    a.add_argument("customer")
    a.add_argument("email")
    a.add_argument("items")
    r = sub.add_parser("report")
    r.add_argument("--min-total", type=float, default=0)
    args = p.parse_args()
    if args.cmd == "add":
        add_order(args.customer, args.email, args.items)
    elif args.cmd == "report":
        report(args.min_total)
    else:
        p.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
