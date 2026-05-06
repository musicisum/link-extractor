import undetected_chromedriver as uc
import time
import re

def test_bypass():
    print("Initializing Undetected Chromedriver (Stealth Mode)...")
    options = uc.ChromeOptions()
    options.add_argument('--headless') # Trying headless first
    
    driver = uc.Chrome(
        options=options,
        browser_executable_path=r"C:\Users\asus\AppData\Local\ms-playwright\chromium-1217\chrome-win64\chrome.exe"
    )
    
    try:
        url = "https://in.tgstat.com/channel/PoYzE1jxdJtiZTc1"
        print(f"Visiting: {url}")
        driver.get(url)
        
        print("Waiting 15 seconds for Cloudflare to resolve...")
        time.sleep(15)
        
        print(f"Page Title: {driver.title}")
        
        html = driver.page_source
        with open("debug_uc.html", "w", encoding="utf-8") as f:
            f.write(html)
            
        # Search for Terabox links
        tb_regex = r"(https?:\/\/[a-zA-Z0-9-]+\.terabox\.com\/s\/[a-zA-Z0-9_-]+)"
        links = re.findall(tb_regex, html)
        
        print(f"--- RESULTS ---")
        print(f"Found {len(links)} Terabox links!")
        for link in links:
            print(f"LINK: {link}")
            
    except Exception as e:
        print(f"ERROR: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    test_bypass()
