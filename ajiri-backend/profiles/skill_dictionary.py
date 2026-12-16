"""Shared skill vocabulary for CV import and vacancy ingestion.

One vocabulary on both sides keeps matching honest: a CV that says "MS Excel"
and a vacancy that says "Excel" must land on the same Skill name, or the match
score silently drops. Pure functions only: no database, no network.
see docs/CONCEPTS.md#skill-dictionary
"""
import re

# Canonical names, as stored in profiles.Skill. Curated for the Kenyan job market;
# extend here (with a test) rather than inventing names at call sites.
CANONICAL = (
    # Office and business software
    'Microsoft Excel', 'Microsoft Word', 'Microsoft PowerPoint', 'Microsoft Office',
    'Google Workspace', 'QuickBooks', 'Sage', 'SAP', 'Tally', 'Xero', 'Odoo',
    'KRA iTax', 'Power BI', 'Tableau',
    # Finance and accounting
    'Accounting', 'Bookkeeping', 'Auditing', 'Financial Reporting', 'Budgeting',
    'Payroll', 'Taxation', 'Accounts Payable', 'Accounts Receivable',
    'Bank Reconciliation', 'Credit Analysis', 'Financial Analysis', 'IFRS',
    'Procurement', 'Inventory Management', 'Risk Management', 'Compliance',
    # Sales, marketing and customer work
    'Sales', 'Business Development', 'Customer Service', 'Marketing',
    'Digital Marketing', 'Social Media Marketing', 'Content Writing', 'SEO',
    'Branding', 'Market Research', 'Public Relations', 'Negotiation',
    'Account Management', 'Telemarketing', 'Merchandising',
    # Management and office
    'Project Management', 'Operations Management', 'Office Administration',
    'Data Entry', 'Records Management', 'Human Resources', 'Recruitment',
    'Training', 'Team Leadership', 'Strategic Planning', 'Report Writing',
    'Monitoring and Evaluation', 'Grant Writing', 'Supply Chain Management',
    'Logistics', 'Fleet Management', 'Warehouse Management', 'Customs Clearance',
    # Technology
    'Python', 'JavaScript', 'TypeScript', 'Java', 'C#', 'C++', 'PHP', 'Go', 'Kotlin',
    'Swift', 'SQL', 'PostgreSQL', 'MySQL', 'MongoDB', 'HTML', 'CSS', 'React',
    'Angular', 'Vue.js', 'Node.js', 'Django', 'Flask', 'Laravel', 'Spring Boot',
    'Android Development', 'iOS Development', 'REST APIs', 'Git', 'Docker',
    'Kubernetes', 'Linux', 'AWS', 'Microsoft Azure', 'Google Cloud',
    'DevOps', 'Networking', 'Cybersecurity', 'IT Support', 'Data Analysis',
    'Machine Learning', 'Excel VBA', 'UI/UX Design', 'Graphic Design',
    'Adobe Photoshop', 'Adobe Illustrator', 'Video Editing', 'Web Development',
    # Health, education, field and trade work
    'Nursing', 'Patient Care', 'Pharmacy', 'Clinical Medicine', 'Laboratory Testing',
    'Public Health', 'Nutrition', 'First Aid', 'Teaching', 'Curriculum Development',
    'Early Childhood Education', 'Agronomy', 'Agriculture', 'Livestock Management',
    'Civil Engineering', 'Electrical Installation', 'Plumbing', 'Welding',
    'AutoCAD', 'Quantity Surveying', 'Surveying', 'Mechanical Engineering',
    'Driving', 'Security Management', 'Hospitality', 'Food and Beverage Service',
    'Housekeeping', 'Cooking', 'Customer Relationship Management',
    # Languages
    'English', 'Kiswahili', 'French', 'Arabic', 'German', 'Mandarin',
)

# Lower-case alias -> canonical name. Only unambiguous aliases belong here.
ALIASES = {
    'excel': 'Microsoft Excel', 'ms excel': 'Microsoft Excel', 'advanced excel': 'Microsoft Excel',
    'word': 'Microsoft Word', 'ms word': 'Microsoft Word',
    'powerpoint': 'Microsoft PowerPoint', 'ms powerpoint': 'Microsoft PowerPoint',
    'ms office': 'Microsoft Office', 'microsoft office suite': 'Microsoft Office',
    'g suite': 'Google Workspace', 'gsuite': 'Google Workspace',
    'quickbooks online': 'QuickBooks', 'sage pastel': 'Sage', 'pastel': 'Sage',
    'itax': 'KRA iTax', 'kra itax': 'KRA iTax', 'powerbi': 'Power BI',
    'book keeping': 'Bookkeeping', 'audit': 'Auditing', 'tax': 'Taxation',
    'accounts payables': 'Accounts Payable', 'accounts receivables': 'Accounts Receivable',
    'reconciliation': 'Bank Reconciliation', 'bank reconciliations': 'Bank Reconciliation',
    'purchasing': 'Procurement', 'stock management': 'Inventory Management',
    'stock control': 'Inventory Management',
    'customer care': 'Customer Service', 'customer support': 'Customer Service',
    'crm': 'Customer Relationship Management',
    'social media': 'Social Media Marketing', 'search engine optimization': 'SEO',
    'search engine optimisation': 'SEO', 'copywriting': 'Content Writing',
    'pr': 'Public Relations', 'administration': 'Office Administration',
    'hr': 'Human Resources', 'human resource management': 'Human Resources',
    'talent acquisition': 'Recruitment', 'leadership': 'Team Leadership',
    'm&e': 'Monitoring and Evaluation', 'm & e': 'Monitoring and Evaluation',
    'monitoring & evaluation': 'Monitoring and Evaluation',
    'supply chain': 'Supply Chain Management', 'scm': 'Supply Chain Management',
    'js': 'JavaScript', 'ts': 'TypeScript', 'golang': 'Go', 'c sharp': 'C#',
    'postgres': 'PostgreSQL', 'reactjs': 'React', 'react.js': 'React',
    'vue': 'Vue.js', 'vuejs': 'Vue.js', 'nodejs': 'Node.js', 'node': 'Node.js',
    'rest': 'REST APIs', 'rest api': 'REST APIs', 'restful apis': 'REST APIs',
    'github': 'Git', 'amazon web services': 'AWS', 'azure': 'Microsoft Azure',
    'gcp': 'Google Cloud', 'computer networking': 'Networking',
    'information security': 'Cybersecurity', 'technical support': 'IT Support',
    'help desk': 'IT Support', 'helpdesk': 'IT Support', 'data analytics': 'Data Analysis',
    'ml': 'Machine Learning', 'vba': 'Excel VBA', 'ui/ux': 'UI/UX Design',
    'ux design': 'UI/UX Design', 'ui design': 'UI/UX Design', 'photoshop': 'Adobe Photoshop',
    'illustrator': 'Adobe Illustrator', 'web design': 'Web Development',
    'nurse': 'Nursing', 'lab testing': 'Laboratory Testing', 'teacher': 'Teaching',
    'ecde': 'Early Childhood Education', 'farming': 'Agriculture',
    'electrical wiring': 'Electrical Installation', 'auto cad': 'AutoCAD',
    'driving licence': 'Driving', "driver's licence": 'Driving', 'driving license': 'Driving',
    'swahili': 'Kiswahili', 'chinese': 'Mandarin', 'catering': 'Cooking',
}

_BY_LOWER = {name.lower(): name for name in CANONICAL}
_BY_LOWER.update(ALIASES)
MAX_SKILL_LENGTH = 100


def _clean(value):
    return re.sub(r'\s+', ' ', str(value)).strip(' \t.,;:-–—•*')


def canonical(value):
    """Return the canonical name for a known skill or alias, else None."""
    return _BY_LOWER.get(_clean(value).lower())


def normalise(value):
    """Canonical name when known; otherwise the cleaned text itself, or '' if unusable.

    Unknown skills are kept (a seeker's niche skill is still theirs), but trimmed and
    bounded so they fit profiles.Skill.name.
    """
    cleaned = _clean(value)
    if not cleaned or len(cleaned) > MAX_SKILL_LENGTH or not re.search(r'[A-Za-z]', cleaned):
        return ''
    return canonical(cleaned) or cleaned


def _pattern(term):
    # Word boundaries that also respect symbols such as C#, C++ and Node.js.
    return re.compile(r'(?<![A-Za-z0-9+#])' + re.escape(term) + r'(?![A-Za-z0-9+#])', re.IGNORECASE)


# Short or common-word aliases would create false positives in free text
# ("go", "word", "node", "pr"); they are only accepted inside a Skills list.
_FREE_TEXT_EXCLUDED = {'go', 'word', 'node', 'pr', 'js', 'ts', 'rest', 'tax', 'audit', 'excel',
                       'hr', 'ml', 'nurse', 'teacher', 'english', 'sales', 'driving'}
_FREE_TEXT_TERMS = sorted(
    ((term, name) for term, name in _BY_LOWER.items() if term not in _FREE_TEXT_EXCLUDED),
    key=lambda item: -len(item[0]),
)
_FREE_TEXT_PATTERNS = [(_pattern(term), name) for term, name in _FREE_TEXT_TERMS]


def find_skills(text, limit=50):
    """Canonical skills mentioned in free text, in order of first appearance."""
    found = {}
    for pattern, name in _FREE_TEXT_PATTERNS:
        match = pattern.search(text or '')
        if match and name not in found:
            found[name] = match.start()
    return [name for name, _ in sorted(found.items(), key=lambda item: item[1])][:limit]
