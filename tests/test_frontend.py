"""Headless interaction and rendering checks for the Tk chess interface."""
import copy
import unittest
from types import SimpleNamespace

from chess import StavHry
from chess_frontend import SachovyFrontend, VELKOST_POLICKA


class CanvasStub:
    def __init__(self):
        self.items = []

    def delete(self, _tag):
        self.items.clear()

    def create_rectangle(self, *coords, **options):
        self.items.append(("rectangle", coords, options))

    def create_image(self, *coords, **options):
        self.items.append(("image", coords, options))

    def create_text(self, *coords, **options):
        self.items.append(("text", coords, options))


class LabelStub:
    def __init__(self):
        self.text = ""

    def configure(self, **options):
        self.text = options["text"]


def frontend(engine):
    ui = SachovyFrontend.__new__(SachovyFrontend)
    ui.engine = engine
    ui.canvas = CanvasStub()
    ui.status_label = LabelStub()
    ui.obrazky = {piece: piece for color in "wb" for piece in
                  (color + "P", color + "R", color + "N", color + "B", color + "Q", color + "K")}
    ui.vybrany_start = None
    ui.ponuka_remizy_od = None
    ui.vykresli_ponuku_remizy = lambda: None
    return ui


def click_square(ui, square):
    x = ord(square[0]) - 97
    y = 8 - int(square[1])
    ui.klik_mysou(SimpleNamespace(
        x=x * VELKOST_POLICKA + VELKOST_POLICKA // 2,
        y=y * VELKOST_POLICKA + VELKOST_POLICKA // 2,
    ))


def board_piece(ui, square):
    x = (ord(square[0]) - 97) * VELKOST_POLICKA + VELKOST_POLICKA // 2
    y = (8 - int(square[1])) * VELKOST_POLICKA + VELKOST_POLICKA // 2
    return next(item[2]["image"] for item in ui.canvas.items
                if item[0] == "image" and item[1] == (x, y))


def position(pieces, turn="w"):
    game = StavHry()
    game.sachovnica = [["--"] * 8 for _ in range(8)]
    game.na_tahu = turn
    for square, piece in pieces.items():
        x, y = ord(square[0]) - 97, 8 - int(square[1])
        game.sachovnica[y][x] = piece
        if piece == "wK":
            game.pozicia_bieleho_krala = (x, y)
        elif piece == "bK":
            game.pozicia_cierneho_krala = (x, y)
    game.bielych = sum(piece[0] == "w" for row in game.sachovnica for piece in row)
    game.ciernych = sum(piece[0] == "b" for row in game.sachovnica for piece in row)
    game.biely_kral_pohyb = "e1" not in pieces or pieces["e1"] != "wK"
    game.cierny_kral_pohyb = "e8" not in pieces or pieces["e8"] != "bK"
    game.biela_lava_veza_rosada_zakazana = pieces.get("a1") != "wR"
    game.biela_prava_veza_rosada_zakazana = pieces.get("h1") != "wR"
    game.cierna_lava_veza_rosada_zakazana = pieces.get("a8") != "bR"
    game.cierna_prava_veza_rosada_zakazana = pieces.get("h8") != "bR"
    game.historia_pozicii = {game._kluc_pozicie(): 1}
    return game


class FrontendTests(unittest.TestCase):
    def test_initial_render_status_and_selected_square(self):
        ui = frontend(StavHry())
        ui.vykresli_vsetko()
        self.assertEqual(ui.status_label.text, "Na ťahu: Biely")
        self.assertEqual(sum(item[0] == "rectangle" for item in ui.canvas.items), 64)
        self.assertEqual(board_piece(ui, "e1"), "wK")
        click_square(ui, "e2")
        selected = [item for item in ui.canvas.items
                    if item[0] == "rectangle" and item[2].get("width") == 4]
        self.assertEqual(len(selected), 1)

    def test_valid_move_updates_turn_and_invalid_move_does_not(self):
        ui = frontend(StavHry())
        ui.vykresli_vsetko()
        click_square(ui, "e2")
        click_square(ui, "e4")
        self.assertEqual(board_piece(ui, "e4"), "wP")
        self.assertEqual(ui.status_label.text, "Na ťahu: Čierny")
        click_square(ui, "e7")
        click_square(ui, "e4")
        self.assertEqual(board_piece(ui, "e4"), "wP")
        self.assertEqual(ui.status_label.text, "Na ťahu: Čierny")

    def test_castling_and_en_passant_render_from_backend_board(self):
        castle = position({"e1": "wK", "h1": "wR", "a8": "bK"})
        ui = frontend(castle)
        ui.vykresli_vsetko()
        click_square(ui, "e1")
        click_square(ui, "g1")
        self.assertEqual(board_piece(ui, "g1"), "wK")
        self.assertEqual(board_piece(ui, "f1"), "wR")
        self.assertEqual(ui.status_label.text, "Na ťahu: Čierny")

        ep = position({"e1": "wK", "e8": "bK", "e5": "wP", "d5": "bP"})
        ep.en_passant_possible = (2, 3)
        ep.historia_pozicii = {ep._kluc_pozicie(): 1}
        ui = frontend(ep)
        ui.vykresli_vsetko()
        click_square(ui, "e5")
        click_square(ui, "d6")
        self.assertEqual(board_piece(ui, "d6"), "wP")
        self.assertFalse(any(item[0] == "image" and item[1] == (3 * 64 + 32, 3 * 64 + 32)
                             for item in ui.canvas.items))
        self.assertEqual(ui.status_label.text, "Na ťahu: Čierny")

    def test_promotion_pauses_turn_and_uses_only_backend_color_choices(self):
        game = position({"e1": "wK", "h6": "bK", "a7": "wP"})
        ui = frontend(game)
        ui.vykresli_vsetko()
        click_square(ui, "a7")
        click_square(ui, "a8")
        self.assertTrue(game.promocia_caka)
        self.assertEqual(ui.status_label.text, "Na ťahu: Biely")
        choices = [item[2]["image"] for item in ui.canvas.items
                   if item[0] == "image" and item[1][0] >= 512]
        self.assertEqual(choices, ["wQ", "wR", "wB", "wN"])
        click_square(ui, "e1")
        self.assertTrue(game.promocia_caka)
        ui.klik_mysou(SimpleNamespace(x=8 * 64 + 20, y=20))
        self.assertFalse(game.promocia_caka)
        self.assertEqual(game.na_tahu, "b")
        self.assertEqual(ui.status_label.text, "Na ťahu: Čierny")

    def test_check_and_terminal_results_are_read_from_backend(self):
        checked = position({"e1": "wK", "e8": "bK", "e7": "bR"})
        ui = frontend(checked)
        ui.vykresli_vsetko()
        self.assertEqual(ui.status_label.text, "Biely je v šachu!")
        for result, expected in (("w", "Šachmat – vyhral biely!"),
                                 ("b", "Šachmat – vyhral čierny!"),
                                 ("remiza", "Koniec hry – remíza")):
            checked.hra_skoncila = True
            checked.vysledok_hry = result
            ui.vykresli_vsetko()
            self.assertEqual(ui.status_label.text, expected)

    def test_checkmate_move_disables_further_board_moves(self):
        game = position({"f6": "wK", "g6": "wQ", "h8": "bK"})
        ui = frontend(game)
        ui.vykresli_vsetko()
        click_square(ui, "g6")
        click_square(ui, "g7")
        self.assertTrue(game.hra_skoncila)
        self.assertEqual(ui.status_label.text, "Šachmat – vyhral biely!")
        board = copy.deepcopy(game.sachovnica)
        click_square(ui, "h8")
        click_square(ui, "h7")
        self.assertEqual(game.sachovnica, board)

    def test_draw_offer_rejection_preserves_engine_and_acceptance_finishes_game(self):
        game = StavHry()
        ui = frontend(game)
        ui.vykresli_vsetko()
        before = copy.deepcopy(vars(game))
        ui.ponukni_remizu()
        self.assertEqual(ui.ponuka_remizy_od, "w")
        self.assertEqual(vars(game), before)
        click_square(ui, "e2")
        click_square(ui, "e4")
        self.assertEqual(vars(game), before)
        ui.odmietni_remizu()
        self.assertIsNone(ui.ponuka_remizy_od)
        self.assertEqual(vars(game), before)
        ui.ponukni_remizu()
        ui.prijmi_remizu()
        self.assertTrue(game.hra_skoncila)
        self.assertEqual(game.vysledok_hry, "remiza")
        self.assertEqual(ui.status_label.text, "Koniec hry – remíza")
        before = copy.deepcopy(vars(game))
        click_square(ui, "e2")
        self.assertEqual(vars(game), before)

    def test_draw_offer_blocked_during_promotion_and_game_end(self):
        game = position({"e1": "wK", "h6": "bK", "a7": "wP"})
        ui = frontend(game)
        game.tah("a7", "a8")
        ui.ponukni_remizu()
        self.assertIsNone(ui.ponuka_remizy_od)
        game.dokonci_promociu("wQ")
        game.prijmi_remizu()
        self.assertTrue(game.hra_skoncila)
        ui.vykresli_vsetko()
        ui.ponukni_remizu()
        self.assertIsNone(ui.ponuka_remizy_od)

    def test_new_game_replaces_backend_and_clears_frontend_pending_state(self):
        game = StavHry()
        game.pocet_poltahov = 77
        game.en_passant_possible = (2, 3)
        game.hra_skoncila = True
        game.vysledok_hry = "remiza"
        ui = frontend(game)
        ui.vybrany_start = "e2"
        ui.ponuka_remizy_od = "w"
        ui.nova_hra()
        self.assertIsNot(ui.engine, game)
        self.assertEqual(ui.engine.na_tahu, "w")
        self.assertEqual(ui.engine.pocet_poltahov, 0)
        self.assertEqual(ui.engine.historia_pozicii, {ui.engine._kluc_pozicie(): 1})
        self.assertIsNone(ui.engine.en_passant_possible)
        self.assertFalse(ui.engine.hra_skoncila)
        self.assertIsNone(ui.engine.vysledok_hry)
        self.assertIsNone(ui.vybrany_start)
        self.assertIsNone(ui.ponuka_remizy_od)
        self.assertEqual(ui.status_label.text, "Na ťahu: Biely")
        self.assertEqual(ui.engine.sachovnica[6][4], "wP")
        self.assertEqual((ui.engine.bielych, ui.engine.ciernych), (16, 16))
        self.assertEqual((ui.engine.pozicia_bieleho_krala, ui.engine.pozicia_cierneho_krala),
                         ((4, 7), (4, 0)))
        self.assertFalse(any((ui.engine.biely_kral_pohyb, ui.engine.cierny_kral_pohyb,
                              ui.engine.biela_lava_veza_rosada_zakazana,
                              ui.engine.biela_prava_veza_rosada_zakazana,
                              ui.engine.cierna_lava_veza_rosada_zakazana,
                              ui.engine.cierna_prava_veza_rosada_zakazana)))


if __name__ == "__main__":
    unittest.main()
