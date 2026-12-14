from urllib.parse import urljoin
from urllib.parse import urlparse
import ipaddress
import socket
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
        "url": canonical_url,
    }

def ssrf_check(url: str) -> bool:
    """
    Checks if the given URL is potentially vulnerable to SSRF (Server-Side Request Forgery).

    Args:
        url (str): The URL to check.
    Returns:
        bool: True if the URL is potentially vulnerable to SSRF, False otherwise. 
    """
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return True  # Invalid URL, treat as potentially vulnerable

        # 1. Check common local hostnames
        if hostname in ("localhost", "ip6-localhost", "ip6-loopback") or hostname.endswith(".local"):
            return True

        # 2. Resolve hostname to IP address (handles both domain names and raw IPs)
        # Note: gethostbyname only handles IPv4; getaddrinfo handles both IPv4 and IPv6
        addr_info = socket.getaddrinfo(hostname, None)
        
        for info in addr_info:
            ip_str = info[4][0]
            ip = ipaddress.ip_address(ip_str)
            
            # 3. Check if the IP is loopback, private (RFC 1918), link-local, or reserved
            if (
                ip.is_loopback
                or ip.is_private
                or ip.is_link_local
                or ip.is_reserved
                or ip.is_unspecified
            ):
                return True

        return False
        # return ip[0][4][0]

    except (socket.gaierror, ValueError):
        # Handle unresolvable domains or malformed URLs based on your security needs.
        # Returning True (fail-closed) is safer if preventing SSRF.
        return True
    # Implement SSRF check logic here
    # For example, you can check if the URL is an internal IP address or localhost
    # Return True if the URL is potentially vulnerable, False otherwise
    # Egress filtering and SSRF protection is a complex topic and may require 
    # additional libraries or services to implement effectively. 
    # For now, this function serves as a placeholder for SSRF checks.
    # Replace with async webhook call to a security service that checks for SSRF vulnerabilities.
    # Sanitize url input and validate against a whitelist of allowed domains or IP ranges.
    # Sanitize url schemes - only allow http and https schemes, reject others like file://, gopher://, etc.
    # combination of input validation and secure server configurations
    # set timeouts and request limits to prevent abuse and resource exhaustion.
    # return False  # Placeholder implementation