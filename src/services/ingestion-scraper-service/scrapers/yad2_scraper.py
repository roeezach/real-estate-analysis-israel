"""
Yad2 Real Estate Scraper
Scrapes property listings from Yad2.co.il
"""
from typing import List, Dict, Any
from playwright.async_api import async_playwright
import logging

logger = logging.getLogger(__name__)


class Yad2Scraper:
    name = "Yad2"
    base_url = "https://www.yad2.co.il/realestate/forsale"
    
    async def scrape(self, max_pages: int = 5) -> List[Dict[str, Any]]:
        """
        Scrape Yad2 listings
        Returns list of raw listing dictionaries
        """
        listings = []
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            for page_num in range(1, max_pages + 1):
                try:
                    url = f"{self.base_url}?page={page_num}"
                    logger.info(f"Scraping Yad2 page {page_num}: {url}")
                    
                    await page.goto(url, wait_until="networkidle")
                    await page.wait_for_timeout(2000)  # Wait for JS to render
                    
                    # Extract listing cards
                    cards = await page.query_selector_all(".feed_item")
                    
                    for card in cards:
                        try:
                            listing = await self._extract_listing(card)
                            if listing:
                                listings.append(listing)
                        except Exception as e:
                            logger.warning(f"Failed to extract listing: {e}")
                    
                except Exception as e:
                    logger.error(f"Error scraping page {page_num}: {e}")
            
            await browser.close()
        
        logger.info(f"Yad2: Scraped {len(listings)} listings")
        return listings
    
    async def _extract_listing(self, card) -> Dict[str, Any]:
        """Extract data from a single listing card"""
        title_elem = await card.query_selector(".title")
        price_elem = await card.query_selector(".price")
        location_elem = await card.query_selector(".subtitle")
        link_elem = await card.query_selector("a")
        
        title = await title_elem.inner_text() if title_elem else "N/A"
        price = await price_elem.inner_text() if price_elem else "N/A"
        location = await location_elem.inner_text() if location_elem else "N/A"
        url = await link_elem.get_attribute("href") if link_elem else ""
        
        if not url:
            return None
        
        return {
            "url": f"https://www.yad2.co.il{url}" if url.startswith("/") else url,
            "title": title.strip(),
            "price": price.strip(),
            "location": location.strip(),
            "raw_html": await card.inner_html()
        }
