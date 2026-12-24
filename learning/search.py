"""Own documentation search: a local full-text index of page catalogs, and Wikipedia for everything else. No key, no fee.

The index is built from what each site publishes for this purpose (Sphinx search index, llms.txt, sitemap,
quick-search list). Pages themselves are read one by one later, by `web.fetch_page`.
"""
from contextlib import closing
from html import unescape
import json
import re
import sqlite3
import time
from urllib.parse import quote, urlencode

from django.conf import settings

from agent_core.lexical import query_terms, score, tokens
from .toolbox import TOOLS
from .web import WebError, allowed_url, download

INDEX_LIMIT = 8_000_000
INDEX_TYPES = {'application/json', 'application/javascript', 'text/javascript', 'text/xml', 'application/xml',
               'text/markdown', 'text/plain'}
UNITY_VERSION = '6000.7'  # What docs.unity.com serves as "current"; 7000.0 is listed but is not the default yet.
MARKDOWN_LINK = re.compile(r'^\s*- \[([^\]]+)\]\(([^)\s]+)\)(?::\s*(.*))?$', re.MULTILINE)
VERSION = re.compile(r'/(draft|20\d\d-\d\d-\d\d)/')  # Only the latest dated edition of a page is useful.
MAX_PARTS = 12
LOCATION = re.compile(r'<loc>([^<]+)</loc>')

# Names that select a site. Long ones also match inflected forms ("Unity-де", "блендере"); short ones match exactly.
ALIASES = {
    'python': ('python', 'питон', 'пайтон'),
    'blender': ('blender', 'блендер'),
    'web': ('html', 'css', 'javascript', 'js', 'джаваскрипт', 'верстк'),
    'unity': ('unity', 'юнити'),
    'unreal': ('unreal', 'анриал', 'анрил', 'ue4', 'ue5'),
    'roblox': ('roblox', 'роблокс', 'luau'),
}
# Words that say nothing about the topic once the site is known.
NOISE = frozenset('''engine studio dev development software game games make making guide tutorial introduction overview compare
движок движке движка студио разработка разработке разработку игра игры игру игр делать сделать создавать создание
ойын ойындар жасау'''.split())
# Pages for a request that names only the program ("learn Blender from scratch"). A page that left the site is skipped.
FIRST_STEPS = {
    'python': ['/tutorial/introduction.html', '/tutorial/controlflow.html', '/tutorial/datastructures.html',
               '/tutorial/interpreter.html', '/tutorial/modules.html'],
    'blender': ['/interface/window_system/introduction.html', '/editors/3dview/introduction.html', '/modeling/meshes/introduction.html',
                '/render/materials/introduction.html', '/render/introduction.html'],
    'web': ['/Your_first_website/Creating_the_content', '/Your_first_website/Styling_the_content',
            '/Your_first_website/Adding_interactivity', '/Your_first_website/Publishing_your_website'],
    'unity': ['/get-started/first-time-user', '/get-started/first-time-user/key-concepts', '/get-started/first-time-user/quickstart3d',
              '/scripting/get-started/intro-to', '/working-with-gameobjects'],
    'unreal': ['/level-designer-quick-start-in-unreal-engine', '/creating-a-new-project-in-unreal-engine',
               '/introduction-to-blueprints-visual-scripting-in-unreal-engine', '/actors-and-geometry-in-unreal-engine',
               '/quick-start-guide-for-blueprints-visual-scripting-in-unreal-engine'],
    'roblox': ['/studio/setup', '/fundamentals/coding-1/create-a-script', '/curriculums/core', '/core/building/create-a-project',
               '/core/scripting/script-game-behavior'],
}
# Correct but narrow sections: they yield to an equally good general page unless the query names them.
NARROW = ('/grease_pencil/', '/c-api/', '/packages-list/', '/platform-specific/', '/reference/engine/', '/deprecated/')


def text_of(url, fetch=download):
    return fetch(url, INDEX_TYPES, INDEX_LIMIT)[1].decode('utf-8', errors='replace')


# -- page catalogs: every function returns [(url, title, headings, body or summary)] --------------
def sphinx(base):
    def catalog(fetch):
        raw = text_of(base + 'searchindex.js', fetch)
        data = json.loads(raw[raw.index('(') + 1:raw.rindex(')')])
        headings, words = {}, {}
        for title, places in data['alltitles'].items():
            for number, _ in places:
                headings.setdefault(number, []).append(title)
        for word, places in data['terms'].items():
            for number in places if isinstance(places, list) else [places]:
                words.setdefault(number, []).append(word)
        def label(name, title):  # Dozens of pages are called just "Introduction".
            return f"{title} ({' / '.join(name.split('/')[:-1]).replace('_', ' ')})" if title in ('Introduction', 'Usage') else title
        return [(f'{base}{name}.html', label(name, title), ' | '.join(headings.get(i, [])), ' '.join(words.get(i, [])))
                for i, (name, title) in enumerate(zip(data['docnames'], data['titles']))]
    return catalog


def mdn(fetch):
    rows = json.loads(text_of('https://developer.mozilla.org/en-US/search-index.json', fetch))
    return [('https://developer.mozilla.org' + row['url'], row['title'], '', '') for row in rows]


def markdown_links(text, root, part):
    """Published llms.txt lists point at Markdown copies; people get the ordinary page address."""
    rows = []
    for title, url, summary in MARKDOWN_LINK.findall(text):
        url = root + url if url.startswith('/') else url
        if url.startswith(root + part) and url.endswith('.md'):
            rows.append((url[:-3], title, '', summary))
    return rows


def unity(fetch):
    root, part = 'https://docs.unity.com', f'/en-us/engine/{UNITY_VERSION}/manual'
    sections = [url for _, url, _ in MARKDOWN_LINK.findall(text_of(root + '/en-us/engine/llms.txt', fetch))
                if url.startswith(root + part + '/') and url.endswith('/llms.txt')]
    return [row for url in sections for row in markdown_links(text_of(url, fetch), root, part)]


def unreal(fetch):
    """Guides only: the C++ and Blueprint API reference is hundreds of thousands of pages of signatures."""
    maps = [url for url in LOCATION.findall(text_of('https://dev.epicgames.com/documentation/sitemap.xml', fetch))
            if '/unreal_engine/external/' in url]
    slugs = {m[1] for url in maps for m in
             re.finditer(r'/documentation/unreal-engine/([\w-]+)(?=[?<])', text_of(url, fetch))}
    def title(slug):
        name = re.sub(r'-(in|for|with|using)-(the-)?unreal-engine(?=-|$)', '', slug).replace('-', ' ')
        return name[:1].upper() + name[1:]
    return [(f'https://dev.epicgames.com/documentation/en-us/unreal-engine/{s}', title(s), '', '') for s in sorted(slugs)]


def roblox(fetch):
    root = 'https://create.roblox.com'
    return markdown_links(text_of(root + '/docs/llms.txt', fetch), root, '/docs/')


CATALOGS = {'python': sphinx('https://docs.python.org/3/'), 'blender': sphinx('https://docs.blender.org/manual/en/latest/'),
            'web': mdn, 'unity': unity, 'unreal': unreal, 'roblox': roblox}


def optional(url, fetch):
    try:
        return text_of(url, fetch)
    except WebError:  # One missing part must not cost the whole catalog.
        return ''


def tool_pages(tool):
    def catalog(fetch):
        if 'pages' in tool:
            return [(url, title, '', summary) for url, title, summary in tool['pages']]
        root, main = 'https://' + tool['llms'].split('/')[2], text_of(tool['llms'], fetch)
        parts = [url for _, url, _ in MARKDOWN_LINK.findall(main) if url.startswith(root) and url.endswith('/llms.txt')]
        rows = [row for text in [main, *(optional(url, fetch) for url in parts[:MAX_PARTS])] for row in markdown_links(text, root, '/')]
        versions = {m[1] for row in rows if (m := VERSION.search(row[0]))}
        return [row for row in rows if not (m := VERSION.search(row[0])) or m[1] == max(versions - {'draft'}, default='')]
    return catalog


for _tool in TOOLS:
    CATALOGS[_tool['id']] = tool_pages(_tool)
    ALIASES[_tool['id']] = tuple(_tool['aliases'])
    FIRST_STEPS[_tool['id']] = _tool.get('start', [])


# -- local index -----------------------------------------------------------------------------------
def connect():
    link = sqlite3.connect(settings.LEARNING_SEARCH_INDEX, timeout=10)
    link.executescript('''
        CREATE TABLE IF NOT EXISTS sites (site TEXT PRIMARY KEY, pages INTEGER, refreshed REAL);
        CREATE VIRTUAL TABLE IF NOT EXISTS pages USING fts5(
            title, headings, body, url UNINDEXED, site UNINDEXED, tokenize = 'porter unicode61');''')
    return link


def patient(fetch, pause=2):
    """A catalog may take dozens of requests: one slow answer must not discard all of them."""
    def attempt(*args):
        for left in (2, 1, 0):
            try:
                return fetch(*args)
            except WebError as error:
                if str(error) not in ('network', 'dns_failed') or not left:
                    raise
                time.sleep(pause)
    return attempt


def refresh(site, fetch=download, pause=2):
    """Replace one site atomically. A failed or suspiciously small answer keeps the previous index."""
    rows = {}
    try:
        for url, title, headings, body in CATALOGS[site](patient(fetch, pause)):
            try:
                allowed_url(url)
            except WebError:
                continue
            rows.setdefault(url, (unescape(re.sub(r'<[^>]+>', '', title)).strip(), headings, body, url, site))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        raise WebError('index_format') from None
    with closing(connect()) as link, link:
        known = link.execute('SELECT pages FROM sites WHERE site = ?', [site]).fetchone()
        if not rows or (known and len(rows) < known[0] / 2):
            raise WebError('index_incomplete')
        link.execute('DELETE FROM pages WHERE site = ?', [site])
        link.executemany('INSERT INTO pages VALUES (?, ?, ?, ?, ?)', rows.values())
        link.execute('INSERT OR REPLACE INTO sites VALUES (?, ?, ?)', [site, len(rows), time.time()])
    return len(rows)


def outdated(days=30):
    """Sites that were never indexed or whose catalog is old."""
    with closing(connect()) as link:
        fresh = {site for site, at in link.execute('SELECT site, refreshed FROM sites') if at > time.time() - days * 86400}
    return [site for site in CATALOGS if site not in fresh]


def refresh_all(sites=None, report=print):
    """Return the sites that could not be refreshed."""
    failed = []
    for site in CATALOGS if sites is None else sites:
        try:
            report(f'Search index, {site}: {refresh(site)} pages')
        except WebError as error:
            failed.append(site)
            report(f'Search index, {site}: not refreshed ({error})')
    return failed


def local(terms, limit, site=None):
    if not terms:
        return []
    words = ['"' + t.replace('"', '') + '"' for t in terms]
    # Inside a chosen site any word may match. Without one, only page titles that contain every word are relevant.
    match = ' OR '.join(words) if site else '{title headings} : (' + ' AND '.join(words) + ')'
    where, values = ('AND site = ?', [site]) if site else ('', [])
    with closing(connect()) as link:
        rows = link.execute(f'''SELECT url, title, headings, body, site FROM pages WHERE pages MATCH ? {where}
            ORDER BY bm25(pages, 12.0, 4.0, 1.0), length(url) LIMIT 60''', [match, *values]).fetchall()
    def value(row):  # A page about all words of the query beats a page that repeats one of them.
        url, title, headings, body, _ = row
        return score(terms, title, body, headings) - 2 * any(part in url for part in NARROW)
    rows.sort(key=value, reverse=True)
    return [page(*row) for row in rows[:limit]]


def first_steps(site, limit):
    with closing(connect()) as link:
        rows = [link.execute('SELECT url, title, headings, body, site FROM pages WHERE site = ? AND url LIKE ? '
                             'ORDER BY length(url) LIMIT 1', [site, '%' + end]).fetchone() for end in FIRST_STEPS[site]]
        if not any(rows):  # The published order of a tool's pages starts with the main ones.
            rows = link.execute('SELECT url, title, headings, body, site FROM pages WHERE site = ? ORDER BY rowid LIMIT ?',
                                [site, limit]).fetchall()
    return [page(*row) for row in rows if row][:limit]


def page(url, title, headings, body, site):
    return found(url, title, headings if site in ('python', 'blender') else body or headings)  # Sphinx bodies are bags of word stems.


def found(url, title, snippet):
    return {'url': url, 'title': ' '.join(title.split())[:300], 'snippet': ' '.join(snippet.split())[:1200]}


# -- Wikipedia and Wikibooks ------------------------------------------------------------------------------
def mediawiki(query, limit, fetch):
    language = 'kk' if re.search('[әғқңөұүһі]', query.lower()) else 'ru' if re.search('[а-яё]', query.lower()) else 'en'
    rows = []
    for host, count in ((f'{language}.wikipedia.org', limit - 2), (f'{language}.wikibooks.org', 2)):
        if host == 'kk.wikibooks.org':
            continue
        answer = text_of(f'https://{host}/w/api.php?' + urlencode({
            'action': 'query', 'list': 'search', 'srsearch': query, 'srlimit': count, 'format': 'json'}), fetch)
        try:
            rows += [found(f"https://{host}/wiki/{quote(r['title'].replace(' ', '_'), safe='/:(),')}", r['title'],
                           unescape(re.sub(r'<[^>]+>', '', r['snippet']))) for r in json.loads(answer)['query']['search']]
        except (ValueError, KeyError, TypeError, AttributeError):
            raise WebError('search_protocol') from None
    return rows


def named_sites(text):
    words = tokens(text)
    return [site for site, names in ALIASES.items()
            if any(w == n or (len(n) > 4 and w.startswith(n)) for w in words for n in names)]


class DocsSearch:
    """`context` is the goal of the course: it selects the site when the query itself does not name a program."""
    def __init__(self, fetch=download):
        self.fetch = fetch
        self.asked_english = False

    def search(self, query, limit=5, context=''):
        sites = named_sites(query) or named_sites(context)
        names = {n for site in sites if site != 'web' for n in ALIASES[site]}
        terms = [t for t in query_terms(query)
                 if not (sites and t in NOISE) and not any(t == n or (len(n) > 4 and t.startswith(n)) for n in names)]
        try:
            groups = [self.site(site, terms, limit) for site in sites]
            rows = [row for place in zip(*(g + [None] * (limit - len(g)) for g in groups)) for row in place if row]
            if not rows:
                rows = local(terms, 2) + mediawiki(query, limit, self.fetch)
        except sqlite3.Error:
            raise WebError('search_index') from None
        unique = {}
        for row in rows:
            try:
                allowed_url(row['url'])
            except WebError:
                continue
            unique.setdefault(row['url'], row)
        return list(unique.values())[:limit]

    def site(self, site, terms, limit):
        rows = local(terms, limit, site)
        if not rows and any(re.search('[а-яё]', t) for t in terms) and not self.asked_english:
            self.asked_english = True  # Once: the model can translate, the index cannot.
            raise WebError('nothing found: this documentation is in English, repeat the query in English')
        return rows or first_steps(site, limit)
