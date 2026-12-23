"""Small RU/KK/EN lexical matcher shared by catalog and source retrieval."""
import re

WORD = re.compile(r'[^\W_]+(?:[+#]+)?', re.UNICODE)
STOP = frozenset('''
а без бы в во для до же за и из или как к ко мне мой моя можно мочь могу на надо не но нужно о об от по под при про с со
так то у уже хочу хотим хотел хотела чтобы что это эта этот я мы день дня дней минут минуты час часа часов неделю неделя
изучить изучать изучение научиться научить учиться учить освоить понять узнать курс курсы курса урок уроки уроков занятие
занятия занятий заниматься создай создать сделай программа программу обучение нуля ноля нуль начинающих начинающий новичок
основы основам основ базовый
мен маған үшін және туралы керек бойынша менің қалаймын келеді оқу үйрену үйренгім сабақ сабақтар күніне минут нөлден бастап
курсы курсын негіздері негіздерін
a an and are at basics beginner beginners by can course courses create day days do for from hour hours how i in is it
learn learning lesson lessons me minute minutes my of on or per scratch start study studying the to want week with you
'''.split())


def tokens(text):
    return [w.casefold().replace('ё', 'е') for w in WORD.findall(text or '')]


def stem(word):
    # Russian/Kazakh inflection lives in the ending; short words must match exactly.
    if len(word) <= 4:
        return word
    return word[:max(4, min(6, len(word) - 2))]


def same(a, b):
    """Two inflected forms of one word: equal stems or a long common beginning."""
    if a == b:
        return True
    if min(len(a), len(b)) < 4:
        return False
    if stem(a) == stem(b):
        return True
    need = max(5, min(len(a), len(b)) - 2)
    return a[:need] == b[:need]


def query_terms(text):
    found = []
    for word in tokens(text):
        if word not in STOP and (len(word) > 1 or word.isdigit()) and not any(same(word, f) for f in found):
            found.append(word)
    return found[:12]


def overlap(terms, text):
    words = set(tokens(text))
    return sum(any(same(t, w) for w in words) for t in terms)


def score(terms, title, body='', keywords=''):
    """Matches count per distinct query term, so long documents gain no advantage."""
    zones = [(5, set(tokens(title))), (4, set(tokens(keywords))), (1, set(tokens(body)))]
    return sum(next((weight for weight, words in zones if any(same(t, w) for w in words)), 0) for t in terms)
