"""Make HTTPS GET requests. This is the only module that opens a network connection.

Ruff rule TID251 bans the HTTP modules in every other module. Each source gets
``get`` as its transport, so a test can give a fake transport instead.
``tests/test_http_module.py`` checks the imports of this module.
"""

from __future__ import annotations

import http.client
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from urllib.parse import urlsplit

DEFAULT_TIMEOUT_SECONDS = 30.0


@dataclass(frozen=True)
class Response:
    """One HTTP response.

    Attributes:
        status: The HTTP status code.
        body: The response body.
        headers: The response headers. Each name is in lower case.
    """

    status: int
    body: bytes
    headers: Mapping[str, str]


Transport = Callable[[str, Mapping[str, str]], Response]
"""A function that sends one GET request to a URL with the given headers."""


def get(url: str, headers: Mapping[str, str]) -> Response:
    """Send one HTTPS GET request. Do not follow redirects.

    Args:
        url: The full ``https://`` URL, with the query string.
        headers: The request headers.

    Returns:
        The response. A status other than 200 does not raise an error.

    Raises:
        ValueError: If the URL does not use ``https`` or has no host.
    """
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        msg = f"URL {url!r} is not valid. Use an https:// URL with a host."
        raise ValueError(msg)
    target = parts.path or "/"
    if parts.query:
        target = f"{target}?{parts.query}"
    connection = http.client.HTTPSConnection(
        parts.hostname, parts.port, timeout=DEFAULT_TIMEOUT_SECONDS
    )
    try:
        connection.request("GET", target, headers=dict(headers))
        response = connection.getresponse()
        body = response.read()
        names = {name.lower(): value for name, value in response.getheaders()}
        return Response(status=response.status, body=body, headers=names)
    finally:
        connection.close()
