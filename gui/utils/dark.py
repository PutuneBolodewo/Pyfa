import subprocess
import sys
import wx

from logbook import Logger

from gui.utils.helpers_wxPython import YesNoDialog
from service.settings import SettingsProvider, ThemeSettings


pyfalog = Logger(__name__)


def systemIsDark():
    """Whether the desktop itself is currently using a dark appearance."""
    try:
        return wx.SystemSettings.GetAppearance().IsDark()
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception:
        return False


def isDark():
    """Whether pyfa should be drawing itself with dark colors.

    Used to pick between the light and dark color maps. wxMSW used to be
    excluded here because wxWidgets 3.2 could not do dark mode on Windows at
    all; 3.3 can, so the platform is no longer special-cased.
    """
    theme = ThemeSettings.getInstance().get('theme')
    if theme == ThemeSettings.DARK:
        return True
    if theme == ThemeSettings.BRIGHT:
        return False
    return systemIsDark()


def applyTheme(app=None):
    """Push the configured theme onto wx so native controls follow it too.

    Returns True if wx accepted the change. On MSW dark mode is opt-in and
    upstream considers it experimental, so it has to be enabled explicitly
    before requesting a dark appearance.
    """
    app = app or wx.GetApp()
    if app is None:
        return False

    theme = ThemeSettings.getInstance().get('theme')
    appearance = {
        ThemeSettings.SYSTEM: wx.App.Appearance.System,
        ThemeSettings.DARK: wx.App.Appearance.Dark,
    }.get(theme, wx.App.Appearance.Light)

    try:
        if 'wxMSW' in wx.PlatformInfo and theme != ThemeSettings.BRIGHT:
            flags = wx.App.DarkMode_Always if theme == ThemeSettings.DARK else wx.App.DarkMode_Auto
            if not app.MSWEnableDarkMode(flags):
                pyfalog.info('wx could not enable dark mode, it needs Windows 10 20H1 or later')
        result = app.SetAppearance(appearance)
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception as e:
        pyfalog.warning('Could not apply theme: {0}', e)
        return False

    if result == wx.App.AppearanceResult.CannotChange:
        pyfalog.info('Appearance can no longer be changed, pyfa has to be restarted to apply it')
        return False
    if result != wx.App.AppearanceResult.Ok:
        pyfalog.info('wx did not apply the requested appearance (result {0})', int(result))
        return False
    return True

def themedColor(light, dark):
    return wx.Colour(*(dark if isDark() else light))


def warningTextColor():
    return themedColor((204, 51, 51), (255, 111, 111))


def errorTextColor():
    return themedColor((255, 0, 0), (255, 122, 122))


def highlightColor():
    return themedColor((255, 255, 0), (112, 96, 0))


def bindBackgroundToTheme(window, sysColor=wx.SYS_COLOUR_WINDOW):

    def apply():
        color = sysColor() if callable(sysColor) else wx.SystemSettings.GetColour(sysColor)
        window.SetBackgroundColour(color)

    def onSysColorChanged(event):
        apply()
        window.Refresh()
        event.Skip()

    apply()
    window.Bind(wx.EVT_SYS_COLOUR_CHANGED, onSysColorChanged)

def borderColor():
    return themedColor((208, 213, 221), (62, 67, 76))


def surfaceColor():
    return themedColor((250, 251, 252), (30, 32, 36))


def elevatedSurfaceColor():
    return themedColor((238, 241, 245), (42, 45, 52))


def hoverSurfaceColor():
    return themedColor((226, 231, 238), (54, 58, 67))


def accentColor():
    return themedColor((37, 118, 210), (77, 157, 255))


def gaugeBackgroundColor():
    return themedColor((74, 79, 88), (42, 45, 52))


def confirmThemeRestart():
    """Ask the user whether to restart pyfa to apply a theme change."""
    return YesNoDialog(
        wx.GetTranslation(
            "Changing the theme requires restarting pyfa to apply.\n"
            "Restart now to apply? Choose No to discard the change."
        ),
        wx.GetTranslation("Restart pyfa"),
    )


def restartApplication(mainFrame):
    """Spawn a fresh pyfa process and close mainFrame."""
    cmd = [sys.executable, *sys.argv[1:]] if getattr(sys, 'frozen', False) else [sys.executable, *sys.argv]
    subprocess.Popen(cmd)
    mainFrame.Close()


def handleThemeChange(choice, themeChoices, themeSettings, mainFrame, confirmFn=None):
    """Confirm theme change; restart on Yes, revert choice and discard on No."""
    value = themeChoices[choice.GetSelection()][0]
    previous = themeSettings.get('theme')
    if value == previous:
        return False

    if confirmFn is None:
        confirmFn = confirmThemeRestart

    if not confirmFn():
        defaultIdx = next(
            (i for i, (v, _) in enumerate(themeChoices) if v == ThemeSettings.defaults['theme']), 0)
        choice.SetSelection(next(
            (i for i, (v, _) in enumerate(themeChoices) if v == previous), defaultIdx))
        return False

    themeSettings.set('theme', value)
    SettingsProvider.getInstance().saveAll()
    dialog = choice.GetTopLevelParent()
    if isinstance(dialog, wx.Dialog) and dialog.IsModal():
        dialog.EndModal(wx.ID_EXIT)
    else:
        wx.CallAfter(restartApplication, mainFrame)
    return True
