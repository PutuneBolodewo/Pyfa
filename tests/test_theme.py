import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.realpath(os.path.join(script_dir, '..')))

from gui.utils.dark import handleThemeChange, isDark, restartApplication  # noqa: E402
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


class TestThemeSelectionConfirmation(unittest.TestCase):

    def _make_inputs(self, initial_theme=ThemeSettings.DARK, selected_idx=1):
        theme_choices = [
            (ThemeSettings.SYSTEM, 'Use system default'),
            (ThemeSettings.BRIGHT, 'Bright'),
            (ThemeSettings.DARK, 'Dark'),
        ]
        theme_settings = MagicMock()
        theme_settings.get.return_value = initial_theme
        choice = MagicMock()
        choice.GetSelection.return_value = selected_idx
        choice.GetTopLevelParent.return_value = SimpleNamespace()
        main_frame = MagicMock()
        return choice, theme_choices, theme_settings, main_frame

    def test_same_theme_does_not_prompt(self):
        choice, theme_choices, theme_settings, main_frame = self._make_inputs(
            initial_theme=ThemeSettings.DARK, selected_idx=2)
        confirm = MagicMock()
        changed = handleThemeChange(choice, theme_choices, theme_settings, main_frame, confirmFn=confirm)
        self.assertFalse(changed)
        confirm.assert_not_called()
        theme_settings.set.assert_not_called()

    def test_no_discards_change_and_reverts_choice(self):
        choice, theme_choices, theme_settings, main_frame = self._make_inputs(
            initial_theme=ThemeSettings.DARK, selected_idx=1)
        changed = handleThemeChange(choice, theme_choices, theme_settings, main_frame, confirmFn=lambda: False)
        self.assertFalse(changed)
        theme_settings.set.assert_not_called()
        choice.SetSelection.assert_called_once_with(2)

    def test_yes_saves_and_ends_modal_with_exit_id(self):
        choice, theme_choices, theme_settings, main_frame = self._make_inputs(
            initial_theme=ThemeSettings.DARK, selected_idx=1)
        modal_dialog = MagicMock(spec=['IsModal', 'EndModal'])
        modal_dialog.IsModal.return_value = True
        choice.GetTopLevelParent.return_value = modal_dialog
        with (
            patch('gui.utils.dark.SettingsProvider') as provider_cls,
            patch('gui.utils.dark.wx.Dialog', new=type(modal_dialog)),
            patch('gui.utils.dark.wx.CallAfter') as call_after,
        ):
            changed = handleThemeChange(choice, theme_choices, theme_settings, main_frame, confirmFn=lambda: True)
        self.assertTrue(changed)
        theme_settings.set.assert_called_once_with('theme', ThemeSettings.BRIGHT)
        provider_cls.getInstance.return_value.saveAll.assert_called_once()
        modal_dialog.EndModal.assert_called_once()
        call_after.assert_not_called()

    def test_yes_non_modal_schedules_restart(self):
        choice, theme_choices, theme_settings, main_frame = self._make_inputs(
            initial_theme=ThemeSettings.DARK, selected_idx=1)
        with (
            patch('gui.utils.dark.SettingsProvider') as provider_cls,
            patch('gui.utils.dark.wx.CallAfter') as call_after,
        ):
            changed = handleThemeChange(choice, theme_choices, theme_settings, main_frame, confirmFn=lambda: True)
        self.assertTrue(changed)
        theme_settings.set.assert_called_once_with('theme', ThemeSettings.BRIGHT)
        provider_cls.getInstance.return_value.saveAll.assert_called_once()
        call_after.assert_called_once_with(restartApplication, main_frame)


if __name__ == '__main__':
    unittest.main()
