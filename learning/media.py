"""Pictures and videos for lessons. The model picks an ID; addresses, licences and ad checks stay on the server.

Pictures come only from openly licensed places. Videos are checked with YouTube's own paid promotion mark.
"""
import hashlib
from html import unescape
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlencode, urljoin
from urllib.request import Request, build_opener

from agent_core.providers.groq import NoRedirectHandler
from .web import MAX_PAGE, TEXT_TYPES, WebError, download, readme

KINDS = ('image', 'video')
PICTURE = re.compile(r'\.(png|jpe?g|gif|webp)$', re.I)
MARKDOWN_IMAGE = re.compile(r'!\[([^\]]*)\]\(\s*([^)\s]+)[^)]*\)')
TAG = re.compile(r'<img\b[^>]*>', re.I)
ATTRIBUTE = re.compile(r'\b(src|alt)\s*=\s*"([^"]*)"', re.I)
DECORATION = re.compile(r'\b(logo|badge|banner|icon|sponsors?|star history|avatar)\b', re.I)
BLENDER = 'https://docs.blender.org/manual/'
COMMONS = 'https://commons.wikimedia.org/w/api.php?'
FREE = re.compile(r'^(CC0|CC BY(-SA)? [\d.]+|Public domain|PDM)', re.I)
OPEN_CODE = ('MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'GPL-2.0', 'GPL-3.0', 'AGPL-3.0', 'LGPL-3.0', 'MPL-2.0', 'ISC',
             'Unlicense', 'CC0-1.0', 'CC-BY-4.0', 'CC-BY-SA-4.0')

YOUTUBE = 'https://www.googleapis.com/youtube/v3/'
DURATION = re.compile(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$')
MINUTES = (3, 60)
MIN_VIEWS = 1000
FRESH_DAYS = 3 * 365
# What authors write when they forget the official mark. "erid" is the advertising label required in Russia.
ADVERTISING = re.compile(
    r'\berid\b|sponsor(ed|ing|s)?\b|paid (promotion|partnership)|promo ?code|coupon|discount code|use (my )?code\b|affiliate|\d+ ?% off'
    r'|спонсор|промокод|скидк|на правах рекламы|реферальн|партн[её]рск|при поддержке|жарнама', re.I)
HYPE = re.compile(
    r'\b(make|earn|making|earning) (money|\$)|\$\s?\d|\b(top|best) \d+\b|\b\d+ (best|insane|crazy|ai tools)\b|заработ|топ[- ]?\d+'
    r'|\btrailer\b|трейлер|giveaway|розыгрыш|\bshorts?\b', re.I)


def picture(url, page, title, credit):
    return {'id': 'image-' + hashlib.sha256(url.encode()).hexdigest()[:16], 'kind': 'image', 'url': url, 'page': page,
            'title': ' '.join(title.split())[:200], 'credit': credit[:120]}


def plain_html(value):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', value or '')).split())


def page_images(url, rights, fetch=download, limit=6):
    """Screenshots of a page we may show: open-source READMEs and the Blender manual."""
    repository = re.fullmatch(r'https://github\.com/([\w.-]+/[\w.-]+)', url)
    if repository:
        licence = rights.rpartition(' ')[2]
        if licence not in OPEN_CODE:
            return []
        base, credit = f'https://raw.githubusercontent.com/{repository[1]}/HEAD/', f'{repository[1]}, {licence}'
        source = readme(url)
    elif url.startswith(BLENDER):
        base, credit, source = url, 'Blender Manual, CC BY-SA 4.0', url
    else:
        return []
    body = fetch(source, TEXT_TYPES, MAX_PAGE)[1].decode('utf-8', errors='replace')
    pairs = MARKDOWN_IMAGE.findall(body) if repository else []
    for tag in TAG.findall(body):
        attributes = {k.lower(): unescape(v) for k, v in ATTRIBUTE.findall(tag)}
        pairs.append((attributes.get('alt', ''), attributes.get('src', '')))
    found = {}
    for title, address in pairs:
        address = urljoin(base, address)
        if not repository:  # The manual names its files instead of describing them.
            title = re.sub(r'[_-]+', ' ', address.rpartition('/')[2].rpartition('.')[0])
        inside = address.startswith(base if repository else BLENDER)
        name = re.sub(r'[_-]+', ' ', address.rpartition('/')[2])
        if inside and PICTURE.search(address) and len(title) >= 12 and not DECORATION.search(f'{title} {name}'):
            found.setdefault(address, picture(address, url, title, credit))
    return list(found.values())[:limit]


def commons(query, fetch=download, limit=6, pauses=(2, 5)):
    """Freely licensed diagrams and photographs of Wikimedia Commons."""
    address = COMMONS + urlencode({
        'action': 'query', 'generator': 'search', 'gsrnamespace': 6, 'gsrsearch': f'{query} filetype:bitmap|drawing', 'gsrlimit': 12,
        'prop': 'imageinfo', 'iiprop': 'url|extmetadata|size', 'iiurlwidth': 960, 'format': 'json'}, quote_via=quote)
    rows = []
    try:
        for pause in (*pauses, None):
            data = json.loads(fetch(address, {'application/json'}, 2_000_000)[1])
            if 'error' not in data:
                break
            if pause is None:  # "Too busy" must not look like "there are no pictures".
                raise WebError('search_busy')
            time.sleep(pause)
        for item in sorted(data.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0)):
            info = item['imageinfo'][0]
            about = {k: plain_html(str(v.get('value', ''))) for k, v in info['extmetadata'].items()}
            licence = about.get('LicenseShortName', '')
            if info['width'] < 400 or not FREE.match(licence) or not info['thumburl'].startswith('https://'):
                continue
            title = about.get('ImageDescription') or unquote(item['title'].partition(':')[2])
            rows.append(picture(info['thumburl'], info['descriptionurl'], title,
                                ', '.join(v for v in (about.get('Artist', '')[:70], licence, 'Wikimedia Commons') if v)))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        raise WebError('search_protocol') from None
    return rows[:limit]


class YouTube:
    """Two calls: search, then the facts needed to refuse advertising. The key travels only in a header."""
    def __init__(self, api_key, transport=None):
        self._key = api_key
        self._transport = transport or build_opener(NoRedirectHandler()).open

    def call(self, method, **parameters):
        request = Request(YOUTUBE + method + '?' + urlencode(parameters), headers={
            'X-Goog-Api-Key': self._key, 'Accept': 'application/json', 'User-Agent': 'AI-Courses-Reader/1.0'})
        try:
            with self._transport(request, timeout=15) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise WebError('too_large')
            items = json.loads(raw)['items']
            if not isinstance(items, list):
                raise ValueError()
            return items
        except HTTPError as error:
            error.close()
            raise WebError('video_quota_or_key' if error.code in (400, 401, 403, 429) else 'video_failed') from None
        except (URLError, OSError):
            raise WebError('video_failed') from None
        except (ValueError, KeyError, TypeError):
            raise WebError('video_protocol') from None

    def search(self, query, language, limit=5):
        items = self.call('search', part='id', type='video', q=query, maxResults=25, videoEmbeddable='true',
                          safeSearch='strict', relevanceLanguage=language)
        ids = [i['id']['videoId'] for i in items if isinstance(i.get('id'), dict) and re.fullmatch(r'[\w-]{11}', str(i['id'].get('videoId')))]
        if not ids:
            return []
        facts = {v.get('id'): v for v in self.call('videos', id=','.join(ids), maxResults=25,
                                                   part='snippet,contentDetails,status,statistics,paidProductPlacementDetails')}
        return [row for row in (video(facts[i]) for i in ids if i in facts) if row][:limit]


def video(item, now=time.time):
    """A lesson video, or None for advertising, hype, streams, shorts, unpopular and outdated ones."""
    try:
        about, title = item['snippet'], ' '.join(item['snippet']['title'].split())
        text = about.get('description', '')
        size = DURATION.match(item['contentDetails']['duration'])
        minutes = sum(int(part or 0) * factor for part, factor in zip(size.groups(), (60, 1, 1 / 60)))
        published = time.mktime(time.strptime(about['publishedAt'][:10], '%Y-%m-%d'))
        paid = item['paidProductPlacementDetails']['hasPaidProductPlacement']  # Unknown is not "no".
        if (paid is not False or item['status']['embeddable'] is not True or about.get('liveBroadcastContent', 'none') != 'none'
                or not MINUTES[0] <= minutes <= MINUTES[1] or int(item['statistics'].get('viewCount', 0)) < MIN_VIEWS
                or published < now() - FRESH_DAYS * 86400 or HYPE.search(title) or ADVERTISING.search(f'{title}\n{text}')):
            return None
        address = 'https://www.youtube.com/watch?v=' + item['id']
        return {'id': 'video-' + item['id'], 'kind': 'video', 'url': address, 'page': address, 'title': title[:200],
                'credit': about['channelTitle'][:120], 'minutes': round(minutes), 'published': about['publishedAt'][:7],
                'about': ' '.join(re.sub(r'https?://\S+', '', text).split())[:300]}
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return None


def configured_videos():
    from courses.ai_guide import environment_value
    key = environment_value('YOUTUBE_API_KEY')
    return YouTube(key) if key else None
