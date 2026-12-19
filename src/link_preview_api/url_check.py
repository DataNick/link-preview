import ipaddress
import socket
import asyncio
from urllib.parse import urlparse

def is_local_hostname(hostname: str) -> bool:
    """
    Checks if the given hostname is a local hostname.

    Args:
        hostname (str): The hostname to check.
    Returns:
        bool: True if the hostname is local, False otherwise.
    """
    local_hostnames = {"localhost", "ip6-localhost", "ip6-loopback"}
    if hostname in local_hostnames or hostname.endswith(".local"):
        return True
    return False

def is_unsafe_ip(ip: str) -> bool:
    """
    Checks if the given IP address is unsafe (loopback, private, link-local, or reserved).

    Args:
        ip (str): The IP address to check.
    Returns:
        bool: True if the IP address is unsafe, False otherwise.
    """
    try:
        ip_obj = ipaddress.ip_address(ip)
        return (
            ip_obj.is_loopback
            or ip_obj.is_private
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        )
    except ValueError:
        # If the IP address is invalid, consider it unsafe.
        return True

async def ssrf_check(url: str) -> bool:
    """
    Checks if the given URL is potentially vulnerable to SSRF (Server-Side Request Forgery).

    Args:
        url (str): The URL to check.
    Returns:
        bool: True if the URL is potentially vulnerable to SSRF, False otherwise. 
    """
    try:
        parsed = urlparse(url) #if it raised a ValueError, except is triggered and returns True (fail-closed)
        if parsed.scheme not in ("http", "https"):
            return True  # Only allow http and https schemes
        # print(parsed.scheme)   # "https"
        # print(parsed.netloc)   # "example.com"
        # print(parsed.path)     # "/page"
        # print(parsed.params)   # "" (usually blank)
        # print(parsed.query)    # "q=test"
        # print(parsed.fragment) # "section"
        hostname = parsed.hostname
        if not hostname:
            return True  # Invalid URL, treat as potentially vulnerable

        # 1. Check common local hostnames
        if is_local_hostname(hostname):
            return True
            

        # 2. Resolve hostname to IP address (handles both domain names and raw IPs)
        # Note: gethostbyname only handles IPv4; getaddrinfo handles both IPv4 and IPv6
        loop = asyncio.get_running_loop()                # 1. get the event loop
        addr_info = await loop.getaddrinfo(hostname, None) # 2. run getaddrinfo in the event loop (async)
        # addr_info = socket.getaddrinfo(hostname, None) # raisessocket.gaierror when DNS can't find the name
        
        for info in addr_info:
            ip_str = info[4][0]
            if is_unsafe_ip(ip_str):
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