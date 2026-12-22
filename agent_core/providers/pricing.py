"""Read only the public official model page; never attach inference credentials."""
from html.parser import HTMLParser
import re
from urllib.request import Request, build_opener
from .deadline import request_deadline
from .groq import NoRedirectHandler
from ..feasibility import ProofError

MODEL_DOCUMENTATION = 'https://console.groq.com/docs/model/openai/gpt-oss-20b'


class PageText(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []; self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in {'script', 'style'}:
            self.hidden += 1
    def handle_endtag(self, tag):
        if tag in {'script', 'style'} and self.hidden:
            self.hidden -= 1
    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def verify_pricing(transport=None):
    opener = transport or build_opener(NoRedirectHandler()).open
    try:
        with request_deadline(10):
            with opener(Request(MODEL_DOCUMENTATION, headers={'User-Agent': 'AI-Courses-A1-doc-verification'}), timeout=10) as response:
                raw = response.read(2000001)
        if len(raw) > 2000000:
            raise ValueError()
        parser = PageText(); parser.feed(raw.decode('utf-8'))
        text = ' '.join(' '.join(parser.parts).split())
        if not all(re.search(pattern, text, re.I) for pattern in [
            r'openai/gpt-oss-20b', r'Input\s*\$\s*0\.17\b',
            r'Output\s*\$\s*0\.36\b', r'CONTEXT WINDOW\s*131,?072\b',
        ]):
            raise ValueError()
        return (131072, 170, 360)
    except Exception:
        # No page/error body in logs. Changed/unclear prices stop BEFORE inference.
        raise ProofError('budget_pricing_unverified') from None
