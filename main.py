"""Bachelorsportal scraper — fetches bachelor's degree program data.

Usage:
    python main.py                          # Scrape all categories
    python main.py --start 0                # Start from category index 0
    python main.py --categories "Computer Sciences,Finance"  # Specific categories
    python main.py --concat                 # Concatenate all output files
"""

import argparse
import json
import logging
import threading
from pathlib import Path

import pandas as pd

from scraper import PortalClient, parse_program_details
from scraper import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bachelorsportal")


def divide_list(lst: list, n: int) -> list[list]:
    """Split a list into n roughly equal chunks."""
    if n <= 0:
        return [lst]
    k, remainder = divmod(len(lst), n)
    chunks = []
    start = 0
    for i in range(n):
        size = k + (1 if i < remainder else 0)
        chunks.append(lst[start:start + size])
        start += size
    return chunks


def fetch_ids_worker(client: PortalClient, query: str, start: int, results: list, lock: threading.Lock):
    """Thread worker to fetch program IDs for a given offset."""
    ids = client.fetch_program_ids(query, start=start)
    with lock:
        results.extend(ids)


def fetch_details_worker(
    client: PortalClient, id_batch: list[str], category: str,
    results: list, lock: threading.Lock,
):
    """Thread worker to fetch details for a batch of program IDs."""
    for program_id in id_batch:
        raw = client.fetch_program_details(program_id)
        if raw is None:
            continue
        parsed = parse_program_details(raw, program_id)
        if parsed:
            parsed["category"] = category
            with lock:
                results.append(parsed)


def scrape_category(client: PortalClient, category: str, query: str):
    """Scrape all programs for a single category."""
    logger.info("=== Scraping category: %s ===", category)

    # Phase 1: Fetch program IDs (threaded)
    all_ids: list[str] = []
    lock = threading.Lock()
    threads = []

    offsets = list(range(0, config.SEARCH_PAGE_SIZE * config.ID_FETCH_THREADS, config.SEARCH_PAGE_SIZE))
    for offset in offsets:
        t = threading.Thread(target=fetch_ids_worker, args=(client, query, offset, all_ids, lock))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    unique_ids = list(set(all_ids))
    logger.info("Found %d unique program IDs for %s", len(unique_ids), category)

    if not unique_ids:
        return

    # Phase 2: Fetch details (threaded)
    all_details: list[dict] = []
    threads = []
    batches = divide_list(unique_ids, config.DETAIL_FETCH_THREADS)

    for batch in batches:
        if not batch:
            continue
        t = threading.Thread(
            target=fetch_details_worker,
            args=(client, batch, category, all_details, lock),
        )
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    logger.info("Fetched details for %d programs in %s", len(all_details), category)

    # Save output
    if all_details:
        save_output(all_details, category)


def save_output(records: list[dict], category: str):
    """Save scraped data to Excel and JSON."""
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = category.replace("/", "-").replace(" ", "_")

    df = pd.DataFrame(records)
    xlsx_path = config.OUTPUT_DIR / f"Bachelorsportal_{safe_name}.xlsx"
    json_path = config.OUTPUT_DIR / f"Bachelorsportal_{safe_name}.json"

    df.to_excel(xlsx_path, index=False)
    df.to_json(json_path, orient="records", indent=2)
    logger.info("Saved %d records to %s", len(records), xlsx_path)


def concat_outputs():
    """Concatenate all output files into a single file."""
    if not config.OUTPUT_DIR.exists():
        logger.error("Output directory not found: %s", config.OUTPUT_DIR)
        return

    dfs = []
    for xlsx in config.OUTPUT_DIR.glob("Bachelorsportal_*.xlsx"):
        try:
            dfs.append(pd.read_excel(xlsx))
        except Exception as e:
            logger.warning("Failed to read %s: %s", xlsx, e)
            json_fallback = xlsx.with_suffix(".json")
            if json_fallback.exists():
                dfs.append(pd.read_json(json_fallback))

    if not dfs:
        logger.warning("No output files found to concatenate.")
        return

    combined = pd.concat(dfs, ignore_index=True).drop_duplicates()
    out_path = config.OUTPUT_DIR / "Bachelorsportal_combined.xlsx"
    combined.to_excel(out_path, index=False)
    logger.info("Combined %d records into %s", len(combined), out_path)


def main():
    parser = argparse.ArgumentParser(description="Scrape bachelor programs from Bachelorsportal.com")
    parser.add_argument("--start", type=int, default=0, help="Category index to start from (default: 0)")
    parser.add_argument("--categories", type=str, help="Comma-separated list of specific categories to scrape")
    parser.add_argument("--concat", action="store_true", help="Concatenate all output files and exit")
    args = parser.parse_args()

    if args.concat:
        concat_outputs()
        return

    # Load category payload
    if not config.PAYLOAD_FILE.exists():
        logger.error("Payload file not found: %s", config.PAYLOAD_FILE)
        return

    with open(config.PAYLOAD_FILE, "r") as f:
        payload = json.load(f)

    client = PortalClient()

    # Filter categories if specified
    if args.categories:
        requested = {c.strip() for c in args.categories.split(",")}
        categories = [(k, v) for k, v in payload.items() if k in requested]
    else:
        categories = list(payload.items())[args.start:]

    logger.info("Scraping %d categories (starting at index %d)", len(categories), args.start)

    for category, query in categories:
        scrape_category(client, category, query)

    logger.info("All categories complete.")


if __name__ == "__main__":
    main()
