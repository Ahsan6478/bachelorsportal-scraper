"""API client for Bachelorsportal search and reflector endpoints."""

import logging
import threading
import time

import requests

from scraper import config

logger = logging.getLogger(__name__)


class PortalClient:
    """Handles all HTTP requests to Bachelorsportal APIs with proxy rotation."""

    SEARCH_URL = "https://search.prtl.co/2023-02-23/"
    REFLECTOR_URL = "https://reflector.prtl.co/"

    def __init__(self):
        self._port_lock = threading.Lock()
        self._current_port = config.PROXY_PORT_START

    def _next_proxy(self) -> dict:
        """Get next rotating proxy with thread-safe port increment."""
        with self._port_lock:
            port = self._current_port
            self._current_port += 1
            if self._current_port > config.PROXY_PORT_END:
                self._current_port = config.PROXY_PORT_START

        proxy_url = (
            f"http://{config.PROXY_USERNAME}:{config.PROXY_PASSWORD}"
            f"@{config.PROXY_SERVER}:{port}"
        )
        return {"http": proxy_url, "https": proxy_url}

    def fetch_program_ids(self, query: str, start: int = 0) -> list[str]:
        """Fetch program IDs from the search API with pagination.

        Args:
            query: Search filter string (e.g. 'en-3362|di-300|lv-bachelor|tc-EUR|uc-129').
            start: Pagination offset.

        Returns:
            List of program ID strings.
        """
        ids = []
        offset = start

        while True:
            params = {"q": query, "start": offset, "size": config.SEARCH_PAGE_SIZE}
            try:
                resp = requests.get(
                    self.SEARCH_URL,
                    params=params,
                    proxies=self._next_proxy(),
                    timeout=30,
                )
                if resp.status_code != 200:
                    logger.warning("Search API returned %d at offset %d", resp.status_code, offset)
                    break

                results = resp.json()
                if not results:
                    break

                batch = [item["id"] for item in results if "id" in item]
                ids.extend(batch)
                logger.info("Fetched %d IDs at offset %d", len(batch), offset)

                if len(batch) < config.SEARCH_PAGE_SIZE:
                    break  # Last page

                offset += config.SEARCH_PAGE_SIZE
                time.sleep(config.REQUEST_DELAY)

            except requests.RequestException as e:
                logger.error("Search request failed at offset %d: %s", offset, e)
                break

        return ids

    def fetch_program_details(self, program_id: str) -> dict | None:
        """Fetch detailed program data from the reflector API.

        Args:
            program_id: The program ID to look up.

        Returns:
            Raw JSON dict on success, None on failure.
        """
        params = {
            "length": 0,
            "include_order": "false",
            "token": config.PRTL_API_TOKEN,
            "q": f"id-{program_id}",
            "path": "data/studies/any/details/",
        }

        for attempt in range(config.MAX_RETRIES):
            try:
                resp = requests.get(
                    self.REFLECTOR_URL,
                    params=params,
                    proxies=self._next_proxy(),
                    timeout=30,
                )
                if resp.status_code == 200:
                    return resp.json()

                logger.warning(
                    "Reflector returned %d for %s (attempt %d/%d)",
                    resp.status_code, program_id, attempt + 1, config.MAX_RETRIES,
                )
            except requests.RequestException as e:
                logger.warning(
                    "Reflector request failed for %s (attempt %d/%d): %s",
                    program_id, attempt + 1, config.MAX_RETRIES, e,
                )

            time.sleep(config.REQUEST_DELAY)

        logger.error("Giving up on program %s after %d attempts", program_id, config.MAX_RETRIES)
        return None
