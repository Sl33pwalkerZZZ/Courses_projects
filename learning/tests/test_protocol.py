"""Closed schemas, lesson quality, answer-key verification and the source packs in the repository."""
import copy
import json
from django.test import SimpleTestCase
from learning.protocol import ProtocolError, block_content, curriculum_content, to_submission, unit_content
from learning.sources import PACKS

BODY = 'Функция len возвращает длину строки. ' * 3
PROSE = 'Строка хранит текст. Функция len возвращает длину строки. ' * 6


def lesson(**changes):
    quiz = {'type': 'quiz', 'text': 'Что вернёт len("код")?', 'question_type': 'single', 'explanation': 'Три символа.',
            'evidence': 'Функция len возвращает длину строки',
            'choices': [{'text': '3', 'correct': True}, {'text': '4', 'correct': False}]}
    return {'title': 'Строки', 'language': 'ru', 'objectives': ['Измерять длину строки'], 'source_ids': ['s1'], 'blocks': [
        {'type': 'explanation', 'title': 'Строка', 'text': PROSE}, {'type': 'explanation', 'title': 'Длина', 'text': PROSE},
        quiz, {'type': 'practice', 'text': 'Измерьте длину имени', 'steps': ['Создайте строку', 'Вызовите len']}], **changes}


class ProtocolTests(SimpleTestCase):
    def refused(self, code, submission, excerpts=None):
        with self.assertRaises(ProtocolError) as caught:
            unit_content(submission, excerpts={'s1': BODY} if excerpts is None else excerpts)
        self.assertEqual(caught.exception.code, code, caught.exception.details)
        return caught.exception.details

    def test_packs_are_complete_and_every_key_is_proved_by_its_source(self):
        packs = [json.loads(p.read_text(encoding='utf-8')) for p in PACKS.glob('*.json')]
        self.assertEqual(len(packs), 2)
        for pack in packs:
            for source in pack['sources']:
                with self.subTest(source['id']):
                    body = '\n'.join(f['text'] + '\n' + f.get('code', '') for f in source['fragments'])
                    self.assertTrue(source['url'].startswith(('https://docs.python.org/3/', 'https://docs.blender.org/manual/')))
                    self.assertGreater(sum(len(f['text']) for f in source['fragments']), 600)
                    kinds = [t['type'] for t in source['templates']]
                    self.assertEqual((kinds.count('quiz'), kinds.count('practice')), (3, 1))
                    for template in source['templates']:
                        public, grading = block_content(template, 'b01', excerpts={source['id']: body}, unit_text='')
                        if grading:
                            self.assertEqual((public['verification'], grading['source_id']), ('source', source['id']))

    def test_public_content_has_no_key_and_round_trips_for_the_author(self):
        content, grading = unit_content(lesson(), excerpts={'s1': BODY})
        public = json.dumps(content, ensure_ascii=False)
        for secret in ('correct', 'Три символа', 'evidence', 'answers'):
            self.assertNotIn(secret, public)
        again = unit_content(to_submission(content, grading), excerpts={'s1': BODY}, trusted_author=True)
        self.assertEqual(again[1]['b03']['explanation'], 'Три символа.')

    def test_outline_without_teaching_is_refused(self):
        value = lesson()
        for block in value['blocks'][:2]:
            block['text'] = 'Коротко о теме.'
        self.assertIn('500+', self.refused('quality_low', value)[0])

    def test_unproved_or_ambiguous_keys_are_refused(self):
        value = lesson()
        value['blocks'][2]['evidence'] = 'Этого предложения нет ни в одном источнике'
        self.refused('answer_key_unverified', value)
        value = lesson()
        value['blocks'][2]['choices'][1]['correct'] = True
        self.refused('schema_invalid', value)
        value = lesson()
        value['blocks'][2]['choices'].append({'text': '3', 'correct': False})
        self.refused('schema_invalid', value)

    def test_unread_sources_urls_and_unknown_fields_are_refused(self):
        self.refused('sources_unknown', lesson(), excerpts={})
        value = lesson()
        value['blocks'][0]['text'] += ' https://example.com/phishing'
        self.refused('schema_invalid', value)
        self.refused('schema_invalid', lesson(html='<script>'))
        value = lesson()
        value['blocks'][0]['type'] = 'iframe'
        self.refused('schema_invalid', value)

    def test_curriculum_rules(self):
        unit = {'title': 'Первый', 'summary': 'Достаточно длинное описание занятия.', 'objectives': ['Понять основу'],
                'minutes': 30, 'practice': 'quiz', 'source_ids': ['s1']}
        plan = {'title': 'План', 'description': 'Описание программы обучения целиком.', 'objectives': ['Понять основу'], 'units': [unit]}
        self.assertEqual(curriculum_content(plan, known_sources={'s1'})['units'][0]['key'], 'u01')
        for code, change, known, count in (('sources_unknown', {}, set(), None), ('quality_low', {}, {'s1'}, 2),
                                           ('quality_low', {'units': [unit, copy.deepcopy(unit)]}, {'s1'}, None)):
            with self.assertRaises(ProtocolError) as caught:
                curriculum_content({**plan, **change}, known_sources=known, expected_units=count)
            self.assertEqual(caught.exception.code, code)
