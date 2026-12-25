import copy
import unittest
from unittest.mock import patch

from chess import StavHry


RIGHTS = (
    "biely_kral_pohyb",
    "cierny_kral_pohyb",
    "biela_lava_veza_rosada_zakazana",
    "biela_prava_veza_rosada_zakazana",
    "cierna_lava_veza_rosada_zakazana",
    "cierna_prava_veza_rosada_zakazana",
)


def square_coords(square):
    return ord(square[0]) - ord("a"), 8 - int(square[1])


def blank_game(color="w", pieces=()):
    game = StavHry()
    game.sachovnica = [["--"] * 8 for _ in range(8)]
    game.na_tahu = color
    for square, piece in pieces:
        x, y = square_coords(square)
        game.sachovnica[y][x] = piece
        if piece == "wK":
            game.pozicia_bieleho_krala = (x, y)
        elif piece == "bK":
            game.pozicia_cierneho_krala = (x, y)
    game.bielych = sum(piece.startswith("w") for row in game.sachovnica for piece in row)
    game.ciernych = sum(piece.startswith("b") for row in game.sachovnica for piece in row)
    game.historia_pozicii = {game._kluc_pozicie(): 1}
    return game


def home_castle_game(color, side):
    row = "1" if color == "w" else "8"
    king = "wK" if color == "w" else "bK"
    rook = "wR" if color == "w" else "bR"
    enemy_king = "bK" if color == "w" else "wK"
    pieces = [("e" + row, king), (("h" if side == "king" else "a") + row, rook)]
    pieces.append(("a8" if color == "w" else "a1", enemy_king))
    return blank_game(color, pieces)


def castle_squares(color, side):
    row = "1" if color == "w" else "8"
    return ("e" + row, ("g" if side == "king" else "c") + row,
            ("h" if side == "king" else "a") + row,
            ("f" if side == "king" else "d") + row)


class CastlingTests(unittest.TestCase):
    def test_all_color_and_direction_combinations_commit_castling(self):
        for color in "wb":
            for side in ("king", "queen"):
                with self.subTest(color=color, side=side):
                    game = home_castle_game(color, side)
                    king_start, king_end, rook_start, rook_end = castle_squares(color, side)
                    before_counts = (game.bielych, game.ciernych)
                    game.en_passant_possible = (2, 3)
                    game.en_passant_sa_deje = True
                    game.tah(king_start, king_end)
                    kx, ky = square_coords(king_end)
                    rx, ry = square_coords(rook_end)
                    sx, sy = square_coords(king_start)
                    rsx, rsy = square_coords(rook_start)
                    king = color + "K"
                    rook = color + "R"
                    self.assertEqual(game.sachovnica[ky][kx], king)
                    self.assertEqual(game.sachovnica[ry][rx], rook)
                    self.assertEqual(game.sachovnica[sy][sx], "--")
                    self.assertEqual(game.sachovnica[rsy][rsx], "--")
                    king_attr = "pozicia_bieleho_krala" if color == "w" else "pozicia_cierneho_krala"
                    self.assertEqual(getattr(game, king_attr), (kx, ky))
                    self.assertTrue(getattr(game, "biely_kral_pohyb" if color == "w" else "cierny_kral_pohyb"))
                    right = ("biela_prava_veza_rosada_zakazana" if color == "w" and side == "king" else
                             "biela_lava_veza_rosada_zakazana" if color == "w" else
                             "cierna_prava_veza_rosada_zakazana" if side == "king" else
                             "cierna_lava_veza_rosada_zakazana")
                    self.assertTrue(getattr(game, right))
                    self.assertEqual((game.bielych, game.ciernych), before_counts)
                    self.assertEqual(game.na_tahu, "b" if color == "w" else "w")
                    self.assertIsNone(game.en_passant_possible)
                    self.assertFalse(game.en_passant_sa_deje)
                    self.assertFalse(game.rosada_sa_deje)
                    self.assertFalse(game.promocia_caka)

    def test_rights_initialize_false(self):
        game = StavHry()
        for name in RIGHTS:
            with self.subTest(right=name):
                self.assertIs(getattr(game, name), False)

    def test_king_moved_and_returned_cannot_castle(self):
        game = blank_game("w", (("e1", "wK"), ("h1", "wR"), ("a8", "bK")))
        game.tah("e1", "e2")
        game.tah("a8", "a7")
        game.tah("e2", "e1")
        game.tah("a7", "a8")
        before = copy.deepcopy(vars(game))
        game.tah("e1", "g1")
        self.assertEqual(vars(game), before)

    def test_rook_moved_and_returned_cannot_castle(self):
        game = blank_game("w", (("e1", "wK"), ("h1", "wR"), ("a8", "bK")))
        game.tah("h1", "h2")
        game.tah("a8", "a7")
        game.tah("h2", "h1")
        game.tah("a7", "a8")
        self.assertTrue(game.biela_prava_veza_rosada_zakazana)
        before = copy.deepcopy(vars(game))
        game.tah("e1", "g1")
        self.assertEqual(vars(game), before)

    def test_captured_original_rook_permanently_disables_its_right(self):
        game = blank_game("b", (("e8", "bK"), ("h8", "bR"), ("g7", "wB"), ("a1", "wK"), ("a3", "wP")))
        game.tah("e8", "e7")
        game.tah("g7", "h8")
        self.assertTrue(game.cierna_prava_veza_rosada_zakazana)
        self.assertEqual(game.sachovnica[0][7], "wB")
        self.assertEqual(game.ciernych, 1)
        game.tah("e7", "e8")
        self.assertTrue(game.cierna_prava_veza_rosada_zakazana)
        game.tah("a1", "a2")
        before = copy.deepcopy(vars(game))
        game.tah("e8", "g8")
        self.assertEqual(vars(game), before)

    def test_promoted_rook_does_not_restore_a_home_rook_right(self):
        game = blank_game("w", (("e1", "wK"), ("h1", "wR"), ("a8", "bK"), ("g7", "wP")))
        game.biela_prava_veza_rosada_zakazana = True
        game.sachovnica[7][7] = "--"
        game.sachovnica[0][7] = "bR"
        game.tah("g7", "h8")
        self.assertTrue(game.promocia_caka)
        game.dokonci_promociu("wR")
        self.assertTrue(game.biela_prava_veza_rosada_zakazana)
        game.na_tahu = "w"
        before = copy.deepcopy(vars(game))
        game.tah("e1", "g1")
        self.assertEqual(vars(game), before)

    def test_missing_or_wrong_color_rook_rejects_castling(self):
        for rook in ("--", "bR"):
            with self.subTest(rook=rook):
                game = blank_game("w", (("e1", "wK"), ("a8", "bK")))
                game.sachovnica[7][7] = rook
                before = copy.deepcopy(vars(game))
                game.tah("e1", "g1")
                self.assertEqual(vars(game), before)

    def test_occupied_squares_between_king_and_rook_reject(self):
        for side, blocker in (("king", "f1"), ("queen", "b1"), ("queen", "d1")):
            with self.subTest(side=side, blocker=blocker):
                game = home_castle_game("w", side)
                x, y = square_coords(blocker)
                game.sachovnica[y][x] = "wN"
                game.bielych += 1
                before = copy.deepcopy(vars(game))
                game.tah(*castle_squares("w", side)[:2])
                self.assertEqual(vars(game), before)

    def test_current_check_and_attacked_transit_or_destination_reject(self):
        cases = (
            ("e8", "bR", "king"),  # Check on e1.
            ("f8", "bR", "king"),  # Transit f1 attacked.
            ("g8", "bR", "king"),  # Destination g1 attacked.
            ("d8", "bR", "queen"),  # Transit d1 attacked.
            ("c8", "bR", "queen"),  # Destination c1 attacked.
        )
        for attacker_square, attacker, side in cases:
            with self.subTest(attacker_square=attacker_square, side=side):
                game = home_castle_game("w", side)
                x, y = square_coords(attacker_square)
                game.sachovnica[y][x] = attacker
                before = copy.deepcopy(vars(game))
                game.tah(*castle_squares("w", side)[:2])
                self.assertEqual(vars(game), before)

    def test_rook_may_be_attacked_and_queenside_b_file_attack_is_allowed(self):
        game = home_castle_game("w", "king")
        game.sachovnica[0][7] = "bR"  # Attacks h1, not the king's path.
        game.tah("e1", "g1")
        self.assertEqual(game.sachovnica[7][6], "wK")
        self.assertEqual(game.sachovnica[7][5], "wR")

        game = home_castle_game("w", "queen")
        game.sachovnica[0][1] = "bR"  # Attacks b1 only; the king never occupies b1.
        game.tah("e1", "c1")
        self.assertEqual(game.sachovnica[7][2], "wK")
        self.assertEqual(game.sachovnica[7][3], "wR")

    def test_invalid_two_square_king_move_is_rejected_and_rights_unchanged(self):
        game = blank_game("w", (("e1", "wK"), ("h1", "wR"), ("a8", "bK")))
        game.sachovnica[7][7] = "--"
        before = copy.deepcopy(vars(game))
        game.tah("e1", "g1")
        self.assertEqual(vars(game), before)

    def test_simulation_restores_board_cached_position_and_rights_on_success(self):
        for color in "wb":
            for side in ("king", "queen"):
                with self.subTest(color=color, side=side):
                    game = home_castle_game(color, side)
                    before = copy.deepcopy(vars(game))
                    king_start, king_end, _, _ = castle_squares(color, side)
                    sx, sy = square_coords(king_start)
                    dx, dy = square_coords(king_end)
                    self.assertTrue(game.dokaze_figurka_ten_tah(sy, sx, dy, dx))
                    self.assertEqual(vars(game), before)

    def test_simulation_restores_on_attacked_square_early_return(self):
        game = home_castle_game("w", "king")
        game.sachovnica[0][5] = "bR"
        before = copy.deepcopy(vars(game))
        self.assertFalse(game.validuj_rosadu(0, 2, 7, 4))
        self.assertEqual(vars(game), before)

    def test_simulation_restores_all_squares_and_cached_king_if_check_detection_raises(self):
        for color in "wb":
            with self.subTest(color=color):
                game = home_castle_game(color, "queen")
                before = copy.deepcopy(vars(game))
                with patch.object(game, "je_kral_v_sachu", side_effect=RuntimeError("check detector")):
                    with self.assertRaises(RuntimeError):
                        game.validuj_rosadu(0, -2, 7 if color == "w" else 0, 4)
                # The patched instance method is restored by the context manager.
                before.pop("je_kral_v_sachu", None)
                self.assertEqual(vars(game), before)

    def test_rejected_castling_does_not_change_rights_or_temporary_flag(self):
        game = home_castle_game("w", "king")
        game.sachovnica[0][5] = "bR"
        before_rights = tuple(getattr(game, right) for right in RIGHTS)
        game.tah("e1", "g1")
        self.assertEqual(tuple(getattr(game, right) for right in RIGHTS), before_rights)
        self.assertFalse(game.rosada_sa_deje)
        self.assertEqual(game.na_tahu, "w")

    def test_castling_does_not_repeat_ordinary_two_square_safety_simulation(self):
        game = home_castle_game("w", "king")
        with patch.object(game, "validuj_bezpecnost_tahu", side_effect=AssertionError("ordinary simulation used")):
            game.tah("e1", "g1")
        self.assertEqual(game.sachovnica[7][6], "wK")


if __name__ == "__main__":
    unittest.main(verbosity=2)
