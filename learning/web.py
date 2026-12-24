"""Bounded web access: one allowlisted HTTPS reader and the choice of a search adapter. No generic fetch tool."""
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import ipaddress
import json
import re
import socket
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, build_opener

from django.conf import settings
from agent_core.providers.groq import NoRedirectHandler, strict_json

SEARCH_ENDPOINT = 'https://api.tavily.com/search'
MAX_PAGE = 2_000_000  # Documentation pages often carry the whole menu.
MAX_SEARCH = 200_000
TEXT_TYPES = {'text/html', 'text/plain', 'text/markdown', 'application/xhtml+xml'}
# These sites publish a clean Markdown copy of every page at the same address plus ".md".
MARKDOWN_COPIES = ('https://docs.unity.com/', 'https://create.roblox.com/docs/')
# Official documentation and open encyclopedias. Extend via settings, never from model output.
DEFAULT_DOMAINS = ('docs.python.org', 'docs.blender.org', 'developer.mozilla.org', 'docs.unity.com',
                   'dev.epicgames.com', 'create.roblox.com', 'ru.wikipedia.org',
                   'kk.wikipedia.org', 'en.wikipedia.org', 'ru.wikibooks.org', 'en.wikibooks.org',
                   'commons.wikimedia.org', 'github.com', 'api.github.com', 'raw.githubusercontent.com')


class WebError(Exception):
    pass


def domains():
    from .toolbox import HOSTS  # Documentation of the reviewed AI tools.
    return tuple(getattr(settings, 'LEARNING_WEB_DOMAINS', DEFAULT_DOMAINS)) + HOSTS


def readme(url):
    """The project description of a GitHub repository page, or None for any other address."""
    match = re.fullmatch(r'https://github\.com/([\w.-]+/[\w.-]+)', url)
    return f'https://raw.githubusercontent.com/{match[1]}/HEAD/README.md' if match else None


def markdown_copy(url):
    """Address of the clean copy of a page, or None when the site has only HTML."""
    from .toolbox import TOOLS
    if readme(url):
        return readme(url)
    listed = tuple('https://' + urlsplit(t['llms']).hostname + '/' for t in TOOLS if 'llms' in t)
    if url.startswith(MARKDOWN_COPIES + listed):
        return url if url.endswith('.md') else url.split('#')[0].rstrip('/') + '.md'
    return None


def allowed_url(url):
    """Return (host, path) only for a plain HTTPS URL on an approved host."""
    try:
        parts = urlsplit(url)
        host, port = (parts.hostname or '').lower(), parts.port
    except (ValueError, AttributeError):
        raise WebError('url_invalid') from None
    if (parts.scheme != 'https' or parts.username or parts.password or port not in (None, 443)
            or host not in domains() or len(url) > 1000 or any(ord(c) <= 32 or c == '\\' for c in url)):
        raise WebError('url_denied')
    target = parts.path or '/'
    if parts.query:
        target += '?' + parts.query
    try:
        # http.client needs ASCII on the wire. Keep URI delimiters and existing escapes.
        return host, quote(target, safe="/?:@!$&'()*+,;=%")
    except UnicodeEncodeError:
        raise WebError('url_invalid') from None


def public_address(host):
    """Resolve once, require every answer to be public, and connect to that exact address."""
    try:
        found = {item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    except OSError:
        raise WebError('dns_failed') from None
    addresses = [ipaddress.ip_address(a.split('%')[0]) for a in found]
    if not addresses or any(not a.is_global or a.is_multicast or getattr(a, 'ipv4_mapped', None) for a in addresses):
        raise WebError('address_denied')
    return str(sorted(addresses, key=lambda a: (a.version, int(a)))[0])


class PinnedConnection(HTTPSConnection):
    """TLS is verified for the host name while TCP goes to the pre-checked address (no rebinding)."""
    def __init__(self, host, address, timeout):
        super().__init__(host, 443, timeout=timeout, context=ssl.create_default_context())
        self.address = address

    def connect(self):
        raw = socket.create_connection((self.address, 443), self.timeout)
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


class PageText(HTMLParser):
    SKIP = {'script', 'style', 'nav', 'header', 'footer', 'aside', 'form', 'svg', 'noscript', 'template'}
    BREAK = {'p', 'li', 'h1', 'h2', 'h3', 'h4', 'pre', 'tr', 'dt', 'dd', 'div', 'section', 'br'}

    def __init__(self):
        super().__init__()
        self.parts, self.skip, self.title, self.in_title = [], 0, '', False

    def handle_starttag(self, tag, attrs):
        self.skip += tag in self.SKIP
        self.in_title = self.in_title or (tag == 'title' and not self.skip)  # Icons have titles too.
        if tag in self.BREAK:
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.parts.append(data)

    def text(self):
        lines = [' '.join(line.split()) for line in ''.join(self.parts).split('\n')]
        return '\n'.join(line for line in lines if len(line) > 1)


def download(url, kinds, limit, *, connection=PinnedConnection, resolve=public_address):
    """Return (content type, bytes). No redirects, cookies or credentials."""
    host, path = allowed_url(url)
    link = connection(host, resolve(host), 10)
    try:
        link.request('GET', path, headers={'User-Agent': 'AI-Courses-Reader/1.0', 'Accept': ','.join(sorted(kinds)),
                                           'Accept-Encoding': 'identity'})
        response = link.getresponse()
        kind = (response.getheader('Content-Type') or '').split(';')[0].strip().lower()
        if response.status != 200:
            raise WebError('http_status')
        if kind not in kinds or (response.getheader('Content-Encoding') or 'identity') != 'identity':
            raise WebError('content_type')
        raw = response.read(limit + 1)
    except (OSError, HTTPException):
        raise WebError('network') from None
    finally:
        link.close()
    if len(raw) > limit:
        raise WebError('too_large')
    return kind, raw


def markdown_page(body):
    """Drop the metadata header, link targets and table rulers."""
    head = re.match(r'---\n(.*?)\n---\n', body, re.DOTALL)
    title = re.search(r'^title:\s*(.+)$', head[1], re.MULTILINE) if head else None
    body = re.sub(r'!?\[([^\]]*)\]\([^)\s]*\)', r'\1', body[head.end():] if head else body)
    lines = [' '.join(line.split()) for line in body.split('\n')]
    return (title[1].strip().strip('"\'')[:300] if title else '',
            '\n'.join(line for line in lines if len(line) > 1 and not re.fullmatch(r'[|\s:-]+', line)))


def fetch_page(url, **network):
    """Return (title, text) of one approved page."""
    repository = readme(url)
    kind, raw = download(markdown_copy(url) or url, TEXT_TYPES, MAX_PAGE, **network)
    body = raw.decode('utf-8', errors='replace')
    if repository:
        return '', markdown_page(re.sub(r'<!--.*?-->|<[^>\n]+>|!\[[^\]]*\]\([^)]*\)', '', body, flags=re.DOTALL))[1]
    if kind == 'text/plain':
        return '', body
    if kind == 'text/markdown':
        return markdown_page(body)
    parser = PageText()
    parser.feed(body)
    return ' '.join(parser.title.split())[:300], parser.text()


class TavilySearch:
    """POST /search, basic depth (1 credit). The key stays in the Authorization header."""
    def __init__(self, api_key, transport=None):
        self._key = api_key
        self._transport = transport or build_opener(NoRedirectHandler()).open

    def search(self, query, limit=5, context=''):
        body = json.dumps({'query': query, 'search_depth': 'basic', 'max_results': limit, 'topic': 'general',
                           'include_answer': False, 'include_raw_content': False, 'include_images': False,
                           'include_domains': list(domains())}, ensure_ascii=False).encode()
        request = Request(SEARCH_ENDPOINT, data=body, method='POST', headers={
            'Authorization': 'Bearer ' + self._key, 'Content-Type': 'application/json',
            'User-Agent': 'AI-Courses-Search/1.0'})
        try:
            with self._transport(request, timeout=15) as response:
                raw = response.read(MAX_SEARCH + 1)
            if len(raw) > MAX_SEARCH:
                raise WebError('too_large')
            rows = strict_json(raw)['results']
            if not isinstance(rows, list):
                raise ValueError()
        except HTTPError as error:
            error.close()
            raise WebError('search_denied' if error.code in (401, 403, 429, 432, 433) else 'search_failed') from None
        except (URLError, OSError):
            raise WebError('search_failed') from None
        except (ValueError, KeyError, TypeError, RecursionError):
            raise WebError('search_protocol') from None
        found = []
        for row in rows[:limit]:
            url, title, content = (row.get(k) if isinstance(row, dict) else None for k in ('url', 'title', 'content'))
            if not all(isinstance(v, str) and v.strip() for v in (url, title)):
                continue
            try:
                allowed_url(url)  # The provider filter is not a security boundary.
            except WebError:
                continue
            found.append({'url': url, 'title': ' '.join(title.split())[:300],
                          'snippet': ' '.join((content or '').split())[:1200] if isinstance(content, str) else ''})
        return found


def configured_search():
    """Explicit opt-in: neither a key nor an index alone enables outbound search."""
    if not getattr(settings, 'LEARNING_WEB_SEARCH_ENABLED', False):
        return None
    if settings.LEARNING_SEARCH_PROVIDER != 'tavily':
        from .search import DocsSearch
        return DocsSearch()
    from courses.ai_guide import environment_value
    key = environment_value('TAVILY_API_KEY')
    return TavilySearch(key) if key else None
