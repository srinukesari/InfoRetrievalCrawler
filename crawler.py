#!/usr/bin/env python3

import argparse
import os
import time
from collections import deque
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from urllib import robotparser


def is_same_library_domain(url: str, base_domain: str = "library.concordia.ca"):
    """
    Check if the URL is within the library.concordia.ca domain (incl. subdomains like
    spectrum.library.concordia.ca).
    """
    try:
        netloc = urlparse(url).netloc.lower()
    except Exception:
        return False

    return netloc == base_domain or netloc.endswith("." + base_domain)


def setup_robots(start_url: str) -> robotparser.RobotFileParser:
    """
    Initialize and read robots.txt for the start domain.
    """
    parsed = urlparse(start_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    rp = robotparser.RobotFileParser()
    rp.set_url(robots_url)

    try:
        rp.read()
        print(f"[INFO] Loaded robots.txt from {robots_url}")
    except Exception as e:
        print(f"[WARN] Could not read robots.txt ({e}), defaulting to 'allow all'")
        # If robots cannot be read, be conservative (you can also choose to block instead)
        rp = robotparser.RobotFileParser()
        rp.parse([])

    return rp


def is_allowed_by_robots(rp: robotparser.RobotFileParser, url: str, user_agent: str):
    """
    Check if URL is allowed by robots.txt for our user-agent.
    """
    try:
        return rp.can_fetch(user_agent, url)
    except Exception:
        # If something goes wrong, be conservative and disallow
        return False


def download_pdf(url: str, output_dir: str, session: requests.Session, timeout: int = 15):
    """
    Download a PDF from the given URL into output_dir.
    Returns the local file path or None on failure.
    """
    os.makedirs(output_dir, exist_ok=True)

    # Use the last part of the path as filename, but make it safe
    parsed = urlparse(url)
    filename = os.path.basename(parsed.path) or "document.pdf"

    # Avoid weird querystring filenames
    if "?" in filename:
        filename = filename.split("?", 1)[0]

    # Simple dedup: if file exists, append a counter
    base_name, ext = os.path.splitext(filename)
    if ext.lower() != ".pdf":
        ext = ".pdf"

    candidate = os.path.join(output_dir, base_name + ext)
    counter = 1
    while os.path.exists(candidate):
        candidate = os.path.join(output_dir, f"{base_name}_{counter}{ext}")
        counter += 1

    try:
        print(f"[PDF] Downloading: {url}")
        resp = session.get(url, timeout=timeout)
        resp.raise_for_status()

        # Basic content-type check (not mandatory, but nice to have)
        content_type = resp.headers.get("Content-Type", "").lower()
        if "pdf" not in content_type and not url.lower().endswith(".pdf"):
            print(f"[WARN] URL does not look like a PDF (Content-Type={content_type}). Skipping.")
            return None

        with open(candidate, "wb") as f:
            f.write(resp.content)

        print(f"[PDF] Saved to: {candidate}")
        return candidate

    except Exception as e:
        print(f"[ERROR] Failed to download PDF {url}: {e}")
        return None


def handle_pdf(pdf_path: str, url: str):
    """
    Placeholder for pipeline step:
      PDF → text → tokens → add to inverted index.

    For now: just print a message. We will connect this to the indexer later.
    """
    print(f"[PIPELINE] (TODO) Process {pdf_path} from {url}")


def crawl_spectrum(
    start_url: str,
    max_pdfs: int,
    output_dir: str = "data/pdfs",
    user_agent: str = "Comp479Crawler/1.0 (+student project)",
    delay: float = 0.5,
):
    """
    Breadth-first crawl starting from start_url within *.library.concordia.ca,
    obeying robots.txt, stopping after max_pdfs PDFs have been downloaded.
    """
    rp = setup_robots(start_url)

    visited_pages = set()
    queue = deque([start_url])

    session = requests.Session()
    session.headers.update({"User-Agent": user_agent})

    downloaded_pdfs = 0

    while queue and downloaded_pdfs < max_pdfs:
        current_url = queue.popleft()

        # Normalize (remove fragment) and deduplicate
        parsed = urlparse(current_url)
        current_url = parsed._replace(fragment="").geturl()

        if current_url in visited_pages:
            continue
        visited_pages.add(current_url)

        # Domain check
        if not is_same_library_domain(current_url):
            # print(f"[SKIP] Outside library domain: {current_url}")
            continue

        # Robots check
        if not is_allowed_by_robots(rp, current_url, user_agent):
            print(f"[ROBOTS] Disallowed by robots.txt: {current_url}")
            continue

        print(f"[FETCH] {current_url}")
        try:
            resp = session.get(current_url, timeout=15)
            resp.raise_for_status()
        except Exception as e:
            print(f"[ERROR] Failed to fetch {current_url}: {e}")
            continue

        # If this is a PDF directly (can happen if we enqueue a pdf link),
        # handle it and continue.
        content_type = resp.headers.get("Content-Type", "").lower()
        if "pdf" in content_type or current_url.lower().endswith(".pdf"):
            pdf_path = download_pdf(current_url, output_dir, session)
            if pdf_path:
                downloaded_pdfs += 1
                handle_pdf(pdf_path, current_url)
            time.sleep(delay)
            continue

        # Otherwise assume HTML and parse links
        html = resp.text
        soup = BeautifulSoup(html, "html.parser")

        # Look for PDF links + more HTML pages to crawl
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not href:
                continue

            # Absolute URL
            next_url = urljoin(current_url, href)

            # Skip mailto, javascript, etc.
            parsed_next = urlparse(next_url)
            if parsed_next.scheme not in {"http", "https"}:
                continue

            # If it’s a PDF
            if parsed_next.path.lower().endswith(".pdf"):
                if downloaded_pdfs >= max_pdfs:
                    break

                # Robots check for file itself
                if not is_allowed_by_robots(rp, next_url, user_agent):
                    print(f"[ROBOTS] Disallowed PDF: {next_url}")
                    continue

                pdf_path = download_pdf(next_url, output_dir, session)
                if pdf_path:
                    downloaded_pdfs += 1
                    handle_pdf(pdf_path, next_url)

                # small politeness delay
                time.sleep(delay)
                continue

            # If it’s an HTML page within domain, enqueue it
            if is_same_library_domain(next_url) and next_url not in visited_pages:
                queue.append(next_url)

        time.sleep(delay)

    print(f"\n[DONE] Downloaded {downloaded_pdfs} PDF files (limit was {max_pdfs}).")


def main():
    parser = argparse.ArgumentParser(description="Crawl Spectrum and download PDFs.")
    
    parser.add_argument(
        "--start-url",
        type=str,
        default="https://spectrum.library.concordia.ca/",
        help="Starting URL for the crawler (default: Spectrum home).",
    )

    parser.add_argument(
        "--max-pdfs",
        type=int,
        required=True,
        help="Upper bound on the total number of PDF files to download.",
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/pdfs",
        help="Directory where downloaded PDFs will be stored.",
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=0.5,
        help="Politeness delay (seconds) between HTTP requests.",
    )

    args = parser.parse_args()

    crawl_spectrum(
        start_url=args.start_url,
        max_pdfs=args.max_pdfs,
        output_dir=args.output_dir,
    )


if __name__ == "__main__":
    main()
