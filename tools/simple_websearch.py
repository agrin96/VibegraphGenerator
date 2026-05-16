import httpx
import trafilatura

from ddgs import DDGS 
from playwright.async_api import async_playwright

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



async def read_page_content(url: str) -> str:
    """Fetch and extract the text content of a URL. Returns up to 15,000 
    characters of extracted text."""
    try:
        response = httpx.get(
            url,
            follow_redirects=True,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()
        html = response.text
        text = trafilatura.extract(html, url = url, include_tables = True) or ""

        if not is_page_spa(html=html, extracted_text=text):
            return text[:15_000] or "No content extracted."
    except httpx.HTTPError:
        pass

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless = True)
            page = await browser.new_page()
            await page.goto(url, wait_until = "networkidle", timeout = 20000)
            html = await page.content()
            await browser.close()

        text = trafilatura.extract(html, url = url, include_tables = True) or ""
        return text[:15_000] or "No content extracted."
    except Exception as e:
        return f"Failed to fetch: {e}"



def create_websearch_tool_bundle() -> ToolBundle:
    '''Create a bundle of tools containing all the functionality necessary for searching the web and reading content.'''
    return ToolBundle(
        callables = [
            text_search_web,
            read_page_content,
        ]
    )
