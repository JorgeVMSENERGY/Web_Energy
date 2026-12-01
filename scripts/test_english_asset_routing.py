"""Regression tests for English asset URL resolution.

English documents live one directory below the shared
stylesheets and assets. Custom properties consumed by
external stylesheets must retain stylesheet-relative URLs.
Document-local consumers require document-relative URLs.
"""

import importlib.util
import re
import sys
import unittest

from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

SPEC = importlib.util.spec_from_file_location(
    "vms_asset_routing_generator",
    ROOT / "scripts" / "build_english.py",
)

GENERATOR = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = GENERATOR
SPEC.loader.exec_module(GENERATOR)


class Attributes(HTMLParser):

    def __init__(self, source):
        super().__init__()
        self.elements = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def values(self, attribute):
        return [
            attrs[attribute]
            for _, attrs in self.elements
            if attribute in attrs
        ]


def transform(source, fragment=False):
    translator = GENERATOR.Translator(
        {}, collect=True, allow_missing=True
    )
    return GENERATOR.transform_html(
        source, translator, fragment=fragment
    )


def transform_page(name):
    return transform(
        (ROOT / name).read_text(encoding="utf-8-sig")
    )


class AssetRoutingTests(unittest.TestCase):

    def test_standard_image(self):
        result = transform(
            '<img src="assets/img/example.webp">',
            fragment=True,
        )
        self.assertEqual(
            Attributes(result).values("src"),
            ["../assets/img/example.webp"],
        )

    def test_lazy_image(self):
        result = transform(
            '<img data-src="assets/img/example.webp">',
            fragment=True,
        )
        self.assertEqual(
            Attributes(result).values("data-src"),
            ["../assets/img/example.webp"],
        )

    def test_dynamic_image(self):
        result = transform(
            '<button data-image="assets/img/example.webp">'
            'Example</button>',
            fragment=True,
        )
        self.assertEqual(
            Attributes(result).values("data-image"),
            ["../assets/img/example.webp"],
        )

    def test_dynamic_image_preserves_query_and_fragment(self):
        result = transform(
            '<button data-image="assets/img/example.webp?v=2#detail">'
            'Example</button>',
            fragment=True,
        )
        self.assertEqual(
            Attributes(result).values("data-image"),
            ["../assets/img/example.webp?v=2#detail"],
        )

    def test_dynamic_image_already_relative(self):
        result = transform(
            '<button data-image="../assets/img/example.webp">'
            'Example</button>',
            fragment=True,
        )
        self.assertEqual(
            Attributes(result).values("data-image"),
            ["../assets/img/example.webp"],
        )

    def test_dynamic_image_external_url(self):
        result = transform(
            '<button data-image="https://example.com/image.webp">'
            'Example</button>',
            fragment=True,
        )
        self.assertEqual(
            Attributes(result).values("data-image"),
            ["https://example.com/image.webp"],
        )

    def test_dynamic_image_data_uri(self):
        value = "data:image/png;base64,AAAA"
        result = transform(
            f'<button data-image="{value}">Example</button>',
            fragment=True,
        )
        self.assertEqual(
            Attributes(result).values("data-image"),
            [value],
        )

    def test_responsive_srcset(self):
        result = transform(
            '<img srcset="assets/img/a.webp 320w, '
            'assets/img/b.webp 640w">',
            fragment=True,
        )
        self.assertEqual(
            Attributes(result).values("srcset"),
            ["../assets/img/a.webp 320w, "
             "../assets/img/b.webp 640w"],
        )

    def test_preload_imagesrcset(self):
        result = transform(
            '<link rel="preload" as="image" '
            'href="assets/img/a.webp" '
            'imagesrcset="assets/img/a.webp 320w, '
            'assets/img/b.webp 640w">',
            fragment=True,
        )
        attrs = Attributes(result)

        self.assertEqual(
            attrs.values("href"),
            ["../assets/img/a.webp"],
        )
        self.assertEqual(
            attrs.values("imagesrcset"),
            ["../assets/img/a.webp 320w, "
             "../assets/img/b.webp 640w"],
        )

    def test_external_hero_desktop_and_mobile(self):
        result = transform(
            '<section class="hero hero--photo" '
            'style="--hero-image:url(assets/img/a.webp);'
            '--hero-image-m:url(assets/img/b.webp)">'
            '</section>',
            fragment=True,
        )
        self.assertIn(
            "--hero-image:url(assets/img/a.webp)", result
        )
        self.assertIn(
            "--hero-image-m:url(assets/img/b.webp)", result
        )

    def test_external_equipment_hero(self):
        result = transform(
            '<section class="hero" '
            'style="--equip-hero-img:url(assets/img/a.webp)">'
            '</section>',
            fragment=True,
        )
        self.assertIn(
            "--equip-hero-img:url(assets/img/a.webp)",
            result,
        )

    def test_external_corporate_hero(self):
        result = transform(
            '<section class="hero" '
            'style="--corp-hero-img:url(assets/img/a.webp)">'
            '</section>',
            fragment=True,
        )
        self.assertIn(
            "--corp-hero-img:url(assets/img/a.webp)",
            result,
        )

    def test_external_privacy_hero(self):
        result = transform(
            '<section class="hero" '
            'style="--priv-hero-img:url(assets/img/a.webp)">'
            '</section>',
            fragment=True,
        )
        self.assertIn(
            "--priv-hero-img:url(assets/img/a.webp)",
            result,
        )

    def test_document_local_hero_frame(self):
        result = transform(
            '<div class="hero__frame" '
            'style="--hero-image:url(assets/img/a.webp)">'
            '</div>',
            fragment=True,
        )
        self.assertIn(
            "--hero-image:url(../assets/img/a.webp)",
            result,
        )

    def test_document_local_article_image(self):
        result = transform(
            '<div style="--article-image:url(assets/img/a.webp)">'
            '</div>',
            fragment=True,
        )
        self.assertIn(
            "--article-image:url(../assets/img/a.webp)",
            result,
        )

    def test_document_local_slide_image(self):
        result = transform(
            '<div style="--slide-image:url(assets/img/a.webp)">'
            '</div>',
            fragment=True,
        )
        self.assertIn(
            "--slide-image:url(../assets/img/a.webp)",
            result,
        )

    def test_document_local_background(self):
        result = transform(
            '<div style="background-image:url(assets/img/a.webp)">'
            '</div>',
            fragment=True,
        )
        self.assertIn(
            "background-image:url(../assets/img/a.webp)",
            result,
        )

    def test_mixed_hero_consumers(self):
        source = (
            '<style>@media (min-width:981px){'
            '.hero.hero--fade-left::before{'
            'background:var(--hero-image,none)}}'
            '</style>'
            '<section class="hero hero--photo hero--fade-left" '
            'style="--hero-image:url(assets/img/a.webp);'
            '--hero-image-m:url(assets/img/b.webp)">'
            '</section>'
        )

        result = transform(source)

        self.assertIn(
            "var(--hero-image-local,none)", result
        )
        self.assertIn(
            "--hero-image:url(assets/img/a.webp)", result
        )
        self.assertIn(
            "--hero-image-m:url(assets/img/b.webp)", result
        )
        self.assertRegex(
            result,
            r"""--hero-image-local:\s*url\(["']?"""
            r"""\.\./assets/img/a\.webp["']?\)""",
        )

    def test_mixed_consumer_helper_is_idempotent(self):
        source = (
            '<style>.hero.hero--fade-left::before{'
            'background:var(--hero-image,none)}</style>'
            '<section class="hero hero--photo hero--fade-left" '
            'style="--hero-image:url(assets/img/a.webp)">'
            '</section>'
        )

        first = GENERATOR.split_mixed_hero_urls(source)
        second = GENERATOR.split_mixed_hero_urls(first)

        self.assertEqual(first, second)
        self.assertIn("--hero-image-local", first)


class RealPageAssetTests(unittest.TestCase):

    def test_industrial_landing(self):
        result = transform_page(
            "generacion-electrica-industrial.html"
        )

        self.assertRegex(
            result,
            r"""--hero-image:\s*url\(["']?assets/img/"""
        )
        self.assertRegex(
            result,
            r"""--hero-image-m:\s*url\(["']?assets/img/"""
        )

    def test_mixed_hero_real_pages(self):
        pages = [
            "lp-cable-de-potencia-kei.html",
            "lp-cables-extra-alta-tension.html",
            "lp-cables-fotovoltaicos.html",
            "soluciones-correccion-factor-potencia.html",
            "soluciones-transformadores-industriales.html",
            "soluciones-variadores-frecuencia.html",
        ]

        for name in pages:
            with self.subTest(page=name):
                result = transform_page(name)

                self.assertIn(
                    "var(--hero-image-local", result
                )
                self.assertRegex(
                    result,
                    r"""--hero-image-local:\s*url\(["']?"""
                    r"""\.\./assets/"""
                )

    def test_extra_high_voltage_dynamic_images(self):
        result = transform_page(
            "lp-cables-extra-alta-tension.html"
        )

        values = Attributes(result).values("data-image")

        self.assertEqual(len(values), 6)

        for value in values:
            with self.subTest(asset=value):
                self.assertTrue(
                    value.startswith("../assets/")
                )
                self.assertTrue(
                    (ROOT / value[3:]).is_file()
                )

    def test_existing_extra_high_voltage_images(self):
        source = (
            ROOT / "en" /
            "lp-cables-extra-alta-tension.html"
        ).read_text(encoding="utf-8-sig")

        values = Attributes(source).values("data-image")

        self.assertEqual(len(values), 6)

        for value in values:
            self.assertTrue(
                value.startswith("../assets/")
            )
            self.assertTrue(
                (ROOT / value[3:]).is_file()
            )

    def test_preload_paths_on_real_pages(self):
        pages = [
            "lp-cables-alta-tension.html",
            "lp-cables-fotovoltaicos.html",
            "lp-cables-fv.html",
        ]

        for name in pages:
            with self.subTest(page=name):
                result = transform_page(name)
                values = Attributes(result).values(
                    "imagesrcset"
                )

                self.assertTrue(values)

                for value in values:
                    self.assertNotRegex(
                        value,
                        r"(?:^|,\s*)assets/"
                    )




class GeneralizedConsumerTests(unittest.TestCase):

    def check_selector(self, selector):
        source = (
            "<style>" + selector +
            "{background:var(--hero-image,none)}"
            "</style>"
            '<section class="hero hero--photo hero--fade-left" '
            'style="--hero-image:url(assets/img/a.webp);'
            '--hero-image-m:url(assets/img/b.webp)">'
            '</section>'
        )

        result = transform(source)

        self.assertIn(
            "var(--hero-image-local,none)", result
        )

        self.assertIn(
            "--hero-image:url(assets/img/a.webp)", result
        )

        self.assertIn(
            "--hero-image-m:url(assets/img/b.webp)", result
        )

        self.assertRegex(
            result,
            r"""--hero-image-local:\s*url\(["']?"""
            r"""\.\./assets/img/a\.webp["']?\)"""
        )

        self.assertEqual(
            GENERATOR.split_mixed_hero_urls(result),
            result
        )

    def test_class_selector(self):
        self.check_selector(
            ".hero.hero--fade-left::before"
        )

    def test_inicio_selector(self):
        self.check_selector(
            "#inicio.hero--fade-left::before"
        )

    def test_esp_selector(self):
        self.check_selector(
            "#hero-esp.hero--fade-left::before"
        )

    def test_retrofit_selector(self):
        self.check_selector(
            "#hero-retrofit.hero--fade-left::before"
        )

    def test_privacy_mixed_consumers(self):
        source = (
            "<style>"
            ":root{--priv-hero-img:url(assets/img/a.webp);}"
            "#inicio.privacy-hero::before{"
            "background:var(--priv-hero-img)}"
            "</style>"
            '<section id="inicio" class="privacy-hero">'
            '</section>'
        )

        result = transform(source)

        self.assertIn(
            "var(--priv-hero-img-local)", result
        )

        self.assertIn(
            "--priv-hero-img:url(assets/img/a.webp)",
            result
        )

        self.assertRegex(
            result,
            r"""--priv-hero-img-local:\s*url\(["']?"""
            r"""\.\./assets/img/a\.webp["']?\)"""
        )

        self.assertEqual(
            GENERATOR.split_privacy_hero_urls(result),
            result
        )

    def test_generalized_real_pages(self):
        cases = [('carreras.html', 'assets/img/services/hero_carreras_equipo.webp', '--hero-image-local'), ('certificaciones.html', 'assets/img/services/hero_certificaciones_qhse.webp', '--priv-hero-img-local'), ('especialidad_capacitacion.html', 'assets/img/services/hero_capacitacion_tecnica.webp', '--hero-image-local'), ('especialidad_mantenimiento.html', 'assets/img/services/hero_mantenimiento_electrico.webp', '--hero-image-local'), ('lp-cables-especiales.html', 'assets/img/services/hero_cables_esp_flat.webp', '--hero-image-local'), ('lp-celdas-media-tension.html', 'assets/img/services/hero_celdas_media_tension_mt.webp', '--hero-image-local'), ('lp-retrofit-subestaciones.html', 'assets/img/services/hero_retrofit_subestaciones.webp', '--hero-image-local'), ('lp-transporte-vertical-elevadores.html', 'assets/img/services/hero_elevadores_maquina_traccion.webp', '--hero-image-local'), ('lp-triol-variadores.html', 'assets/img/services/hero_triol_variadores_mineria.webp', '--hero-image-local'), ('lp-turbogeneradores-woodward.html', 'assets/img/services/hero_turbogeneradores_control.webp', '--hero-image-local'), ('lp-mantenimiento-oil-gas.html', 'assets/img/services/hero_mantenimiento_oil_gas_plataforma.webp', '--hero-image-local'), ('proyectos-vms.html', 'assets/img/services/hero_proyectos_planta_atardecer.webp', '--hero-image-local'), ('soluciones_hvac_industrial.html', 'assets/img/services/hero_hvac_industrial_planta.webp', '--hero-image-local')]

        for page, asset, variable in cases:
            with self.subTest(page=page):
                result = transform_page(page)

                self.assertIn(
                    "var(" + variable, result
                )

                self.assertRegex(
                    result,
                    re.escape(variable)
                    + r"\s*:\s*url\(\s*['\"]?"
                    + re.escape("../" + asset)
                )

                self.assertTrue(
                    (ROOT / asset).is_file()
                )


if __name__ == "__main__":
    unittest.main()
