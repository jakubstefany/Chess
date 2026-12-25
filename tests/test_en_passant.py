import copy
import unittest
from unittest.mock import patch

from chess import StavHry


def blank_game(color="w", pieces=()):
    game = StavHry()
    game.sachovnica = [["--"] * 8 for _ in range(8)]
    game.na_tahu = color
    pieces = tuple(pieces)
    if any(piece == "wK" for _, _, piece in pieces):
        game.sachovnica[7][4] = "--"
    if any(piece == "bK" for _, _, piece in pieces):
        game.sachovnica[0][4] = "--"
    game.pozicia_bieleho_krala = (4, 7)
    game.pozicia_cierneho_krala = (4, 0)
    game.sachovnica[7][4] = "wK"
    game.sachovnica[0][4] = "bK"
    for x, y, piece in pieces:
        game.sachovnica[y][x] = piece
        if piece == "wK":
            game.pozicia_bieleho_krala = (x, y)
        elif piece == "bK":
            game.pozicia_cierneho_krala = (x, y)
    game.bielych = sum(piece.startswith("w") for row in game.sachovnica for piece in row)
    game.ciernych = sum(piece.startswith("b") for row in game.sachovnica for piece in row)
    game.historia_pozicii = {game._kluc_pozicie(): 1}
    return game


def full_state(game):
    return copy.deepcopy(vars(game))


class EnPassantTests(unittest.TestCase):
    def test_white_en_passant_both_directions(self):
        for start_x, destination_x in ((3, 4), (5, 4)):
            with self.subTest(start_x=start_x):
                game = blank_game("w", ((start_x, 3, "wP"), (4, 3, "bP")))
                game.en_passant_possible = (2, 4)
                before_counts = game.bielych, game.ciernych
                game.tah(chr(97 + start_x) + "5", "e6")
                self.assertEqual(game.sachovnica[2][4], "wP")
                self.assertEqual(game.sachovnica[3][start_x], "--")
                self.assertEqual(game.sachovnica[3][4], "--")
                self.assertEqual(game.ciernych, before_counts[1] - 1)
                self.assertEqual(game.bielych, before_counts[0])
                self.assertEqual(game.na_tahu, "b")
                self.assertIsNone(game.en_passant_possible)
                self.assertFalse(game.en_passant_sa_deje)

    def test_black_en_passant_both_directions(self):
        for start_x in (3, 5):
            with self.subTest(start_x=start_x):
                game = blank_game("b", ((start_x, 4, "bP"), (4, 4, "wP")))
                game.en_passant_possible = (5, 4)
                before_counts = game.bielych, game.ciernych
                game.tah(chr(97 + start_x) + "4", "e3")
                self.assertEqual(game.sachovnica[5][4], "bP")
                self.assertEqual(game.sachovnica[4][start_x], "--")
                self.assertEqual(game.sachovnica[4][4], "--")
                self.assertEqual(game.bielych, before_counts[0] - 1)
                self.assertEqual(game.ciernych, before_counts[1])
                self.assertEqual(game.na_tahu, "w")
                self.assertIsNone(game.en_passant_possible)
                self.assertFalse(game.en_passant_sa_deje)

    def test_legal_two_square_pawn_advance_sets_intermediate_target(self):
        game = blank_game("w", ((4, 6, "wP"), (4, 1, "bP")))
        game.tah("e2", "e4")
        self.assertEqual(game.en_passant_possible, (5, 4))
        self.assertEqual(game.sachovnica[4][4], "wP")
        self.assertEqual(game.na_tahu, "b")
        game.tah("e7", "e5")
        self.assertEqual(game.en_passant_possible, (2, 4))

    def test_successful_intervening_move_expires_availability(self):
        game = blank_game("b", ((4, 4, "wP"), (3, 4, "bP"), (0, 1, "bP"), (7, 6, "wP")))
        game.en_passant_possible = (5, 4)
        game.tah("a7", "a6")
        self.assertIsNone(game.en_passant_possible)
        self.assertEqual(game.na_tahu, "w")
        game.tah("h2", "h3")
        self.assertIsNone(game.en_passant_possible)
        self.assertEqual(game.na_tahu, "b")
        before = full_state(game)
        game.tah("d4", "e3")
        self.assertEqual(vars(game), before)

    def test_rejected_move_preserves_available_target_and_all_state(self):
        game = blank_game("w", ((0, 3, "bR"), (7, 3, "wK"), (5, 3, "bP"), (6, 3, "wP")))
        game.en_passant_possible = (2, 5)
        before = full_state(game)
        game.tah("g5", "f6")
        self.assertEqual(vars(game), before)

    def test_two_pawns_can_capture_same_target(self):
        for start_x in (3, 5):
            with self.subTest(start_x=start_x):
                game = blank_game("w", ((3, 3, "wP"), (5, 3, "wP"), (4, 3, "bP")))
                game.en_passant_possible = (2, 4)
                game.tah(chr(97 + start_x) + "5", "e6")
                self.assertEqual(game.sachovnica[2][4], "wP")
                self.assertEqual(game.sachovnica[3][4], "--")
                self.assertEqual(game.ciernych, 1)
                self.assertEqual(game.na_tahu, "b")

    def test_rejects_missing_or_wrong_color_captured_piece(self):
        for captured_piece in ("--", "wP", "bN", "wN"):
            with self.subTest(captured_piece=captured_piece):
                game = blank_game("w", ((3, 3, "wP"),))
                if captured_piece != "--":
                    game.sachovnica[3][4] = captured_piece
                    if captured_piece.startswith("w"):
                        game.bielych += 1
                    else:
                        game.ciernych += 1
                game.en_passant_possible = (2, 4)
                before = full_state(game)
                game.tah("d5", "e6")
                self.assertEqual(vars(game), before)

    def test_rejects_en_passant_exposing_horizontal_vertical_and_diagonal_attacks(self):
        cases = (
            ("horizontal", ((0, 3, "bR"), (7, 3, "wK"), (5, 3, "bP"), (6, 3, "wP")), "g5", "f6", (2, 5)),
            ("vertical", ((4, 0, "bR"), (4, 7, "wK"), (3, 3, "bP"), (4, 3, "wP"), (7, 0, "bK")), "e5", "d6", (2, 3)),
            ("diagonal", ((0, 0, "bB"), (4, 4, "wK"), (4, 3, "bP"), (3, 3, "wP"), (7, 0, "bK")), "d5", "e6", (2, 4)),
        )
        for label, pieces, start, end, target in cases:
            with self.subTest(ray=label):
                game = blank_game("w", pieces)
                game.en_passant_possible = target
                before = full_state(game)
                game.tah(start, end)
                self.assertEqual(vars(game), before)

    def test_en_passant_can_resolve_existing_check(self):
        game = blank_game("w", ((4, 4, "wK"), (4, 3, "wP"), (3, 3, "bP"), (7, 0, "bK")))
        game.en_passant_possible = (2, 3)
        self.assertTrue(game.je_kral_v_sachu("w"))
        game.tah("e5", "d6")
        self.assertEqual(game.sachovnica[2][3], "wP")
        self.assertEqual(game.sachovnica[3][3], "--")
        self.assertFalse(game.je_kral_v_sachu("w"))
        self.assertEqual(game.na_tahu, "b")

    def test_en_passant_simulation_restores_all_three_squares(self):
        game = blank_game("w", ((3, 3, "wP"), (4, 3, "bP")))
        game.en_passant_possible = (2, 4)
        game.en_passant_sa_deje = True
        before = full_state(game)
        self.assertTrue(game.validuj_bezpecnost_tahu(3, 3, 4, 2))
        self.assertEqual(vars(game), before)

    def test_en_passant_simulation_restores_state_if_check_detection_raises(self):
        game = blank_game("w", ((3, 3, "wP"), (4, 3, "bP")))
        game.en_passant_possible = (2, 4)
        game.en_passant_sa_deje = True
        before = full_state(game)
        with patch.object(game, "je_kral_v_sachu", side_effect=RuntimeError("check detection")):
            with self.assertRaises(RuntimeError):
                game.validuj_bezpecnost_tahu(3, 3, 4, 2)
        self.assertEqual(vars(game), before)

    def test_rejected_en_passant_preserves_temporary_flag(self):
        for prior_flag in (False, True):
            with self.subTest(prior_flag=prior_flag):
                game = blank_game("w", ((0, 3, "bR"), (7, 3, "wK"), (5, 3, "bP"), (6, 3, "wP")))
                game.en_passant_possible = (2, 5)
                game.en_passant_sa_deje = prior_flag
                before = full_state(game)
                game.tah("g5", "f6")
                self.assertEqual(vars(game), before)

    def test_tah_restores_temporary_flag_when_check_detection_raises(self):
        game = blank_game("w", ((3, 3, "wP"), (4, 3, "bP")))
        game.en_passant_possible = (2, 4)
        before = full_state(game)
        with patch.object(game, "je_kral_v_sachu", side_effect=RuntimeError("check detection")):
            with self.assertRaises(RuntimeError):
                game.tah("d5", "e6")
        self.assertEqual(vars(game), before)


if __name__ == "__main__":
    unittest.main()
