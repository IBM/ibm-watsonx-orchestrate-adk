import re
from urllib.parse import urlsplit

from ibm_watsonx_orchestrate.agent_builder.tools import tool
from web_router import WebRouter

DOCS_HOST = "developer.watson-orchestrate.ibm.com"


def is_docs_page(url: str) -> bool:
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    return (
        parsed.scheme == "https"
        and parsed.netloc == DOCS_HOST
        and bool(parsed.path.strip("/"))
        and not parsed.query
        and not parsed.fragment
    )


@tool
def lookup_adk_docs(topic: str) -> dict[str, str]:
    """Find a public watsonx Orchestrate ADK guide and return a cited excerpt.

    Args:
        topic: A short topic, such as Python tool decorators.

    Returns:
        The page title, source URL and a short paragraph mentioning the topic.
    """
    terms = {word for word in re.findall(r"[a-z0-9]+", topic.lower()) if len(word) > 2}
    if not terms:
        raise ValueError(
            "Enter a documentation topic with at least one word of three characters."
        )

    with WebRouter(use_environment=False) as router:
        response = router.search(f"site:{DOCS_HOST} {topic}", max_results=5, timeout=30)
        pages = [item for item in response.results if is_docs_page(item.url)]
        if not pages:
            raise ValueError("Search returned no matching IBM documentation page.")
        # Prefer the current docs over a release snapshot when search returns both.
        source = next(
            (
                page
                for page in pages
                if not urlsplit(page.url).path.startswith("/_releases/")
            ),
            pages[0],
        )
        extracted = router.extract(source.url, format="markdown", timeout=45)
    document = next((doc for doc in extracted.documents if doc.url == source.url), None)
    if not document:
        raise ValueError("The selected documentation page could not be read.")

    paragraphs = (
        " ".join(block.split()) for block in re.split(r"\n\s*\n", document.content)
    )
    prose = (block for block in paragraphs if len(block) >= 50 and block[0].isalpha())

    def matches(block: str) -> int:
        return len(terms.intersection(re.findall(r"[a-z0-9]+", block.lower())))

    paragraph = max(prose, key=matches, default="")
    if not matches(paragraph):
        raise ValueError("The selected page had no prose matching the topic.")
    return {"title": source.title, "url": source.url, "excerpt": paragraph[:600]}
