from duckduckgo_search import DDGS
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

class WebSearchTool:
    def __init__(self):
        pass

    def search(self, query: str, max_results: int = 3) -> str:
        """
        Searches the web and returns a summarised string of results.
        """
        logger.info(f"Searching web for: {query}")
        try:
            results = DDGS().text(keywords=query, max_results=max_results)
            if not results:
                return "No results found on the web."
            
            formatted_results = []
            for r in results:
                title = r.get('title', 'No Title')
                body = r.get('body', '')
                href = r.get('href', '')
                formatted_results.append(f"Title: {title}\nSummary: {body}\nLink: {href}\n")
            
            return "\n---\n".join(formatted_results)
        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return "Error performing web search."
