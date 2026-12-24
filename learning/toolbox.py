"""AI tools for a practical task: a reviewed list of services, and MCP servers and skills found live on GitHub."""
import json
from pathlib import Path
import re
import time
from urllib.parse import quote, urlsplit

from agent_core.lexical import query_terms, score, tokens
from .web import WebError, download

TOOLS = json.loads((Path(__file__).parent / 'toolbox.json').read_text(encoding='utf-8'))['tools']
HOSTS = tuple(sorted({urlsplit(url).hostname for t in TOOLS
                      for url in ([t['llms']] if 'llms' in t else [p[0] for p in t['pages']])}))
MIN_STARS = 300
ACTIVE_DAYS = 180
CACHE_SECONDS = 86400  # GitHub allows 10 anonymous searches per minute.
HYPE = re.compile(r'[$€]\s?\d|\b(crack(ed)?|cheats?|uncensored|nsfw|(make|earn) money|jailbreak)\b', re.I)
_cache = {}


def github(query, fetch=download, now=time.time):
    key = query.casefold()
    if key in _cache and _cache[key][0] > now() - CACHE_SECONDS:
        return _cache[key][1]
    since = time.strftime('%Y-%m-%d', time.gmtime(now() - ACTIVE_DAYS * 86400))
    text = f'{query} in:name,description,topics stars:>={MIN_STARS} archived:false pushed:>{since}'
    _, raw = fetch(f"https://api.github.com/search/repositories?q={quote(text, safe='')}&sort=stars&per_page=15",
                   {'application/json'}, 1_000_000)
    try:
        rows = [{'name': r['full_name'], 'about': ' '.join((r['description'] or '').split())[:240], 'stars': int(r['stargazers_count']),
                 'updated': r['pushed_at'][:10], 'license': (r.get('license') or {}).get('spdx_id') or '',
                 'topics': ' '.join(r.get('topics') or [])} for r in json.loads(raw)['items']]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise WebError('search_protocol') from None
    _cache[key] = (now(), rows)
    return rows


def repositories(subject, fetch=download, limit=5):
    """Maintained and widely used projects that name the program; those with it in the title come first."""
    words = [w for w in tokens(subject) if len(w) > 1][:3]
    if not words:
        return []
    found = {}
    for query in (' '.join(words) + ' mcp', ' '.join(words) + ' skills agent'):
        try:
            for row in github(query, fetch):
                found.setdefault(row['name'], row)
        except WebError:
            continue  # The list of services is still useful.
    def named(row):
        return all(w in row['name'].casefold() for w in words)
    rows = [r for r in found.values() if not HYPE.search(r['about'])
            and all(w in f"{r['name']} {r['about']} {r['topics']}".casefold() for w in words)]
    return sorted(rows, key=lambda r: (not named(r), -r['stars']))[:limit]


def services(subject, tasks, limit=9):
    """The best two of every kind that fits; an agent and the way to connect it always belong to the answer."""
    terms = query_terms(f'{tasks} {subject}')
    ranked = sorted(((score(terms, t['name'], t['what'], t['kind']), -i, t) for i, t in enumerate(TOOLS)), key=lambda r: r[:2], reverse=True)
    taken, kinds = [t for t in TOOLS if t['id'] in ('claude', 'codex', 'mcp')], {'agent': 2, 'connection': 1}
    for value, _, tool in ranked:
        if value and tool not in taken and kinds.get(tool['kind'], 0) < 2 and len(taken) < limit:
            kinds[tool['kind']] = kinds.get(tool['kind'], 0) + 1
            taken.append(tool)
    return taken
