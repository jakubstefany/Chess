"""Automatic draw rules, with compact custom-board fixtures."""
import copy
import unittest

from chess import StavHry


def square(name):
    return ord(name[0]) - 97, 8 - int(name[1])


def position(pieces, turn="w", ep=None):
    game = StavHry()
    game.sachovnica = [["--"] * 8 for _ in range(8)]
    game.na_tahu = turn
    game.en_passant_possible = ep
    for name, piece in pieces.items():
        x, y = square(name)
        game.sachovnica[y][x] = piece
        if piece == "wK":
            game.pozicia_bieleho_krala = (x, y)
        elif piece == "bK":
            game.pozicia_cierneho_krala = (x, y)
    game.bielych = sum(p[0] == "w" for row in game.sachovnica for p in row)
    game.ciernych = sum(p[0] == "b" for row in game.sachovnica for p in row)
    game.biely_kral_pohyb = "e1" not in pieces or pieces["e1"] != "wK"
    game.cierny_kral_pohyb = "e8" not in pieces or pieces["e8"] != "bK"
    game.biela_lava_veza_rosada_zakazana = pieces.get("a1") != "wR"
    game.biela_prava_veza_rosada_zakazana = pieces.get("h1") != "wR"
    game.cierna_lava_veza_rosada_zakazana = pieces.get("a8") != "bR"
    game.cierna_prava_veza_rosada_zakazana = pieces.get("h8") != "bR"
    game.historia_pozicii = {game._kluc_pozicie(): 1}
    return game


class DrawConditionTests(unittest.TestCase):
    def assert_draw(self, game):
        self.assertTrue(game.hra_skoncila)
        self.assertEqual(game.vysledok_hry, "remiza")

    def test_counter_initial_increment_threshold_and_terminal_lock(self):
        game = StavHry()
        self.assertEqual(game.pocet_poltahov, 0)
        self.assertEqual(game.historia_pozicii, {game._kluc_pozicie(): 1})
        game.pocet_poltahov = 98
        game.tah("g1", "f3")
        self.assertEqual(game.pocet_poltahov, 99)
        self.assertFalse(game.hra_skoncila)
        game.tah("g8", "f6")
        self.assertEqual(game.pocet_poltahov, 100)
        self.assert_draw(game)
        before = copy.deepcopy(vars(game))
        game.tah("f3", "g1")
        game.dokonci_promociu("wQ")
        self.assertEqual(vars(game), before)

    def test_invalid_moves_and_safety_simulation_preserve_draw_state(self):
        game = StavHry()
        before = copy.deepcopy(vars(game))
        game.tah("e2", "e5")
        self.assertTrue(game.validuj_bezpecnost_tahu(6, 7, 5, 5))
        self.assertEqual(vars(game), before)

    def test_pawn_move_and_capture_reset_counter_and_history(self):
        game = StavHry()
        game.pocet_poltahov = 42
        game.tah("e2", "e3")
        self.assertEqual(game.pocet_poltahov, 0)
        self.assertEqual(game.historia_pozicii, {game._kluc_pozicie(): 1})

        game = position({"e1": "wK", "e8": "bK", "a3": "wR", "a5": "bN"})
        game.pocet_poltahov = 17
        game.tah("a3", "a5")
        self.assertEqual(game.pocet_poltahov, 0)
        self.assertEqual(game.ciernych, 1)
        self.assertEqual(game.historia_pozicii, {game._kluc_pozicie(): 1})

    def test_castling_and_lost_right_clear_history_without_counter_reset(self):
        game = position({"e1": "wK", "e8": "bK", "a1": "wR", "h1": "wR"})
        game.pocet_poltahov = 12
        game.tah("e1", "g1")
        self.assertEqual(game.pocet_poltahov, 13)
        self.assertEqual(game.historia_pozicii, {game._kluc_pozicie(): 1})

        game = position({"e1": "wK", "e8": "bK", "a1": "wR", "h1": "wR"})
        game.pocet_poltahov = 12
        game.tah("a1", "a2")
        self.assertEqual(game.pocet_poltahov, 13)
        self.assertFalse(game._prava_rosady()[0])
        self.assertTrue(game._prava_rosady()[1])
        self.assertEqual(game.historia_pozicii, {game._kluc_pozicie(): 1})

    def test_repetition_draw_occurs_on_third_identical_position(self):
        game = StavHry()
        moves = (("g1", "f3"), ("g8", "f6"), ("f3", "g1"), ("f6", "g8")) * 2
        for index, (start, end) in enumerate(moves):
            game.tah(start, end)
            if index < len(moves) - 1:
                self.assertFalse(game.hra_skoncila)
        self.assert_draw(game)
        self.assertEqual(game.historia_pozicii[game._kluc_pozicie()], 3)

    def test_position_key_includes_turn_board_and_castling_rights(self):
        game = StavHry()
        key = game._kluc_pozicie()
        game.na_tahu = "b"
        self.assertNotEqual(game._kluc_pozicie(), key)
        game.na_tahu = "w"
        game.biely_kral_pohyb = True
        self.assertNotEqual(game._kluc_pozicie(), key)
        game.biely_kral_pohyb = False
        game.sachovnica[5][0] = "wN"
        self.assertNotEqual(game._kluc_pozicie(), key)

    def test_position_key_only_includes_legal_en_passant_target(self):
        pieces = {"e1": "wK", "e8": "bK", "e5": "wP", "d5": "bP"}
        with_target = position(pieces, ep=(2, 3))
        without_target = position(pieces)
        self.assertEqual(with_target._kluc_pozicie()[-1], (2, 3))
        self.assertNotEqual(with_target._kluc_pozicie(), without_target._kluc_pozicie())

        no_capturer = position({"e1": "wK", "e8": "bK", "d5": "bP"}, ep=(2, 3))
        self.assertIsNone(no_capturer._kluc_pozicie()[-1])
        illegal = position({"a5": "wK", "h5": "bR", "c5": "wP", "b5": "bP", "h8": "bK"}, ep=(2, 1))
        before = copy.deepcopy(vars(illegal))
        self.assertIsNone(illegal._kluc_pozicie()[-1])
        self.assertEqual(vars(illegal), before)

    def test_insufficient_material_exact_supported_cases(self):
        cases = (
            ({"e1": "wK", "e8": "bK"}, True),
            ({"e1": "wK", "e8": "bK", "c1": "wB"}, True),
            ({"e1": "wK", "e8": "bK", "c1": "bN"}, True),
            ({"e1": "wK", "e8": "bK", "c1": "wB", "f8": "bB"}, True),
            ({"e1": "wK", "e8": "bK", "c1": "wB", "h7": "bB"}, False),
            ({"e1": "wK", "e8": "bK", "c1": "wB", "f8": "bN"}, False),
            ({"e1": "wK", "e8": "bK", "c1": "wN", "f8": "wN"}, False),
            ({"e1": "wK", "e8": "bK", "c1": "wQ"}, False),
        )
        for pieces, expected in cases:
            with self.subTest(pieces=pieces):
                self.assertIs(position(pieces).je_nedostatok_materialu(), expected)

    def test_insufficient_material_draws_after_a_committed_move(self):
        game = position({"e1": "wK", "e8": "bK", "c1": "wB"})
        game.tah("c1", "d2")
        self.assert_draw(game)

    def test_same_color_promoted_bishops_are_insufficient(self):
        game = position({"e1": "wK", "e8": "bK", "a8": "wB", "c8": "bB"})
        self.assertTrue(game.je_nedostatok_materialu())
        game.sachovnica[0][2] = "--"
        game.sachovnica[1][2] = "bB"
        self.assertFalse(game.je_nedostatok_materialu())

    def test_checkmate_precedes_hundred_half_move_draw(self):
        game = position({"f6": "wK", "g6": "wQ", "h8": "bK"})
        game.pocet_poltahov = 99
        game.tah("g6", "g7")
        self.assertEqual(game.pocet_poltahov, 100)
        self.assertTrue(game.hra_skoncila)
        self.assertEqual(game.vysledok_hry, "w")

    def test_promotion_changes_counter_history_and_result_only_when_completed(self):
        game = position({"e1": "wK", "h6": "bK", "a7": "wP"})
        game.pocet_poltahov = 99
        before = copy.deepcopy(game.historia_pozicii)
        game.tah("a7", "a8")
        self.assertTrue(game.promocia_caka)
        self.assertEqual(game.pocet_poltahov, 99)
        self.assertEqual(game.historia_pozicii, before)
        self.assertFalse(game.hra_skoncila)
        game.dokonci_promociu("wQ")
        self.assertEqual(game.pocet_poltahov, 0)
        self.assertEqual(game.historia_pozicii, {game._kluc_pozicie(): 1})
        self.assertFalse(game.hra_skoncila)

    def test_en_passant_capture_resets_counter_and_history(self):
        game = position({"e1": "wK", "e8": "bK", "e5": "wP", "d5": "bP"}, ep=(2, 3))
        game.pocet_poltahov = 20
        game.tah("e5", "d6")
        self.assertEqual(game.pocet_poltahov, 0)
        self.assertEqual(game.ciernych, 1)
        self.assertIsNone(game.en_passant_possible)
        self.assertEqual(game.historia_pozicii, {game._kluc_pozicie(): 1})

    def test_simulations_do_not_change_counter_or_history_even_on_exception(self):
        game = position({"e1": "wK", "e8": "bK", "e5": "wP", "d5": "bP"}, ep=(2, 3))
        before = copy.deepcopy(vars(game))
        self.assertTrue(game.validuj_bezpecnost_tahu(4, 3, 3, 2))
        self.assertEqual(vars(game), before)
        with unittest.mock.patch.object(game, "je_kral_v_sachu", side_effect=RuntimeError("probe")):
            with self.assertRaises(RuntimeError):
                game._kluc_pozicie()
        self.assertEqual(vars(game), before)


if __name__ == "__main__":
    unittest.main()
