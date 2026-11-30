"""Reject invalid AI output before it can replace the current news page."""
import copy
import datetime as dt
import importlib.util
from pathlib import Path
import unittest
import os
import subprocess
import sys
import tempfile
import yaml

spec = importlib.util.spec_from_file_location('mb_news', Path(__file__).resolve().parents[1] / 'scripts/build-mb-news.py')
news = importlib.util.module_from_spec(spec)
spec.loader.exec_module(news)


class NewsTests(unittest.TestCase):
    def setUp(self):
        self.today = dt.date(2026, 11, 30)
        self.evidence = 'The council announced a new Murray Bridge community event for residents to attend this weekend.'
        self.payload = {'articles': [{'title': 'Community event announced', 'date': '2026-11-29',
            'url': 'https://www.murraybridge.sa.gov.au/council/latest-news/event',
            'section': 'Council', 'summary': 'Council announced a community event for residents.',
            'evidence': self.evidence, 'localityEvidence': self.evidence}]}
        original = self.payload['articles'][0]
        for index in range(1, 4):
            item = copy.deepcopy(original)
            item['url'] = f'https://murraybridge.news/local-story-{index}'
            item['title'] = f'Local story {index}'
            item['section'] = 'Community and Events'
            self.payload['articles'].append(item)

    def validate(self, payload):
        return news.validate(payload, self.today, lambda url: self.evidence)

    def test_evidence_tolerates_punctuation_but_not_changed_facts(self):
        self.assertTrue(news.evidence_matches(
            'The competition is open to eligible properties within the Rural City of Murray Bridge.',
            'The competition is open to eligible properties within the Rural City of Murray Bridge, with one nomination permitted.'))
        self.assertTrue(news.evidence_matches('An 18-year-old man from Murray Bridge was reported',
            'An 18-year-old man from Murray Bridge, was reported'))
        self.assertFalse(news.evidence_matches('The result was 0.179', 'The result was 0.079'))
        self.assertFalse(news.evidence_matches('Police confirmed theft', 'Police have not confirmed theft'))
        self.assertFalse(news.evidence_matches('Murray Bridge', 'Murray Bridgeland'))

    def test_valid_digest_matches_page_structure(self):
        page = news.render(self.validate(self.payload), dt.datetime(2026, 11, 30, tzinfo=dt.timezone.utc))
        self.assertTrue(page.startswith('---\ntitle: "Murray Bridge news"\ntoc: true\n---'))
        self.assertIn('## Council', page)
        self.assertIn('[News](news.qmd)', page)
        self.assertNotIn(self.evidence, page)

    def test_rejects_missing_stale_future_duplicate_or_unverified_news(self):
        invalid = [{'articles': []}]
        for key, value in [('date', '2026-12-01'), ('date', '2026-09-01'),
                           ('url', 'https://example.com/story'), ('section', 'Invented'),
                           ('summary', 'word ' * 46),
                           ('evidence', 'These are twelve entirely invented words which do not appear in the article.')]:
            payload = copy.deepcopy(self.payload)
            payload['articles'][0][key] = value
            invalid.append(payload)
        duplicate = copy.deepcopy(self.payload)
        duplicate['articles'] *= 2
        invalid.append(duplicate)
        for payload in invalid:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                self.validate(payload)

    def test_thin_or_single_source_digest_is_rejected(self):
        payloads = []
        thin = copy.deepcopy(self.payload)
        thin['articles'] = thin['articles'][:1]
        payloads.append(thin)
        one_source = copy.deepcopy(self.payload)
        for index, item in enumerate(one_source['articles']):
            item['url'] = f'https://murraybridge.news/story-{index}'
        payloads.append(one_source)
        one_section = copy.deepcopy(self.payload)
        for item in one_section['articles']:
            item['section'] = 'Environment'
        payloads.append(one_section)
        for payload in payloads:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                self.validate(payload)

    def test_regional_story_without_local_connection_is_rejected(self):
        payload = copy.deepcopy(self.payload)
        payload['articles'][0]['localityEvidence'] = 'A trial at Woolenook Fruits in Murtho tests new fish screens.'
        with self.assertRaisesRegex(ValueError, 'Murray Bridge connection'):
            self.validate(payload)

    def test_generated_text_cannot_inject_quarto_or_html(self):
        self.payload['articles'][0]['summary'] = '<script>alert(1)</script> [click](javascript:bad) `{python}`'
        page = news.render(self.validate(self.payload), dt.datetime.now(dt.timezone.utc))
        self.assertNotIn('<script>', page)
        self.assertIn(r'\[click\]', page)
        self.assertIn(r'\`\{python\}\`', page)

    def test_redirects_to_unapproved_hosts_are_rejected(self):
        with self.assertRaises(ValueError):
            news.SafeRedirect().redirect_request(None, None, 302, '', {}, 'https://example.com/story')

    def test_failed_copilot_run_leaves_page_unchanged(self):
        root = Path(__file__).resolve().parents[1]
        workflow = yaml.safe_load((root / '.github/workflows/daily-mb-news.yml').read_text())
        research = next(step for step in workflow['jobs']['generate']['steps'] if step.get('id') == 'research')
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            page = directory / 'mb-news.qmd'
            page.write_text('Existing page and original timestamp\n')
            prompts = directory / '.github/prompts'
            prompts.mkdir(parents=True)
            (prompts / 'daily-mb-news.txt').write_text('Test prompt')
            executable = directory / 'copilot'
            executable.write_text('#!/bin/sh\necho "Usage allowance exhausted"\nexit 1\n')
            executable.chmod(0o755)
            result = subprocess.run(['bash', '-e', '-c', research['run']], cwd=directory,
                env={**os.environ, 'PATH': str(directory) + os.pathsep + os.environ['PATH'],
                     'RUNNER_TEMP': str(directory), 'COPILOT_GITHUB_TOKEN': 'test-placeholder'}, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Usage allowance exhausted', (directory / 'mb-news.json').read_text())
            self.assertEqual(page.read_text(), 'Existing page and original timestamp\n')
            self.assertFalse((directory / 'validated-news/mb-news.qmd').exists())

    def test_actions_reports_insufficient_news_as_skip_without_replacing_page(self):
        builder = Path(__file__).resolve().parents[1] / 'scripts/build-mb-news.py'
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            page = directory / 'mb-news.qmd'
            page.write_text('Existing news and timestamp')
            candidate = directory / 'result.json'
            candidate.write_text('{"articles": []}')
            output = directory / 'github-output'
            result = subprocess.run([sys.executable, str(builder), str(candidate),
                '--output', str(page), '--github-output', str(output)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(output.read_text(), 'ready=false\n')
            self.assertIn('News update skipped', result.stdout)
            self.assertNotIn('Traceback', result.stderr)
            self.assertEqual(page.read_text(), 'Existing news and timestamp')

    def test_invalid_output_preserves_existing_page_and_timestamp(self):
        builder = Path(__file__).resolve().parents[1] / 'scripts/build-mb-news.py'
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            page = directory / 'mb-news.qmd'
            page.write_text('Existing news — last fetched yesterday\n')
            before = page.stat().st_mtime_ns
            candidate = directory / 'result.json'
            for output in ('', 'Usage allowance exhausted', '{"articles": []}'):
                candidate.write_text(output)
                result = subprocess.run([sys.executable, str(builder), str(candidate), '--output', str(page)],
                                        capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(page.read_text(), 'Existing news — last fetched yesterday\n')
                self.assertEqual(page.stat().st_mtime_ns, before)


if __name__ == '__main__':
    unittest.main()
