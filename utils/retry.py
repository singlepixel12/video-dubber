"""HTTP retry logic with exponential backoff and file download helper."""

import time

import requests

from logger import get_logger

log = get_logger()


def requests_with_retry(
    method: str,
    url: str,
    max_retries: int = 3,
    base_delay: float = 1.0,
    **kwargs,
) -> requests.Response:
    """Make an HTTP request with exponential backoff on retryable errors."""
    last_exception = None
    for attempt in range(max_retries + 1):
        try:
            response = requests.request(method, url, **kwargs)
            if response.status_code == 429 or response.status_code >= 500:
                raise requests.HTTPError(
                    f"HTTP {response.status_code}", response=response
                )
            response.raise_for_status()
            return response
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as e:
            last_exception = e
            if attempt < max_retries:
                delay = base_delay * (2**attempt)
                log.warning(f"Request failed (attempt {attempt + 1}/{max_retries + 1}): {e}. Retrying in {delay:.1f}s...")
                time.sleep(delay)
            else:
                log.error(f"Request failed after {max_retries + 1} attempts: {e}")
    raise last_exception


def download_file(url: str, output_path: str, **kwargs) -> None:
    """Download a file from a URL to a local path."""
    response = requests_with_retry("GET", url, stream=True, **kwargs)
    with open(output_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    log.info(f"Downloaded: {output_path}")
