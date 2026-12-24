"""Learning Protocol v1: closed schemas, normalization and content validation.

Models and authors submit one flat "submission" shape. The server assigns IDs and splits
it into a public payload and a separate grading spec, so answer keys never reach students.
"""
import hashlib
import json
import re
import unicodedata

from agent_core.lexical import same, tokens

UNIT_VERSION = 'learning-unit/v1'
CURRICULUM_VERSION = 'learning-curriculum/v1'
LANGUAGES = ('ru', 'kk', 'en')
LEVELS = ('beginner', 'intermediate', 'advanced')
BLOCK_TYPES = ('explanation', 'code_example', 'quiz', 'practice', 'resource', 'feedback', 'diagram', 'image', 'video')
VISUALS = ('diagram', 'image', 'video')
QUESTION_TYPES = ('single', 'multiple', 'short')
PRACTICE_KINDS = ('quiz', 'exercise', 'project')
MAX_UNITS = 20
CONTROL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')
URL = re.compile(r'(?:https?://|www\.)\S+', re.I)


class ProtocolError(Exception):
    def __init__(self, code, details):
        self.code, self.details = code, list(details)
        super().__init__(code)


# --- Closed JSON Schema subset, used both as tool definitions and as the validator -----------

def text(maximum, minimum=1, **extra):
    return {'type': 'string', 'minLength': minimum, 'maxLength': maximum, **extra}


def array(items, maximum, minimum=0):
    return {'type': 'array', 'items': items, 'minItems': minimum, 'maxItems': maximum}


def integer(low, high):
    return {'type': 'integer', 'minimum': low, 'maximum': high}


def obj(properties, required=None):
    return {'type': 'object', 'properties': properties, 'additionalProperties': False,
            'required': list(properties) if required is None else list(required)}


def check(schema, value, path='$'):
    """Return a list of 'path: problem' strings; no coercion and no unknown fields."""
    kind = schema['type']
    if kind == 'object':
        if type(value) is not dict:
            return [f'{path}: object required']
        errors = [f'{path}.{k}: unknown field' for k in list(value)[:20] if k not in schema['properties']]
        errors += [f'{path}.{k}: required' for k in schema['required'] if k not in value]
        for key, child in schema['properties'].items():
            if key in value:
                errors += check(child, value[key], f'{path}.{key}')
        return errors
    if kind == 'array':
        if type(value) is not list:
            return [f'{path}: array required']
        if not schema['minItems'] <= len(value) <= schema['maxItems']:
            return [f"{path}: {schema['minItems']}-{schema['maxItems']} items required, got {len(value)}"]
        return [e for i, item in enumerate(value) for e in check(schema['items'], item, f'{path}[{i}]')]
    if kind == 'string':
        if type(value) is not str:
            return [f'{path}: string required']
        size = len(value.strip())
        if not schema.get('minLength', 0) <= size or len(value) > schema['maxLength']:
            return [f"{path}: {schema.get('minLength', 0)}-{schema['maxLength']} characters required, got {size}"]
        if CONTROL.search(value):
            return [f'{path}: control characters are not allowed']
        if 'enum' in schema and value not in schema['enum']:
            return [f"{path}: must be one of {', '.join(schema['enum'])}"]
        return []
    if kind == 'integer':
        if type(value) is not int or not schema['minimum'] <= value <= schema['maximum']:
            return [f"{path}: integer {schema['minimum']}-{schema['maximum']} required"]
        return []
    if kind == 'boolean':
        return [] if type(value) is bool else [f'{path}: boolean required']
    raise ValueError(kind)


def require(schema, value):
    errors = check(schema, value)
    if errors:
        raise ProtocolError('schema_invalid', errors)


SOURCE_IDS = array(text(40), 8)
UNIT_OUTLINE = obj({
    'title': text(160, 3), 'summary': text(600, 20), 'objectives': array(text(240, 5), 5, 1),
    'minutes': integer(5, 180), 'practice': text(10, enum=list(PRACTICE_KINDS)),
    'module': text(160), 'source_ids': SOURCE_IDS,
}, ['title', 'summary', 'objectives', 'minutes', 'practice'])
CURRICULUM = obj({
    'title': text(200, 3), 'description': text(2000, 30), 'objectives': array(text(240, 5), 8, 1),
    'units': array(UNIT_OUTLINE, MAX_UNITS, 1),
    'questions': array(text(240, 5), 3), 'warnings': array(text(400, 5), 6),
}, ['title', 'description', 'objectives', 'units'])
CHOICE = obj({'text': text(400), 'correct': {'type': 'boolean'}})
BLOCK = obj({
    'type': text(20, enum=list(BLOCK_TYPES)), 'title': text(160, 0), 'text': text(4000, 0),
    'code': text(4000, 0), 'code_language': text(24, 0),
    'question_type': text(10, enum=list(QUESTION_TYPES)), 'choices': array(CHOICE, 6),
    'answers': array(text(120), 8), 'explanation': text(1200, 0), 'evidence': text(400, 0),
    'steps': array(text(600), 12), 'source_id': text(40, 0),
}, ['type'])
UNIT = obj({
    'title': text(160, 3), 'language': text(2, enum=list(LANGUAGES)),
    'objectives': array(text(240, 5), 5, 1), 'blocks': array(BLOCK, 20, 4),
    'source_ids': SOURCE_IDS, 'warnings': array(text(400, 5), 6),
}, ['title', 'language', 'objectives', 'blocks'])


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def plain(value):
    """Drop the `code` and **bold** marks where only plain text is shown: names, objectives and LMS lessons."""
    if isinstance(value, str):
        return re.sub(r'`([^`\n]+)`|(?<![\w*])\*\*(?=[^\s*])([^*\n]*[^\s*])\*\*(?![\w*])', lambda m: m[1] or m[2], value)
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    return [plain(v) for v in value] if isinstance(value, list) else value


def normal(value):
    """Comparison form for short answers and evidence quotes."""
    value = unicodedata.normalize('NFKC', value).casefold().replace('ё', 'е')
    value = re.sub(r'[«»“”„"\'`]', '', value)
    return ' '.join(value.split()).strip(' .,;:!')


# --- Curriculum ------------------------------------------------------------------------------

def _no_urls(values, path):
    return [f'{path}: put links in source_ids, not in text' for v in values if v and URL.search(v)]


def curriculum_content(submission, *, keys=None, known_sources=(), expected_units=None):
    """keys: existing stable unit keys aligned with submission units (None entries get new keys)."""
    require(CURRICULUM, submission)
    units, errors = submission['units'], []
    if expected_units and len(units) != expected_units:
        errors.append(f'$.units: exactly {expected_units} units requested, got {len(units)}')
    titles = [normal(u['title']) for u in units]
    if len(set(titles)) != len(titles):
        errors.append('$.units: unit titles must be unique')
    errors += _no_urls([submission['title'], submission['description'], *submission['objectives'],
                        *[s for u in units for s in (u['title'], u['summary'], *u['objectives'])]], '$')
    if errors:
        raise ProtocolError('quality_low', errors)
    unknown = sorted({s for u in units for s in u.get('source_ids', [])} - set(known_sources))
    if unknown:
        raise ProtocolError('sources_unknown', [f'unknown source_id {s}; use IDs returned by the tools' for s in unknown])
    keys = list(keys or [None] * len(units))
    used = {k for k in keys if k}
    counter = 0
    result = []
    for key, unit in zip(keys, units):
        while key is None:
            counter += 1
            candidate = f'u{counter:02d}'
            if candidate not in used:
                key = candidate
                used.add(key)
        result.append({'key': key, 'title': unit['title'].strip(), 'summary': unit['summary'].strip(),
                       'objectives': [o.strip() for o in unit['objectives']], 'minutes': unit['minutes'],
                       'practice': unit['practice'], 'module': unit.get('module', '').strip(),
                       'source_ids': list(dict.fromkeys(unit.get('source_ids', [])))})
    return {'schema_version': CURRICULUM_VERSION, 'title': submission['title'].strip(),
            'description': submission['description'].strip(),
            'objectives': [o.strip() for o in submission['objectives']], 'units': result,
            'questions': submission.get('questions', []), 'warnings': submission.get('warnings', [])}


# --- Learning unit ---------------------------------------------------------------------------

FIELDS = {  # Fields meaningful for each block type; anything else is refused, not ignored.
    'explanation': {'title', 'text'}, 'code_example': {'title', 'text', 'code', 'code_language'},
    'quiz': {'title', 'text', 'question_type', 'choices', 'answers', 'explanation', 'evidence', 'source_id'},
    'practice': {'title', 'text', 'steps'}, 'resource': {'title', 'text', 'source_id'}, 'feedback': {'title', 'text'},
    'diagram': {'title', 'text', 'steps'}, 'image': {'title', 'text', 'source_id'}, 'video': {'title', 'text', 'source_id'},
}


MEDIA = ('kind', 'url', 'page', 'title', 'credit', 'minutes', 'published')
HABIT = {'question_type', 'evidence', 'source_id', 'code_language'}  # Carry no teaching text on their own.


def tidy(submission):
    """Drop what models add to a block by habit: empty fields and labels its type does not use.

    Text, code, steps or choices in a wrong block are kept, so the validator still reports them.
    """
    if not isinstance(submission.get('blocks'), list):
        return submission
    blocks = []
    for block in submission['blocks']:
        if isinstance(block, dict) and block.get('type') in FIELDS:
            used = FIELDS[block['type']]
            block = {k: v for k, v in block.items()
                     if k == 'type' or (v is not None and (k in used or (v not in ('', []) and k not in HABIT)))}
            if block['type'] == 'quiz' and not block.get('text') and block.get('title'):
                block['text'] = block.pop('title')  # The question was written as a heading.
            choices, answers = block.get('choices'), block.get('answers')
            if block.get('question_type') in ('single', 'multiple') and isinstance(answers, list) and isinstance(choices, list):
                correct = {str(c.get('text')).strip() for c in choices if isinstance(c, dict) and c.get('correct') is True}
                if not answers or {str(a).strip() for a in answers} == correct:
                    del block['answers']  # The same key twice; a contradicting one is still an error.
        blocks.append(block)
    return {**submission, 'blocks': blocks}


def _quiz_errors(block, path):
    errors, kind = [], block.get('question_type')
    if kind not in QUESTION_TYPES:
        return [f'{path}.question_type: required']
    if not block.get('explanation', '').strip():
        errors.append(f'{path}.explanation: explain why the answer is correct')
    if kind == 'short':
        answers = [normal(a) for a in block.get('answers', [])]
        if not answers or not all(answers):
            errors.append(f'{path}.answers: accepted short answers required')
        if block.get('choices'):
            errors.append(f'{path}.choices: not used for short answers')
        return errors
    if block.get('answers'):
        errors.append(f'{path}.answers: only for short questions')
    choices = block.get('choices', [])
    texts = [' '.join(c['text'].split()) for c in choices]  # Case and quotes matter in code answers.
    correct = sum(c['correct'] for c in choices)
    if not 2 <= len(choices) <= 6:
        errors.append(f'{path}.choices: 2-6 choices required')
    if len(set(texts)) != len(texts):
        errors.append(f'{path}.choices: duplicate choices make the key ambiguous')
    if kind == 'single' and correct != 1:
        errors.append(f'{path}.choices: exactly one correct choice required')
    if kind == 'multiple' and not 1 <= correct < max(2, len(choices)):
        errors.append(f'{path}.choices: at least one correct and one wrong choice required')
    return errors


def verify_key(block, excerpts, unit_text):
    """Separate answer-key check: the quoted evidence must really exist in read material."""
    evidence = normal(block.get('evidence', ''))
    if len(evidence) >= 12:
        for source_id, body in excerpts.items():
            if evidence in normal(body):
                return 'source', source_id
        if evidence in normal(unit_text):
            return 'lesson', None
    return None, None


def closest(wanted, unit_text, limit=2):
    """Lesson sentences ranked by the share of the wanted words they contain: [(share, sentence)]."""
    words = set(tokens(wanted))
    rows = []
    for sentence in re.split(r'(?<=[.!?])\s+|\n+', unit_text):
        found = set(tokens(sentence))
        if words and len(found) >= 4 and len(sentence) <= 400:
            rows.append((sum(any(same(w, f) for f in found) for w in words) / len(words), sentence.strip()))
    return sorted(rows, key=lambda row: -row[0])[:limit]


def exact_quote(block, unit_text):
    """A slightly reworded quote becomes the real sentence of the lesson; a loose one stays unproved."""
    evidence = block.get('evidence', '')
    best = closest(evidence, unit_text, 1) if len(set(tokens(evidence))) >= 4 else []
    return {**block, 'evidence': best[0][1]} if best and best[0][0] >= 0.8 else block


def _shuffled(choices, seed):
    return sorted(choices, key=lambda c: hashlib.sha256((seed + c['text']).encode()).hexdigest())


def block_content(block, block_id, *, excerpts, unit_text, media=None, path='$', trusted_author=False):
    """Return (public, grading or None) for a schema-checked block. media: {id: picture or video found by the server}."""
    kind = block['type']
    extra = {k for k, v in block.items() if v not in ('', [], None)} - FIELDS[kind] - {'type'}
    errors = [f'{path}.{k}: {kind} has no such field; delete it or move its content to a fitting block' for k in sorted(extra)]
    title, body = block.get('title', '').strip(), block.get('text', '').strip()
    if kind not in ('code_example', 'resource', *VISUALS) and not body:
        errors.append(f'{path}.text: required')
    errors += _no_urls([title, body, block.get('explanation', ''), *block.get('steps', [])], path)
    public, grading = {'id': block_id, 'type': kind, 'title': title, 'text': body}, None
    if kind == 'code_example':
        if not block.get('code', '').strip():
            errors.append(f'{path}.code: required')
        public.update(code=block.get('code', '').strip('\n'), code_language=block.get('code_language', '').strip())
    elif kind == 'practice':
        if not block.get('steps'):
            errors.append(f'{path}.steps: step-by-step instructions required')
        public['steps'] = [s.strip() for s in block.get('steps', [])]
    elif kind == 'diagram':
        steps = [s.strip() for s in block.get('steps', []) if s.strip()]
        if not 2 <= len(steps) <= 8 or any(len(s) > 200 for s in steps):
            errors.append(f'{path}.steps: 2-8 stages in order, up to 200 characters each, for example "Name: what happens"')
        public['steps'] = steps
    elif kind in ('image', 'video'):
        item = (media or {}).get(block.get('source_id'))
        if item is None or item['kind'] != kind:
            raise ProtocolError('sources_unknown', [f'{path}.source_id: must be {kind}_id returned by a tool in this run; otherwise delete the block'])
        public.update(source_id=block['source_id'], media={k: item[k] for k in MEDIA if k in item})
    elif kind == 'resource':
        if block.get('source_id') not in excerpts:
            raise ProtocolError('sources_unknown', [f'{path}.source_id: must be a source read in this run'])
        public['source_id'] = block['source_id']
    elif kind == 'quiz':
        errors += _quiz_errors(block, path)
        if not errors:
            level, source_id = verify_key(block, excerpts, unit_text)
            if level is None and not trusted_author:
                block = exact_quote(block, unit_text)
                level, source_id = verify_key(block, excerpts, unit_text)
            if level is None and not trusted_author:
                proof = ' '.join([block.get('evidence', ''), block['explanation'], body])
                raise ProtocolError('answer_key_unverified', [
                    f'{path}.evidence: this sentence is not in the lesson. Copy one that proves the answer from your explanation '
                    'blocks character by character, for example: '
                    + ' or '.join(f'«{sentence}»' for _, sentence in closest(proof, unit_text))])
            public.update(question_type=block['question_type'], verification=level or 'author')
            grading = {'type': block['question_type'], 'explanation': block['explanation'].strip(),
                       'evidence': block.get('evidence', '').strip(), 'source_id': source_id}
            if block['question_type'] == 'short':
                grading['answers'] = [a.strip() for a in block['answers']]
            else:
                rows = [{**c, 'text': c['text'].strip()} for c in block['choices']]
                if not trusted_author:  # Models tend to put the right answer first; authors choose order.
                    rows = _shuffled(rows, block_id + body)
                public['choices'] = [{'id': 'abcdef'[i], 'text': c['text']} for i, c in enumerate(rows)]
                grading['correct'] = ['abcdef'[i] for i, c in enumerate(rows) if c['correct']]
    if errors:
        raise ProtocolError('schema_invalid', errors)
    return public, grading


def unit_content(submission, *, excerpts, media=None, visual=False, trusted_author=False):
    """excerpts: {source_id: text actually read}. Returns (content, grading_by_block)."""
    require(UNIT, submission)
    blocks = submission['blocks']
    unknown = sorted(set(submission.get('source_ids', [])) - set(excerpts))
    if unknown:
        raise ProtocolError('sources_unknown', [f'{s}: read the source before citing it' for s in unknown])
    count = {kind: sum(b['type'] == kind for b in blocks) for kind in BLOCK_TYPES}
    prose = sum(len(b.get('text', '').strip()) for b in blocks if b['type'] == 'explanation')
    quality = [message for bad, message in [
        (count['explanation'] < 2, 'at least two explanation blocks required'),
        (prose < 500, f'explanations must teach the topic: 500+ characters required, got {prose}'),
        (count['quiz'] < 1, 'at least one quiz block required'),
        (count['practice'] < 1, 'at least one practice block required'),
        (visual and not any(count[k] for k in VISUALS), 'at least one diagram, image or video block required'),
        (blocks[0]['type'] != 'explanation', 'the first block must be an explanation')] if bad]
    if quality:
        raise ProtocolError('quality_low', quality)
    unit_text = '\n'.join(b.get('text', '') + '\n' + b.get('code', '') for b in blocks
                          if b['type'] in ('explanation', 'code_example'))
    public, grading, problems, code, unproved = [], {}, [], 'schema_invalid', set()
    for index, block in enumerate(blocks):
        try:
            item, key = block_content(block, f'b{index + 1:02d}', excerpts=excerpts, unit_text=unit_text, media=media,
                                      path=f'$.blocks[{index}]', trusted_author=trusted_author)
            public.append(item)
            if key:
                grading[item['id']] = key
        except ProtocolError as error:
            problems += error.details
            code = error.code
            if code == 'answer_key_unverified':
                unproved.add(index)
    if unproved and len(unproved) == len(problems) and grading:
        # An unproved question is refused, not the whole lesson, as long as a proved one remains.
        try:
            return unit_content({**submission, 'blocks': [b for i, b in enumerate(blocks) if i not in unproved]}, excerpts=excerpts, media=media)
        except ProtocolError:
            pass  # Too little is left; ask for a correction.
    if problems:
        raise ProtocolError(code, problems)
    used = {b['source_id'] for b in public if b.get('source_id') and 'media' not in b} | {g['source_id'] for g in grading.values() if g['source_id']}
    sources = list(dict.fromkeys([*submission.get('source_ids', []), *sorted(used)]))
    return ({'schema_version': UNIT_VERSION, 'language': submission['language'], 'title': submission['title'].strip(),
             'objectives': [o.strip() for o in submission['objectives']], 'sources': sources,
             'warnings': submission.get('warnings', []), 'blocks': public}, grading)


def media_of(content):
    return {b['source_id']: b['media'] for b in content['blocks'] if 'media' in b}


def to_submission(content, grading):
    """Inverse form for authors only: includes answer keys, so never return it to a student."""
    blocks = []
    for item in content['blocks']:
        block = {'type': item['type'], 'title': item['title'], 'text': item['text']}
        for key in ('code', 'code_language', 'steps', 'source_id', 'question_type'):
            if key in item:
                block[key] = item[key]
        if item['type'] == 'quiz':
            key = grading[item['id']]
            block.update(explanation=key['explanation'], evidence=key['evidence'])
            if item['question_type'] == 'short':
                block['answers'] = key['answers']
            else:
                block['choices'] = [{'text': c['text'], 'correct': c['id'] in key['correct']} for c in item['choices']]
        blocks.append(block)
    return {'title': content['title'], 'language': content['language'], 'objectives': content['objectives'],
            'blocks': blocks, 'source_ids': content['sources'], 'warnings': content['warnings']}
