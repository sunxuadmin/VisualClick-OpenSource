"""Small HTTPS-only transport. Redirects are rejected, never silently trusted."""
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, HTTPRedirectHandler, Request, build_opener
from .core import Halt


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Halt("redirect_rejected")


def https_url(url):
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password or p.fragment:
        raise Halt("untrusted_url")
    return p


class HttpsTransport:
    def __init__(self, context=None):
        self.opener = build_opener(NoRedirect(), HTTPSHandler(context=context))

    def get(self, url, limit):
        https_url(url)
        with self.opener.open(Request(url,headers={"User-Agent":"VisualClick"}),timeout=10) as response:
            data = response.read(limit+1)
        if len(data) > limit:
            raise Halt("response_too_large")
        return data
