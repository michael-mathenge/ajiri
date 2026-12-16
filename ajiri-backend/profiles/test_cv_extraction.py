from django.test import SimpleTestCase

from . import skill_dictionary
from .cv_extraction import MAX_TEXT_CHARS, ExtractionError, extract_text, parse_cv
from .cv_validation import validate_content
from .upload_fixtures import doc_bytes, pdf_bytes, text_docx_bytes, text_pdf_bytes

SAMPLE = [
    'JANE WANJIKU MWANGI', 'Senior Accountant',
    'Nairobi, Kenya | jane.mwangi@example.com | 0712 345 678',
    'PROFESSIONAL SUMMARY', 'CPA-K accountant with 7 years in audit and financial reporting.',
    'WORK EXPERIENCE', 'Senior Accountant', 'Acme Holdings Ltd, Nairobi', 'Jan 2020 - Present',
    '- Prepared monthly IFRS financial statements', '- Led payroll for 300 staff using Sage',
    'Accountant | Beta Traders | 03/2016 - 12/2019', 'Handled accounts payable and bank reconciliations.',
    'EDUCATION', 'Bachelor of Commerce (Accounting), University of Nairobi, 2011 - 2015',
    'KCSE, Alliance High School, 2010',
    'SKILLS', 'MS Excel, QuickBooks, Taxation; Budgeting | KRA iTax',
    'CERTIFICATIONS', 'CPA (K) - KASNEB, 2016',
    'REFERENCES', 'Available on request',
]


class ExtractTextTests(SimpleTestCase):
    def test_pdf_text_layer_is_read(self):
        text = extract_text(text_pdf_bytes(SAMPLE), '.pdf')
        self.assertIn('JANE WANJIKU MWANGI', text)
        self.assertIn('Jan 2020 - Present', text)

    def test_docx_paragraphs_and_tables_are_read(self):
        data = text_docx_bytes(['Peter Otieno', 'Driver', 'Kisumu', 'SKILLS'],
                               table_rows=[('Driving', 'First Aid'), ('Customer care', 'Kiswahili')])
        text = extract_text(data, '.docx')
        for expected in ('Peter Otieno', 'Driving', 'First Aid', 'Kiswahili'):
            self.assertIn(expected, text)

    def test_pdf_without_a_text_layer_is_reported_not_guessed(self):
        with self.assertRaises(ExtractionError) as caught:
            extract_text(text_pdf_bytes([]), '.pdf')
        self.assertEqual(caught.exception.code, 'no_text')

    def test_broken_pdf_is_unreadable_or_empty(self):
        with self.assertRaises(ExtractionError) as caught:
            extract_text(pdf_bytes(), '.pdf')
        self.assertIn(caught.exception.code, {'unreadable', 'no_text'})

    def test_legacy_doc_is_not_extracted(self):
        with self.assertRaises(ExtractionError) as caught:
            extract_text(doc_bytes(), '.doc')
        self.assertEqual(caught.exception.code, 'unsupported_type')

    def test_text_is_bounded_and_control_characters_removed(self):
        text = extract_text(text_docx_bytes(['Lorem ipsum dolor sit amet ' * 40] * 400), '.docx')
        self.assertLessEqual(len(text), MAX_TEXT_CHARS)
        text = extract_text(text_pdf_bytes(['Name\x07 Here', 'Some readable CV text here']), '.pdf')
        self.assertIn('Name Here', text)
        self.assertNotIn('\x07', text)


class ParseCVTests(SimpleTestCase):
    def parse(self, lines):
        return parse_cv('\n'.join(lines))

    def test_sample_cv_maps_to_builder_fields(self):
        result = parse_cv(extract_text(text_pdf_bytes(SAMPLE), '.pdf'))
        content = result['content']
        self.assertEqual(content['contact'], {
            'name': 'Jane Wanjiku Mwangi', 'email': 'jane.mwangi@example.com',
            'phone': '+254712345678', 'location': 'Nairobi, Kenya'})
        self.assertEqual(content['headline'], 'Senior Accountant')
        self.assertIn('financial reporting', content['summary'])
        first, second = content['employment']
        self.assertEqual((first['title'], first['organisation'], first['start'], first['current']),
                         ('Senior Accountant', 'Acme Holdings Ltd', '2020-01', True))
        self.assertEqual(first['achievements'][1], 'Led payroll for 300 staff using Sage')
        self.assertEqual((second['title'], second['organisation'], second['start'], second['end']),
                         ('Accountant', 'Beta Traders', '2016-03', '2019-12'))
        degree, school = content['education']
        self.assertEqual((degree['qualification'], degree['institution']),
                         ('Bachelor of Commerce (Accounting)', 'University of Nairobi'))
        self.assertEqual((school['qualification'], school['institution'], school['end']),
                         ('KCSE', 'Alliance High School', '2010-12'))
        self.assertEqual(content['certifications'][0]['name'], 'CPA (K)')
        self.assertEqual(content['certifications'][0]['issuer'], 'KASNEB')
        for skill in ('Microsoft Excel', 'QuickBooks', 'KRA iTax', 'IFRS', 'Payroll'):
            self.assertIn(skill, content['skills'])
        self.assertNotIn('Available on request', str(content))

    def test_year_only_dates_are_flagged_for_review(self):
        result = self.parse(['Ann Njeri', 'EDUCATION', 'Diploma in Nursing, KMTC Nakuru, 2014 - 2017'])
        entry = result['content']['education'][0]
        self.assertEqual((entry['start'], entry['end']), ('2014-01', '2017-12'))
        self.assertIn(f"education.{entry['id']}.start", result['review'])
        self.assertIn(f"education.{entry['id']}.end", result['review'])

    def test_title_at_organisation_and_long_month_names(self):
        result = self.parse(['Brian Kiprop', 'EXPERIENCE',
                             'Software Developer at Safaricom PLC, June 2019 – May 2021',
                             '• Built REST APIs in Django'])
        job = result['content']['employment'][0]
        self.assertEqual((job['title'], job['organisation'], job['start'], job['end']),
                         ('Software Developer', 'Safaricom PLC', '2019-06', '2021-05'))
        self.assertEqual(job['achievements'], ['Built REST APIs in Django'])

    def test_kenyan_phone_formats(self):
        for raw in ('+254 722 000 111', '254722000111', '0722-000-111', '0110 222 333'):
            phone = self.parse(['Sam Mutua', raw])['content']['contact']['phone']
            self.assertTrue(phone.startswith('+254') and len(phone) == 13, (raw, phone))

    def test_unrecognised_layout_warns_and_keeps_what_is_certain(self):
        result = self.parse(['Mary Achieng', 'mary@example.com', 'I like working with people.'])
        self.assertEqual(result['content']['contact']['email'], 'mary@example.com')
        self.assertEqual(result['content']['employment'], [])
        self.assertTrue(result['warnings'])

    def test_missing_name_and_location_are_flagged(self):
        result = self.parse(['curriculum vitae 2024', 'SKILLS', 'Excel'])
        self.assertIn('contact.name', result['review'])
        self.assertIn('contact.location', result['review'])

    def test_markup_is_kept_as_literal_text_and_output_always_validates(self):
        hostile = ['<script>alert(1)</script> Name', 'EXPERIENCE', '{{7*7}} | ${x} | 2020 - 2021',
                   'SKILLS', 'a' * 300 + ', <b>Python</b>, ' + 'x, ' * 80, 'PROJECTS',
                   'http://example.com/only-a-link', 'Portfolio site https://example.com/p']
        content = self.parse(hostile)['content']
        self.assertEqual(validate_content(content), content)
        self.assertLessEqual(len(content['skills']), 50)
        self.assertTrue(all(len(skill) <= 100 for skill in content['skills']))
        self.assertEqual(content['projects'][0]['url'], 'https://example.com/p')

    def test_invalid_date_order_drops_entry_with_warning(self):
        result = self.parse(['Tom Were', 'EXPERIENCE', 'Clerk | County Office | 2021 - 2019'])
        self.assertEqual(result['content']['employment'], [])
        self.assertTrue(any('work experience' in warning for warning in result['warnings']))


class SkillDictionaryTests(SimpleTestCase):
    def test_aliases_map_to_canonical_names(self):
        self.assertEqual(skill_dictionary.normalise('ms excel'), 'Microsoft Excel')
        self.assertEqual(skill_dictionary.normalise(' Swahili. '), 'Kiswahili')
        self.assertEqual(skill_dictionary.canonical('reactjs'), 'React')

    def test_unknown_skills_are_kept_but_bounded(self):
        self.assertEqual(skill_dictionary.normalise('Beekeeping'), 'Beekeeping')
        self.assertEqual(skill_dictionary.normalise('x' * 101), '')
        self.assertEqual(skill_dictionary.normalise('1234'), '')

    def test_free_text_avoids_common_word_false_positives(self):
        found = skill_dictionary.find_skills('A go-getter with a good word for every node, fluent in C# and C++.')
        self.assertEqual(found, ['C#', 'C++'])

    def test_free_text_order_follows_first_mention(self):
        self.assertEqual(skill_dictionary.find_skills('Used Power BI, then Python and PostgreSQL.'),
                         ['Power BI', 'Python', 'PostgreSQL'])
