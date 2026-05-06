from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import asyncio
import json
from schemas import CrawlRequest, CrawlProgress, CrawlStatus
from crawler import Crawler

app = FastAPI(title="Premium Link Extractor API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store active crawls
active_crawls = {}

@app.post("/api/crawl")
async def start_crawl(request: CrawlRequest):
    crawl_id = str(hash(str(request.url) + str(asyncio.get_event_loop().time())))
    
    crawler = Crawler(
        start_url=request.url,
        max_depth=request.max_depth,
        max_pages=request.max_pages,
        respect_robots=request.respect_robots,
        check_broken_links=request.check_broken_links
    )
    
    active_crawls[crawl_id] = {
        "crawler": crawler,
        "progress_queue": asyncio.Queue()
    }
    
    async def progress_callback(progress_data):
        await active_crawls[crawl_id]["progress_queue"].put(progress_data)

    # Start crawling in the background
    asyncio.create_task(crawler.crawl(progress_callback=progress_callback))
    
    return {"crawl_id": crawl_id}

@app.get("/api/crawl/{crawl_id}/stream")
async def stream_crawl(crawl_id: str):
    if crawl_id not in active_crawls:
        raise HTTPException(status_code=404, detail="Crawl not found")

    async def event_generator():
        queue = active_crawls[crawl_id]["progress_queue"]
        crawler = active_crawls[crawl_id]["crawler"]
        
        while True:
            try:
                # Wait for progress updates
                progress = await queue.get()
                yield f"data: {json.dumps(progress)}\n\n"
                
                if progress["status"] in [CrawlStatus.COMPLETED, CrawlStatus.FAILED]:
                    # Keep results for a bit then cleanup? 
                    # For simplicity, we'll just break here.
                    break
            except Exception as e:
                logger.error(f"Stream error for {crawl_id}: {e}")
                yield f"data: {json.dumps({'error': str(e), 'status': CrawlStatus.FAILED})}\n\n"
                break
        
        # Cleanup after stream ends
        # active_crawls.pop(crawl_id, None)

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/api/crawl/{crawl_id}/results")
async def get_results(crawl_id: str):
    if crawl_id not in active_crawls:
        raise HTTPException(status_code=404, detail="Crawl not found")
    
    crawler = active_crawls[crawl_id]["crawler"]
    return crawler.get_progress()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
