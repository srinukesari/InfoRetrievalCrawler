import scrapy
from urllib.parse import urlparse
from InfoRetrievalCrawler.items import PDFItem


class ConcordiaSpectrumSpider(scrapy.Spider):
    name = "crawl_concordia_spectrum"

    # Only crawl inside library.concordia.ca (includes spectrum.library.concordia.ca)
    allowed_domains = ["library.concordia.ca"]

    start_urls = ["https://spectrum.library.concordia.ca/"]

    def __init__(self, max_pdfs=20, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_pdfs = int(max_pdfs)
        self.pdf_count = 0

    def from_concordia_library_domain(self, url: str) -> bool:
        #Accept URLs that are within library.concordia.ca or its subdomains *.library.concordia.ca .
        try:
            netloc = urlparse(url).netloc.lower()
        except Exception:
            return False

        return netloc == "library.concordia.ca" or netloc.endswith(".library.concordia.ca")

    def parse(self, response):
        if self.pdf_count >= self.max_pdfs:
            return

        # Extract all links on the current page
        links = response.css("a::attr(href)").getall()
        for href in links:
            if not href:
                continue

            url = response.urljoin(href)

            # Skip non http/https urls from crawling
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"}:
                continue

            # If this is a PDF link
            if parsed.path.lower().endswith(".pdf"):
                if self.pdf_count >= self.max_pdfs:
                    break

                self.pdf_count += 1
                self.logger.info(f"[PDF {self.pdf_count}/{self.max_pdfs}] {url}")
                print(f"[PDF {self.pdf_count}/{self.max_pdfs}] {url}")
                item = PDFItem()
                item["file_urls"] = [url]
                item["source_page"] = response.url
                item["pdf_url"] = url
                yield item

            # Otherwise, follow internal HTML pages within library.concordia.ca
            elif self.from_concordia_library_domain(url) and self.pdf_count < self.max_pdfs:
                # Let Scrapy handle duplicates via its built-in dupefilter
                yield response.follow(url, callback=self.parse)
