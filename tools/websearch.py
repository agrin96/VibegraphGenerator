import re
from typing import Generator

import httpx
import trafilatura
import numpy as np

from ddgs import DDGS 
from playwright.async_api import async_playwright
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer

from .bundle import ToolBundle



def text_search_web(query: str) -> str:
    """Search the web and return titles, URLs, and snippets."""
    with DDGS() as search_engine:
        hits = list(search_engine.text(query, max_results = 10))

    return "\n".join(
        f"[{i}] {h['title']}\n    {h['href']}\n    {h['body']}"
        for i, h in enumerate(hits)
    )



def is_page_spa(html: str, extracted_text: str | None) -> bool:
    """Heuristics to detect if a static fetch missed JS-rendered content."""
    SPA_SIGNALS = [
        'id="root"',
        'id="app"',
        'id="__next"',
        'id="__nuxt"',
        "ng-app",
        "data-reactroot",
        "window.__INITIAL_STATE__",
        "window.__NUXT__",
        "<noscript>",
    ]

    # 1. Extraction got nothing or almost nothing
    if not extracted_text or len(extracted_text.strip()) < 200:
        # But the HTML itself is substantial — something was supposed to render
        if len(html) > 5000:
            return True

    # 2. HTML has framework-specific markers
    signal_count = sum(1 for s in SPA_SIGNALS if s in html)
    if signal_count >= 2:
        # Multiple framework markers + thin content = likely SPA
        if not extracted_text or len(extracted_text.strip()) < 500:
            return True

    # 3. Very low text-to-markup ratio
    if extracted_text and len(html) > 0:
        ratio = len(extracted_text) / len(html)
        if ratio < 0.02 and len(html) > 10000:
            return True
    return False



async def fetch_page_into_chunks(url: str) -> list[str]:
    '''Fetch the content of the URL specified first with a regular get and only then
    falling back to a headless chromium for SPAs. SPAs are heavy so we try our best to
    do a regular fetch and get data first. Trafilatura will handle the text extraction
    for the HTML we pass in.'''
    try:
        response = httpx.get(
            url,
            follow_redirects = True,
            timeout = 15,
            headers = {"User-Agent": "Mozilla/5.0"},
        )

        response.raise_for_status()
        html = response.text
        text = trafilatura.extract(html, url = url, include_tables = True) or ""

        if not is_page_spa(html = html, extracted_text = text):
            return chunk_text(text = text)
    except httpx.HTTPError:
        # If there is an error on get - we move on to trying full headless. 
        pass

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless = True)
            page = await browser.new_page()

            await page.goto(url, wait_until = "networkidle", timeout = 20000)

            html = await page.content()
            await browser.close()

        text = trafilatura.extract(html, url = url, include_tables = True) or ""
        return chunk_text(text = text)
    except Exception as e:
        print(f"Failed to fetch for {url}: {e}")
        return []



def chunk_text(text: str, max_chunk_size: int = 10_000) -> list[str]:
    """Split text into overlapping chunks by character count."""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    chunks: list[str] = []
    current: list[str] = []
    current_size = 0

    for sentence in sentences:
        if current_size + len(sentence) > max_chunk_size and current:
            chunks.append(" ".join(current))
            current = []
            current_size = 0
        current.append(sentence)
        current_size += len(sentence)

    if current:
        chunks.append(" ".join(current))
    
    # If splitting produced nothing useful (no sentence boundaries found),
    # fall back to the original text as a single chunk or simple split
    if not chunks:
        chunks = (
            [text[:max_chunk_size]] 
            if len(text) > max_chunk_size 
            else [text]
        )
    
    return chunks



def ranked_chunk_generator(focus: str, chunks: list[str]) -> Generator[str, None, None]:
    """Rank and sort the text chunks using the focus text by way of cosine similarity. 

    ### Returns
    Ordering of chunks from most relavent to least relavent."""
    vectorizer = TfidfVectorizer(stop_words = "english")
    tfidf = vectorizer.fit_transform([focus] + chunks)

    similarities = cosine_similarity(tfidf[0:1], tfidf[1:]).flatten()
    ranked_indices = np.argsort(similarities)[::-1]
    ranked_chunks = [chunks[i] for i in ranked_indices]
    for chunk in ranked_chunks:
        yield chunk



_readers: dict[tuple[str, str], Generator[str, None, None]] = {}
async def read_page_content(url: str, focus: str) -> str:
    """Fetch the content of a URL, split it into chunks, and rank the chunks based on 
    the focus text provided. The focus text should be seen as a keywrod query of sorts
    against the data.

    Returns the first most relavent chunk in a page."""
    result = await fetch_page_into_chunks(url)
    if not result:
        return "Unable to fetch page content."

    key = (url, focus)
    _readers[key] = ranked_chunk_generator(focus, result)
    return next(_readers[key])



async def read_more_page_content(url: str, focus: str) -> str:
    """Get additional content chunks from a previously fetched page. If the previous 
    chunks did not contain the relavent information we can use this to keep looking 
    until we run out."""
    key = (url, focus)
    if key not in _readers:
        return await read_page_content(url, focus)

    try:
        return next(_readers[key])
    except StopIteration:
        return "No more content available from this page."



def create_websearch_tool_bundle() -> ToolBundle:
    '''Create a bundle of tools containing all the functionality necessary for searching the web and reading content.'''
    return ToolBundle(
        callables = [
            text_search_web,
            read_page_content,
            read_more_page_content,
        ]
    )
