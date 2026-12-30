"""Every link between the files of this repository leads somewhere, and every App is in the README."""
from pathlib import Path
import re
import unittest

REPO = Path(__file__).resolve().parents[1]
PAGES = [page for page in REPO.rglob('*.md') if '.git' not in page.parts]


def anchors(page):
    headings = re.findall(r'^#+ (.+)$', page.read_text(), re.M)
    return {re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-') for heading in headings}


class LinkTests(unittest.TestCase):
    def test_every_local_link_has_its_target(self):
        for page in PAGES:
            for target in re.findall(r'\]\(([^)\s]+)\)', page.read_text()):
                if re.match(r'[a-z]+:', target):
                    continue
                path, _, anchor = target.partition('#')
                with self.subTest(page=str(page.relative_to(REPO)), target=target):
                    found = (page.parent / path).resolve() if path else page
                    self.assertTrue(found.exists())
                    if anchor:
                        self.assertIn(anchor, anchors(found))

    def test_every_app_is_in_the_readme(self):
        readme = (REPO / 'README.md').read_text()
        for guide in REPO.glob('images/*/UREMOT.md'):
            self.assertIn(f'(images/{guide.parent.name})', readme)


if __name__ == '__main__':
    unittest.main()
