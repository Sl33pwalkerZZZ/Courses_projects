"""Read only the public official model page; never attach inference credentials."""
from html.parser import HTMLParser
import re
from urllib.request import Request, build_opener
from .deadline import request_deadline
from .groq import NoRedirectHandler
from ..feasibility import ProofError

MODEL_DOCUMENTATION = 'https://console.groq.com/docs/model/openai/gpt-oss-20b'
# (context tokens, input nano-USD/token, output nano-USD/token); checked 2026-12-23.
PRICES = {'openai/gpt-oss-20b': (131072, 170, 360), 'openai/gpt-oss-120b': (131072, 330, 710),
          'gpt-5.4': (1050000, 2500, 15000), 'gpt-4.1-mini': (1047576, 400, 1600)}  # OpenAI; checked 2026-12-24.
OPENAI_DOCUMENTATION = 'https://developers.openai.com/api/docs/models/'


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


def page_and_patterns(model):
    context, price_in, price_out = PRICES[model]
    if model.startswith('openai/'):  # Hosted by Groq.
        return MODEL_DOCUMENTATION.rsplit('/', 2)[0] + '/' + model, [
            re.escape(model), rf'Input\s*\$\s*{re.escape(dollars(price_in))}\b',
            rf'Output\s*\$\s*{re.escape(dollars(price_out))}\b', r'CONTEXT WINDOW\s*131,?072\b']
    row = r'\|\s*{}\s*\|\s*\$\s*{}0*\s*\|\s*1M tokens'
    return OPENAI_DOCUMENTATION + model + '.md', [
        rf'Model ID: `{re.escape(model)}`', row.format('Input', re.escape(f'{price_in / 1000:g}')),
        row.format('Output', re.escape(f'{price_out / 1000:g}')), rf'{context:,} context window']


def verify_pricing(transport=None, *, model='openai/gpt-oss-20b'):
    url, patterns = page_and_patterns(model)
    opener = transport or build_opener(NoRedirectHandler()).open
    try:
        with request_deadline(10):
            with opener(Request(url, headers={'User-Agent': 'AI-Courses-A1-doc-verification'}), timeout=10) as response:
                raw = response.read(2000001)
        if len(raw) > 2000000:
            raise ValueError()
        parser = PageText(); parser.feed(raw.decode('utf-8'))
        text = ' '.join(' '.join(parser.parts).split())
        if not all(re.search(pattern, text, re.I) for pattern in patterns):
            raise ValueError()
        return PRICES[model]
    except Exception:
        # No page/error body in logs. Changed/unclear prices stop BEFORE inference.
        raise ProofError('budget_pricing_unverified') from None
