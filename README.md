# Contact-scraper
Python tool that collects published business contacts from company websites and exports them to CSV.

# Contact Scraper

A small Python tool that collects published business contacts (emails, phone numbers and social links) from a list of company websites and exports them to CSV.

## Setup
    pip install -r requirements.txt

## Usage
Add one website per line to `companies.txt`, then run:

    python scraper.py scrape companies.txt
    python scraper.py export contacts.csv
    python scraper.py remove someone@example.com   # delete and never collect again

## How it works
- Checks up to 6 pages per site (home, contact, about, team), 1 second apart
- Obeys `robots.txt`
- Saves results in `contacts.db` with the source page and date

## Limitations
- Misses contacts loaded by JavaScript or hidden in images
- Reads phone numbers from `tel:` links only

## Tests
    python -m unittest

## Responsible use
Contact details can be personal data. Follow the data protection laws that apply to you, tell people where you got their details, and honour opt-outs.
