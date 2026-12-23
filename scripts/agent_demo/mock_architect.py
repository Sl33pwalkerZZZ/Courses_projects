"""Deterministic MOCK for Course Architect and Tutor runs.

It has no language model: every step is derived from what the real tools returned, and lesson
text is assembled from the reviewed source packs. The real registry, validators, database,
approvals and worker are exercised; answer quality of a live model is not.
"""
import json

from agent_core.lexical import overlap, query_terms
from agent_core.providers.base import Completion, ToolCall

L = {
    'ru': {
        'none': 'Подходящих разрешённых источников по этой теме нет. Программа не составлена, чтобы не выдумывать факты. '
                'Уточните запрос или включите веб-поиск.',
        'mock': 'MOCK: материал собран по правилам из проверенных конспектов, без языковой модели.',
        'language': 'Источник написан на русском языке. MOCK не переводит материалы.',
        'personal': 'Персональная программа от простого к сложному. Каждое занятие рассчитано примерно на {m} мин. и содержит '
                    'объяснение, пример, вопросы и практику.',
        'course': 'Черновик курса: {n} занятий примерно по {m} мин. В каждом есть объяснение, проверка знаний и практика.',
        'objective': 'Понимать и применять: {t}', 'do': 'Самостоятельно выполнить практическое задание по теме занятия',
        'summary': 'Разбираем: {t}. В конце занятия — вопросы и практическое задание.', 'final': 'Собрать небольшой собственный проект',
        'first': 'Уверенно пользоваться основами: {t}', 'version': 'Какая версия Blender у вас установлена? Названия пунктов меню отличаются.',
        'modules': ['Основы', 'Работа с данными', 'Самостоятельные проекты'], 'workshop': 'Практикум {i}: {t}',
        'workshop_summary': 'Повторяем и соединяем темы: {t}. Больше практики, меньше новой теории.',
        'recap': 'Итог занятия', 'recap_text': 'Вы разобрали: {t}. Если практика получилась, переходите к следующему занятию.',
        'resource': 'Подробнее в первоисточнике.', 'title': 'Персональная программа: {t}', 'course_title': '{t}: практический курс',
        'again': 'Разберём ещё раз: {t}', 'again_text': 'Ответ пока неверный. Вернитесь к этому объяснению и найдите в нём признак, '
                    'который отличает варианты.\n\n{t}', 'review': 'Несколько ответов подряд неверны. Перечитайте объяснения этого '
                    'занятия, прежде чем пробовать снова.', 'insert': 'Дополнительная практика: {t}',
        'insert_summary': 'Короткое повторение темы на новых примерах, чтобы закрепить её до следующего шага.',
        'insert_reason': 'В теме «{t}» много ошибок подряд. Предлагаю добавить короткое занятие с повторением.',
        'next': 'Занятие пройдено. Следующий шаг: «{t}».', 'last': 'Это последнее занятие программы. Повторите сложные темы или соберите свой проект.',
        'solved': 'Ответ верный. Выполните оставшиеся задания занятия, затем переходите дальше.',
        'feedback': 'Предварительная обратная связь', 'feedback_text': 'Отмечено шагов: {d} из {n}. {left}\n\nВы написали: «{r}». '
                    'Проверьте, что в отчёте есть результат, а не только действия, и сравните его с заданием.\n\n'
                    'Это не оценка: Tutor видит только ваш текст, а не файлы, экран или проект.',
        'left': 'Не отмечено: {t}.', 'all': 'Все шаги отмечены.', 'answer': 'По вашему вопросу: {t}', 'done': 'Готово: подсказка сохранена в занятии.',
    },
    'kk': {
        'none': 'Бұл тақырып бойынша рұқсат етілген дереккөз табылмады. Деректерді ойдан шығармау үшін бағдарлама жасалмады.',
        'mock': 'MOCK: материал тілдік модельсіз, тексерілген конспектілерден ереже бойынша жиналды.',
        'language': 'Дереккөз орыс тілінде жазылған. MOCK материалдарды аудармайды.',
        'personal': 'Қарапайымнан күрделіге құрылған жеке бағдарлама. Әр сабақ шамамен {m} минут: түсіндіру, мысал, сұрақтар және практика.',
        'course': 'Курс жобасы: шамамен {m} минуттық {n} сабақ. Әрқайсысында түсіндіру, білімді тексеру және практика бар.',
        'objective': 'Түсіну және қолдану: {t}', 'do': 'Сабақ тақырыбы бойынша практикалық тапсырманы өз бетінше орындау',
        'summary': 'Қарастырамыз: {t}. Сабақ соңында сұрақтар мен практикалық тапсырма бар.', 'final': 'Шағын жеке жоба жасау',
        'first': 'Негіздерді сенімді қолдану: {t}', 'version': 'Сізде Blender бағдарламасының қай нұсқасы орнатылған? Мәзір атаулары әртүрлі.',
        'modules': ['Негіздер', 'Деректермен жұмыс', 'Өзіндік жобалар'], 'workshop': 'Практикум {i}: {t}',
        'workshop_summary': 'Тақырыптарды қайталап, біріктіреміз: {t}. Практика көбірек, жаңа теория азырақ.',
        'recap': 'Сабақ қорытындысы', 'recap_text': 'Сіз қарастырдыңыз: {t}. Практика орындалса, келесі сабаққа өтіңіз.',
        'resource': 'Толығырақ — түпнұсқада.', 'title': 'Жеке бағдарлама: {t}', 'course_title': '{t}: практикалық курс',
        'again': 'Тағы бір рет қарастырайық: {t}', 'again_text': 'Жауап әзірге дұрыс емес. Осы түсіндірмеге оралып, нұсқаларды ажырататын белгіні табыңыз.\n\n{t}',
        'review': 'Қатарынан бірнеше жауап қате. Қайта жауап бермес бұрын сабақтың түсіндірмелерін оқып шығыңыз.',
        'insert': 'Қосымша практика: {t}', 'insert_summary': 'Келесі қадамға дейін тақырыпты бекіту үшін жаңа мысалдармен қысқаша қайталау.',
        'insert_reason': '«{t}» тақырыбында қатарынан көп қате бар. Қайталау сабағын қосуды ұсынамын.',
        'next': 'Сабақ аяқталды. Келесі қадам: «{t}».', 'last': 'Бұл бағдарламаның соңғы сабағы. Қиын тақырыптарды қайталаңыз немесе жеке жоба жасаңыз.',
        'solved': 'Жауап дұрыс. Қалған тапсырмаларды орындап, әрі қарай өтіңіз.',
        'feedback': 'Алдын ала кері байланыс', 'feedback_text': 'Белгіленген қадамдар: {d}/{n}. {left}\n\nСіз жаздыңыз: «{r}». '
                    'Есепте тек әрекеттер емес, нәтиже де бар екенін тексеріңіз.\n\nБұл баға емес: Tutor файлдарды, экранды немесе жобаны көрмейді.',
        'left': 'Белгіленбеген: {t}.', 'all': 'Барлық қадам белгіленген.', 'answer': 'Сұрағыңыз бойынша: {t}', 'done': 'Дайын: кеңес сабаққа сақталды.',
    },
    'en': {
        'none': 'No permitted source covers this topic. No curriculum was created, to avoid inventing facts. Refine the request or enable web search.',
        'mock': 'MOCK: assembled by rules from reviewed summaries, without a language model.',
        'language': 'The source is written in Russian. The MOCK does not translate materials.',
        'personal': 'A personal programme from simple to complex. Each session takes about {m} minutes and has an explanation, an example, questions and practice.',
        'course': 'Course draft: {n} lessons of about {m} minutes. Each has an explanation, a knowledge check and practice.',
        'objective': 'Understand and apply: {t}', 'do': 'Complete the practical task of the lesson independently',
        'summary': 'We cover: {t}. The lesson ends with questions and a practical task.', 'final': 'Build a small project of your own',
        'first': 'Use the basics with confidence: {t}', 'version': 'Which Blender version do you use? Menu names differ between versions.',
        'modules': ['Basics', 'Working with data', 'Independent projects'], 'workshop': 'Workshop {i}: {t}',
        'workshop_summary': 'We review and combine topics: {t}. More practice, less new theory.',
        'recap': 'Lesson summary', 'recap_text': 'You covered: {t}. If the practice worked, continue to the next lesson.',
        'resource': 'More detail in the original source.', 'title': 'Personal programme: {t}', 'course_title': '{t}: a practical course',
        'again': 'Another look: {t}', 'again_text': 'The answer is not right yet. Return to this explanation and find what separates the options.\n\n{t}',
        'review': 'Several answers in a row were wrong. Reread the explanations of this lesson before trying again.',
        'insert': 'Extra practice: {t}', 'insert_summary': 'A short review of the topic with new examples before the next step.',
        'insert_reason': 'There were many mistakes in a row in "{t}". I suggest adding a short review lesson.',
        'next': 'Lesson completed. Next step: "{t}".', 'last': 'This is the last lesson. Review difficult topics or build your own project.',
        'solved': 'Correct. Finish the remaining tasks of the lesson, then move on.',
        'feedback': 'Preliminary feedback', 'feedback_text': 'Steps marked: {d} of {n}. {left}\n\nYou wrote: "{r}". '
                    'Check that the report describes the result, not only the actions.\n\nThis is not a grade: the Tutor sees only your text, not files, your screen or the project.',
        'left': 'Not marked: {t}.', 'all': 'All steps are marked.', 'answer': 'About your question: {t}', 'done': 'Done: the hint is saved in the lesson.',
    },
}


def history(messages):
    """[(tool name, arguments, result)] in call order, matched by call id."""
    results = {m['tool_call_id']: json.loads(m['content']) for m in messages if m['role'] == 'tool'}
    return [(c['function']['name'], json.loads(c['function']['arguments']), results[c['id']])
            for m in messages if m['role'] == 'assistant' for c in m.get('tool_calls', []) if c['id'] in results]


class Script:
    def __init__(self, messages, tools):
        self.done = history(messages)
        self.offered = {t['function']['name'] for t in tools}
        system = messages[0]['content']
        self.t = L['kk' if 'in Kazakh.' in system else 'en' if 'in English.' in system else 'ru']
        self.goal = messages[1]['content']

    def result(self, name, default=None):
        rows = [r for n, _, r in self.done if n == name and not (type(r) is dict and ('error' in r or 'omitted' in r))]
        return rows[-1] if rows else default

    def called(self, name):
        return sum(n == name for n, _, _ in self.done)

    def call(self, name, arguments):
        return Completion(None, (ToolCall(f'mock-{len(self.done) + 1}', name, arguments),), 'tool_calls', 10, 10)

    def say(self, value):
        return Completion('MOCK — ' + value, (), 'stop', 10, 10)

    # -- Architect: curriculum ---------------------------------------------------------------
    def plan(self):
        brief = self.result('get_learning_brief')
        if not self.called('get_learning_brief'):
            return self.call('get_learning_brief', {})
        if not self.called('search_published_courses'):
            return self.call('search_published_courses', {'query': brief['goal'][:160]})
        if not self.called('search_sources'):
            return self.call('search_sources', {'query': brief['goal'][:160], 'limit': 12})
        found = self.result('search_sources', [])
        if not found or found[0]['kind'] != 'curated':
            if 'search_web' in self.offered and not self.called('search_web'):
                return self.call('search_web', {'query': brief['goal'][:160]})
            return self.say(self.t['none'])
        if not self.called('read_source'):
            return self.call('read_source', {'source_id': found[0]['source_id']})
        if self.called('propose_curriculum'):
            return self.say(self.t['none'])
        family = found[0]['source_id'].split('-')[0]
        rows = sorted((r for r in found if r['source_id'].startswith(family + '-')), key=lambda r: r['source_id'])
        return self.call('propose_curriculum', self.curriculum(brief, rows, family))

    def curriculum(self, brief, rows, family):
        t, wanted = self.t, brief.get('lessons')
        minutes = max(15, min(90, brief.get('minutes_per_day') or brief['minutes_per_lesson']))
        if not wanted and brief['level'] != 'beginner' and len(rows) > 5:
            rows = rows[2:]
        rows = rows[:wanted or 12]
        units = [{'title': r['title'], 'summary': t['summary'].format(t=', '.join(r['topics']).lower()),
                  'objectives': [t['objective'].format(t=topic.lower()) for topic in r['topics'][:3]] + [t['do']],
                  'minutes': minutes, 'practice': 'project' if i == len(rows) - 1 else 'exercise' if i % 3 else 'quiz',
                  'source_ids': [r['source_id']]} for i, r in enumerate(rows)]
        for i in range((wanted or 0) - len(units)):  # More lessons than topics: honest workshops, no invented theory.
            pair = [rows[(2 * i) % len(rows)], rows[(2 * i + 1) % len(rows)]]
            names = ', '.join(dict.fromkeys(p['title'].lower() for p in pair))
            units.append({'title': t['workshop'].format(i=i + 1, t=names)[:160], 'summary': t['workshop_summary'].format(t=names),
                          'objectives': [t['do'], t['final']], 'minutes': minutes, 'practice': 'project',
                          'source_ids': list(dict.fromkeys(p['source_id'] for p in pair))})
        for i, unit in enumerate(units):
            unit['module'] = t['modules'][min(2, i * 3 // len(units))]
        subject = {'py': 'Python', 'bl': 'Blender'}.get(family, rows[0]['title'])
        course = 'minutes_per_lesson' in brief
        warnings = [t['mock']] + ([t['language']] if brief['language'] != rows[0]['language'] else [])
        return {'title': t['course_title' if course else 'title'].format(t=subject),
                'description': t['course' if course else 'personal'].format(n=len(units), m=minutes),
                'objectives': [t['first'].format(t=subject), t['do'], t['final']], 'units': units, 'warnings': warnings,
                'questions': [t['version']] if family == 'bl' and 'blender' not in brief.get('notes', '').lower() else []}

    # -- Architect: lesson -------------------------------------------------------------------
    def unit(self):
        brief = self.result('get_unit_brief')
        if brief is None:
            return self.call('get_unit_brief', {})
        wanted = brief['unit']['source_ids'][:2]
        if not wanted:
            if not self.called('search_sources'):
                return self.call('search_sources', {'query': brief['unit']['title'][:160], 'limit': 3})
            wanted = [r['source_id'] for r in self.result('search_sources', []) if r['kind'] == 'curated'][:1]
        if not wanted or self.called('submit_unit') > 1:
            return self.say(self.t['none'])
        read = {r['source_id']: r for n, _, r in self.done if n == 'read_source' and 'fragments' in r}
        for source_id in wanted:
            if source_id not in read:
                if any(n == 'read_source' and a['source_id'] == source_id for n, a, _ in self.done):
                    return self.say(self.t['none'])
                return self.call('read_source', {'source_id': source_id})
        sources = [read[s] for s in wanted]
        if not all(s.get('question_templates') for s in sources):
            return self.say(self.t['none'])
        return self.call('submit_unit', self.lesson(brief, sources))

    def lesson(self, brief, sources):
        t, blocks = self.t, []
        for source in sources:
            quizzes = [q for q in source['question_templates'] if q['type'] == 'quiz']
            # The last question stays in reserve: the Tutor offers it after mistakes.
            chosen = quizzes[:2] if len(sources) == 1 else [quizzes[-1]]
            for fragment in source['fragments'][:3 if len(sources) == 1 else 2]:
                if fragment.get('code'):
                    blocks.append({'type': 'explanation', 'title': fragment['locator'], 'text': fragment['text']})
                    blocks.append({'type': 'code_example', 'title': '', 'text': '', 'code': fragment['code'], 'code_language': 'python'})
                else:
                    blocks.append({'type': 'explanation', 'title': fragment['locator'], 'text': fragment['text']})
            blocks += chosen
        blocks.append(next(q for q in sources[-1]['question_templates'] if q['type'] == 'practice'))
        blocks += [{'type': 'resource', 'title': s['title'], 'text': t['resource'], 'source_id': s['source_id']} for s in sources]
        topics = ', '.join(f['locator'].lower() for s in sources for f in s['fragments'][:3])
        blocks.append({'type': 'feedback', 'title': t['recap'], 'text': t['recap_text'].format(t=topics)})
        unit, language = brief['unit'], brief['language']
        return {'title': unit['title'], 'language': language, 'objectives': unit['objectives'], 'blocks': blocks,
                'source_ids': [s['source_id'] for s in sources],
                'warnings': [t['mock']] + ([t['language']] if sources[0]['language'] != language else [])}

    # -- Tutor -------------------------------------------------------------------------------
    def tutor(self):
        t = self.t
        lesson = self.result('get_current_unit')
        if lesson is None:
            return self.call('get_current_unit', {})
        attempt = self.result('get_practice_attempt')
        if attempt is None and 'get_practice_attempt' in self.offered:
            return self.call('get_practice_attempt', {})
        units = lesson['units']
        index = next((i for i, u in enumerate(units) if u['title'] == lesson['title']), 0)
        if attempt and attempt['type'] == 'practice':
            if self.called('offer_explanation'):
                return self.say(t['done'])
            left = [s for i, s in enumerate(attempt['steps']) if i not in attempt['steps_done']]
            text = t['feedback_text'].format(d=len(attempt['steps_done']), n=len(attempt['steps']), r=attempt['student_report'][:400],
                                             left=t['left'].format(t='; '.join(s.rstrip('.') for s in left)) if left else t['all'])
            return self.call('offer_explanation', {'kind': 'feedback', 'title': t['feedback'], 'text': text[:3000]})
        if attempt and attempt['is_correct']:
            return self.say(t['done']) if self.called('suggest_next_step') else self.call('suggest_next_step', {'text': t['solved']})
        if attempt:
            return self.after_mistake(lesson, attempt, units[index])
        terms = query_terms(self.goal)
        ranked = sorted((b for b in lesson['blocks'] if b['type'] == 'explanation'), key=lambda b: -relevance(terms, b))
        if ranked and relevance(terms, ranked[0]) and not self.goal.startswith('Suggest what'):
            if self.called('offer_explanation'):
                return self.say(t['done'])
            return self.call('offer_explanation', {'kind': 'explanation', 'title': t['answer'].format(t=ranked[0]['title'])[:160],
                                                   'text': ranked[0]['text'][:3000]})
        if self.called('suggest_next_step'):
            return self.say(t['done'])
        state = lesson['progress']
        text = (t['solved'].split('. ', 1)[-1] if state['done'] < state['required'] else
                t['next'].format(t=units[index + 1]['title']) if index + 1 < len(units) else t['last'])
        return self.call('suggest_next_step', {'text': text})

    def after_mistake(self, lesson, attempt, unit):
        t = self.t
        streak = attempt['wrong_in_a_row']
        if lesson['sources'] and not self.called('read_source'):
            return self.call('read_source', {'source_id': lesson['sources'][-1]})
        source = self.result('read_source', {})
        if not self.called('offer_explanation'):
            terms = query_terms(attempt['task'] + ' ' + ' '.join(attempt['student_answer']))
            parts = [{'title': f['locator'], **f} for f in source.get('fragments', [])] or [
                b for b in lesson['blocks'] if b['type'] == 'explanation']
            best = max(parts, key=lambda b: relevance(terms, b))
            return self.call('offer_explanation', {'kind': 'example' if best.get('code') else 'explanation', 'title': t['again'].format(t=best['title'])[:160],
                                                   'text': t['again_text'].format(t=best['text'])[:3000], 'code': best.get('code', '')[:2000]})
        if streak < 3 and not self.called('offer_practice'):
            spare = [q for q in source.get('question_templates', []) if q['type'] == 'quiz' and q['text'] != attempt['task']]
            if spare:
                return self.call('offer_practice', {'question': spare[-1]})
        if streak == 3 and not self.called('suggest_review'):
            return self.call('suggest_review', {'unit_key': unit['key'], 'reason': t['review']})
        if streak > 3 and not self.called('propose_path_change'):
            return self.call('propose_path_change', {'after_unit_key': unit['key'], 'reason': t['insert_reason'].format(t=unit['title']), 'unit': {
                'title': t['insert'].format(t=unit['title'])[:160], 'summary': t['insert_summary'],
                'objectives': [t['do']], 'minutes': 20, 'practice': 'exercise', 'source_ids': lesson['sources'][-1:]}})
        return self.say(t['done'])


def relevance(terms, block):
    return overlap(terms, f"{block['title']} {block['text']} {block.get('code', '')}")


def next_step(messages, tools):
    script = Script(messages, tools)
    if 'propose_curriculum' in script.offered:
        return script.plan()
    if 'submit_unit' in script.offered:
        return script.unit()
    return script.tutor()
