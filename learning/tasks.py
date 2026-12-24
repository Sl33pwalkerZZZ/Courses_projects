"""Scoped tools for the Course Architect and the Tutor.

The model chooses which tools to call and in which order. The server owns the actor, the plan
and unit in scope, prerequisites (catalog and source research), schemas and every write.
"""
import re

from django.conf import settings

from agent_core.feasibility import ProofError, definition
from agent_core.policy import POLICIES, course_test_quotas_disabled
from agent_core.registry import execute as execute_lms, rank_courses
from agent_core.runner import ToolRejected
from agent_core.state import event_locked, fenced
from studio.permissions import instructor

from . import engine, media, plans, search, sources, toolbox, web
from .models import LearningBlockAttempt, LearningPlan, PlanUnit, RunSource, TutorSuggestion
from .protocol import (BLOCK, CURRICULUM, UNIT, UNIT_OUTLINE, ProtocolError, block_content, check, curriculum_content,
                       integer, obj, plain, text, tidy, unit_content)

LANGUAGE_NAMES = {'ru': 'Russian', 'kk': 'Kazakh', 'en': 'English'}
COMMON = ('You design learning for the AI Courses platform. Work only through the provided tools and choose them '
          'yourself according to what you still need to know. Cite only source_id values returned by tools; never invent '
          'sources, links or facts. When a tool returns an error, fix exactly the listed problems and call it again. '
          'Never put course or source identifiers into learner-facing text. In a curriculum, "questions" are only clarifying '
          'questions to the person who made the request (for example the program version), never quiz questions. ')
THIN = ('Search the web at most twice. If the sources cover the topic only partly, still propose a curriculum of well-established '
        'basics, cite the closest sources and state in "warnings" that details must be checked in the official documentation. ')
PRACTICE = ('Teach the way practitioners work now, not the way one vendor presents its product. "With AI" does not mean the AI built into '
            'the main program: usually an agent such as Claude Code or Codex works in the project and drives the program through an MCP '
            'server, skills or a plugin, while separate services make 3D models, pictures, sound, music, voices or video. When the goal '
            'involves AI, or making something that AI speeds up, call find_ai_tools for this program and these tasks and rely on what it '
            'returns, not on a fixed list. Choose tools by the job: name the main one, an alternative and when neither is worth it. State '
            'what to check before use: price, commercial licence of the result, quality, and what access an agent gets; keep the project '
            'under version control. Never advertise and never state a price or limit you have not read. ')
VISUAL = ('Make the lesson visual. Use a diagram block for a process or a chain of tools ("steps" are its stages in order, each '
          '"Name: what happens"). Add an image block when a tool returned a fitting image_id: judge it only by its title. If search_videos '
          'is available, search once with a specific English or lesson-language query and add one or two videos that show exactly this work; '
          'skip product promotion and "best tools" lists. You have not watched the video: write only what its title and description support '
          'and what to look for. Never describe a screenshot or a video that you did not get from a tool. ')
SYSTEM = {
    'path_plan': COMMON + 'Goal: propose a realistic personal curriculum. Check the published catalog first, research sources, '
        'then call propose_curriculum once; a curriculum written as text is lost. Units go from simple to complex, fit the daily time, have measurable objectives and '
        'alternate quizzes, exercises and projects. Build the curriculum around the problem in the goal and "notes": when the '
        'learner has a project of their own, every unit improves that project and ends with a result they can see. Never spend a '
        'unit on a tour of a tool; teach a tool where the work needs it. ' + PRACTICE +
        'For software skills put a question about the program version in "questions" '
        'when it matters. ' + THIN +
        'Only if the tools returned no source at all, answer briefly that sources are insufficient.',
    'course_plan': COMMON + 'Goal: propose the outline of a course an instructor will review. Respect the audience, goals, exact '
        'number of lessons and lesson duration from the brief. Group lessons into modules with the "module" field. Check the '
        'catalog and sources, then call propose_curriculum once; a curriculum written as text is lost. ' + PRACTICE + THIN,
    'unit': COMMON + 'Goal: write one complete lesson, not an outline. '
        'Write for the person in the brief: start from the goal and "notes", use their project and difficulty in the examples and '
        'practice, and lead to one concrete result. Teach how to do and decide things: exact steps, settings, numbers, a weak and an '
        'improved version, how to check the result. Leave out advertising phrases and lists of features. ' + PRACTICE + VISUAL +
        'Read the unit brief and its sources, then call submit_unit '
        'with explanations in your own words that really teach the topic (500+ characters in total), a worked example, '
        'checks of understanding and step-by-step practice. Give every block a short title. Only code_example blocks may have "code" and "code_language". Fill the unit time: normally 3-5 '
        'explanation blocks that cover every objective with reasons and typical mistakes, 1-2 code_example blocks (code, commands, settings or ready prompts for an agent), 2-3 quizzes. '
        'Practice must be solvable exactly as written: state every starting value, sample input and wording the student needs, '
        'and for a task with a computable answer give the expected result to compare with. Never leave the student to invent '
        'missing data; when a question template lacks it, add it. Every quiz needs an explanation and an "evidence" sentence copied '
        'character by character from the text of an explanation block in the same submission; sources are often in another language, '
        'so never translate or retell a source as evidence. '
        'If quiz evidence is rejected, copy the supporting sentence from your explanation block (at least 12 '
        'characters) and resubmit the complete corrected unit. Code is shown, never executed.',
    'tutor_help': 'You are a personal tutor. Look at the actual situation with the tools before acting, then choose the action that '
        'fits it: after a wrong answer explain the misconception and offer a different exercise; after repeated mistakes suggest '
        'a review or propose a path change; after success suggest the next step; for free practice give preliminary feedback on '
        'what the student wrote. Never state the answer to an unsolved question: explain the idea on a different example and invite '
        'another try. Never grade and never claim to have seen '
        'files, screenshots or videos. Save help with the offer_/suggest_ tools, then finish with one short sentence. ',
}
QUERY = {'query': text(160, 2)}


def tool(name, description, properties, required=None):
    schema = obj(properties, required)
    return name, {'definition': definition(name, description, schema['properties'], schema['required']), 'schema': schema}


SPECS = dict([
    tool('search_published_courses', 'Search the published course catalog by topic.', QUERY),
    tool('get_my_learning_context', 'List courses the user is enrolled in.', {}),
    tool('get_learning_brief', 'Read the confirmed request: goal, level, language, time and limits.', {}),
    tool('search_sources', 'Search permitted learning sources by topic. Returns source_id values.',
         {**QUERY, 'limit': integer(1, 12)}, ['query']),
    tool('read_source', 'Read a found source. Only read sources may be cited in a lesson.', {'source_id': text(40)}),
    tool('search_web', 'Search official documentation when permitted sources are not enough: Python, Blender, Unity, Unreal Engine, '
         'Roblox, HTML/CSS/JavaScript; other topics are searched in Wikipedia. Name the program and the topic in English, for '
         'example "Unity rigidbody collision".', QUERY),
    tool('find_ai_tools', 'Find what practitioners use with AI for a task: agents, services (3D, images, video, music, voice, automation) '
         'and maintained MCP servers and skills on GitHub. Returns source_id values: read the ones you teach. Write in English.',
         {'subject': text(60, 2), 'tasks': text(160, 2)}),
    tool('search_images', 'Search freely licensed diagrams and photographs in Wikimedia Commons: science, nature, history, technology, '
         'classic program windows. Write in English. Returns image_id values.', QUERY),
    tool('search_videos', 'Search YouTube for tutorials that show this work. Advertising is already removed. Returns video_id values.', QUERY),
    tool('propose_curriculum', 'Save the curriculum proposal for the user to review. Final action.', CURRICULUM['properties'],
         CURRICULUM['required']),
    tool('get_unit_brief', 'Read the unit to prepare, neighbouring units and suggested sources.', {}),
    tool('submit_unit', 'Save the finished lesson. Final action. "blocks" must have at least two explanation blocks (the first '
         'block is one), a quiz and a practice. Fields by type: explanation: title, text. code_example: title, text, code, '
         'code_language. quiz: the question in "text", question_type, explanation, evidence and either "choices" with correct flags '
         '(single, multiple) or "answers" up to 120 characters (short). practice: the task in "text" and "steps"; no answers. '
         'diagram: title, "steps" with 2-8 stages. image and video: caption in "text", image_id or video_id in "source_id".', UNIT['properties'], UNIT['required']),
    tool('get_current_unit', 'Read the lesson the student is studying, without answer keys.', {}),
    tool('get_practice_attempt', 'Read the student attempt that needs help and how often it failed.', {}),
    tool('offer_explanation', 'Show the student an explanation, another example or feedback on free practice.',
         {'kind': text(12, enum=['explanation', 'example', 'feedback']), 'title': text(160, 3), 'text': text(3000, 40),
          'code': text(2000, 0)}, ['kind', 'title', 'text']),
    tool('offer_practice', 'Offer one additional quiz question with a verifiable key.', {'question': BLOCK}),
    tool('suggest_review', 'Suggest returning to an earlier or current unit.', {'unit_key': text(8), 'reason': text(600, 10)}),
    tool('suggest_next_step', 'Suggest how to continue after success.', {'text': text(600, 10)}),
    tool('propose_path_change', 'Propose inserting one unit after an existing one. The student must confirm it.',
         {'after_unit_key': text(8), 'unit': UNIT_OUTLINE, 'reason': text(600, 10)}),
])
RESEARCH = ['search_sources', 'read_source', 'search_web', 'find_ai_tools']
VISUALS = ['search_images', 'search_videos']
TOOLSETS = {
    'path_plan': ['get_learning_brief', 'search_published_courses', 'get_my_learning_context', *RESEARCH, 'propose_curriculum'],
    'course_plan': ['get_learning_brief', 'search_published_courses', *RESEARCH, 'propose_curriculum'],
    'path_unit': ['get_unit_brief', *RESEARCH, *VISUALS, 'submit_unit'],
    'course_unit': ['get_unit_brief', *RESEARCH, *VISUALS, 'submit_unit'],
    'tutor_help': ['get_current_unit', 'get_practice_attempt', 'search_sources', 'read_source', 'offer_explanation',
                   'offer_practice', 'suggest_review', 'suggest_next_step', 'propose_path_change'],
}


MARKERS = re.compile(r'[ \u00a0]?【[^】]{0,80}】|[\u200b\u2060\ufeff]')


def clean(value):
    """Remove citation markers and invisible characters some models add to texts; sources have their own field."""
    if isinstance(value, str):
        return MARKERS.sub('', value)
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    return [clean(v) for v in value] if isinstance(value, list) else value


class LearningTask:
    def __init__(self, run, plan, unit, attempt, *, external, origin):
        self.run, self.plan, self.unit, self.attempt = run, plan, unit, attempt
        self.actor, self.external, self.origin = run.owner, external, origin
        self.policy = POLICIES[run.task]
        self.kinds = tuple(plan.brief.get('sources') or sources.KINDS)
        self.searcher = web.configured_search() if external and 'web' in self.kinds else None
        self.videos = media.configured_videos() if self.searcher else None
        ready = {'search_web': self.searcher, 'find_ai_tools': self.searcher, 'search_images': self.searcher,
                 'search_videos': self.videos, 'get_practice_attempt': attempt}
        names = [n for n in TOOLSETS[run.task] if ready.get(n, True)]
        self.media = {}          # Pictures and videos the tools really returned in this run.
        self.calls = {}
        self.visual_asked = False
        self.names = frozenset(names)
        self.definitions = [SPECS[n]['definition'] for n in names]
        key = 'unit' if run.task.endswith('_unit') else run.task
        self.system = SYSTEM[key] + f' Write all learner-facing text in {LANGUAGE_NAMES[plan.language]}.'
        self.message = run.goal
        self.final = None
        self.catalog = None      # Set by the catalog tool; a plan cannot be proposed without it.
        self.researched = False
        self.found = set()       # Source IDs the tools really returned in this run.
        self.web_calls = 0
        self.offers = self.leaks = 0
        self.acted = False       # The Tutor saved at least one action.
        self.reminded = False    # One reminder to read the sources; after that, to submit.

    # -- dispatch ------------------------------------------------------------------------------
    def execute(self, name, arguments):
        if name not in self.names:
            raise ProofError('tool_denied')
        self.authorize()
        arguments = clean(arguments)
        if name == 'submit_unit':
            arguments = tidy(arguments)
        errors = check(SPECS[name]['schema'], arguments)
        if errors:
            raise ToolRejected('schema_invalid', errors)
        try:
            result = getattr(self, name)(**arguments)
        except ProtocolError as error:
            raise ToolRejected(error.code, error.details) from None
        if len(str(result).encode()) > self.policy.tool_result_bytes * 2:
            raise ProofError('tool_result_limit')
        return result

    def authorize(self):
        """Role, activity and plan ownership may change while a run is in progress."""
        self.actor.refresh_from_db(fields=['is_active', 'role'])
        self.plan.refresh_from_db()
        if (not self.actor.is_active or self.plan.owner_id != self.actor.pk or self.plan.status == 'archived'
                or (self.plan.kind == 'course' and not instructor(self.actor))):
            raise ProofError('agent_access_denied')

    def result(self):
        return self.final

    def unfinished(self):
        """(tool to require, reminder) before a plain text answer may end the run; None when nothing is missing."""
        if self.run.task == 'tutor_help':
            name = None if self.acted else 'required'
        elif self.run.task.endswith('_unit'):
            unread = self.unit.outline.get('source_ids') and not sources.excerpts_for(self.run)
            name = 'read_source' if unread and not self.reminded else 'submit_unit'
            self.reminded = True
        else:  # Without a single source an honest refusal is the right end.
            name = 'propose_curriculum' if self.found or not self.researched else None
        if name is None:
            return None
        action = {'required': 'one of the offer_, suggest_ or propose_ tools',
                  'read_source': 'read_source for the sources of this unit, then submit_unit'}.get(name, name)
        return name, (f'Nothing has been saved: text answers are discarded. Call {action} now with the complete '
                      'result in its arguments, not as text.')

    def can_submit(self):
        """A curriculum needs the catalog and at least one source; without them an honest refusal may end the run."""
        return self.run.task.endswith('_unit') or bool(self.catalog is not None and self.found)

    def save(self, write, *, event='artifact.saved'):
        """Fenced domain write: a cancelled, expired or replaced worker changes nothing."""
        with fenced(self.run.pk, self.run.lease) as run:
            value = write()
            event_locked(run, event)
            return value

    # -- research ------------------------------------------------------------------------------
    def search_published_courses(self, query):
        rows = rank_courses(query)[:5]
        known = {r['id'] for r in self.catalog or []}
        self.catalog = (self.catalog or []) + [r for r in rows if r['id'] not in known]
        return [{'course_id': r['id'], 'title': r['title'], 'level': r['level']} for r in rows]

    def get_my_learning_context(self):
        return execute_lms(self.actor, 'architect', 'get_my_learning_context', {})

    def get_learning_brief(self):
        data = {'goal': self.plan.goal, 'level': self.plan.level, 'language': self.plan.language, **self.plan.brief}
        data['minutes_per_day' if self.plan.kind == 'personal' else 'minutes_per_lesson'] = self.plan.minutes
        return data

    def search_sources(self, query, limit=8):
        self.researched = True
        rows = sources.search(self.actor, query, external=self.external, limit=limit, kinds=self.kinds)
        for source in sources.Source.objects.filter(pk__in=[r['source_id'] for r in rows]):
            sources.record(self.run, source)
        self.found |= {r['source_id'] for r in rows}
        return rows

    def read_source(self, source_id):
        source, fragments, templates = sources.read(self.actor, source_id, external=self.external, kinds=self.kinds,
                                                    limit=9000 if self.policy.submission_tool else sources.EXCERPT)
        if source is None:
            raise ToolRejected('not_available', [f'{source_id}: not found, not permitted or could not be read'])
        body = '\n'.join(f['text'] + '\n' + f.get('code', '') for f in fragments)
        sources.record(self.run, source, excerpt=body)
        self.found |= {source.pk}
        return {**sources.describe(source), 'fragments': fragments,
                **({'question_templates': templates} if templates else {}), **self.page_images(source)}

    def page_images(self, source):
        if source.kind != 'web' or 'search_images' not in self.names:
            return {}
        try:
            return {'images': self.offer(media.page_images(source.url, source.rights))}
        except web.WebError:
            return {}

    def offer(self, rows):
        self.media |= {row['id']: row for row in rows}
        return [{f"{row['kind']}_id": row['id'], **{k: row[k] for k in ('title', 'credit', 'minutes', 'published', 'about') if k in row}}
                for row in rows]

    def limited(self, name, maximum=2):
        self.calls[name] = self.calls.get(name, 0) + 1
        if self.calls[name] > maximum:
            raise ToolRejected('limit_reached', [f'{name}: {maximum} calls per run at most; continue with what you have'])

    def find_ai_tools(self, subject, tasks):
        self.limited('find_ai_tools')
        if re.search('[а-яёәғқңөұүһі]', f'{subject} {tasks}'.casefold()):
            raise ToolRejected('not_available', ['write subject and tasks in English'])
        self.researched = True
        rows = []
        for tool in toolbox.services(subject, tasks):
            page = next(iter(search.first_steps(tool['id'], 1)), None)
            if page:
                rows.append({**page, 'name': tool['name'], 'kind': tool['kind'], 'about': tool['what']})
        for row in toolbox.repositories(subject):
            rows.append({'url': f"https://github.com/{row['name']}", 'title': row['name'], 'snippet': row['about'], 'name': row['name'],
                         'kind': 'mcp or skills', 'about': row['about'], 'stars': row['stars'], 'updated': row['updated'],
                         'rights': f"GitHub project, {row['license']}"})
        found = sources.register_web(self.actor, rows)
        for source in found:
            sources.record(self.run, source)
        self.found |= {s.pk for s in found}
        return [{'source_id': s.pk, **{k: r[k] for k in ('name', 'kind', 'about', 'stars', 'updated') if k in r}} for s, r in zip(found, rows)]

    def search_images(self, query):
        self.limited('search_images')
        try:
            return self.offer(media.commons(query))
        except web.WebError as error:
            raise ToolRejected('not_available', [str(error)]) from None

    def search_videos(self, query):
        self.limited('search_videos')
        try:
            return self.offer(self.videos.search(query, self.plan.language))
        except web.WebError as error:
            raise ToolRejected('not_available', [f'{error}: continue without a video']) from None

    def search_web(self, query):
        self.researched = True
        self.web_calls += 1
        if not course_test_quotas_disabled(self.run.task) and self.web_calls > getattr(settings, 'LEARNING_WEB_CALLS_PER_RUN', 2):
            raise ToolRejected('limit_reached', ['web search limit for this run reached'])
        try:
            rows = self.searcher.search(query, context=f'{self.plan.title} {self.plan.goal}')
        except web.WebError as error:
            raise ToolRejected('not_available', [str(error)]) from None
        found = sources.register_web(self.actor, rows)
        for source in found:
            sources.record(self.run, source)
        self.found |= {s.pk for s in found}
        return [{**sources.describe(s), 'snippet': r['snippet'][:300]} for s, r in zip(found, rows)]

    # -- architect -----------------------------------------------------------------------------
    def propose_curriculum(self, **submission):
        if self.catalog is None:
            raise ToolRejected('catalog_required', ['call search_published_courses before proposing a curriculum'])
        if not self.researched:
            raise ToolRejected('research_required', ['call search_sources before proposing a curriculum'])
        content = curriculum_content(plain(submission), known_sources=self.found,
                                     expected_units=self.plan.brief.get('lessons'))
        if not any(u['source_ids'] for u in content['units']):
            content['warnings'] = [*content['warnings'], plans.NO_SOURCES[self.plan.language]][:7]
        self.save(lambda: plans.propose(self.plan, content, origin=self.origin, run=self.run,
                                        catalog=[{k: r[k] for k in ('id', 'title', 'slug', 'level')} for r in self.catalog]),
                  event='approval.requested')
        self.final = content['title']
        return {'saved': True}

    def get_unit_brief(self):
        units = list(self.plan.units.filter(active=True))
        index = next(i for i, u in enumerate(units) if u.pk == self.unit.pk)
        near = {'previous': units[index - 1].outline['title'] if index else None,
                'next': units[index + 1].outline['title'] if index + 1 < len(units) else None}
        return {'plan': self.plan.title, 'goal': self.plan.goal, 'level': self.plan.level, 'language': self.plan.language,
                'unit': {k: v for k, v in self.unit.outline.items() if k != 'key'}, 'position': index + 1,
                'total': len(units), **near, 'audience': self.plan.brief.get('audience', ''),
                'notes': self.plan.brief.get('notes', '')}

    def submit_unit(self, **submission):
        submission.update({k: plain(submission[k]) for k in ('title', 'objectives')},
                          blocks=[{**b, **({'title': plain(b['title'])} if 'title' in b else {})} for b in submission['blocks']])
        # Asked once, together with other remarks: a lesson without visuals is still better than none.
        visual, self.visual_asked = self.origin == 'live' and not self.visual_asked, True
        content, grading = unit_content(submission, excerpts=sources.excerpts_for(self.run), media=self.media, visual=visual)
        if self.plan.kind == 'course' and len(content['blocks']) < len(submission['blocks']):
            content['warnings'] = [*content['warnings'], plans.QUIZ_DROPPED[self.plan.language]][:7]
        if not content['sources']:
            content['warnings'] = [*content['warnings'], plans.NO_SOURCES[self.plan.language]][:7]
        self.save(lambda: plans.save_unit(self.unit, content, grading, origin=self.origin, run=self.run))
        self.final = content['title']
        return {'saved': True}

    # -- tutor ---------------------------------------------------------------------------------
    def get_current_unit(self):
        content = self.unit.current.content
        blocks = [{k: v for k, v in b.items() if k in ('id', 'type', 'title', 'text', 'code', 'steps')} for b in content['blocks']]
        size, kept = 0, []
        for block in blocks:
            size += len(str(block))
            if size > 5000:
                break
            kept.append(block)
        return {'title': content['title'], 'objectives': content['objectives'], 'sources': content['sources'], 'blocks': kept,
                'progress': engine.progress(self.unit),
                'units': [{'key': u.key, 'title': u.outline['title']} for u in self.plan.units.filter(active=True)]}

    def get_practice_attempt(self):
        return engine.attempt_for_tutor(self.attempt)

    def _suggest(self, kind, content, grading=None):
        self.offers += 1
        if self.offers > 3:
            raise ToolRejected('limit_reached', ['three suggestions per run at most; finish now'])
        self.save(lambda: TutorSuggestion.objects.create(
            session=self.unit.session, run=self.run, attempt=self.attempt, kind=kind, origin=self.origin,
            content=content, grading=grading or {}))
        self.acted = True
        return {'saved': True}

    def _material(self):
        lesson = [part for b in self.unit.current.content['blocks'] for part in (b['title'], b['text'], b.get('code', ''))]
        return '\n'.join([*lesson, *sources.excerpts_for(self.run).values()])

    def offer_explanation(self, kind, title, text, code=''):
        if self.leaks < 2 and engine.reveals_answer(self.attempt, f'{title}\n{text}\n{code}', material=self._material()):
            self.leaks += 1  # Bounded: a common word may be the key and must not block all help.
            raise ToolRejected('answer_revealed', ['the student has not solved this question yet: explain the idea on a different '
                                                   'example, do not say what the correct answer is and let the student try again'])
        return self._suggest(kind, {'title': title, 'text': text, 'code': code,
                                    'sources': list(sources.excerpts_for(self.run))})

    def offer_practice(self, question):
        if question['type'] != 'quiz':
            raise ToolRejected('schema_invalid', ['question.type must be quiz'])
        unit_text = '\n'.join(b['text'] + '\n' + b.get('code', '') for b in self.unit.current.content['blocks']
                              if b['type'] in ('explanation', 'code_example'))
        public, grading = block_content(question, 'x01', excerpts=sources.excerpts_for(self.run), unit_text=unit_text,
                                        path='$.question')
        return self._suggest('practice', {'block': public}, grading)

    def suggest_review(self, unit_key, reason):
        target = self.plan.units.filter(active=True, key=unit_key).first()
        if target is None:
            raise ToolRejected('not_found', ['unknown unit_key'])
        return self._suggest('review', {'unit_key': target.key, 'title': target.outline['title'], 'text': reason})

    def suggest_next_step(self, text):
        return self._suggest('next_step', {'text': text})

    def propose_path_change(self, after_unit_key, unit, reason):
        base = self.plan.revision
        if base is None or not self.plan.units.filter(active=True, key=after_unit_key).exists():
            raise ToolRejected('not_found', ['unknown after_unit_key'])
        content = plans.with_inserted_unit(base.content, after_unit_key, unit, known=self.found)
        def write():
            revision = plans.propose(self.plan, content, origin=self.origin, run=self.run, reason=reason)
            TutorSuggestion.objects.create(session=self.unit.session, run=self.run, attempt=self.attempt, kind='path_change',
                origin=self.origin, content={'text': reason, 'title': unit['title'], 'revision': revision.number})
        self.save(write, event='approval.requested')
        self.acted = True
        return {'saved': True, 'requires_confirmation': True}


def build_task(run, *, external, origin):
    """Scope comes from the server-written payload and is checked again at execution time."""
    scope = run.payload
    plan = LearningPlan.objects.filter(pk=scope.get('plan'), owner=run.owner).first()
    kind = 'course' if run.task.startswith('course_') else 'personal'
    unit = PlanUnit.objects.filter(plan=plan, key=scope['unit'], active=True).first() if plan and scope.get('unit') else None
    attempt = None
    if scope.get('attempt'):
        attempt = LearningBlockAttempt.objects.filter(pk=scope['attempt'], session__unit=unit).first() if unit else None
    if (plan is None or plan.kind != kind or (scope.get('unit') and unit is None) or (scope.get('attempt') and attempt is None)
            or (run.task == 'tutor_help' and (unit is None or unit.current is None))):
        raise ProofError('run_scope_invalid')
    RunSource.objects.filter(run=run).delete()
    task = LearningTask(run, plan, unit, attempt, external=external, origin=origin)
    task.authorize()
    return task
