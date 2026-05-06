from pydantic import BaseModel, HttpUrl
from typing import List, Optional, Dict
from enum import Enum

class LinkType(str, Enum):
    INTERNAL = "internal"
    EXTERNAL = "external"
    IMAGE = "image"
    SCRIPT = "script"
    STYLESHEET = "stylesheet"
    MEDIA = "media"
    DOCUMENT = "document"
    SOCIAL = "social"

class ExtractedLink(BaseModel):
    url: str
    type: LinkType
    text: Optional[str] = None
    status_code: Optional[int] = None
    parent_url: str
    extension: Optional[str] = None
    is_secure: bool = True
    content_type: Optional[str] = None

class CrawlRequest(BaseModel):
    url: HttpUrl
    max_depth: int = 1
    max_pages: int = 100
    respect_robots: bool = True
    check_broken_links: bool = False

class CrawlStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class CrawlProgress(BaseModel):
    total_pages_crawled: int
    total_links_found: int
    current_url: Optional[str]
    status: CrawlStatus
    error: Optional[str] = None
