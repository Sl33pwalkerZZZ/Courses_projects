"""Own documentation search on small synthetic catalogs. Nothing leaves the process."""
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from learning import search
from learning.web import WebError

UNITY = f'https://docs.unity.com/en-us/engine/{search.UNITY_VERSION}/manual'
EPIC = 'https://dev.epicgames.com'
SPHINX = {'docnames': ['modeling/meshes/introduction', 'modeling/mirror', 'grease_pencil/mirror'],
          'titles': ['Introduction', 'Mirror <em>Modifier</em>', 'Mirror Modifier'],
          'alltitles': {'Introduction': [[0, None]], 'Bisect': [[1, 'bisect']]}, 'terms': {'symmetri': [1, 2], 'mesh': 0}}
WIKI = {'query': {'search': [{'title': 'Фото синтез', 'snippet': 'процесс <span>синтеза</span> &amp; свет'}]}}
SITES = {
    'https://docs.python.org/3/searchindex.js': 'Search.setIndex(' + json.dumps({
        'docnames': ['tutorial/datastructures'], 'titles': ['Data Structures'], 'alltitles': {'List Comprehensions': [[0, 'x']]},
        'terms': {'loop': 0}}) + ')',
    'https://docs.blender.org/manual/en/latest/searchindex.js': f'Search.setIndex({json.dumps(SPHINX)})',
    'https://developer.mozilla.org/en-US/search-index.json': json.dumps([{'title': 'Recursion', 'url': '/en-US/docs/Glossary/Recursion'}]),
    'https://docs.unity.com/en-us/engine/llms.txt':
        f'- [physics]({UNITY}/physics/llms.txt)\n- [old](https://docs.unity.com/en-us/engine/2019/manual/physics/llms.txt)',
    f'{UNITY}/physics/llms.txt': f'- [Rigidbody]({UNITY}/physics/rigidbody.md): Control motion.\n- [Player settings]({UNITY}/player.md): Build.\n'
                                 f'- [Player control]({UNITY}/physics/control.md): Movement of a character.\n- [x](https://evil.example/a.md)',
    f'{EPIC}/documentation/sitemap.xml': f'<loc>{EPIC}/x/unreal_engine/external/1.xml</loc><loc>{EPIC}/x/unreal_engine/ue_cpp_api_external/1.xml</loc>',
    f'{EPIC}/x/unreal_engine/external/1.xml': ''.join(f'<loc>{EPIC}/documentation/unreal-engine/{p}?lang={c}</loc>' for c in ('ja', 'en-US')
                                                    for p in ('blueprint-variables-in-unreal-engine', 'API/Runtime/FName')),
    'https://create.roblox.com/docs/llms.txt': '- [Build a hinged door](/docs/en-us/physics/door.md)\n- [Roblox Studio setup](/docs/en-us/studio/setup.md)',
}


class SearchTests(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        configured = override_settings(LEARNING_SEARCH_INDEX=Path(folder.name) / 'index.sqlite3')
        configured.enable()
        self.addCleanup(configured.disable)
        self.asked = []
        for site in ('python', 'blender', 'web', 'unity', 'unreal', 'roblox'):
            search.refresh(site, self.fetch)
        self.asked.clear()

    def fetch(self, url, kinds, limit):
        self.asked.append(url)
        if '/w/api.php' in url:
            return 'application/json', json.dumps(WIKI if 'wikipedia' in url else {'query': {'search': []}}).encode()
        return 'text/plain', SITES[url].encode()

    def urls(self, query, **options):
        return [row['url'] for row in search.DocsSearch(self.fetch).search(query, **options)]

    def test_each_program_is_answered_by_its_own_documentation_without_network(self):
        for query, url in (('Blender mirror modifier', 'https://docs.blender.org/manual/en/latest/modeling/mirror.html'),
                           ('Unity rigidbody', f'{UNITY}/physics/rigidbody'),
                           ('Unreal Engine blueprint variables', f'{EPIC}/documentation/en-us/unreal-engine/blueprint-variables-in-unreal-engine'),
                           ('Roblox door script', 'https://create.roblox.com/docs/en-us/physics/door'),
                           ('Python list comprehension', 'https://docs.python.org/3/tutorial/datastructures.html')):
            with self.subTest(query):
                self.assertEqual(self.urls(query)[0], url)
        self.assertEqual(self.asked, [])

    def test_a_request_that_only_names_the_program_gets_first_steps(self):
        for query in ('хочу научиться блендер', 'Blender', 'I want to learn Blender from scratch'):
            self.assertEqual(self.urls(query), ['https://docs.blender.org/manual/en/latest/modeling/meshes/introduction.html'])
        self.assertEqual(self.urls('хочу делать игры в роблокс'), ['https://create.roblox.com/docs/en-us/studio/setup'])

    def test_course_goal_selects_the_site_and_the_query_overrides_it(self):
        self.assertEqual(self.urls('rigidbody', context='Курс по Юнити'), [f'{UNITY}/physics/rigidbody'])
        self.assertIn('docs.blender.org', self.urls('Blender mirror', context='Курс по Юнити')[0])

    def test_a_page_about_all_words_beats_a_page_about_one(self):
        self.assertEqual(self.urls('Unity player movement')[0], f'{UNITY}/physics/control')

    def test_russian_topic_is_returned_once_for_translation(self):
        docs = search.DocsSearch(self.fetch)
        with self.assertRaisesMessage(WebError, 'in English'):
            docs.search('Blender зеркало')
        self.assertEqual(len(docs.search('Blender зеркало')), 1)

    def test_other_topics_go_to_wikipedia(self):
        row = search.DocsSearch(self.fetch).search('фотосинтез')[0]
        self.assertEqual(row, {'url': 'https://ru.wikipedia.org/wiki/%D0%A4%D0%BE%D1%82%D0%BE_%D1%81%D0%B8%D0%BD%D1%82%D0%B5%D0%B7',
                               'title': 'Фото синтез', 'snippet': 'процесс синтеза & свет'})

    def test_query_syntax_is_never_interpreted(self):
        for query in ('Unity " OR *', 'Unity title:x NEAR(', "Python '; DROP TABLE pages; --", 'Blender -(mirror)'):
            self.assertTrue(self.urls(query), query)

    def test_a_broken_answer_keeps_the_previous_catalog(self):
        for body, code in (('', 'index_incomplete'), (None, 'network')):
            def broken(url, kinds, limit):
                if body is None:
                    raise WebError('network')
                return 'text/plain', body.encode()
            with self.subTest(code), self.assertRaisesMessage(WebError, code):
                search.refresh('unity', broken, pause=0)
        with patch.dict(SITES, {'https://docs.python.org/3/searchindex.js': '<html>'}), self.assertRaisesMessage(WebError, 'index_format'):
            search.refresh('python', self.fetch)
        self.assertEqual(self.urls('Unity rigidbody'), [f'{UNITY}/physics/rigidbody'])

    def test_one_dropped_connection_is_retried(self):
        answers = iter([WebError('network')])
        def flaky(*args):
            for error in answers:
                raise error
            return self.fetch(*args)
        self.assertEqual(search.refresh('roblox', flaky, pause=0), 2)

    def test_tool_catalog_reads_its_parts_and_keeps_the_latest_edition(self):
        root = 'https://modelcontextprotocol.io'
        pages = {f'{root}/llms.txt': f'- [Old]({root}/docs/2025-01-01/a.md)\n- [New]({root}/docs/2026-01-01/a.md)\n- [Next]({root}/docs/draft/a.md)\n'
                                     f'- [Part]({root}/part/llms.txt)\n- [Gone]({root}/gone/llms.txt)\n- [Away](https://evil.example/llms.txt)',
                 f'{root}/part/llms.txt': f'- [Sound effects]({root}/sound.md): Make a sound'}
        def fetch(url, *rest):
            if url not in pages:
                raise WebError('http_status')
            return 'text/plain', pages[url].encode()
        self.assertEqual(search.refresh('mcp', fetch), 2)
        self.assertEqual(self.urls('MCP sound effects'), [f'{root}/sound'])
        self.assertEqual(search.refresh('suno', None), 3)  # Listed by hand, no network.
        self.assertIn('rights', self.urls('Suno commercial licence')[0])

    def test_only_missing_or_old_catalogs_are_outdated(self):
        self.assertEqual(search.outdated(), [t['id'] for t in search.TOOLS])  # setUp indexes the program manuals only.
        self.assertEqual(search.outdated(days=-1), list(search.CATALOGS))
