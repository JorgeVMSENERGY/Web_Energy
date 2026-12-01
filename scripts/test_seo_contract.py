"""Offline checks of the shared 404, source generation and deployment boundary."""
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import build_english
import build_seo_redirects
from deploy_plan import publishable

ROOT = Path(__file__).resolve().parents[1]
BASE = 'a6545272976e671cf5824a51a3eed2e80c8d3456'


def git_read(*args):
    # CI mounts the reviewed checkout read-only under a different container UID.
    # Trust only this explicit checkout for reads, never global safe.directory=*.
    return subprocess.check_output(['git', '-c', 'safe.directory=' + str(ROOT), *args], cwd=ROOT)


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class SeoContractTests(unittest.TestCase):
    def test_generated_source_and_quota(self):
        actual = (ROOT / 'infra/site/functions/unified-viewer-request.js').read_bytes()
        self.assertEqual(actual, build_seo_redirects.render().encode('utf-8'))
        self.assertLessEqual(len(actual), 10240)
        self.assertIsNotNone(build_english.esprima, 'Install the existing esprima requirement for static parsing')
        build_english.esprima.parseScript(actual.decode('utf-8'))

    def test_exact_approved_rules_checksum(self):
        rules = json.loads(build_seo_redirects.DATA.read_text(encoding='utf-8'))['redirects']
        self.assertEqual(len(rules), 24)
        canonical = json.dumps(rules, sort_keys=True, separators=(',', ':')).encode('utf-8')
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), '9c64ae7b2bad550dfa6d19a963cdfbb7f2db14a73db9cb517cfebeec7dfa2e71')

    def test_generator_rejects_duplicate_and_unsafe_targets(self):
        with self.assertRaises(ValueError):
            build_seo_redirects.unique_pairs([('a', 1), ('a', 2)])
        data = json.loads(build_seo_redirects.DATA.read_text(encoding='utf-8'))
        data['redirects']['/nosotros'] = 'https://evil.example/'
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'rules.json'
            source.write_text(json.dumps(data), encoding='utf-8')
            with patch.object(build_seo_redirects, 'DATA', source), self.assertRaises(ValueError):
                build_seo_redirects.render()

    def test_robots_and_legacy_redirects_byte_unchanged(self):
        for name in ('robots.txt', 'infra/site/functions/redirects.js'):
            expected = git_read('show', BASE + ':' + name)
            self.assertEqual(
                (ROOT / name).read_bytes().replace(b'\r\n', b'\n'),
                expected.replace(b'\r\n', b'\n'),
                name,
            )

    @staticmethod
    def sitemap_entries(source):
        from datetime import date
        from urllib.parse import urlsplit

        ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
        doc = ET.fromstring(source)

        if doc.tag != ns + 'urlset':
            raise ValueError('Invalid sitemap root')

        entries = {}

        for node in doc:
            if node.tag != ns + 'url':
                raise ValueError('Unexpected sitemap element')

            locations = node.findall(ns + 'loc')

            if len(locations) != 1:
                raise ValueError('Expected exactly one loc per URL')

            url = locations[0].text or ''
            parsed = urlsplit(url)

            if (
                url != url.strip()
                or parsed.scheme != 'https'
                or parsed.netloc != 'vmsenergy.com'
                or not parsed.path.startswith('/')
                or parsed.query
                or parsed.fragment
                or not re.fullmatch(
                    r'/[A-Za-z0-9_./-]*', parsed.path
                )
                or '//' in parsed.path
                or any(
                    part in {'.', '..'}
                    for part in parsed.path.split('/')
                )
            ):
                raise ValueError('Invalid sitemap URL: ' + url)

            if url in entries:
                raise ValueError('Duplicate sitemap URL: ' + url)

            dates = node.findall(ns + 'lastmod')

            if len(dates) > 1:
                raise ValueError('Duplicate lastmod: ' + url)

            if dates:
                value = dates[0].text or ''

                if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
                    raise ValueError('Invalid lastmod: ' + url)

                date.fromisoformat(value)

            entries[url] = node

        if not entries:
            raise ValueError('Empty sitemap')

        return entries

    @staticmethod
    def sitemap_file(url):
        from urllib.parse import urlsplit

        relative = urlsplit(url).path.lstrip('/')

        if not relative or relative.endswith('/'):
            relative += 'index.html'

        if not relative.endswith('.html'):
            raise ValueError('Non-HTML sitemap destination: ' + url)

        return relative

    @classmethod
    def validate_sitemap(cls, source, protected, forbidden, read_page):
        entries = cls.sitemap_entries(source)
        urls = set(entries)
        protected = set(protected)

        removed = protected - urls

        if removed:
            raise ValueError(
                'Protected URLs removed: ' + repr(sorted(removed))
            )

        blocked = urls & set(forbidden)

        if blocked:
            raise ValueError(
                'Forbidden sitemap URLs: ' + repr(sorted(blocked))
            )

        added = urls - protected

        for url in sorted(urls):
            relative = cls.sitemap_file(url)

            if not publishable(relative):
                raise ValueError('Non-publishable URL: ' + url)

            text = read_page(relative)

            if text is None:
                raise ValueError('Missing sitemap file: ' + relative)

            # Preserve historical URLs without forcing an unrelated
            # migration of existing canonical or hreflang metadata.
            if url not in added:
                continue

            document = Document(text)
            tags = document.tags

            for tag, attrs in tags:
                if tag != 'meta':
                    continue

                if (
                    attrs.get('name', '').lower() in {
                        'robots', 'googlebot'
                    }
                    and re.search(
                        r'\b(?:noindex|none)\b',
                        attrs.get('content', ''),
                        re.I,
                    )
                ):
                    raise ValueError('Non-indexable page: ' + url)

                if attrs.get('http-equiv', '').lower() == 'refresh':
                    raise ValueError('Meta refresh page: ' + url)

            canonicals = [
                attrs.get('href')
                for tag, attrs in tags
                if tag == 'link'
                and attrs.get('rel', '').lower() == 'canonical'
            ]

            if canonicals != [url]:
                raise ValueError('Invalid canonical: ' + url)

            language = 'en' if relative.startswith('en/') else 'es-MX'

            languages = [
                attrs.get('lang')
                for tag, attrs in tags
                if tag == 'html'
            ]

            if languages != [language]:
                raise ValueError('Invalid HTML language: ' + url)

            alternates = [
                (
                    attrs.get('hreflang'),
                    attrs.get('href'),
                )
                for tag, attrs in tags
                if tag == 'link'
                and attrs.get('rel', '').lower() == 'alternate'
                and 'hreflang' in attrs
            ]

            mapping = dict(alternates)

            if len(mapping) != len(alternates):
                raise ValueError('Duplicate hreflang: ' + url)

            if set(mapping) != {'es-MX', 'en', 'x-default'}:
                raise ValueError('Incomplete hreflang: ' + url)

            if mapping[language] != url:
                raise ValueError('Invalid self hreflang: ' + url)

            if mapping['x-default'] != mapping['es-MX']:
                raise ValueError('Invalid x-default: ' + url)

            es_url = mapping['es-MX']
            en_url = mapping['en']

            if (
                es_url == en_url
                or not es_url.startswith('https://vmsenergy.com/')
                or es_url.startswith('https://vmsenergy.com/en/')
                or not en_url.startswith('https://vmsenergy.com/en/')
                or es_url not in urls
                or en_url not in urls
            ):
                raise ValueError('Missing bilingual pair: ' + url)

            other = en_url if language == 'es-MX' else es_url
            other_text = read_page(cls.sitemap_file(other))

            if other_text is None:
                raise ValueError('Missing counterpart: ' + other)

            other_tags = Document(other_text).tags

            reciprocal = [
                (a.get('hreflang'), a.get('href'))
                for t, a in other_tags
                if t == 'link'
                and a.get('rel', '').lower() == 'alternate'
                and 'hreflang' in a
            ]

            if (
                len(reciprocal) != len(alternates)
                or dict(reciprocal) != mapping
            ):
                raise ValueError('Non-reciprocal hreflang: ' + url)

        return urls

    def test_sitemap_semantic_contract(self):
        import os

        historical = self.sitemap_entries(
            git_read('show', BASE + ':sitemap.xml')
        )

        self.assertEqual(len(historical), 174)

        current_base = os.environ.get('BASE_SHA') or BASE

        if not re.fullmatch(r'[0-9a-fA-F]{40}', current_base):
            self.fail('Invalid BASE_SHA')

        previous = self.sitemap_entries(
            git_read('show', current_base + ':sitemap.xml')
        )

        protected = set(historical) | set(previous)

        forbidden = {
            '404.html',
            'directorio.html',
            'aviso-privacidad.html',
            'codigo-conducta.html',
            'buzon-sugerencias.html',
        }

        rules = json.loads(
            build_seo_redirects.DATA.read_text(encoding='utf-8')
        )['redirects']

        forbidden.update(key.lstrip('/') for key in rules)

        forbidden = {
            'https://vmsenergy.com/' + name
            for name in forbidden
        }

        def read_page(relative):
            path = ROOT / relative

            if not path.is_file():
                return None

            return path.read_text(encoding='utf-8-sig')

        urls = self.validate_sitemap(
            (ROOT / 'sitemap.xml').read_bytes(),
            protected,
            forbidden,
            read_page,
        )

        for target in (
            'lp-celdas-media-tension.html',
            'nosotros.html',
        ):
            self.assertIn('https://vmsenergy.com/' + target, urls)

    def test_dynamic_sitemap_accepts_new_bilingual_pages(self):
        es = 'https://vmsenergy.com/example.html'
        en = 'https://vmsenergy.com/en/example.html'

        def page(url, lang):
            return (
                f'<html lang="{lang}"><head>'
                f'<link rel="canonical" href="{url}">'
                f'<link rel="alternate" hreflang="es-MX" href="{es}">'
                f'<link rel="alternate" hreflang="en" href="{en}">'
                f'<link rel="alternate" hreflang="x-default" href="{es}">'
                '</head><body>Example</body></html>'
            )

        def sitemap(urls, lastmod='2026-11-30'):
            return (
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                + ''.join(
                    f'<url><loc>{url}</loc><lastmod>{lastmod}</lastmod></url>'
                    for url in urls
                )
                + '</urlset>'
            )

        pages = {
            'example.html': page(es, 'es-MX'),
            'en/example.html': page(en, 'en'),
        }

        for date in ('2026-11-29', '2026-11-30'):
            self.assertEqual(
                self.validate_sitemap(
                    sitemap([es, en], date),
                    set(),
                    set(),
                    pages.get,
                ),
                {es, en},
            )

        cases = [
            ('duplicate-url', sitemap([es, en, es]), set(), set(), pages),
            ('removed-url', sitemap([es]), {es, en}, set(), pages),
            ('missing-pair', sitemap([es]), set(), set(), pages),
            ('forbidden-url', sitemap([es, en]), set(), {es}, pages),
            ('missing-file', sitemap([es, en]), set(), set(), {
                'example.html': pages['example.html'],
            }),
            ('invalid-date', sitemap([es, en], '2026-02-30'), set(), set(), pages),
            ('foreign-host', sitemap([es, 'https://evil.example/en.html']),
                set(), set(), pages),
            ('query-string', sitemap([es + '?utm_source=test', en]),
                set(), set(), pages),
        ]

        mutations = {
            'noindex': pages['example.html'].replace(
                '</head>', '<meta name="robots" content="noindex,follow"></head>'
            ),
            'wrong-canonical': pages['example.html'].replace(
                f'rel="canonical" href="{es}"',
                f'rel="canonical" href="{en}"',
            ),
            'wrong-language': pages['example.html'].replace(
                'lang="es-MX"', 'lang="en"', 1
            ),
            'missing-hreflang': pages['example.html'].replace(
                f'<link rel="alternate" hreflang="en" href="{en}">', ''
            ),
            'duplicate-hreflang': pages['example.html'].replace(
                '</head>',
                f'<link rel="alternate" hreflang="en" href="{en}"></head>',
            ),
            'wrong-x-default': pages['example.html'].replace(
                f'hreflang="x-default" href="{es}"',
                f'hreflang="x-default" href="{en}"',
            ),
            'meta-refresh': pages['example.html'].replace(
                '</head>', '<meta http-equiv="refresh" content="0"></head>'
            ),
        }

        for label, modified in mutations.items():
            cases.append((
                label, sitemap([es, en]), set(), set(),
                dict(pages, **{'example.html': modified}),
            ))

        for label, xml, protected, forbidden, files in cases:
            with self.subTest(case=label):
                with self.assertRaises(ValueError):
                    self.validate_sitemap(
                        xml, protected, forbidden, files.get
                    )

    def test_404_is_bilingual_unindexed_and_assets_are_root_relative(self):
        text = (ROOT / '404.html').read_text(encoding='utf-8')
        document = Document(text)
        metas = [a for t, a in document.tags if t == 'meta']
        self.assertIn({'name': 'robots', 'content': 'noindex,follow'}, metas)
        self.assertFalse(any(a.get('http-equiv', '').lower() == 'refresh' for a in metas))
        links = [a.get('href') for t, a in document.tags if t == 'a']
        self.assertIn('/', links)
        self.assertIn('/en/', links)
        for tag, attrs in document.tags:
            if tag == 'script':
                self.fail('The shared error page does not need script dependencies')
            for attr in ('href', 'src'):
                if attr in attrs:
                    value = attrs[attr]
                    self.assertTrue(value.startswith('/') or value.startswith('#'), value)
                    if value.startswith('/') and value != '/':
                        self.assertTrue((ROOT / value.lstrip('/')).exists(), value)

    def test_404_is_excluded_from_future_english_generation_even_when_tracked(self):
        with patch.object(build_english, 'TRACKED', build_english.TRACKED | {'404.html'}):
            self.assertNotIn(ROOT / '404.html', build_english.source_pages())

    def test_deployment_boundary(self):
        self.assertTrue(publishable('404.html'))
        self.assertTrue(publishable('tokens.css'))
        for parent in ('infra/site/functions', 'scripts/seo'):
            for file in (ROOT / parent).rglob('*'):
                if file.is_file():
                    self.assertFalse(publishable(file.relative_to(ROOT).as_posix()), file)
        self.assertFalse(publishable('scripts/test_seo_routing.cjs'))
        self.assertFalse(publishable('scripts/preview_seo.cjs'))

    def test_error_mapping_and_activation_are_disabled_by_default(self):
        errors = (ROOT / 'infra/site/seo-errors.tf').read_text(encoding='utf-8')
        self.assertEqual(errors.count('default     = false'), 2)
        routing = (ROOT / 'infra/site/redirects.tf').read_text(encoding='utf-8')
        self.assertIn('default     = false', routing)
        self.assertIn('VMSWebEnglishIndexRewrite', routing)
        self.assertNotIn('resource "aws_cloudfront_function" "redirects"', routing)

    @staticmethod
    def parse_release_switches(source):
        allowed = {
            'seo_unified_routing_enabled',
            'seo_custom_404_enabled',
            'seo_map_s3_403_to_404',
        }

        assignments = {}

        for number, raw in enumerate(source.splitlines(), 1):
            line = raw.strip()

            if not line or line.startswith('#'):
                continue

            match = re.fullmatch(
                r'([A-Za-z_][A-Za-z0-9_]*)[ \\t]*=[ \\t]*(true|false)',
                line,
            )

            if not match:
                raise ValueError(
                    f'Invalid release assignment at line {number}'
                )

            name, value = match.groups()

            if name not in allowed:
                raise ValueError(f'Unknown release switch: {name}')

            if name in assignments:
                raise ValueError(f'Duplicate release switch: {name}')

            assignments[name] = value == 'true'

        if set(assignments) != allowed:
            raise ValueError('Missing required release switches')

        if (
            assignments['seo_map_s3_403_to_404']
            and not assignments['seo_custom_404_enabled']
        ):
            raise ValueError('403 conversion requires custom 404')

        return assignments

    def test_persisted_release_switches_are_valid_and_trackable(self):
        source = (ROOT / 'infra/site/seo.auto.tfvars').read_text(
            encoding='utf-8'
        )
        self.parse_release_switches(source)

        ignore = git_read(
            'check-ignore', '--no-index', '-v',
            'infra/site/seo.auto.tfvars'
        ).decode()

        self.assertIn('!infra/site/seo.auto.tfvars', ignore)
        self.assertFalse(publishable('infra/site/seo.auto.tfvars'))

    def test_release_switches_accept_all_valid_activation_and_rollback_states(self):
        from itertools import product

        names = (
            'seo_unified_routing_enabled',
            'seo_custom_404_enabled',
            'seo_map_s3_403_to_404',
        )

        accepted = 0
        rejected = 0

        for values in product((False, True), repeat=3):
            source = '# Approved release configuration\n' + '\n'.join(
                f'{name} = {str(value).lower()}'
                for name, value in zip(names, values)
            )

            with self.subTest(values=values):
                if values[2] and not values[1]:
                    with self.assertRaises(ValueError):
                        self.parse_release_switches(source)
                    rejected += 1
                else:
                    self.assertEqual(
                        self.parse_release_switches(source),
                        dict(zip(names, values)),
                    )
                    accepted += 1

        self.assertEqual(accepted, 6)
        self.assertEqual(rejected, 2)

    def test_release_switches_reject_invalid_assignments(self):
        baseline = (
            'seo_unified_routing_enabled = false\n'
            'seo_custom_404_enabled = false\n'
            'seo_map_s3_403_to_404 = false\n'
        )

        self.assertEqual(
            self.parse_release_switches(baseline),
            {
                'seo_unified_routing_enabled': False,
                'seo_custom_404_enabled': False,
                'seo_map_s3_403_to_404': False,
            },
        )

        invalid = {
            'unknown-seo-variable':
                baseline + 'seo_extra = true\n',
            'unknown-non-seo-variable':
                baseline + 'aws_profile = true\n',
            'secret-assignment':
                baseline + 'api_token = "example-only"\n',
            'duplicate-same-value':
                baseline + 'seo_unified_routing_enabled = false\n',
            'duplicate-conflicting-value':
                baseline + 'seo_unified_routing_enabled = true\n',
            'missing-switch':
                baseline.replace('seo_custom_404_enabled = false\n', ''),
            'quoted-boolean':
                baseline.replace('false', '"false"', 1),
            'numeric-value':
                baseline.replace('false', '0', 1),
            'uppercase-boolean':
                baseline.replace('false', 'False', 1),
            'null-value':
                baseline.replace('false', 'null', 1),
            'dynamic-expression':
                baseline.replace('false', 'var.other', 1),
            'function-expression':
                baseline.replace('false', 'tobool("false")', 1),
            'collection-value':
                baseline.replace('false', '[false]', 1),
            'additional-block':
                baseline + 'unexpected {}\n',
            'trailing-expression':
                baseline.replace('false', 'false || true', 1),
            'multiple-assignments':
                baseline.replace('\n', ' ', 1),
            'invalid-error-dependency':
                baseline.replace(
                    'seo_map_s3_403_to_404 = false',
                    'seo_map_s3_403_to_404 = true'
                ),
            'empty-source': '',
        }

        for label, source in invalid.items():
            with self.subTest(case=label):
                with self.assertRaises(ValueError):
                    self.parse_release_switches(source)


if __name__ == '__main__':
    unittest.main()
