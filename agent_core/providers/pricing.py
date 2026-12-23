"""Read only the public official model page; never attach inference credentials."""
from html.parser import HTMLParser
import re
from urllib.request import Request, build_opener
from .deadline import request_deadline
from .groq import NoRedirectHandler
from ..feasibility import ProofError

MODEL_DOCUMENTATION = 'https://console.groq.com/docs/model/openai/gpt-oss-20b'
# (context tokens, input nano-USD/token, output nano-USD/token); checked 2026-12-23.
PRICES = {'openai/gpt-oss-20b': (131072, 170, 360), 'openai/gpt-oss-120b': (131072, 330, 710)}


def dollars(nano):
    return f'{nano / 1000:.2f}'  # nano-USD per token == USD per million / 1000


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


def verify_pricing(transport=None, *, model='openai/gpt-oss-20b'):
    context, price_in, price_out = PRICES[model]
    opener = transport or build_opener(NoRedirectHandler()).open
    try:
        with request_deadline(10):
            with opener(Request(MODEL_DOCUMENTATION.rsplit('/', 2)[0] + '/' + model, headers={'User-Agent': 'AI-Courses-A1-doc-verification'}), timeout=10) as response:
                raw = response.read(2000001)
        if len(raw) > 2000000:
            raise ValueError()
        parser = PageText(); parser.feed(raw.decode('utf-8'))
        text = ' '.join(' '.join(parser.parts).split())
        if not all(re.search(pattern, text, re.I) for pattern in [
            re.escape(model), rf'Input\s*\$\s*{re.escape(dollars(price_in))}\b',
            rf'Output\s*\$\s*{re.escape(dollars(price_out))}\b', r'CONTEXT WINDOW\s*131,?072\b',
        ]):
            raise ValueError()
        return context, price_in, price_out
    except Exception:
        # No page/error body in logs. Changed/unclear prices stop BEFORE inference.
        raise ProofError('budget_pricing_unverified') from None
