"""AI tools, pictures and videos: relevance, licences and the advertising filter. Nothing leaves the process."""
import copy
from io import BytesIO
import json
import time
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from django.test import SimpleTestCase, override_settings

from learning import media, toolbox
from learning.protocol import ProtocolError, media_of, to_submission, unit_content
from learning.tasks import build_task
from learning.web import WebError, allowed_url, fetch_page, markdown_copy
from .base import LearningCase, Scripted
from .test_protocol import BODY, lesson

TODAY = time.strftime('%Y-%m-%dT00:00:00Z', time.gmtime(time.time() - 30 * 86400))
VIDEO = {'id': 'abcdefghijk', 'snippet': {'title': 'Connect Claude Code to Unity with MCP', 'description': 'We build a door. https://x.example',
         'channelTitle': 'Teacher', 'publishedAt': TODAY, 'liveBroadcastContent': 'none'}, 'contentDetails': {'duration': 'PT12M30S'},
         'status': {'embeddable': True}, 'statistics': {'viewCount': '5000'}, 'paidProductPlacementDetails': {'hasPaidProductPlacement': False}}
PICTURE = {'id': 'image-1', 'kind': 'image', 'url': 'https://raw.githubusercontent.com/a/b/HEAD/x.png', 'page': 'https://github.com/a/b',
           'title': 'Scene view', 'credit': 'a/b, MIT'}


def repo(name, about, stars=1000, **changes):
    return {'full_name': name, 'description': about, 'stargazers_count': stars, 'pushed_at': TODAY, 'license': {'spdx_id': 'MIT'},
            'topics': [], **changes}


def changed(path, value):
    item = copy.deepcopy(VIDEO)
    *parents, last = path.split('.')
    target = item
    for key in parents:
        target = target[key]
    target[last] = value
    return item


class VideoTests(SimpleTestCase):
    def test_tutorial_is_accepted_and_advertising_is_not(self):
        row = media.video(VIDEO)
        self.assertEqual((row['id'], row['minutes'], row['credit']), ('video-abcdefghijk', 12, 'Teacher'))
        self.assertNotIn('http', row['about'])
        for path, value in (('paidProductPlacementDetails.hasPaidProductPlacement', True), ('paidProductPlacementDetails', {}),
                            ('snippet.description', 'This video is sponsored by Service'), ('snippet.description', 'Реклама. ООО Ромашка, erid: 2Vt'),
                            ('snippet.description', 'Промокод UNITY даёт скидку'), ('snippet.description', 'Get 20% off with my link'),
                            ('snippet.title', 'Top 10 AI tools for games'), ('snippet.title', 'How I make money with AI'),
                            ('snippet.title', 'Официальный трейлер'), ('contentDetails.duration', 'PT45S'), ('contentDetails.duration', 'PT3H'),
                            ('contentDetails.duration', 'P0D'), ('statistics.viewCount', '12'), ('snippet.publishedAt', '2019-01-01T00:00:00Z'),
                            ('status.embeddable', False), ('snippet.liveBroadcastContent', 'live')):
            with self.subTest(path=path, value=value):
                self.assertIsNone(media.video(changed(path, value)))

    def test_order_of_search_is_kept_and_the_key_stays_out_of_the_address(self):
        second = {**copy.deepcopy(VIDEO), 'id': 'ABCDEFGHIJK'}
        found = {'items': [{'id': {'videoId': i}} for i in ('ABCDEFGHIJK', 'abcdefghijk', '../etc')]}
        transport = Mock(side_effect=[BytesIO(json.dumps(d).encode()) for d in (found, {'items': [VIDEO, second]})])
        rows = media.YouTube('synthetic-key', transport).search('unity mcp', 'ru')
        self.assertEqual([r['id'] for r in rows], ['video-ABCDEFGHIJK', 'video-abcdefghijk'])
        for call in transport.call_args_list:
            self.assertNotIn('synthetic-key', call.args[0].full_url)
            self.assertEqual(call.args[0].get_header('X-goog-api-key'), 'synthetic-key')
        refused = Mock(side_effect=HTTPError('https://x', 403, 'x', {}, BytesIO(b'synthetic-key')))
        with self.assertRaisesRegex(WebError, '^video_quota_or_key$'):
            media.YouTube('synthetic-key', refused).search('unity', 'ru')


class PictureTests(SimpleTestCase):
    def test_only_own_screenshots_of_an_open_project(self):
        page = ('![Build passing badge](https://img.shields.io/x.png) ![Dragon made by an agent](docs/dragon.png)\n'
                '<img src="assets/logo-header.png" alt="Project for Unity users"> <img alt="Scene built from a prompt" src="docs/scene.gif">'
                '![Tracking pixel of a stranger](https://evil.example/a.png) ![Escape from the project](../../../c/d/HEAD/a.png)')
        fetch = Mock(return_value=('text/plain', page.encode()))
        rows = media.page_images('https://github.com/a/b', 'GitHub project, MIT', fetch)
        self.assertEqual([r['url'].partition('/HEAD/')[2] for r in rows], ['docs/dragon.png', 'docs/scene.gif'])
        self.assertEqual(rows[0]['credit'], 'a/b, MIT')
        for url, rights in (('https://github.com/a/b', 'GitHub project, '), ('https://github.com/a/b', 'GitHub project, NOASSERTION'),
                            ('https://docs.unity.com/en-us/x', 'Third-party page')):
            self.assertEqual(media.page_images(url, rights, fetch), [])

    def test_commons_returns_free_pictures_only(self):
        def item(index, licence, width=900):
            return {'title': f'File:Cell {index}.png', 'index': index, 'imageinfo': [{
                'width': width, 'thumburl': f'https://thumb.example/{index}.png', 'descriptionurl': 'https://commons.wikimedia.org/x',
                'extmetadata': {'LicenseShortName': {'value': licence}, 'Artist': {'value': '<a href="x">Ann</a>'}}}]}
        pages = {str(i): item(i, licence) for i, licence in enumerate(('CC BY-SA 4.0', 'Fair use', 'CC BY-NC 4.0', 'CC0', ''))}
        pages['9'] = item(9, 'CC0', width=90)
        fetch = Mock(return_value=('application/json', json.dumps({'query': {'pages': pages}}).encode()))
        self.assertEqual([r['credit'] for r in media.commons('cell', fetch)],
                         ['Ann, CC BY-SA 4.0, Wikimedia Commons', 'Ann, CC0, Wikimedia Commons'])


    def test_busy_commons_is_repeated_and_never_looks_empty(self):
        busy = ('application/json', b'{"error": {"code": "cirrussearch-too-busy-error"}}')
        fetch = Mock(side_effect=[busy, ('application/json', b'{}')])
        self.assertEqual(media.commons('cell', fetch, pauses=(0,)), [])
        self.assertEqual(fetch.call_count, 2)
        with self.assertRaisesRegex(WebError, '^search_busy$'):
            media.commons('cell', Mock(return_value=busy), pauses=(0,))


class ToolboxTests(SimpleTestCase):
    def setUp(self):
        toolbox._cache.clear()
        self.addCleanup(toolbox._cache.clear)

    def test_catalogue_is_complete_and_readable(self):
        self.assertEqual(len({t['id'] for t in toolbox.TOOLS}), len(toolbox.TOOLS))
        for tool in toolbox.TOOLS:
            for url in [tool['llms']] if 'llms' in tool else [p[0] for p in tool['pages']]:
                allowed_url(url)

    def test_services_follow_the_task_not_a_fixed_list(self):
        def ids(*query):
            return {t['id'] for t in toolbox.services(*query)}
        game = ids('Unity', '3D models, music, voice acting')
        self.assertTrue({'claude', 'codex', 'mcp', 'suno', 'elevenlabs'} <= game and game & {'tripo', 'meshy', 'varco'})
        office = ids('Excel', 'reports, automation of data')
        self.assertIn('n8n', office)
        self.assertFalse(office & {'suno', 'elevenlabs', 'tripo'})

    def test_repositories_are_relevant_and_requested_once(self):
        answer = {'items': [repo('big/agents', 'Works with everything', 90000), repo('x/opengame', 'Unity agent: ship a $100K game', 9000),
                            repo('c/list', 'Awesome Unity tools', 8000), repo('a/unity-mcp', 'Bridge to the editor', 700)]}
        fetch = Mock(return_value=('application/json', json.dumps(answer).encode()))
        self.assertEqual([r['name'] for r in toolbox.repositories('Unity', fetch)], ['a/unity-mcp', 'c/list'])
        toolbox.repositories('unity', fetch)
        self.assertEqual(fetch.call_count, 2)  # Two queries, then the cache.
        self.assertIn('archived%3Afalse', fetch.call_args.args[0])
        toolbox._cache.clear()
        self.assertEqual(toolbox.repositories('Unity', Mock(side_effect=WebError('http_status'))), [])

    def test_project_page_is_read_as_its_readme(self):
        self.assertEqual(markdown_copy('https://github.com/a/b'), 'https://raw.githubusercontent.com/a/b/HEAD/README.md')
        self.assertIsNone(markdown_copy('https://help.suno.com/en'))
        with patch('learning.web.download', return_value=('text/plain', b'<!-- x --># Title\n<b>Run</b> `npx tool`\n![logo](a.png)')) as call:
            self.assertEqual(fetch_page('https://github.com/a/b')[1], '# Title\nRun `npx tool`')
        self.assertTrue(call.call_args.args[0].endswith('/HEAD/README.md'))


class VisualBlockTests(SimpleTestCase):
    def draft(self, *blocks):
        value = lesson()
        value['blocks'][2:2] = blocks
        return value

    def test_media_comes_from_the_server_and_survives_editing(self):
        value = self.draft({'type': 'image', 'text': 'Окно сцены', 'source_id': 'image-1'},
                           {'type': 'diagram', 'title': 'Путь модели', 'steps': ['Tripo: создаёт', 'Unity: импорт']})
        content, grading = unit_content(value, excerpts={'s1': BODY}, media={'image-1': PICTURE}, visual=True)
        self.assertEqual(content['blocks'][2]['media']['credit'], 'a/b, MIT')
        self.assertEqual(content['sources'], ['s1'])
        again, _ = unit_content(to_submission(content, grading), excerpts={'s1': BODY}, media=media_of(content), trusted_author=True)
        self.assertEqual(again['blocks'][2], content['blocks'][2])

    def test_invented_media_and_bad_diagrams_are_refused(self):
        for block, code in (({'type': 'image', 'source_id': 'image-9'}, 'sources_unknown'), ({'type': 'video', 'source_id': 'image-1'}, 'sources_unknown'),
                            ({'type': 'image', 'text': 'Окно'}, 'sources_unknown'), ({'type': 'diagram', 'steps': ['Один']}, 'schema_invalid')):
            with self.subTest(block=block), self.assertRaises(ProtocolError) as caught:
                unit_content(self.draft(block), excerpts={'s1': BODY}, media={'image-1': PICTURE})
            self.assertEqual(caught.exception.code, code)
        with self.assertRaisesRegex(ProtocolError, 'quality_low'):
            unit_content(lesson(), excerpts={'s1': BODY}, visual=True)


@override_settings(LEARNING_WEB_SEARCH_ENABLED=True, LEARNING_SEARCH_PROVIDER='docs')
class ToolChainTests(LearningCase):
    def test_lesson_with_found_tool_picture_and_video(self):
        plan = self.confirmed(work=False)
        page = {'url': 'https://help.suno.com/en/x', 'title': 'Suno', 'snippet': 'music'}
        row = {'name': 'a/unity-mcp', 'about': 'Bridge', 'stars': 900, 'updated': '2026-12-01', 'license': 'MIT', 'topics': ''}
        clip = media.video(VIDEO)
        draft = lesson(source_ids=[])
        draft['blocks'] += [{'type': 'image', 'text': 'Окно', 'source_id': 'image-1'}, {'type': 'video', 'text': 'Подключение', 'source_id': clip['id']}]

        def read(messages):
            found = json.loads(messages[-1]['content'])
            return 'read_source', {'source_id': next(r['source_id'] for r in found if r['name'] == 'a/unity-mcp')}
        writer = Scripted(('get_unit_brief', {}), ('find_ai_tools', {'subject': 'Unity', 'tasks': 'music, code'}), read,
                          ('search_videos', {'query': 'unity mcp'}), ('submit_unit', draft))
        writer.label = 'live'
        with (patch('learning.search.first_steps', return_value=[page]), patch('learning.toolbox.repositories', return_value=[row]),
              patch('learning.web.fetch_page', return_value=('', 'npx unity-mcp\n' + 'The server connects an agent to the editor. ' * 5)),
              patch('learning.media.page_images', return_value=[PICTURE]) as images,
              patch('learning.media.configured_videos', return_value=Mock(search=Mock(return_value=[clip])))):
            self.work(writer)
        images.assert_called_once_with('https://github.com/a/unity-mcp', 'GitHub project, MIT')
        self.assertIn('npx unity-mcp', writer.seen[3])
        self.assertIn('image-1', writer.seen[3])
        unit = self.unit(plan)
        self.assertEqual((unit.status, unit.error), ('ready', ''))
        self.assertEqual([b['media']['kind'] for b in unit.current.content['blocks'] if 'media' in b], ['image', 'video'])

    def test_without_a_key_or_web_the_tools_are_not_offered(self):
        plan = self.confirmed(work=False)
        run = self.unit(plan).run
        with patch('learning.media.configured_videos', return_value=None):
            names = build_task(run, external=True, origin='live').names
        self.assertTrue({'find_ai_tools', 'search_images'} <= names and 'search_videos' not in names)
        self.assertFalse(build_task(run, external=False, origin='mock').names & {'find_ai_tools', 'search_images', 'search_videos', 'search_web'})
