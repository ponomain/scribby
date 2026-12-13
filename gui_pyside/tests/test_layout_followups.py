# coding: utf-8
"""Follow-ups to the 2026-11-03 main-window layout audit
(local-ai-app-ux-designer, 2026-11-04):

1. Initial window geometry: main() used to open the window at a fixed
   932x800 client area. On a 1366x768 laptop (~720-728 px available height
   once the taskbar is subtracted) the bottom of the window -- the Log card
   -- landed under the taskbar. The window must open fully inside the
   screen's available geometry (frame included), never below its minimum
   size, and with its title bar reachable when even the minimum doesn't fit.
2. Profile chips row: a rebuild of the chips (every settings change, and
   twice during construction) only deleteLater()'d the old chip labels, so
   until the event loop ran they stayed visible -- never laid out, at
   QWidget's default 640x480 -- and painted a wide strip behind the real
   chips. The chips also used border-radius 999px, which Qt's stylesheet
   engine doesn't clamp (it falls back to square corners), so the
   design spec's pill shape never rendered.
3. Save to / Speakers and Log cards: their row containers inherited the
   page's background-color from TaskTab's selector-less stylesheet and
   painted it as opaque rectangles over the card -- the card's own colour
   never showed and its rounded corners were cut square.
4. Speakers control: the stepper's value label resized with its text
   ("Auto" <-> "2" <-> "2-4"), so the right-aligned control changed width
   and the Auto/Exact/Range segment jumped sideways on every mode switch.

Pixel assertions compare against theme tokens; geometry assertions against
the widgets' own size hints -- both independent of offscreen font metrics.
"""
import pytest
from PySide6.QtCore import QMargins, QPoint, QRect, QSize, QTranslator
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

LAPTOP_AVAILABLE = QRect(0, 0, 1366, 728)        # 1366x768 minus a 40 px taskbar
WIN_FRAME = QMargins(8, 31, 8, 8)                 # typical Windows 11 frame at 100%
PREFERRED = QSize(932, 800)
MINIMUM = QSize(700, 620)


def _settle(qapp):
    for _ in range(3):
        qapp.processEvents()


def _outer(client, frame):
    return client.marginsAdded(frame)


# ------------------------------------------------------------------ 1. initial geometry

def test_initial_geometry_fits_a_1366x768_laptop_screen():
    from main import fit_window_geometry

    client = fit_window_geometry(LAPTOP_AVAILABLE, PREFERRED, MINIMUM, WIN_FRAME)

    assert LAPTOP_AVAILABLE.contains(_outer(client, WIN_FRAME)), (
        f"window frame {_outer(client, WIN_FRAME)} leaves the available area {LAPTOP_AVAILABLE}")
    assert client.width() == PREFERRED.width(), "width fits as-is, it must not shrink"
    assert client.height() == LAPTOP_AVAILABLE.height() - WIN_FRAME.top() - WIN_FRAME.bottom()
    assert client.height() >= MINIMUM.height()


def test_initial_geometry_keeps_the_preferred_size_centred_on_a_large_screen():
    from main import fit_window_geometry

    avail = QRect(0, 0, 1920, 1040)
    client = fit_window_geometry(avail, PREFERRED, MINIMUM, WIN_FRAME)
    outer = _outer(client, WIN_FRAME)

    assert client.size() == PREFERRED
    assert avail.contains(outer)
    assert abs(outer.center().x() - avail.center().x()) <= 1
    assert abs(outer.center().y() - avail.center().y()) <= 1


def test_initial_geometry_never_goes_below_the_minimum_and_keeps_the_title_bar_reachable():
    from main import fit_window_geometry

    tiny = QRect(0, 0, 680, 560)   # e.g. 1366x768 at 200 % scaling
    client = fit_window_geometry(tiny, PREFERRED, MINIMUM, WIN_FRAME)
    outer = _outer(client, WIN_FRAME)

    assert client.size() == MINIMUM
    assert outer.topLeft() == tiny.topLeft(), "title bar must stay on-screen to be draggable"


def test_initial_geometry_respects_a_secondary_screen_origin():
    from main import fit_window_geometry

    left_monitor = QRect(-1366, 200, 1366, 728)
    client = fit_window_geometry(left_monitor, PREFERRED, MINIMUM, WIN_FRAME)

    assert left_monitor.contains(_outer(client, WIN_FRAME))


def test_place_on_screen_fits_the_real_main_window(main_window, qapp):
    from main import place_on_screen

    win = main_window
    place_on_screen(win, available=LAPTOP_AVAILABLE)
    _settle(qapp)

    assert win.height() >= win.minimumHeight()
    assert win.width() >= win.minimumSizeHint().width()
    # Not shown yet -> no native frame; win.pos() is where the frame's
    # top-left will go, and place_on_screen must have reserved room for a
    # frame so the first map is already inside the screen.
    outer = QRect(win.pos(), win.size().grownBy(WIN_FRAME))
    assert LAPTOP_AVAILABLE.contains(outer), f"window + Windows frame {outer} leaves {LAPTOP_AVAILABLE}"


def test_main_places_the_window_before_and_after_showing_it(monkeypatch):
    """main() must not open a fixed-size window: one placement before show()
    (estimated frame -- the first map is already on-screen) and one after
    (real frame -- exact fit)."""
    import main as main_module

    events = []

    class FakeApp:
        def __init__(self, argv):
            pass

        def exec(self):
            return 0

    class FakeTaskTab:
        def start_live_retention_checks(self):
            pass  # main() starts the in-app Live WAV retention timer

    class FakeSettingsTab:
        def start_update_check(self, auto=False):
            events.append("update_check")  # main() starts the weekly update check last
            return False

    class FakeWindow:
        task_tab = FakeTaskTab()
        settings_tab = FakeSettingsTab()

        def resize(self, *a):
            events.append("resize")

        def show(self):
            events.append("show")

    monkeypatch.setattr(main_module, "QApplication", FakeApp)
    monkeypatch.setattr(main_module, "MainWindow", FakeWindow)
    monkeypatch.setattr(main_module, "place_on_screen", lambda win: events.append("place"))
    monkeypatch.setattr(main_module.live_capture, "sweep_stale_live_leftovers", lambda *a, **k: None)
    monkeypatch.setattr(main_module.sys, "exit", lambda code=0: None)
    if main_module.sys.platform == "win32":
        import ctypes
        monkeypatch.setattr(ctypes.windll.shell32, "SetCurrentProcessExplicitAppUserModelID", lambda *_: 0)

    main_module.main()

    assert events == ["place", "show", "place", "update_check"]


# ------------------------------------------------------------------ 2. chips row

def test_rebuilding_the_profile_chips_leaves_no_stale_visible_chip(main_window, qapp):
    tt = main_window.task_tab
    tt._update_chips()
    tt._update_chips()   # no event loop in between: deleteLater() hasn't run

    visible = [w for w in tt.chips_wrap.findChildren(QLabel) if w.isVisibleTo(tt.chips_wrap)]
    assert len(visible) == tt.chips_flow.count(), (
        f"{len(visible)} chip labels visible, {tt.chips_flow.count()} in the row -- "
        "the replaced ones still paint until the event loop deletes them")


@pytest.mark.parametrize("dark", [False, True])
def test_profile_chips_are_pills(main_window, qapp, dark):
    import theme as th

    win = main_window
    win._on_theme_toggled(dark)
    win.resize(1100, 800)
    win.show()
    _settle(qapp)
    tt = win.task_tab
    chip = tt.chips_flow.itemAt(0).widget()
    img = tt.grab().toImage()
    corner = chip.mapTo(tt, QPoint(0, 0))
    edge_mid = chip.mapTo(tt, QPoint(chip.width() // 2, 0))

    assert img.pixelColor(edge_mid) == QColor(th.tokens(dark)["line2"]), "precondition: chip border sampled"
    assert img.pixelColor(corner) != QColor(th.tokens(dark)["line2"]), "chip corner is square, not a pill"


# ------------------------------------------------------------------ 3. card backgrounds

@pytest.mark.parametrize("dark", [False, True])
def test_card_rows_show_the_card_colour_not_the_page_colour(main_window, qapp, dark):
    import theme as th

    win = main_window
    win._on_theme_toggled(dark)
    win.resize(1100, 800)
    win.show()
    _settle(qapp)
    tt = win.task_tab
    card = QColor(th.tokens(dark)["card"])
    img = tt.grab().toImage()

    save_row = tt.output_browse_btn.parentWidget()
    result_head = tt.rename_speakers_btn.parentWidget()
    samples = {
        "Save to row (empty middle)": save_row.mapTo(tt, QPoint(save_row.width() // 2, 4)),
        "Log header (empty middle)": result_head.mapTo(tt, QPoint(result_head.width() // 3, 3)),
        "Log body (empty page)": tt.result_stack.mapTo(tt, QPoint(10, 10)),
        "Speakers stepper value": tt.speakers_control.stepper.value_lbl.mapTo(tt, QPoint(1, 1)),
    }
    wrong = {name: img.pixelColor(p).name() for name, p in samples.items() if img.pixelColor(p) != card}
    assert not wrong, f"expected card colour {card.name()}, got {wrong}"


@pytest.mark.parametrize("dark", [False, True])
def test_card_rounded_corners_are_not_covered_by_rows(main_window, qapp, dark):
    import theme as th

    win = main_window
    win._on_theme_toggled(dark)
    win.resize(1100, 800)
    win.show()
    _settle(qapp)
    tt = win.task_tab
    bg = QColor(th.tokens(dark)["bg"])
    img = tt.grab().toImage()
    for card in (tt.list_card, tt.result_card):
        # 1 px inside the bounding box at each corner: outside an 8 px
        # radius, so the page shows through unless a row paints over it.
        for x, y in ((1, 1), (card.width() - 2, 1), (1, card.height() - 2), (card.width() - 2, card.height() - 2)):
            p = card.mapTo(tt, QPoint(x, y))
            assert img.pixelColor(p) == bg, f"{card is tt.list_card and 'list' or 'log'} card corner ({x},{y}) covered"


# ------------------------------------------------------------------ 4. Speakers control

class _LongAutoTranslator(QTranslator):
    def translate(self, context, source, disambiguation=None, n=-1):
        return "Automatischhhhhhhh" if source == "Auto" else None

    def isEmpty(self):
        return False


def _host(control):
    host = QWidget()
    lay = QHBoxLayout(host)
    lay.addStretch(1)
    lay.addWidget(control)
    host.resize(700, 60)
    host.show()
    return host


def _segment_x(sc, host):
    return sc.segment.mapTo(host, QPoint(0, 0)).x()


def _cycle_positions(sc, host, qapp):
    xs = {}
    for mode, value in (("auto", 2), ("exact", 2), ("exact", 12), ("range", 2), ("range", 12), ("auto", 12)):
        sc.set_state(mode, value)
        _settle(qapp)
        xs[(mode, value)] = _segment_x(sc, host)
    return xs


def test_speakers_segment_does_not_move_when_switching_modes(qapp):
    import theme as th
    from task_tab import SpeakersControl

    sc = SpeakersControl(th.tokens(True))
    host = _host(sc)
    _settle(qapp)

    xs = _cycle_positions(sc, host, qapp)
    assert len(set(xs.values())) == 1, f"segment x per state: {xs}"
    host.close()


def test_speakers_segment_stays_put_and_unclipped_in_a_long_locale(qapp):
    import theme as th
    from task_tab import SpeakersControl

    sc = SpeakersControl(th.tokens(True))
    host = _host(sc)
    tr = _LongAutoTranslator()
    qapp.installTranslator(tr)
    try:
        sc.retranslate_ui()
        _settle(qapp)
        xs = _cycle_positions(sc, host, qapp)
        assert len(set(xs.values())) == 1, f"segment x per state: {xs}"

        sc.set_state("auto", 2)
        _settle(qapp)
        lbl = sc.stepper.value_lbl
        assert lbl.text() == "Automatischhhhhhhh"
        assert lbl.width() >= lbl.sizeHint().width(), "long Auto label clipped"
        assert lbl.minimumWidth() >= lbl.sizeHint().width(), "layout may still squeeze it at min width"
    finally:
        qapp.removeTranslator(tr)
        sc.retranslate_ui()
        host.close()


# ------------------------------------------- 5. taskbar identity (T16 finding 21)
# The process sets the same AppUserModelID as setup.ps1's Scribby.lnk (pinned
# equal by tests/test_setup_shortcuts.py), before any window exists; a failed
# call never stops the app.

def _run_main_with_fakes(monkeypatch, main_module, events):
    class FakeApp:
        def __init__(self, argv):
            events.append("app")

        def exec(self):
            return 0

    class FakeTaskTab:
        def start_live_retention_checks(self):
            pass

    class FakeSettingsTab:
        def start_update_check(self, auto=False):
            return False

    class FakeWindow:
        task_tab = FakeTaskTab()
        settings_tab = FakeSettingsTab()

        def show(self):
            events.append("show")

    monkeypatch.setattr(main_module, "QApplication", FakeApp)
    monkeypatch.setattr(main_module, "MainWindow", FakeWindow)
    monkeypatch.setattr(main_module, "place_on_screen", lambda win: None)
    monkeypatch.setattr(main_module.live_capture, "sweep_stale_live_leftovers", lambda *a, **k: None)
    monkeypatch.setattr(main_module.sys, "exit", lambda code=0: None)
    main_module.main()


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="Windows taskbar API")
def test_main_sets_the_app_user_model_id_before_the_application(monkeypatch):
    import ctypes
    import main as main_module
    events = []

    def fake_set(app_id):
        events.append(("aumid", app_id))
        return 0

    monkeypatch.setattr(ctypes.windll.shell32, "SetCurrentProcessExplicitAppUserModelID", fake_set)
    _run_main_with_fakes(monkeypatch, main_module, events)
    assert events[:2] == [("aumid", "Scribby.GUI.1"), "app"], events
    assert main_module.APP_USER_MODEL_ID == "Scribby.GUI.1"


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="Windows taskbar API")
@pytest.mark.parametrize("failure", ["raises", "hresult"])
def test_a_failed_app_user_model_id_does_not_stop_startup(monkeypatch, failure):
    import ctypes
    import main as main_module

    def fake_set(app_id):
        if failure == "raises":
            raise OSError("refused")
        return -2147024809  # E_INVALIDARG

    monkeypatch.setattr(ctypes.windll.shell32, "SetCurrentProcessExplicitAppUserModelID", fake_set)
    assert main_module.set_process_app_user_model_id() is False
    events = []
    _run_main_with_fakes(monkeypatch, main_module, events)
    assert events == ["app", "show"], events


def test_app_user_model_id_is_a_no_op_off_windows(monkeypatch):
    import main as main_module
    monkeypatch.setattr(main_module.sys, "platform", "linux")
    assert main_module.set_process_app_user_model_id() is False
