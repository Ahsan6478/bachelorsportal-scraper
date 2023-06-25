# Bachelorsportal Scraper

Automated scraper for collecting bachelor's degree program data from Bachelorsportal.com. Extracts detailed program information across 120+ degree categories using proxy rotation and multi-threaded fetching.

## Features

- **Multi-threaded scraping** — parallel ID fetching and detail extraction for speed.
- **Proxy rotation** — Smartproxy integration with rotating ports for IP diversity.
- **24 data fields** per program including fees, duration, requirements, and more.
- **Retry logic** — automatic retries on failed requests.
- **Multi-format export** — Excel and JSON output per category.
- **Concatenation** — combine all category outputs into a single file.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Fill in your proxy credentials and API token in .env
```

## Usage

```bash
# Scrape all categories
python main.py

# Start from a specific category index
python main.py --start 50

# Scrape specific categories only
python main.py --categories "Computer Sciences,Finance"

# Combine all outputs into one file
python main.py --concat
```

## Project Structure

```
bachelorsportal-scraper/
├── main.py                     # CLI entry point with threading orchestration
├── scraper/
│   ├── config.py               # Environment config and validation
│   ├── client.py               # API client with proxy rotation
│   └── parser.py               # Response parsing and field extraction
├── payload_bachelors.json      # Category-to-query mapping (120+ categories)
├── output/                     # Generated data files (gitignored)
├── .env.example
├── requirements.txt
└── .gitignore
```

## Data Fields Extracted

| Field | Description |
|---|---|
| program_id | Unique program identifier |
| name | Program name |
| university | University name |
| about | Program summary |
| start_date | Program start date |
| language | Teaching language |
| ielts_score | Required IELTS score |
| credits | Credit value |
| disciplines | Associated disciplines |
| description | Full program description |
| program_content | Curriculum details |
| requirements | Entry requirements |
| living_cost_min/max | Living cost range |
| tuition_amount | Tuition fee |
| tuition_currency | Fee currency |
| tuition_type | National/International |
| duration_fulltime | Full-time duration |
| duration_parttime | Part-time duration |
| application_deadline | Deadline date |
| link | Program URL |
