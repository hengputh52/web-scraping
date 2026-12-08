import hashlib
import scrapy
from urllib.parse import urljoin

RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

class BooksSpider(scrapy.Spider):
    name = "books"
    allowed_domains = ["books.toscrape.com"]
    start_urls = ["https://books.toscrape.com/"]

    def __init__(self, max_pages=2, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_pages = max(1, int(max_pages))
        self.pages_seen = 0

    def parse(self, response):
        self.pages_seen += 1
        
        # Yield requests for every book detail page on the current listing page
        cards = response.css("article.product_pod")
        for card in cards:
            detail_href = card.css("h3 a::attr(href)").get()
            if detail_href:
                yield response.follow(detail_href, callback=self.parse_book)
        
        # Follow pagination if limits permit
        if self.pages_seen < self.max_pages:
            next_page = response.css("li.next a::attr(href)").get()
            if next_page:
                yield response.follow(next_page, callback=self.parse)

    def parse_book(self, response):
        # Extract details with CSS Selectors
        title = response.css("div.product_main h1::text").get()
        title = title.strip() if title else ""
        
        description_text = response.css("#product_description + p::text").get()
        description = description_text.strip() if description_text else None
        
        text = f"{title} {description}" if description else title
        
        category = response.css("ul.breadcrumb li:nth-child(3) a::text").get()
        category = category.strip() if category else "Unknown"
        
        price_raw = response.css("div.product_main p.price_color::text").get()
        price_gbp = float(price_raw.replace("£", "").strip()) if price_raw else None
        
        rating_class = response.css("div.product_main p.star-rating::attr(class)").get()
        rating = None
        if rating_class:
            for word in rating_class.split():
                if word in RATINGS:
                    rating = RATINGS[word]
                    break
                    
        availability_raw = response.css("div.product_main p.instock.availability::text").getall()
        availability = "".join(availability_raw).strip() if availability_raw else ""
        
        doc_id = hashlib.sha1(response.url.encode("utf-8")).hexdigest()[:12]
        
        yield {
            "doc_id": doc_id,
            "title": title,
            "text": text,
            "description": description,
            "url": response.url,
            "category": category,
            "price_gbp": price_gbp,
            "rating": rating,
            "availability": availability,
            "source": "https://books.toscrape.com/"
        }