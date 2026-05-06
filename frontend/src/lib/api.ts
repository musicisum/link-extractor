import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const startCrawl = async (url: string, maxDepth: number = 1) => {
  const response = await axios.post(`${API_BASE_URL}/api/crawl`, {
    url,
    max_depth: maxDepth,
    max_pages: 100,
    respect_robots: true
  });
  return response.data;
};

export const getCrawlStream = (crawlId: string, onMessage: (data: any) => void, onError: (err: any) => void) => {
  const eventSource = new EventSource(`${API_BASE_URL}/api/crawl/${crawlId}/stream`);
  
  eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    onMessage(data);
    
    if (data.status === 'completed' || data.status === 'failed') {
      eventSource.close();
    }
  };
  
  eventSource.onerror = (err) => {
    onError(err);
    eventSource.close();
  };
  
  return eventSource;
};
