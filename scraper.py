"""Collect published business contacts from a list of company websites."""
import argparse, csv, re, sqlite3, sys, time
from datetime import date
from urllib.parse import unquote, urldefrag, urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

AGENT = "ContactScraper/1.0"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PAGE_HINT = re.compile(r"contact|about|team|people|management", re.I)
ROLES = {"info", "sales", "contact", "hello", "admin", "support", "hr", "careers",
         "office", "enquiries", "inquiries", "marketing", "accounts", "mail"}
FREEMAIL = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com"}
SOCIAL = ("linkedin.com", "facebook.com", "instagram.com", "x.com", "twitter.com")


def host(url):
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def business_email(email, site):
    """Keep the company's own domain, or a free mailbox named after the company."""
    local, domain = email.split("@")
    if domain == site or domain.endswith("." + site):
        return True
    name = site.split(".")[0].replace("-", "")
    return domain in FREEMAIL and len(name) > 3 and name in re.sub(r"[._-]", "", local)


def extract(html, url, site):
    soup = BeautifulSoup(html, "html.parser")
    found, links, emails = set(), [], set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        low = href.lower()
        if low.startswith("mailto:"):
            emails.update(EMAIL.findall(unquote(href[7:].split("?")[0])))
        elif low.startswith("tel:"):
            number = re.sub(r"[^\d+]", "", unquote(href[4:]))
            if 7 <= len(number.lstrip("+")) <= 15:
                found.add(("phone", number))
        else:
            link = urldefrag(urljoin(url, href))[0]
            h = host(link)
            if any(h == s or h.endswith("." + s) for s in SOCIAL):
                if "share" not in link.lower():
                    found.add(("social", link))
            elif h == site and PAGE_HINT.search(link + " " + a.get_text()):
                links.append(link)
    for tag in soup(["script", "style"]):
        tag.decompose()
    emails.update(EMAIL.findall(soup.get_text(" ")))
    for e in (e.lower() for e in emails):
        if business_email(e, site):
            role = e.split("@")[0] in ROLES
            found.add(("role_email" if role else "person_email", e))
    return found, links


def get(session, url):
    try:
        r = session.get(url, timeout=15)
    except requests.RequestException as err:
        print(f"  failed {url}: {err}", file=sys.stderr)
        return None
    return r


def robots_for(session, start):
    rp = RobotFileParser()
    r = get(session, urljoin(start, "/robots.txt"))
    if r is None or r.status_code >= 500 or r.status_code in (401, 403, 429):
        rp.disallow_all = True  # cannot confirm permission, so skip the site
    elif r.ok:
        rp.parse(r.text.splitlines())
    else:
        rp.allow_all = True
    return rp


def crawl(session, start, max_pages=6, delay=1.0):
    """Yield (kind, value, source_url) from the home page and contact/about/team pages."""
    site = host(start)
    robots = robots_for(session, start)
    queue, seen = [start], set()
    while queue and len(seen) < max_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if not robots.can_fetch(AGENT, url):
            print(f"  not allowed or robots.txt unavailable: {url}", file=sys.stderr)
            continue
        time.sleep(delay)
        r = get(session, url)
        if r is None or not r.ok or "html" not in r.headers.get("content-type", ""):
            continue
        if host(r.url) != site:
            if len(seen) > 1:
                continue
            site, robots = host(r.url), robots_for(session, r.url)  # home page redirected
            if not robots.can_fetch(AGENT, r.url):
                continue
        found, links = extract(r.text, r.url, site)
        queue.extend(links)
        for kind, value in sorted(found):
            yield kind, value, r.url


def connect(path="contacts.db"):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS contacts(
            company TEXT, kind TEXT, value TEXT, source_url TEXT, collected_on TEXT,
            UNIQUE(company, value));
        CREATE TABLE IF NOT EXISTS do_not_contact(value TEXT PRIMARY KEY);""")
    return db


def save(db, company, kind, value, source):
    if db.execute("SELECT 1 FROM do_not_contact WHERE value=?", (value.lower(),)).fetchone():
        return 0
    return db.execute("INSERT OR IGNORE INTO contacts VALUES(?,?,?,?,?)",
                      (company, kind, value, source, date.today().isoformat())).rowcount


def remove(db, value):
    db.execute("INSERT OR IGNORE INTO do_not_contact VALUES(?)", (value.lower(),))
    return db.execute("DELETE FROM contacts WHERE lower(value)=?", (value.lower(),)).rowcount


def export(db, path):
    rows = db.execute("SELECT * FROM contacts ORDER BY company, kind, value")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([c[0] for c in rows.description])
        for row in rows:
            # A leading tab stops Excel reading a value as a formula or dropping "+"
            w.writerow(["\t" + v if v[:1] in "=+-@" else v for v in row])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scrape").add_argument("file", help="one website per line")
    sub.add_parser("export").add_argument("file", nargs="?", default="contacts.csv")
    sub.add_parser("remove", help="delete and never collect again").add_argument("value")
    args = p.parse_args()
    db = connect()
    if args.cmd == "scrape":
        session = requests.Session()
        session.headers["User-Agent"] = AGENT
        with open(args.file, encoding="utf-8-sig") as f:
            sites = [s.strip() for s in f if s.strip() and not s.startswith("#")]
        for s in sites:
            start = s if "://" in s else "https://" + s
            print(start)
            new = sum(save(db, host(start), *item) for item in crawl(session, start))
            db.commit()
            print(f"  {new} new contacts")
    elif args.cmd == "export":
        export(db, args.file)
        print("Saved", args.file)
    else:
        print("Removed", remove(db, args.value), "rows")
        db.commit()


if __name__ == "__main__":
    main()
