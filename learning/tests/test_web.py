"""SSRF boundaries of the page reader and the search adapter. Nothing leaves the process."""
import io
import json
import socket
from unittest.mock import patch
from urllib.error import HTTPError
from django.test import SimpleTestCase, override_settings
from learning import web
from learning.search import DocsSearch


class Page:
    def __init__(self, status=200, kind='text/html; charset=utf-8', body=b'', encoding=None):
        self.status, self.kind, self.body, self.encoding = status, kind, body, encoding

    def __call__(self, host, address, timeout):
        self.target = (host, address)
        return self

    def request(self, method, path, headers):
        self.sent = (method, path, headers)

    def getresponse(self):
        return self

    def getheader(self, name):
        return {'Content-Type': self.kind, 'Content-Encoding': self.encoding}.get(name)

    def read(self, limit):
        return self.body[:limit]

    def close(self):
        pass


class WebTests(SimpleTestCase):
    def denied(self, call, code):
        with self.assertRaises(web.WebError) as caught:
            call()
        self.assertEqual(str(caught.exception), code)

    def test_only_plain_https_on_approved_hosts(self):
        for url in ('http://docs.python.org/3/', 'https://127.0.0.1/', 'https://localhost/', 'https://169.254.169.254/latest/meta-data/',
                    'https://docs.python.org.evil.example/', 'https://evil.example/docs.python.org', 'https://user:pw@docs.python.org/',
                    'https://docs.python.org:8443/', 'file:///etc/passwd', 'gopher://docs.python.org/', 'https://docs.python.org\\@evil.example/',
                    'https://docs.python.org/ x', 'https://[::1]/', '//docs.python.org/', '', None):
            with self.subTest(url), self.assertRaises(web.WebError):
                web.allowed_url(url)
        self.assertEqual(web.allowed_url('https://docs.python.org/3/?q=1#x'), ('docs.python.org', '/3/?q=1'))

    def test_every_resolved_address_must_be_public(self):
        def answers(*addresses):
            return [(socket.AF_INET, 1, 6, '', (a, 443)) for a in addresses]
        for bad in (['127.0.0.1'], ['10.0.0.5'], ['151.101.0.223', '192.168.1.1'], ['169.254.169.254'], ['100.64.0.1'], ['::1'],
                    ['fc00::1'], ['::ffff:127.0.0.1'], ['0.0.0.0'], ['224.0.0.1']):
            with self.subTest(bad), patch.object(web.socket, 'getaddrinfo', return_value=answers(*bad)):
                self.denied(lambda: web.public_address('docs.python.org'), 'address_denied')
        with patch.object(web.socket, 'getaddrinfo', return_value=answers('151.101.0.223')):
            self.assertEqual(web.public_address('docs.python.org'), '151.101.0.223')

    def fetch(self, page, url='https://docs.python.org/3/'):
        return web.fetch_page(url, connection=page, resolve=lambda host: '151.101.0.223')

    def test_reader_encodes_unicode_path_and_query_once(self):
        page = Page(kind='text/plain', body=b'source')
        url = 'https://ru.wikipedia.org/wiki/Я%2F?q=я&lang=ru#section'
        self.assertEqual(self.fetch(page, url), ('', 'source'))
        self.assertEqual(page.sent[1], '/wiki/%D0%AF%2F?q=%D1%8F&lang=ru')
        self.denied(lambda: web.allowed_url('https://ru.wikipedia.org/wiki/\ud800'), 'url_invalid')

    def test_page_reader_is_bounded_and_strips_active_content(self):
        page = Page(body='<title>Док</title><script>steal()</script><nav>меню</nav><p>Полезный текст</p>'.encode())
        self.assertEqual(self.fetch(page), ('Док', 'Полезный текст'))
        self.assertEqual(page.target, ('docs.python.org', '151.101.0.223'))
        self.assertNotIn('Authorization', page.sent[2])
        self.assertNotIn('Cookie', page.sent[2])
        self.denied(lambda: self.fetch(Page(status=302)), 'http_status')
        self.denied(lambda: self.fetch(Page(kind='application/pdf')), 'content_type')
        self.denied(lambda: self.fetch(Page(encoding='gzip')), 'content_type')
        self.denied(lambda: self.fetch(Page(body=b'x' * (web.MAX_PAGE + 1))), 'too_large')

    def test_markdown_copy_is_read_where_the_site_publishes_one(self):
        page = Page(kind='text/markdown', body=b'---\ntitle: "Create a script"\n---\n\n# Create\n\nOpen [Studio](/docs/studio.md).\n| --- | --- |\n')
        self.assertEqual(self.fetch(page, 'https://create.roblox.com/docs/en-us/script#part'),
                         ('Create a script', '# Create\nOpen Studio.'))
        self.assertEqual(page.sent[1], '/docs/en-us/script.md')

    def test_icon_titles_are_not_part_of_the_page_title(self):
        page = Page(body=b'<title>Mirror</title><svg><title>Dark mode</title></svg><p>Text of the page</p>')
        self.assertEqual(self.fetch(page), ('Mirror', 'Text of the page'))

    def test_search_drops_foreign_hosts_and_never_exposes_the_key(self):
        rows = [{'url': 'https://docs.python.org/3/', 'title': 'Python', 'content': 'text'},
                {'url': 'http://169.254.169.254/', 'title': 'metadata', 'content': 'x'}, {'url': 'https://evil.example/', 'title': 'evil'}, 'junk']
        requests = []
        def transport(request, timeout):
            requests.append(request)
            return io.BytesIO(json.dumps({'results': rows}).encode())
        found = web.TavilySearch('synthetic-key', transport).search('python')
        self.assertEqual([r['url'] for r in found], ['https://docs.python.org/3/'])
        self.assertNotIn(b'synthetic-key', requests[0].data)
        self.assertEqual(requests[0].full_url, web.SEARCH_ENDPOINT)

    def test_search_failures_are_safe_codes(self):
        def failing(error):
            def transport(request, timeout):
                raise error
            return web.TavilySearch('synthetic-key', transport)
        for error, code in ((HTTPError(web.SEARCH_ENDPOINT, 429, 'secret body', {}, io.BytesIO()), 'search_denied'),
                            (HTTPError(web.SEARCH_ENDPOINT, 500, 'x', {}, io.BytesIO()), 'search_failed'), (OSError('dns'), 'search_failed')):
            self.denied(lambda: failing(error).search('python'), code)
        self.denied(lambda: web.TavilySearch('k', lambda r, timeout: io.BytesIO(b'{"results": 5}')).search('x'), 'search_protocol')

    def test_a_key_alone_does_not_enable_search(self):
        with patch.dict('os.environ', {'TAVILY_API_KEY': 'synthetic-key'}):
            self.assertIsNone(web.configured_search())
            with override_settings(LEARNING_WEB_SEARCH_ENABLED=True):
                self.assertIsInstance(web.configured_search(), DocsSearch)
            with override_settings(LEARNING_WEB_SEARCH_ENABLED=True, LEARNING_SEARCH_PROVIDER='tavily'):
                self.assertIsInstance(web.configured_search(), web.TavilySearch)
