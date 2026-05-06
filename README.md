# Premium Link Extractor & Crawler

A production-ready web application to extract and crawl links from any website. Built with FastAPI (Python) and Next.js (TypeScript).

## Features
- **Dynamic Scrapping**: Uses Playwright to handle JavaScript-heavy websites.
- **Deep Crawling**: Configure crawl depth and maximum pages.
- **Real-time Progress**: View crawling progress live via Server-Sent Events (SSE).
- **Comprehensive Extraction**: Extracts links from anchors, images, scripts, and stylesheets.
- **Security**: Built-in SSRF protection and URL validation.
- **Premium UI**: Modern, responsive dashboard with Tailwind CSS.

## Setup Instructions

### Prerequisites
- Python 3.10+
- Node.js 18+

### Backend Setup
1. Navigate to the `backend` directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Install Playwright browsers:
   ```bash
   playwright install chromium
   ```
5. Start the backend:
   ```bash
   uvicorn main:app --reload
   ```

### Frontend Setup
1. Navigate to the `frontend` directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the development server:
   ```bash
   npm run dev
   ```

## Deployment
 
### Online (Cloud)
1. **Backend**: Use [Railway](https://railway.app) or [Render](https://render.com). They will detect the `Dockerfile` in the `backend` folder automatically.
2. **Frontend**: Use [Vercel](https://vercel.com). Connect your GitHub repo and set the `Root Directory` to `frontend`.
3. **Environment Variables**: In Vercel, add `NEXT_PUBLIC_API_URL` set to your deployed backend URL (e.g., `https://your-api.railway.app`).

### Mobile Use
- Open the deployed URL in Chrome (Android) or Safari (iOS).
- Tap the **Share** button (browser menu) and select **Add to Home Screen**.
- The app will now launch in fullscreen like a native mobile app!
