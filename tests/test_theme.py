import os
import sys
import tempfile
import unittest
from unittest.mock import patch

script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.realpath(os.path.join(script_dir, '..')))

from gui.utils.dark import isDark  # noqa: E402
from service.settings import SettingsProvider, ThemeSettings  # noqa: E402


class TestThemeSettings(unittest.TestCase):

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_instance = ThemeSettings._instance
        self._orig_provider_instance = SettingsProvider._instance
        self._orig_settings = dict(SettingsProvider.settings)
        self._orig_base_path = getattr(SettingsProvider, 'BASE_PATH', None)

        ThemeSettings._instance = None
        SettingsProvider._instance = None
        SettingsProvider.settings = {}
        SettingsProvider.BASE_PATH = self._tmpdir.name

    def tearDown(self):
        ThemeSettings._instance = self._orig_instance
        SettingsProvider._instance = self._orig_provider_instance
        SettingsProvider.settings = self._orig_settings
        SettingsProvider.BASE_PATH = self._orig_base_path
        self._tmpdir.cleanup()

    def test_default_theme_is_dark(self):
        self.assertEqual(ThemeSettings.defaults['theme'], ThemeSettings.DARK)
        settings = ThemeSettings.getInstance()
        self.assertEqual(settings.get('theme'), ThemeSettings.DARK)
        self.assertTrue(isDark())

    def test_bright_theme_disables_dark_mode(self):
        settings = ThemeSettings.getInstance()
        settings.set('theme', ThemeSettings.BRIGHT)
        self.assertFalse(isDark())

    def test_system_theme_follows_system_appearance(self):
        settings = ThemeSettings.getInstance()
        settings.set('theme', ThemeSettings.SYSTEM)
        with patch('gui.utils.dark.systemIsDark', return_value=True):
            self.assertTrue(isDark())
        with patch('gui.utils.dark.systemIsDark', return_value=False):
            self.assertFalse(isDark())


if __name__ == '__main__':
    unittest.main()
