import unittest
from html.parser import HTMLParser
from pathlib import Path

class LayoutParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.section = None
        self.ids = {}
        self.pages = set()
        self.buttons = set()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'section' and 'page' in a.get('class', '').split():
            self.section = a['id']
            self.pages.add(self.section)
        if 'id' in a:
            self.ids.setdefault(a['id'], []).append(self.section)
        if tag == 'button' and a.get('data-page'):
            self.buttons.add(a['data-page'])
    def handle_endtag(self, tag):
        if tag == 'section':
            self.section = None

class Navigation0923(unittest.TestCase):
    def setUp(self):
        self.html = (Path(__file__).resolve().parents[1] / 'web/index.html').read_text(encoding='utf-8')
        self.layout = LayoutParser()
        self.layout.feed(self.html)

    def test_sidebar_matches_every_page(self):
        self.assertEqual(self.layout.buttons, self.layout.pages)
        self.assertIn('updates', self.layout.pages)
        self.assertIn("function openFarmUpdates(){navigate('updates')", self.html)

    def test_admin_controls_live_on_their_own_pages(self):
        for name in ('farmUpdateSender', 'farmUpdatePublish', 'farmUpdateZip', 'farmUpdateVersion',
                     'officialUpdateStatus', 'farmUpdateVersions', 'localUpdateAction'):
            self.assertEqual(self.layout.ids[name], ['updates'], name)
        self.assertEqual(self.layout.ids['workerHardwareResult'], ['settings'])
        self.assertEqual(self.layout.ids['sharedModelsRoot'], ['models'])
        self.assertEqual(self.layout.ids['jobTarget'], ['sender'])
        self.assertEqual(self.layout.ids['jobRows'], ['jobs'])
        self.assertEqual(self.layout.ids['farmUpdateNotice'], ['worker'])

    def test_unique_dom_ids_and_role_guard(self):
        duplicates = [i for i, pages in self.layout.ids.items() if len(pages) > 1]
        self.assertEqual(duplicates, [])
        self.assertIn("$('farmUpdatePublish').style.display=['sender','solo'].includes", self.html)
        self.assertIn("aria-current", self.html)

if __name__ == '__main__':
    unittest.main()
