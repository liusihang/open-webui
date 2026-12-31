import unittest

from tools.search.gpt_web_search import Tools


class SearchEvidenceTests(unittest.TestCase):
    def test_find_keeps_late_lines_in_both_pages_and_ui_citations(self):
        pages = [
            f'Page {i} (https://example.org/{i})\nciteturn0view{i} [wordlim: 200]\n'
            + 'L1: navigation\n' * 600 + f'L700: {"x" * 5000}needle-{i}\n'
            for i in range(2)
        ]
        commands = {'find': [{'pattern': 'NEEDLE'}], 'response_length': 'short'}
        parsed = Tools()._parse({'output': '\n'.join(pages)}, 3, commands)
        self.assertTrue(parsed['truncated'])
        self.assertLessEqual(len(parsed['content']), 4000)
        self.assertEqual(len(parsed['citation_sources']), 2)
        for i in range(2):
            self.assertIn(f'needle-{i}', parsed['content'])
            self.assertIn(f'turn0view{i}', parsed['content'])
            self.assertEqual(parsed['content'].count(f'https://example.org/{i}'), 1)

    def test_budgets_and_admin_cap(self):
        tool = Tools()
        for size, limit in [('short', 4000), ('medium', 8000), ('long', 16000)]:
            commands = {'open': [{'ref_id': 'turn0search0'}], 'response_length': size}
            self.assertEqual(len(tool._parse({'output': 'x' * 20000}, 3, commands)['content']), limit)
        tool.valves.MAX_OUTPUT_CHARS = 1200
        self.assertEqual(len(tool._parse({'output': 'x' * 20000}, 3, commands)['content']), 1200)

    def test_later_search_sources_keep_their_own_refs(self):
        output = 'Page (https://example.org/)\nciteturn0search0\n' + 'x' * 12000
        output += '\nNext (https://example.org/b)\nciteturn0search1\nsecond source'
        parsed = Tools()._parse({'output': output}, 2, {'search_query': [{'q': 'sample'}]})
        self.assertLessEqual(len(parsed['content']), 8000)
        self.assertIn('turn0search1', parsed['content'])
        self.assertIn('second source', parsed['content'])
