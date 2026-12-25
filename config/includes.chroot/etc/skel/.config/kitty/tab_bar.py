"""Le schede del terminale di Orbita: pillole staccate, un punto arancione su quella aperta."""
from kitty.fast_data_types import Screen
from kitty.tab_bar import DrawData, ExtraData, TabBarData, as_rgb
from kitty.utils import color_as_int

ARANCIO, CELESTE = as_rgb(0xFF9A2E), as_rgb(0x7CB4FF)


def draw_tab(draw_data: DrawData, screen: Screen, tab: TabBarData, before: int, max_tab_length: int, index: int, is_last: bool, extra_data: ExtraData) -> int:
    fondo = as_rgb(color_as_int(draw_data.default_bg))
    pillola = as_rgb(color_as_int(draw_data.active_bg if tab.is_active else draw_data.inactive_bg))
    testo = as_rgb(color_as_int(draw_data.active_fg if tab.is_active else draw_data.inactive_fg))
    titolo = (tab.title or "").strip().rsplit("/", 1)[-1] or tab.title or "~"
    spazio = max(1, min(26, max_tab_length - 4 - (not is_last)))
    if len(titolo) > spazio:
        titolo = titolo[: spazio - 1] + "…"

    def scrivi(s: str, fg: int, bg: int) -> None:
        screen.cursor.fg, screen.cursor.bg = fg, bg
        screen.draw(s)

    screen.cursor.italic = False
    screen.cursor.bold = tab.is_active
    scrivi("\ue0b6", pillola, fondo)
    if tab.is_active:
        scrivi("● ", ARANCIO, pillola)
    elif tab.needs_attention or tab.has_activity_since_last_focus:
        scrivi("● ", CELESTE, pillola)
    else:
        scrivi(f"{index} ", testo, pillola)
    scrivi(titolo, testo, pillola)
    scrivi("\ue0b4", pillola, fondo)
    screen.cursor.bold = False
    fine = screen.cursor.x
    if not is_last:
        scrivi(" ", 0, fondo)
    return fine
