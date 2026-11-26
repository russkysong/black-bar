"""Russian (Cyrillic) contract rules: dates, addresses, quoted company names,
Ф.И.О. labels, and the precision gate for Cyrillic NER output.

Bilingual EN/RU agreements repeat every fact in Russian. The English layers
cannot read those lines, and the multilingual NER model tags contract
vocabulary ("Стороны", "Новой компании", "МОВ") as names. This module adds
the deterministic recall the Russian half needs and the filter that keeps the
model's Cyrillic output to real names.
"""

from __future__ import annotations

import re

from redactor.detection.dates import classify_date
from redactor.models import Category, Source, TextSpan

_CYRILLIC_RE = re.compile(r"[А-Яа-яЁё]")

# --- dates -------------------------------------------------------------------

_MONTH = (
    r"(?:январ|феврал|март|апрел|ма[йяе]|июн|июл|август|сентябр|октябр|ноябр|декабр)"
    r"[а-яё]{0,3}"
)
_DATE_RE = re.compile(
    r"(?<![\w«])(?:«?\d{1,2}»?[ \t]+)?" + _MONTH
    + r"(?:[ \t]+месяца)?[ \t]+(?:19|20)\d{2}(?![\d])"
    r"(?:[ \t]*(?:года\b|году\b|г\.|г\b))?",
    re.IGNORECASE,
)

# --- addresses ---------------------------------------------------------------

# "находящимся по адресу: Россия, 117133, г. Москва, ул. Академика Варги д. 26Б"
_ADDRESS_CUE_RE = re.compile(
    r"(?i:\bпо[ \t]+адресу|\bадрес(?:[ \t]+[а-яё]+)?[ \t]*[:：]|\bместо[ \t]+нахождения|"
    r"\bместонахождени[ея])[ \t]*[:：]?[ \t]*"
    r"([0-9А-ЯЁA-Z][^\n();«»\"“”]{4,200}?)"
    r"(?=[ \t]*[(«;]|[ \t]*\n|$)"
)
# Same shape without a cue: postal code, city, then a house number.
_ADDRESS_SHAPE_RE = re.compile(
    r"(?:(?:Россия|Российская[ \t]+Федерация|РФ),[ \t]*)?\d{6},[ \t]*(?:г\.[ \t]*|город[ \t]+)"
    r"[А-ЯЁ][^\n();«»]{2,150}?(?:\bд\.|\bдом)[ \t]*\d+[А-Яа-яЁё]?"
    r"(?:,?[ \t]*(?:корп\.|стр\.|кв\.|оф\.|офис|пом\.)[ \t]*\d+[А-Яа-яЁё]?)*"
)
_ADDRESS_TAIL_RE = re.compile(r"(?i)(?:,[ \t]*(?:головной|главный|центральный)[ \t]+офис)?[ \t,.]*$")

# --- organizations ------------------------------------------------------------

_ORG_FORM = (
    r"(?:ООО|ОАО|ЗАО|ПАО|НАО|АО|ИП|ГУП|МУП|ФГУП|НКО|АНО|"
    r"(?i:компани|корпораци|обществ|автозавод|завод|фабрик|фирм|групп|банк|фонд|холдинг|концерн)[а-яё]*)"
)
_QUOTED_AFTER_FORM_RE = re.compile(_ORG_FORM + r"[ \t]+«([^«»\n]{2,80})»")
# «Киа Моторc Корпорейшэн» (Kia Motors Corporation): the English name is the
# legal entity, so the quoted Russian name is the same company.
_QUOTED_WITH_LATIN_ORG_RE = re.compile(
    r"«([^«»\n]{2,80})»[ \t]*\([ \t]*[A-Z][^()\n]{0,80}?"
    r"(?:Corporation|Corp|Company|Co|Ltd|Limited|LLC|Inc|Group|GmbH|AG|PLC|Holdings)\.?[ \t]*\)"
)
_ORG_WORD_RE = re.compile(
    r"(?i)(?:\bООО\b|\bОАО\b|\bЗАО\b|\bПАО\b|\bАО\b|лтд|лимитед|корпорейш|корпораци|групп|холдинг|банк\b|инк\b)"
)

# A defined short name in parentheses: («КМК»), («СоКиа»).
_DEFINED_ALIAS_RE = re.compile(r"\([ \t]*«([^«»\n]{2,40})»[ \t]*\)")

# --- people ------------------------------------------------------------------

_LATIN_NAME = r"[A-Z][a-z'-]+(?:[ \t]+[A-Z]\.)*(?:[ \t]+[A-Z][a-z'-]+){1,2}"
_CYR_NAME = (
    r"[А-ЯЁ][а-яё-]+(?:[ \t]+[А-ЯЁ][а-яё-]+){1,2}"
    r"|[А-ЯЁ][а-яё-]+[ \t]+[А-ЯЁ]\.[ \t]*[А-ЯЁ]\."
)
_FIO_RE = re.compile(
    r"Ф\.?[ \t]*И\.?[ \t]*О\.?[ \t]*[:：]?[ \t_]*(" + _LATIN_NAME + "|" + _CYR_NAME + r")"
)

# --- precision gate for Cyrillic NER ------------------------------------------

# Contract vocabulary stems; a token is noise when it is stem + a case ending.
_RU_STOP_STEMS = (
    "сторон", "договор", "соглашени", "контракт", "меморандум", "взаимопонимани",
    "компани", "график", "исполнени", "приложени", "стать", "пункт", "раздел",
    "глав", "английск", "русск", "российск", "корейск", "головн", "создани",
    "нов", "момент", "настоящ", "данн", "вышесказанн", "подтверждени", "проч",
    "цен", "передач", "агент", "агентск", "дистрибьютор", "дистрибьюторск",
    "покупател", "продавц", "продав", "арендатор", "арендодател", "заказчик",
    "исполнител", "подрядчик", "поставщик", "работник", "работодател",
    "директор", "президент", "генеральн", "председател", "заместител",
    "должност", "подпис", "дат", "адрес", "город", "улиц", "республик",
    "федераци", "правительств", "министерств", "основн", "принцип",
    "расторжени", "активов", "актив", "купли", "продаж", "управлени",
    "уведомлени", "обязательств", "ответственност", "гаранти", "сделк",
    "услови", "определени", "цел", "решени", "уполномоченн", "представител",
    "общ", "лиц", "юридическ", "физическ", "учредител", "участник",
)
_RU_ENDINGS = (
    "", "а", "я", "ы", "и", "у", "ю", "е", "о", "ой", "ей", "ом", "ем", "ам", "ям",
    "ами", "ями", "ах", "ях", "ов", "ев", "ий", "ый", "ая", "яя", "ое", "ее", "ые",
    "ие", "ых", "их", "ым", "им", "ыми", "ими", "ого", "его", "ому", "ему", "ую",
    "юю", "ия", "ии", "ию", "ией", "ием", "иям", "иями", "иях", "ь", "ью",
)
_RU_STOP_RE = re.compile(
    r"^(?:" + "|".join(sorted(_RU_STOP_STEMS, key=len, reverse=True)) + r")"
    r"(?:" + "|".join(sorted(_RU_ENDINGS, key=len, reverse=True)) + r")$"
)
# Document and statute acronyms, not parties.
_RU_DOC_ACRONYMS = frozenset(
    "МОВ США РФ ЦКД СКД НДС ИНН КПП ОГРН БИК ЕС ООН СНГ ГК УК НК ТК АПК ГПК "
    "МСФО РСБУ ЦБ МВД ФНС ЕГРЮЛ ООО АО ЗАО ОАО ПАО МОУ".split()
)
_CONNECTORS = frozenset({"и", "де", "фон", "ван", "&"})


def has_cyrillic(text: str) -> bool:
    return bool(_CYRILLIC_RE.search(text))


def keep_cyrillic_entity(surface: str, category: Category) -> bool:
    """True when a Cyrillic NER span looks like a real name, not contract text."""
    if "\n" in surface or ":" in surface or "\f" in surface:
        return False
    tokens = [t.strip(".,;«»\"()") for t in surface.split()]
    tokens = [t for t in tokens if t]
    if not tokens:
        return False
    for token in tokens:
        if token in _CONNECTORS:
            continue
        if not token[0].isupper():
            return False
        if _RU_STOP_RE.match(token.casefold()):
            return False
    if all(t in _RU_DOC_ACRONYMS for t in tokens):
        return False
    # A single long ALL-CAPS word is a heading ("ВЗАИМОПОНИМАНИИ").
    if len(tokens) == 1 and tokens[0].isupper() and len(tokens[0]) > 6:
        return False
    return True


def cyrillic_category(surface: str, category: Category) -> Category:
    """A legal-form word makes the span a company even if NER said person."""
    return Category.ORG if _ORG_WORD_RE.search(surface) else category


def _span(text: str, start: int, end: int, category: Category, confidence: float) -> TextSpan:
    return TextSpan(start=start, end=end, text=text[start:end], category=category,
                    confidence=confidence, sources=[Source.REGEX])


class RussianDetector:
    name = "russian"

    def detect(self, text: str) -> list[TextSpan]:
        if not has_cyrillic(text):
            return []
        out: list[TextSpan] = []

        for m in _DATE_RE.finditer(text):
            start, end = m.span()
            if text[start] == "«":
                start += 1
            out.append(_span(text, start, end, classify_date(text, start, end), 0.95))

        for pattern in (_ADDRESS_CUE_RE, _ADDRESS_SHAPE_RE):
            for m in pattern.finditer(text):
                start, end = m.span(1) if pattern.groups else m.span()
                raw = text[start:end]
                raw = raw[: _ADDRESS_TAIL_RE.search(raw).start()]
                end = start + len(raw)
                if len(raw) < 8 or not re.search(r"\d", raw) or "\f" in raw:
                    continue
                out.append(_span(text, start, end, Category.ADDRESS, 0.9))

        for pattern in (_QUOTED_AFTER_FORM_RE, _QUOTED_WITH_LATIN_ORG_RE):
            for m in pattern.finditer(text):
                start, end = m.span(1)
                name = text[start:end].strip()
                if not name or not name[0].isupper() or "\f" in name:
                    continue
                out.append(_span(text, start, start + len(name), Category.ORG, 0.9))

        for m in _DEFINED_ALIAS_RE.finditer(text):
            start, end = m.span(1)
            alias = text[start:end]
            # Only coined short names: an initialism ("КМК") or a word with an
            # inner capital ("СоКиа"). Places and roles («Россия», «Сторона»)
            # are ordinary capitalized words.
            coined = (alias.isupper() and alias.isalpha() and 2 <= len(alias) <= 6) or (
                alias.isalpha() and any(ch.isupper() for ch in alias[1:])
            )
            if not coined or not has_cyrillic(alias) or not keep_cyrillic_entity(alias, Category.ORG):
                continue
            out.append(TextSpan(start=start, end=end, text=alias, category=Category.ORG,
                                confidence=0.85, sources=[Source.STRUCTURE]))

        for m in _FIO_RE.finditer(text):
            start, end = m.span(1)
            out.append(_span(text, start, end, Category.PERSON, 0.9))
        return out
