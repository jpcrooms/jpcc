#!/usr/bin/env python3
"""Validate Copilot's news digest before atomically replacing the Quarto page."""
import argparse
import datetime as dt
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unicodedata
import urllib.parse
import urllib.request

HOSTS = {'www.murraybridge.sa.gov.au', 'murraybridge.sa.gov.au',
         'murraybridge.news', 'www.murraybridge.news',
         'www.murrayvalleystandard.com.au', 'murrayvalleystandard.com.au',
         'www.police.sa.gov.au', 'police.sa.gov.au', 'pir.sa.gov.au',
         'www.landscape.sa.gov.au', 'landscape.sa.gov.au'}
MIN_ARTICLES = 4
SECTIONS = ('Council', 'Police', 'Community and Events', 'Business and Development', 'Environment', 'Sport')


def check_url(url):
    parsed = urllib.parse.urlsplit(url)
    if (parsed.scheme != 'https' or parsed.hostname not in HOSTS or parsed.username
            or parsed.password or parsed.port not in (None, 443)
            or not parsed.path.strip('/') or any(c.isspace() for c in url)):
        raise ValueError('Article must have a direct HTTPS URL on an approved source')
    return url


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def fetch_text(url):
    check_url(url)
    request = urllib.request.Request(url, headers={'User-Agent': 'JPCC-news-link-check/1.0'})
    with urllib.request.build_opener(SafeRedirect).open(request, timeout=25) as response:
        if response.headers.get_content_type() != 'text/html':
            raise ValueError('Article must be an accessible HTML page')
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError('Article exceeds size limit')
        parser = VisibleText()
        parser.feed(raw.decode(response.headers.get_content_charset() or 'utf-8', errors='replace'))
        return ' '.join(parser.parts)


def normalized(value):
    return ' '.join(html.unescape(value).split()).casefold()


def evidence_matches(excerpt, source):
    # HTML emphasis and excerpts ending mid-sentence can change punctuation.
    # Require consecutive complete words, preserving decimal numbers and order.
    def words(value):
        value = unicodedata.normalize('NFKC', normalized(value))
        return re.findall(r"\w+(?:[.,]\d+)*", value)
    needle, haystack = words(excerpt), words(source)
    return bool(needle) and (' ' + ' '.join(needle) + ' ') in (' ' + ' '.join(haystack) + ' ')


def plain(value, limit):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(ord(c) < 32 for c in value)):
        raise ValueError('Invalid or oversized text field')
    return value.strip()


def validate(payload, today, fetch=fetch_text):
    articles = payload.get('articles') if isinstance(payload, dict) else None
    if not isinstance(articles, list) or not MIN_ARTICLES <= len(articles) <= 12:
        raise ValueError('Expected 4–12 verified local articles; keeping the existing page')
    seen = set()
    for item in articles:
        if not isinstance(item, dict):
            raise ValueError('Article must be an object')
        for key, limit in [('title', 160), ('summary', 500), ('evidence', 500), ('localityEvidence', 700), ('url', 2000)]:
            item[key] = plain(item.get(key), limit)
        if item.get('section') not in SECTIONS:
            raise ValueError('Unknown news section')
        date = dt.date.fromisoformat(item['date'])
        if not 0 <= (today - date).days <= 30:
            raise ValueError('Article is future-dated or older than 30 days')
        if len(item['summary'].split()) > 45 or not 12 <= len(item['evidence'].split()) <= 25:
            raise ValueError('Summary or evidence word count is invalid')
        url = check_url(item['url'])
        identity = urllib.parse.urlsplit(url)._replace(query='', fragment='').geturl().rstrip('/')
        if identity in seen:
            raise ValueError('Duplicate article')
        seen.add(identity)
        try:
            source_text = normalized(fetch(url))
        except OSError as error:
            raise ValueError(f"{item['title']}: cannot verify source {url}: {error}") from error
        if not evidence_matches(item['evidence'], source_text):
            raise ValueError(f"{item['title']}: evidence words could not be verified at {url}")
        locality = normalized(item['localityEvidence'])
        if (not 3 <= len(locality.split()) <= 40 or 'murray bridge' not in locality
                or not evidence_matches(locality, source_text)):
            raise ValueError(f"{item['title']}: localityEvidence does not provide a verified Murray Bridge connection at {url}; keeping the existing page")
    sources = {urllib.parse.urlsplit(a['url']).hostname.removeprefix('www.') for a in articles}
    if len(sources) < 2 or len({a['section'] for a in articles}) < 2:
        raise ValueError('Need at least two sources and two sections; keeping the existing page')
    return sorted(articles, key=lambda a: a['date'], reverse=True)


def escape(value):
    # Generated text cannot introduce HTML, Quarto code blocks or Markdown links.
    return re.sub(r'([\\`*_{}\[\]()#!|>~$])', r'\\\1', html.escape(value, quote=False))


def render(articles, now):
    lines = ['---', 'title: "Murray Bridge news"', 'toc: true', '---', '',
             'Headlines are pulled from public sources for Murray Bridge, South Australia.',
             f'Last fetched **{now:%Y-%m-%d %H:%M UTC}**. Follow the link for the full story.', '',
             'Club items stay on the [News](news.qmd) page.', '',
             'This digest is generated automatically with AI assistance from linked sources.', '']
    for section in SECTIONS:
        selected = [a for a in articles if a['section'] == section]
        if not selected:
            continue
        lines.extend([f'## {section}', ''])
        for article in selected:
            url = urllib.parse.quote(article['url'], safe=':/?=&%+-._~')
            lines.extend([f"- **{article['date']} — [{escape(article['title'])}]({url})**",
                          '  ' + escape(article['summary']), ''])
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path, default=Path('mb-news.qmd'))
    parser.add_argument('--github-output', type=Path, help='Report an expected skip to Actions without failing the step')
    args = parser.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    try:
        payload = json.loads(args.input.read_text())
        # Print only a bounded, escaped research report, never raw model instructions.
        checks = payload.get('sourceChecks', []) if isinstance(payload, dict) else []
        if isinstance(checks, list):
            for check in checks[:10]:
                if isinstance(check, dict):
                    report = {key: str(check.get(key, ''))[:300] for key in ('url', 'status', 'note')}
                    print('Source check: ' + json.dumps(report, ensure_ascii=True), flush=True)
        articles = validate(payload, now.date())
    except (ValueError, OSError, KeyError, TypeError) as error:
        if args.github_output is None:
            raise SystemExit('News update skipped: ' + str(error)) from None
        with args.github_output.open('a') as output:
            output.write('ready=false\n')
        print('News update skipped: ' + str(error))
        return
    temporary = args.output.with_suffix('.qmd.tmp')
    temporary.write_text(render(articles, now), encoding='utf-8')
    temporary.replace(args.output)
    if args.github_output is not None:
        with args.github_output.open('a') as output:
            output.write('ready=true\n')
    print(f'Validated {len(articles)} articles and updated {args.output}')


if __name__ == '__main__':
    main()
