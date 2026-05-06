import asyncio
import re
from urllib.parse import urlparse, urljoin
from playwright.async_api import async_playwright
import validators
import socket
from schemas import LinkType, ExtractedLink, CrawlStatus
import logging
from playwright_stealth import Stealth

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Crawler:
    def __init__(self, start_url, max_depth=1, max_pages=100, respect_robots=False, check_broken_links=False, concurrency=5):
        self.start_url = str(start_url)
        self.domain = urlparse(self.start_url).netloc
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.respect_robots = respect_robots
        self.check_broken_links = check_broken_links
        self.concurrency = concurrency
        
        self.visited_urls = set()
        self.queue = asyncio.Queue()
        self.results = []
        self.status = CrawlStatus.PENDING
        self.total_pages_crawled = 0
        self.current_url = None
        self.lock = asyncio.Lock()
        
    def is_internal(self, url):
        return urlparse(url).netloc == self.domain

    def can_fetch(self, url):
        if not self.respect_robots:
            return True
        try:
            from urllib.robotparser import RobotFileParser
            rp = RobotFileParser()
            # Simple caching for robots.txt
            rp.set_url(urljoin(self.start_url, "/robots.txt"))
            rp.read()
            return rp.can_fetch("*", url)
        except Exception:
            return True

    def normalize_url(self, base, url):
        if not url: return None
        full_url = urljoin(base, url)
        return full_url.split('#')[0]

    def is_safe_url(self, url):
        try:
            parsed = urlparse(url)
            if parsed.scheme not in ['http', 'https']:
                return False
            
            hostname = parsed.hostname
            if not hostname:
                return False
                
            ip = socket.gethostbyname(hostname)
            
            private_patterns = [
                re.compile(r'^127\.'),
                re.compile(r'^10\.'),
                re.compile(r'^172\.(1[6-9]|2[0-9]|3[0-1])\.'),
                re.compile(r'^192\.168\.'),
                re.compile(r'^169\.254\.'),
            ]
            
            for pattern in private_patterns:
                if pattern.match(ip):
                    # Allow localhost for development
                    if ip == '127.0.0.1' or ip == '::1':
                        return True
                    return False
            return True
        except Exception:
            return False

    async def extract_links_in_browser(self, page):
        """Extract all links, images, scripts, and stylesheets using JS in the browser."""
        return await page.evaluate(r"""() => {
            const results = [];
            const currentUrl = window.location.href;
            const seen = new Set();
            const urlRegex = /(https?:\/\/[^\s<"']+)/g;

            const addLink = (url, type, text) => {
                try {
                    if (!url || typeof url !== 'string') return;
                    const fullUrl = new URL(url, currentUrl).href.split('#')[0];
                    if (seen.has(fullUrl)) return;
                    seen.add(fullUrl);
                    results.push({ url: fullUrl, type, text: text?.trim() || 'Source Link' });
                } catch (e) {}
            };

            const scanFrame = (doc, isMain = false) => {
                if (!doc) return;

                // 1. All clickable tags
                doc.querySelectorAll('a[href], [data-href], [data-url], [value]').forEach(el => {
                    const url = el.href || el.getAttribute('data-href') || el.getAttribute('data-url') || el.value;
                    if (url && typeof url === 'string' && url.startsWith('http')) {
                        addLink(url, 'internal', el.innerText || el.title || 'Dynamic Link');
                    }
                });

                // 2. Scan text content
                const bodyText = doc.body.innerText;
                let match;
                while ((match = urlRegex.exec(bodyText)) !== null) {
                    addLink(match[0], 'internal', 'Text URL');
                }

                // 3. Scan attributes
                doc.querySelectorAll('*').forEach(el => {
                    for (const attr of el.attributes) {
                        if (attr.value && attr.value.startsWith('http')) {
                            addLink(attr.value, 'internal', `Attr: ${attr.name}`);
                        }
                    }
                });

                // 4. Source Scrape (Only on main document or large frames)
                if (isMain) {
                   const rawHtml = document.documentElement.innerHTML;
                   while ((match = urlRegex.exec(rawHtml)) !== null) {
                       addLink(match[0], 'internal', 'Source Code URL');
                   }
                }
                
                // 5. Terabox Hunter - Search for anything that looks like a terabox link specifically
                // Expanded regex to catch 1024terabox.com, teraboxapp.com, etc.
                const tbRegex = /((?:1024|[a-zA-Z0-9-]+)\.?terabox(?:[a-zA-Z0-9-]+)?\.(?:com|link|app)\/s\/[a-zA-Z0-9_-]+)/g;
                const fullText = document.body.innerText + document.documentElement.innerHTML;
                let tbMatch;
                while ((tbMatch = tbRegex.exec(fullText)) !== null) {
                    addLink('https://' + tbMatch[0], 'external', 'Terabox Hunter Found');
                }

                // 6. TGStat Post Specifics - Scan for telegram post containers
                document.querySelectorAll('.post-text, .tg-post, .post-container').forEach(post => {
                    const postHtml = post.innerHTML;
                    while ((tbMatch = tbRegex.exec(postHtml)) !== null) {
                        addLink('https://' + tbMatch[0], 'external', 'TG Post Link');
                    }
                });
            };

            scanFrame(document, true);
            document.querySelectorAll('iframe').forEach(iframe => {
                try {
                    scanFrame(iframe.contentDocument || iframe.contentWindow.document);
                } catch (e) {}
            });

            return results;
        }""")

    async def process_url(self, context, url, depth, semaphore, progress_callback):
        async with semaphore:
            async with self.lock:
                if self.total_pages_crawled >= self.max_pages:
                    return
                self.visited_urls.add(url)
                self.total_pages_crawled += 1
                self.current_url = url

            logger.info(f"Crawling: {url} (Depth: {depth})")
            
            page = None
            try:
                page = await context.new_page()
                # Apply stealth
                await Stealth().apply_stealth_async(page)
                
                # Use domcontentloaded + long wait for Cloudflare
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                
                print("\n" + "="*50)
                print("ACTION REQUIRED: PLEASE SOLVE THE CLOUDFLARE CAPTCHA")
                print("IN THE OPEN BROWSER WINDOW IF IT APPEARS!")
                print("="*50 + "\n")
                
                # Wait up to 30 seconds for real content to appear (bypassing the challenge)
                logger.info("Waiting for Cloudflare challenge to resolve (up to 30s)...")
                for i in range(30):
                    # Simulate human mouse movement
                    await page.mouse.move(i * 10, i * 10)
                    
                    title = await page.title()
                    if title and "Just a moment" not in title and "Loading" not in title:
                        logger.info(f"Challenge bypassed! New Title: {title}")
                        # Final "human" wiggle
                        await page.mouse.move(100, 100)
                        break
                    await asyncio.sleep(1)
                
                logger.info(f"Final Page Title: {await page.title()}")
                
                # If still stuck on Cloudflare, try to find a Telegram handle to pivot to
                if "Just a moment" in await page.title() or "Loading" in await page.title():
                    logger.warning("Still blocked by Cloudflare. Attempting to find Telegram handle...")
                    # Try to extract handle from URL or meta tags
                    handle_match = re.search(r'channel/@?([a-zA-Z0-9_]+)', url)
                    if handle_match:
                        handle = handle_match.group(1)
                        pivot_url = f"https://t.me/s/{handle}"
                        logger.info(f"Pivoting to Telegram Web Preview: {pivot_url}")
                        await page.goto(pivot_url, wait_until="domcontentloaded")
                        await asyncio.sleep(5)
                
                # Save debug HTML to see what the crawler sees
                with open("debug.html", "w", encoding="utf-8") as f:
                    f.write(await page.content())
                logger.info("Saved page source to debug.html")
                
                # Scroll to trigger lazy loading
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(3) # Wait for JS to render
                
                raw_extracted = await self.extract_links_in_browser(page)
                
                extracted = []
                for item in raw_extracted:
                    if not validators.url(item['url']):
                        continue
                        
                    url_val = item['url']
                    parsed = urlparse(url_val)
                    l_type = item['type']
                    
                    # Refine link type
                    if l_type == 'internal':
                        if self.is_internal(url_val):
                            l_type = LinkType.INTERNAL
                        else:
                            # Check for social media
                            social_domains = ['facebook.com', 'twitter.com', 'linkedin.com', 'instagram.com', 'github.com', 'youtube.com']
                            if any(sd in parsed.netloc for sd in social_domains):
                                l_type = LinkType.SOCIAL
                            else:
                                l_type = LinkType.EXTERNAL
                    
                    # Extension detection
                    ext = parsed.path.split('.')[-1].lower() if '.' in parsed.path else None
                    if ext in ['jpg', 'jpeg', 'png', 'gif', 'svg', 'webp']:
                        l_type = LinkType.IMAGE
                    elif ext in ['mp4', 'webm', 'ogg', 'mp3', 'wav']:
                        l_type = LinkType.MEDIA
                    elif ext in ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'zip', 'rar']:
                        l_type = LinkType.DOCUMENT

                    link_obj = ExtractedLink(
                        url=url_val,
                        type=l_type,
                        text=item.get('text'),
                        parent_url=url,
                        extension=ext,
                        is_secure=parsed.scheme == 'https'
                    )
                    extracted.append(link_obj)

                if self.check_broken_links:
                    async def check_status(link):
                        try:
                            # Use playwright's request context for async HEAD checks
                            resp = await context.request.head(link.url, timeout=5000)
                            link.status_code = resp.status
                        except Exception:
                            link.status_code = 0
                    
                    await asyncio.gather(*[check_status(l) for l in extracted])

                async with self.lock:
                    self.results.extend(extracted)
                
                # If internal and within depth, add to queue
                if depth < self.max_depth:
                    for link in extracted:
                        async with self.lock:
                            if link.type == LinkType.INTERNAL and link.url not in self.visited_urls:
                                await self.queue.put((link.url, depth + 1))
                
            except Exception as e:
                logger.error(f"Error crawling {url}: {e}")
            finally:
                if page:
                    await page.close()
                
            if progress_callback:
                await progress_callback(self.get_progress())

    async def crawl(self, progress_callback=None):
        self.status = CrawlStatus.RUNNING
        await self.queue.put((self.start_url, 0))
        
        async with async_playwright() as p:
            # Use a temporary user data directory for persistent context
            import tempfile
            import os
            user_data_dir = os.path.join(tempfile.gettempdir(), f"playwright_profile_cr_{os.getpid()}")
            
            # Use the Webkit (Safari) engine for maximum Cloudflare bypass
            context = await p.webkit.launch_persistent_context(
                user_data_dir,
                headless=True, # Back to headless for a clean experience
                viewport={'width': 1920, 'height': 1080}
            )
            
            # Apply stealth to the entire context
            for page in context.pages:
                await Stealth().apply_stealth_async(page)
            
            # Hook new pages to apply stealth automatically
            context.on("page", lambda p: asyncio.create_task(Stealth().apply_stealth_async(p)))
            
            # Commenting out resource blocking - sometimes needed for Cloudflare/JS challenges
            # await context.route("**/*.{png,jpg,jpeg,gif,svg,woff,woff2,ttf,otf,mp4,webm,ogg,wav,mp3}", lambda route: route.abort())
            # Optional: Block common tracking domains to speed up
            # await context.route(re.compile(r'google-analytics|doubleclick|facebook'), lambda route: route.abort())

            semaphore = asyncio.Semaphore(self.concurrency)
            tasks = set()

            while True:
                # Get next batch of URLs from queue
                while not self.queue.empty() and len(tasks) < self.concurrency and self.total_pages_crawled < self.max_pages:
                    url, depth = await self.queue.get()
                    
                    async with self.lock:
                        if url in self.visited_urls or depth > self.max_depth:
                            continue
                    
                    if not self.is_safe_url(url) or not self.can_fetch(url):
                        continue

                    task = asyncio.create_task(self.process_url(context, url, depth, semaphore, progress_callback))
                    tasks.add(task)
                    task.add_done_callback(tasks.discard)

                if not tasks and self.queue.empty():
                    break
                
                # Wait for at least one task to finish before checking queue again
                if tasks:
                    await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                else:
                    await asyncio.sleep(0.1)

            await context.close()
            
        self.status = CrawlStatus.COMPLETED
        if progress_callback:
            await progress_callback(self.get_progress())

    def get_progress(self):
        # Use model_dump(mode='json') for Pydantic v2 to ensure Enums are serialized as strings
        links_data = []
        for link in self.results:
            if hasattr(link, 'model_dump'):
                links_data.append(link.model_dump(mode='json'))
            else:
                links_data.append(link.dict())
                
        return {
            "total_pages_crawled": self.total_pages_crawled,
            "total_links_found": len(self.results),
            "current_url": self.current_url,
            "status": self.status,
            "links": links_data
        }
