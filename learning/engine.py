"""Deterministic Learning Engine: grading, attempts and personal progress. No model calls."""
import re

from django.db import transaction
from django.utils import timezone

from .models import LearningBlockAttempt, LearningSession
from .plans import PlanConflict, writer
from .protocol import ProtocolError, normal

REVEAL_AFTER = 3   # Wrong tries before the explanation is shown without a correct answer.
STRUGGLING = 2     # Consecutive wrong tries on one question that trigger a Tutor offer.


def grade(grading, answer):
    """Exact comparison with the server-side key; raises for an answer of the wrong shape."""
    if grading['type'] == 'short':
        if type(answer) is not dict or set(answer) != {'text'} or type(answer['text']) is not str or not 0 < len(answer['text'].strip()) <= 200:
            raise ProtocolError('answer_invalid', ['text answer required'])
        return normal(answer['text']) in {normal(a) for a in grading['answers']}
    if type(answer) is not dict or set(answer) != {'choices'} or type(answer['choices']) is not list:
        raise ProtocolError('answer_invalid', ['choices required'])
    chosen = answer['choices']
    if (not chosen or any(type(c) is not str for c in chosen) or len(set(chosen)) != len(chosen)
            or (grading['type'] == 'single' and len(chosen) != 1)):
        raise ProtocolError('answer_invalid', ['invalid choices'])
    return set(chosen) == set(grading['correct'])


def _practice_answer(block, answer):
    if (type(answer) is not dict or set(answer) != {'text', 'steps'} or type(answer['text']) is not str
            or not 10 <= len(answer['text'].strip()) <= 5000 or type(answer['steps']) is not list
            or any(type(s) is not int or not 0 <= s < len(block['steps']) for s in answer['steps'])):
        raise ProtocolError('answer_invalid', ['describe the result in at least 10 characters'])


def session_for(unit):
    if unit.current_id is None:
        raise PlanConflict('unit_not_ready')
    return LearningSession.objects.get_or_create(unit=unit)[0]


def _target(session, block_id, suggestion):
    if suggestion is not None:
        if suggestion.kind != 'practice' or suggestion.content['block']['id'] != block_id:
            raise ProtocolError('answer_invalid', ['unknown block'])
        return suggestion.content['block'], suggestion.grading
    version = session.unit.current
    block = next((b for b in version.content['blocks'] if b['id'] == block_id), None)
    if block is None or block['type'] not in ('quiz', 'practice'):
        raise ProtocolError('answer_invalid', ['unknown block'])
    return block, version.grading.get(block_id)


def attempt(unit, *, block_id, answer, submission_id, version, suggestion_id=None):
    """Grade and store one answer. A repeated submission_id returns the stored attempt."""
    with transaction.atomic():
        writer()
        unit.refresh_from_db()
        session = session_for(unit)
        existing = session.attempts.filter(submission_id=submission_id).first()
        if existing:
            if (existing.block_id, existing.answer, existing.suggestion_id) != (block_id, answer, suggestion_id):
                raise PlanConflict('idempotency_conflict')
            return existing, False
        suggestion = None
        if suggestion_id is not None:
            suggestion = session.suggestions.filter(pk=suggestion_id).first()
            if suggestion is None:
                raise ProtocolError('answer_invalid', ['unknown suggestion'])
        elif unit.current.number != version:
            raise PlanConflict('unit_changed')
        if session.attempts.count() >= 500:
            raise PlanConflict('attempt_limit')
        block, grading = _target(session, block_id, suggestion)
        if block['type'] == 'practice':
            _practice_answer(block, answer)
            correct = None
        else:
            correct = grade(grading, answer)
            if set(answer.get('choices', [])) - {c['id'] for c in block.get('choices', [])}:
                raise ProtocolError('answer_invalid', ['unknown choice'])
        row = LearningBlockAttempt.objects.create(
            session=session, submission_id=submission_id, block_id=block_id, answer=answer, is_correct=correct,
            version=None if suggestion else unit.current, suggestion=suggestion)
        return row, True


def _same_target(row):
    rows = LearningBlockAttempt.objects.filter(session_id=row.session_id, block_id=row.block_id)
    return rows.filter(suggestion_id=row.suggestion_id) if row.suggestion_id else rows.filter(version_id=row.version_id)


def wrong_streak(row):
    streak = 0
    for value in _same_target(row).filter(pk__lte=row.pk).order_by('-pk').values_list('is_correct', flat=True)[:20]:
        if value is not False:
            break
        streak += 1
    return streak


def feedback(row):
    """Student-safe result. The key itself is never returned; the explanation appears when earned."""
    data = {'id': row.pk, 'block_id': row.block_id, 'suggestion': row.suggestion_id, 'answer': row.answer,
            'is_correct': row.is_correct, 'created_at': row.created_at.isoformat(), 'explanation': '', 'offer_tutor': False}
    if row.is_correct is None:
        return data
    grading = row.suggestion.grading if row.suggestion_id else row.version.grading[row.block_id]
    streak = wrong_streak(row)
    if row.is_correct or streak >= REVEAL_AFTER:
        data['explanation'] = grading['explanation']
    data['offer_tutor'] = streak >= STRUGGLING
    return data


def attempt_for_tutor(row):
    """The requesting student's own formative attempt; the raw key stays out of the prompt."""
    block, grading = _target(row.session, row.block_id, row.suggestion) if row.suggestion_id else (
        next(b for b in row.version.content['blocks'] if b['id'] == row.block_id), row.version.grading.get(row.block_id))
    data = {'block_id': row.block_id, 'type': block['type'], 'task': block['text'], 'attempts': _same_target(row).count()}
    if block['type'] == 'practice':
        return {**data, 'steps': block['steps'], 'steps_done': row.answer['steps'], 'student_report': row.answer['text'][:3000]}
    if block['question_type'] == 'short':
        chosen = [row.answer['text']]
    else:
        chosen = [c['text'] for c in block['choices'] if c['id'] in row.answer['choices']]
        data['choices'] = [c['text'] for c in block['choices']]
    return {**data, 'student_answer': chosen, 'is_correct': row.is_correct, 'wrong_in_a_row': wrong_streak(row),
            'why': grading['explanation']}


def _words(value):
    return f" {' '.join(re.findall(r'\w+', value.casefold()))} "


def reveals_answer(row, words, *, material=''):
    """True when Tutor text literally names the key of a question the student has not solved yet.

    A safety net for verbatim leaks only: a paraphrase cannot be recognised, short keys are ignored.
    Sentences quoted from the lesson or its sources are material the student can already read.
    """
    if row is None or row.is_correct is not False or _same_target(row).filter(is_correct=True).exists():
        return False
    block, grading = _target(row.session, row.block_id, row.suggestion) if row.suggestion_id else (
        next(b for b in row.version.content['blocks'] if b['id'] == row.block_id), row.version.grading[row.block_id])
    keys = grading['answers'] if grading['type'] == 'short' else [
        c['text'] for c in block['choices'] if c['id'] in grading['correct']]
    material = _words(material)
    own = [s for s in map(_words, re.split(r'[.!?…]\s|\n', words)) if s not in material]
    return any(len(key) >= 6 and key in sentence for key in map(_words, keys) for sentence in own)


def progress(unit):
    """Required blocks of the current version: every quiz solved once, every practice reported."""
    if unit.current_id is None:
        return {'required': 0, 'done': 0, 'done_blocks': [], 'completed': False}
    required = {b['id']: b['type'] for b in unit.current.content['blocks'] if b['type'] in ('quiz', 'practice')}
    session = LearningSession.objects.filter(unit=unit).first()
    done = set()
    if session:
        for block_id, correct in session.attempts.filter(version=unit.current).values_list('block_id', 'is_correct'):
            if block_id in required and (correct or required[block_id] == 'practice'):
                done.add(block_id)
    return {'required': len(required), 'done': len(done), 'done_blocks': sorted(done),
            'completed': bool(session and session.completed_at)}


def complete(unit):
    with transaction.atomic():
        writer()
        unit.refresh_from_db()
        session = session_for(unit)
        state = progress(unit)
        if not session.completed_at:
            if state['done'] < state['required']:
                raise PlanConflict('unit_incomplete')
            session.completed_at = timezone.now()
            session.save(update_fields=['completed_at', 'updated_at'])
        return session


def move(unit, position):
    session = session_for(unit)
    if not 0 <= position < len(unit.current.content['blocks']):
        raise ProtocolError('answer_invalid', ['invalid position'])
    LearningSession.objects.filter(pk=session.pk).update(position=position, updated_at=timezone.now())
