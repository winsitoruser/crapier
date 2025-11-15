import requests
from bs4 import BeautifulSoup
import pandas as pd
from typing import List, Dict
import json
from urllib.parse import urljoin

class WebScraper:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def fetch_page(self, url: str) -> str:
        """Fetch the HTML content of a webpage."""
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return ""

    def parse_quotes(self, html: str) -> List[Dict]:
        """Parse quotes from the HTML content."""
        soup = BeautifulSoup(html, 'lxml')
        quotes = []
        
        for quote_div in soup.select('div.quote'):
            quote = {
                'text': quote_div.find('span', class_='text').get_text(),
                'author': quote_div.find('small', class_='author').get_text(),
                'tags': [tag.get_text() for tag in quote_div.select('div.tags a.tag')]
            }
            quotes.append(quote)
        
        return quotes

    def save_to_json(self, data: List[Dict], filename: str):
        """Save scraped data to a JSON file."""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Data saved to {filename}")

    def save_to_csv(self, data: List[Dict], filename: str):
        """Save scraped data to a CSV file."""
        df = pd.DataFrame(data)
        df.to_csv(filename, index=False, encoding='utf-8')
        print(f"Data saved to {filename}")

def main():
    # Example: Scraping quotes from quotes.toscrape.com
    base_url = "http://quotes.toscrape.com"
    scraper = WebScraper(base_url)
    
    print(f"Scraping {base_url}...")
    html = scraper.fetch_page(base_url)
    
    if html:
        quotes = scraper.parse_quotes(html)
        
        if quotes:
            # Save in different formats
            scraper.save_to_json(quotes, 'quotes.json')
            scraper.save_to_csv(quotes, 'quotes.csv')
            
            # Print first 3 quotes as example
            print("\nFirst 3 quotes:")
            for i, quote in enumerate(quotes[:3], 1):
                print(f"{i}. {quote['text']} - {quote['author']}")
                print(f"   Tags: {', '.join(quote['tags'])}\n")

if __name__ == "__main__":
    main()
