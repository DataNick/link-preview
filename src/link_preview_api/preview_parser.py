from urllib.parse import urljoin
from bs4 import BeautifulSoup

def meta_content(soup, **attrs):
    """
    Extracts meta tags from the given BeautifulSoup object.

    Args:
        soup (BeautifulSoup): A BeautifulSoup object representing the HTML content.
    Returns:
        dict: A dictionary containing the extracted title and meta tags.
    """
    tag = soup.find("meta", attrs=attrs)
    content = tag.get("content") if tag else None
    return content.strip() if content else None

def page_title(soup):
    """
    Extracts the title from the given BeautifulSoup object.

    Args:
        soup (BeautifulSoup): A BeautifulSoup object representing the HTML content.
    Returns:
        str: The extracted title, or None if not found.
    """
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    return None

def extract_tags(html_string: str, page_url: str) -> dict:
    """
    Extracts meta tags from the given HTML content.

    Args:
        html_string (str): The HTML content as a string.
    Returns:
        dict: A dictionary containing the extracted title and meta tags.
    """    
    soup = BeautifulSoup(html_string, "html.parser")
    title = meta_content(soup, property="og:title") or page_title(soup)
    description = meta_content(soup, property="og:description") or meta_content(soup, name="description")
    canonical_url = meta_content(soup, property="og:url") or page_url
    image = meta_content(soup, property="og:image") or meta_content(soup, name="twitter:image")
    return {
        "title": title,
        "description": description,
        "image": urljoin(page_url, image) if image else None,
        "site_name": meta_content(soup, property="og:site_name") or None,
        "url": canonical_url
    }

