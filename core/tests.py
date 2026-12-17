from pathlib import Path

from django.conf import settings
from django.template import TemplateSyntaxError
from django.template.loader import get_template
from django.test import SimpleTestCase


class TemplateSyntaxTests(SimpleTestCase):
    """Every template must compile, even if it is only reached in rare flows."""

    def test_all_templates_compile(self):
        template_dir = Path(settings.BASE_DIR) / 'templates'
        templates = sorted(template_dir.rglob('*.html'))
        self.assertTrue(templates, 'No templates found')
        for path in templates:
            relative = path.relative_to(template_dir).as_posix()
            with self.subTest(template=relative):
                try:
                    get_template(relative)
                except TemplateSyntaxError as exc:  # pragma: no cover - failure detail
                    self.fail(f'{relative} failed to compile: {exc}')
