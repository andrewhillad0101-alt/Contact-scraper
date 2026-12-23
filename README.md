# contact-scraper

Collects published business emails, phone numbers and social links from company websites.

    python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    # add websites to companies.txt, one per line
    python scraper.py scrape companies.txt
    python scraper.py export contacts.csv
    python scraper.py remove someone@example.com   # delete and never collect again

Tests: `python -m unittest`

## What it does
- Reads the home page plus contact, about and team pages (6 pages per site, 1 second apart).
- Obeys robots.txt. If it cannot be read because of an error or refusal, the site is skipped.
- Stores the source page and date for every contact in `contacts.db`.

## Limits
- Pages that load contacts with JavaScript, or hide emails as images or "name [at] domain", are missed.
- Phone numbers are read from `tel:` links only.
- `person_email` means "not a common role address", so check these before use.

## Use responsibly
Named work emails are personal data. Check your obligations (Sri Lanka PDPA, GDPR for EU contacts),
tell people where you got their details, and honour opt-outs with `remove`.
