"""Rule-based CV text extraction and field mapping, entirely on our server.

The result is only a *proposal*: the seeker reviews every field before anything is
saved, and the raw text is never stored. Anything uncertain is listed in `review`
so the UI can highlight it; anything invalid is dropped, never guessed.
see docs/CONCEPTS.md#cv-import-extraction
"""
import io
import re
import time
import unicodedata
import uuid

from rest_framework import serializers

from . import skill_dictionary
from .cv_validation import Certification, Education, Employment, Project, validate_content

MAX_PAGES = 10
MAX_TEXT_CHARS = 200_000
MAX_SECONDS = 10


class ExtractionError(Exception):
    """Text could not be read. `code` is stable for the API and the UI."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


# ---------------------------------------------------------------- text extraction

def extract_text(data, extension):
    """Plain text from an already-validated CV upload (bytes)."""
    extension = extension.lower()
    if extension == '.pdf':
        text = _pdf_text(data)
    elif extension == '.docx':
        text = _docx_text(data)
    else:
        # Legacy .doc needs a binary Word parser we do not ship; ask for PDF/DOCX.
        raise ExtractionError('unsupported_type')
    text = _normalise_text(text)
    if len(re.sub(r'\W', '', text)) < 20:
        # Typically a scanned image PDF: there is no text layer to read.
        raise ExtractionError('no_text')
    return text


def _pdf_text(data):
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError
    deadline = time.monotonic() + MAX_SECONDS
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ExtractionError('unreadable')
        parts = []
        for page in reader.pages[:MAX_PAGES]:
            if time.monotonic() > deadline:
                break
            parts.append(page.extract_text() or '')
            if sum(map(len, parts)) > MAX_TEXT_CHARS:
                break
    except ExtractionError:
        raise
    except (PyPdfError, ValueError, KeyError, TypeError, AttributeError, IndexError,
            RecursionError, OSError, ZeroDivisionError):
        raise ExtractionError('unreadable') from None
    return '\n'.join(parts)[:MAX_TEXT_CHARS]


def _docx_text(data):
    from docx import Document
    try:
        document = Document(io.BytesIO(data))
        lines = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                seen = []
                for cell in row.cells:
                    # Merged cells repeat the same object; keep each text once.
                    if cell.text not in seen:
                        seen.append(cell.text)
                lines.extend(seen)
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        raise ExtractionError('unreadable') from None
    return '\n'.join(lines)[:MAX_TEXT_CHARS]


_BULLETS = '•●▪◦■□➢➤►‣⁃·'


def _normalise_text(text):
    text = unicodedata.normalize('NFKC', text)  # also unfolds ligatures such as "ﬁ"
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace(' ', ' ')
    # Bullets glued mid-line usually start a new item.
    text = re.sub(r'\s+([' + _BULLETS + r'])\s*', r'\n\1 ', text)
    # StrictText rejects control characters; tabs become spaces.
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]', ' ', text.replace('\t', ' '))
    lines = [re.sub(r' {2,}', ' ', line).strip() for line in text.split('\n')]
    return '\n'.join(line for line in lines if line)


# ---------------------------------------------------------------- field mapping

SECTION_HEADINGS = {
    'summary': ('summary', 'profile', 'professional summary', 'personal profile', 'career profile',
                'career objective', 'objective', 'about me', 'professional profile', 'career summary'),
    'employment': ('experience', 'work experience', 'professional experience', 'employment history',
                   'work history', 'employment', 'career history', 'relevant experience',
                   'internships', 'internship experience'),
    'education': ('education', 'academic qualifications', 'educational background', 'academic background',
                  'education and training', 'qualifications', 'academic history'),
    'skills': ('skills', 'key skills', 'core skills', 'technical skills', 'core competencies',
               'competencies', 'skills and competencies', 'areas of expertise', 'computer skills',
               'professional skills', 'languages'),
    'certifications': ('certifications', 'certificates', 'professional certifications', 'licences',
                       'licenses', 'professional qualifications', 'trainings', 'courses'),
    'projects': ('projects', 'key projects', 'selected projects', 'portfolio'),
    'other': ('references', 'referees', 'hobbies', 'interests', 'hobbies and interests',
              'personal details', 'personal information', 'achievements', 'awards',
              'volunteer experience', 'volunteering', 'memberships', 'publications', 'declaration'),
}
_HEADING_LOOKUP = {heading: key for key, headings in SECTION_HEADINGS.items() for heading in headings}

KENYAN_PLACES = (
    'Nairobi', 'Mombasa', 'Kisumu', 'Nakuru', 'Eldoret', 'Thika', 'Machakos', 'Nyeri', 'Meru',
    'Kakamega', 'Kisii', 'Malindi', 'Kitale', 'Garissa', 'Naivasha', 'Kericho', 'Embu', 'Kiambu',
    'Ruiru', 'Kitengela', 'Athi River', 'Nanyuki', 'Kilifi', 'Bungoma', 'Busia', 'Homa Bay',
    'Migori', 'Narok', 'Kajiado', 'Voi', 'Lamu', 'Isiolo', 'Marsabit', 'Lodwar', 'Wajir',
    'Mandera', 'Kitui', 'Makueni', "Murang'a", 'Muranga', 'Kerugoya', 'Nyahururu', 'Limuru',
    'Ngong', 'Rongai', 'Juja', 'Syokimau', 'Westlands', 'Kilimani', 'Karen', 'Embakasi',
)
_PLACE_PATTERN = re.compile(r'\b(' + '|'.join(re.escape(p) for p in KENYAN_PLACES) + r')\b', re.IGNORECASE)

EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
# +254 7xx / 1xx, 07xx / 01xx, with optional spaces or dashes.
PHONE = re.compile(r'(?<!\d)(?:\+?254[\s-]?|0)([17]\d{2})[\s-]?(\d{3})[\s-]?(\d{3})(?!\d)')
URL = re.compile(r'https?://[^\s,;)]+', re.IGNORECASE)

_MONTHS = {name: index for index, names in enumerate((
    ('jan', 'january'), ('feb', 'february'), ('mar', 'march'), ('apr', 'april'), ('may',),
    ('jun', 'june'), ('jul', 'july'), ('aug', 'august'), ('sep', 'sept', 'september'),
    ('oct', 'october'), ('nov', 'november'), ('dec', 'december')), start=1) for name in names}
_MONTH_WORD = r'(?:' + '|'.join(sorted(_MONTHS, key=len, reverse=True)) + r')\.?'
_YEAR = r'(?:19[5-9]\d|20\d{2})'
_POINT = (r'(?:' + _MONTH_WORD + r'\s*,?\s*' + _YEAR + r'|(?:0?[1-9]|1[0-2])\s*[/.]\s*' + _YEAR
          + r'|' + _YEAR + r'\s*-\s*(?:0[1-9]|1[0-2])(?!\d)|' + _YEAR + r')')
_CURRENT = r'(?:present|current|currently|now|to date|date|ongoing)'
DATE_RANGE = re.compile(r'(?P<start>' + _POINT + r')\s*(?:-|–|—|to|until|till)\s*(?P<end>' + _POINT + r'|'
                        + _CURRENT + r')', re.IGNORECASE)
SINGLE_YEAR = re.compile(r'(?<!\d)(' + _YEAR + r')(?!\d)')

QUALIFICATION_WORDS = re.compile(
    r'\b(bachelor|bsc|b\.sc|ba|b\.a|bcom|b\.com|bed|b\.ed|master|msc|m\.sc|mba|ma|phd|doctorate|diploma|'
    r'higher diploma|certificate|degree|kcse|kcpe|k\.c\.s\.e|k\.c\.p\.e|cpa|acca|cifa|cpa-k|cpa\(k\))\b',
    re.IGNORECASE)
INSTITUTION_WORDS = re.compile(
    r'\b(university|college|institute|school|polytechnic|academy|kmtc|tvet|kasneb|campus)\b', re.IGNORECASE)


def _month(point, end=False):
    """YYYY-MM for a date point, and whether the month was assumed (year only)."""
    point = point.strip().lower()
    match = re.fullmatch(r'(' + _MONTH_WORD + r')\s*,?\s*(' + _YEAR + r')', point)
    if match:
        return f'{match.group(2)}-{_MONTHS[match.group(1).rstrip(".")]:02d}', False
    match = re.fullmatch(r'(0?[1-9]|1[0-2])\s*[/.]\s*(' + _YEAR + r')', point)
    if match:
        return f'{match.group(2)}-{int(match.group(1)):02d}', False
    match = re.fullmatch(r'(' + _YEAR + r')\s*-\s*(0[1-9]|1[0-2])', point)
    if match:
        return f'{match.group(1)}-{match.group(2)}', False
    # Year only: the month is a placeholder the seeker must confirm (flagged for review).
    return (f'{point}-12' if end else f'{point}-01'), True


def _is_bullet(line):
    return line[:1] in _BULLETS + '-*–'


def _strip_bullet(line):
    return line.lstrip(_BULLETS + '-*– ').strip()


def _heading_key(line):
    if len(line) > 40 or _is_bullet(line):
        return None
    normalised = re.sub(r'[^a-z& ]', '', line.lower().replace('&', ' and ')).strip()
    normalised = re.sub(r'\s+', ' ', normalised)
    return _HEADING_LOOKUP.get(normalised)


def _sections(lines):
    sections, current = {'header': []}, 'header'
    for line in lines:
        key = _heading_key(line)
        if key:
            current = key
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _truncate(value, limit):
    return value[:limit].strip()


def _split_parts(text):
    """Split 'Title | Org, City' style headers into meaningful parts."""
    text = re.sub(r'\s+at\s+', ' | ', text, count=1, flags=re.IGNORECASE)
    parts = re.split(r'\s*(?:\||–|—|\s-\s|,)\s*', text)
    return [part.strip(' .:') for part in parts if part and part.strip(' .:')]


class _Proposal:
    def __init__(self):
        self.review = []
        self.warnings = []


def _contact(header_lines, text, proposal):
    contact = {'name': '', 'email': '', 'phone': '', 'location': ''}
    email = EMAIL.search(text)
    if email:
        contact['email'] = email.group(0)[:254]
    phone = PHONE.search(text)
    if phone:
        contact['phone'] = '+254' + ''.join(phone.groups())
    for line in header_lines[:6]:
        candidate = line.strip()
        if EMAIL.search(candidate) or PHONE.search(candidate) or re.search(r'\d', candidate):
            continue
        words = candidate.split()
        if 2 <= len(words) <= 5 and all(re.fullmatch(r"[A-Za-z][A-Za-z.'-]*", word) for word in words):
            if _heading_key(candidate) is None:
                contact['name'] = candidate.title() if candidate.isupper() else candidate
                break
    if not contact['name']:
        proposal.review.append('contact.name')
    for line in header_lines[:10]:
        place = _PLACE_PATTERN.search(line)
        if place:
            segment = next((part for part in re.split(r'[|•·,;]', line) if place.group(1).lower() in part.lower()),
                           place.group(1))
            segment = EMAIL.sub('', PHONE.sub('', segment)).strip(' -:')
            location = segment if len(segment) <= 60 else place.group(1)
            if 'kenya' in line.lower() and 'kenya' not in location.lower():
                location = f'{location}, Kenya'
            contact['location'] = location[:255]
            break
    if not contact['location']:
        proposal.review.append('contact.location')
    return contact


def _headline(header_lines, contact, proposal):
    for line in header_lines[1:6]:
        if line == contact['name'] or EMAIL.search(line) or PHONE.search(line) or URL.search(line):
            continue
        if _PLACE_PATTERN.search(line) and len(line.split()) <= 4:
            continue
        if 1 <= len(line.split()) <= 12 and not re.search(r'\d{3,}', line):
            proposal.review.append('headline')
            return _truncate(line.strip(' |'), 255)
    return ''


def _skills(section_lines, text):
    raw = []
    for line in section_lines:
        line = _strip_bullet(line)
        line = re.sub(r'^[A-Za-z ]{2,30}:\s*', '', line)  # "Software: Excel, Sage"
        raw.extend(re.split(r'\s*(?:,|;|\||•|·|/(?!\w*\.)|\band\b)\s*', line))
    skills = []
    for item in raw:
        item = re.sub(r'^(?:proficient|skilled|experienced|competent)\s+(?:in|with)\s+', '', item, flags=re.IGNORECASE)
        if len(item.split()) > 6:
            continue
        name = skill_dictionary.normalise(item)
        if name and name.lower() not in {skill.lower() for skill in skills}:
            skills.append(name)
    for name in skill_dictionary.find_skills(text):
        if name.lower() not in {skill.lower() for skill in skills}:
            skills.append(name)
    return skills[:50]


def _dated_blocks(lines, single_years=False):
    """Split a section into entries, each anchored on a date-range line.

    Education often lists one year per qualification (KCSE 2010), so it may also anchor
    on single years; work history may not, where years appear inside descriptions.
    """
    anchors = [index for index, line in enumerate(lines)
               if DATE_RANGE.search(line)
               or ((single_years or not any(map(DATE_RANGE.search, lines)))
                   and SINGLE_YEAR.search(line) and not _is_bullet(line) and len(line.split()) <= 15)]
    blocks, previous_end = [], 0
    for position, anchor in enumerate(anchors):
        start = anchor
        # Up to two short, non-bullet lines just above the date belong to this entry.
        while start > previous_end and anchor - start < 2:
            above = lines[start - 1]
            if _is_bullet(above) or len(above.split()) > 12 or DATE_RANGE.search(above):
                break
            start -= 1
        if blocks:
            blocks[-1]['body'] = lines[blocks[-1]['body_start']:start]
        blocks.append({'head': lines[start:anchor + 1], 'body_start': anchor + 1, 'body': []})
        previous_end = anchor + 1
    if blocks:
        blocks[-1]['body'] = lines[blocks[-1]['body_start']:]
    return blocks


def _dates(head_text, proposal, path):
    match = DATE_RANGE.search(head_text)
    result = {'start': '', 'end': '', 'current': False}
    if match:
        result['start'], assumed_start = _month(match.group('start'))
        if re.fullmatch(_CURRENT, match.group('end').strip(), re.IGNORECASE):
            result['current'], assumed_end = True, False
        else:
            result['end'], assumed_end = _month(match.group('end'), end=True)
        if assumed_start:
            proposal.review.append(path + '.start')
        if assumed_end:
            proposal.review.append(path + '.end')
        return result, head_text[:match.start()] + ' ' + head_text[match.end():]
    year = SINGLE_YEAR.search(head_text)
    if year:
        result['end'], _ = _month(year.group(1), end=True)
        proposal.review.append(path + '.end')
        return result, head_text[:year.start()] + ' ' + head_text[year.end():]
    return result, head_text


def _body(lines):
    achievements, description = [], []
    for line in lines:
        if _is_bullet(line) and len(achievements) < 10:
            achievements.append(_truncate(_strip_bullet(line), 500))
        else:
            description.append(_strip_bullet(line))
    return achievements, _truncate(' '.join(description), 2000)


def _valid(serializer_class, row, proposal, label):
    serializer = serializer_class(data=row)
    if serializer.is_valid():
        return True
    proposal.warnings.append(f'Skipped one {label} entry that could not be read reliably.')
    return False


def _employment(lines, proposal):
    entries = []
    for block in _dated_blocks(lines)[:20]:
        entry_id = str(uuid.uuid4())
        path = f'employment.{entry_id}'
        dates, rest = _dates(' | '.join(block['head']), proposal, path)
        parts = _split_parts(_PLACE_PATTERN.sub('', rest))
        title = parts[0] if parts else ''
        organisation = parts[1] if len(parts) > 1 else ''
        if not organisation:
            proposal.review.append(path + '.organisation')
        achievements, description = _body(block['body'])
        row = {'id': entry_id, 'title': _truncate(title, 255), 'organisation': _truncate(organisation, 255),
               'description': description, 'achievements': achievements, **dates}
        if row['title'] and _valid(Employment, row, proposal, 'work experience'):
            entries.append(row)
    return entries


def _education(lines, proposal):
    entries = []
    for block in _dated_blocks(lines, single_years=True)[:15]:
        entry_id = str(uuid.uuid4())
        path = f'education.{entry_id}'
        dates, rest = _dates(' | '.join(block['head']), proposal, path)
        parts = _split_parts(rest)
        institution = next((part for part in parts if INSTITUTION_WORDS.search(part)), '')
        qualification = next((part for part in parts if part != institution and QUALIFICATION_WORDS.search(part)),
                             next((part for part in parts if part != institution), ''))
        if not institution:
            institution = next((part for part in parts if part != qualification), '')
            proposal.review.append(path + '.institution')
        _, description = _body(block['body'])
        row = {'id': entry_id, 'qualification': _truncate(qualification, 255),
               'institution': _truncate(institution, 255), 'description': description, **dates}
        if row['qualification'] and row['institution'] and _valid(Education, row, proposal, 'education'):
            entries.append(row)
    return entries


def _certifications(lines, proposal):
    entries = []
    for line in lines[:20]:
        line = _strip_bullet(line)
        year = SINGLE_YEAR.search(line)
        issued = ''
        if year:
            issued, _ = _month(year.group(1))
            line = (line[:year.start()] + line[year.end():]).strip(' ,-–|()')
        parts = _split_parts(re.sub(r'\s+by\s+', ' | ', line, flags=re.IGNORECASE))
        if not parts:
            continue
        entry_id = str(uuid.uuid4())
        row = {'id': entry_id, 'name': _truncate(parts[0], 255),
               'issuer': _truncate(parts[1] if len(parts) > 1 else '', 255), 'issued': issued, 'expiry': ''}
        if issued:
            proposal.review.append(f'certifications.{entry_id}.issued')
        if not row['issuer']:
            proposal.review.append(f'certifications.{entry_id}.issuer')
        if _valid(Certification, row, proposal, 'certification'):
            entries.append(row)
    return entries


def _projects(lines, proposal):
    entries = []
    for line in lines:
        if not _is_bullet(line) and len(line.split()) > 12:
            continue  # description prose, not a project title
        line = _strip_bullet(line)
        url = URL.search(line)
        name = URL.sub('', line).strip(' -–|:')
        if not name:
            continue
        row = {'id': str(uuid.uuid4()), 'name': _truncate(name, 255), 'organisation': '',
               'url': url.group(0)[:2048] if url else ''}
        if _valid(Project, row, proposal, 'project'):
            entries.append(row)
        if len(entries) == 20:
            break
    return entries


def parse_cv(text):
    """Map CV text onto the CV builder schema.

    Returns {'content': validated CVContent, 'review': [field paths to double-check],
    'warnings': [plain-language notes]}.
    """
    proposal = _Proposal()
    lines = text.split('\n')
    sections = _sections(lines)
    header = sections.get('header', [])
    contact = _contact(header, text, proposal)
    summary_lines = sections.get('summary', [])
    content = {
        'schema_version': 1,
        'contact': contact,
        'headline': _headline(header, contact, proposal),
        'summary': _truncate(' '.join(_strip_bullet(line) for line in summary_lines), 3000),
        'skills': _skills(sections.get('skills', []), text),
        'employment': _employment(sections.get('employment', []), proposal),
        'education': _education(sections.get('education', []), proposal),
        'certifications': _certifications(sections.get('certifications', []), proposal),
        'projects': _projects(sections.get('projects', []), proposal),
    }
    if len(sections) == 1:
        proposal.warnings.append('No section headings were recognised; please fill in your details.')
    try:
        validated = validate_content(content)
    except serializers.ValidationError:
        # Defensive: never return something the builder would reject. Keep the safe core.
        proposal.warnings.append('Some details could not be read reliably and were left out.')
        validated = validate_content({'schema_version': 1, 'contact': {'name': '', 'email': '', 'phone': '',
                                                                       'location': ''},
                                      'skills': [s for s in content['skills'] if len(s) <= 100][:50]})
    return {'content': validated, 'review': sorted(set(proposal.review)), 'warnings': proposal.warnings}
