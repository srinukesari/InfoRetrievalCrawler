# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy


class InforetrievalcrawlerItem(scrapy.Item):
    # define the fields for your item here like:
    # name = scrapy.Field()
    pass

class PDFItem(scrapy.Item):
    source_page = scrapy.Field()
    file_urls = scrapy.Field()
    files = scrapy.Field()
    pdf_url = scrapy.Field()
