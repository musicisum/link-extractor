import asyncio
import sys
import os

# Add current directory to path
sys.path.append(os.getcwd())

from crawler import Crawler

async def main():
    url = "https://in.tgstat.com/channel/PoYzE1jxdJtiZTc1"
    print(f"Starting TEST crawl for: {url}")
    crawler = Crawler(url, max_pages=1)
    await crawler.crawl()
    
    terabox_links = [l for l in crawler.results if "terabox" in l.url.lower()]
    
    print("\n--- RESULTS ---")
    print(f"Total links found: {len(crawler.results)}")
    print(f"Terabox links found: {len(terabox_links)}")
    
    for link in terabox_links:
        print(f"LINK: {link.url}")

if __name__ == "__main__":
    asyncio.run(main())
