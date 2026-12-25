import copy
import unittest
from unittest.mock import patch

from chess import StavHry


def position(pieces, turn="w", ep=None):
    g = StavHry()
    g.sachovnica = [["--"] * 8 for _ in range(8)]
    g.na_tahu = turn
    g.en_passant_possible = ep
    for sq, p in pieces.items():
        x, y = ord(sq[0]) - 97, 8 - int(sq[1])
        g.sachovnica[y][x] = p
        if p == "wK":
            g.pozicia_bieleho_krala = (x, y)
        elif p == "bK":
            g.pozicia_cierneho_krala = (x, y)
    g.bielych = sum(p[0] == "w" for row in g.sachovnica for p in row)
    g.ciernych = sum(p[0] == "b" for row in g.sachovnica for p in row)
    g.historia_pozicii = {g._kluc_pozicie(): 1}
    return g


def state(g):
    return copy.deepcopy(vars(g))


class StalemateTests(unittest.TestCase):
    def test_basic_and_blocked_piece_stalemate_both_colors(self):
        cases = (
            ({"a8": "bK", "c6": "wK", "b6": "wQ"}, "b"),
            ({"h1": "wK", "f3": "bK", "g3": "bQ"}, "w"),
            # The black rook is pinned diagonally and cannot move off the ray.
            ({"a8": "bK", "b7": "bR", "c6": "wB", "c5": "wK", "b6": "wQ", "d7": "wN"}, "b"),
        )
        for pieces, turn in cases:
            with self.subTest(pieces=pieces):
                g = position(pieces, turn)
                self.assertFalse(g.je_kral_v_sachu(turn))
                self.assertTrue(g.je_pat())

    def test_checkmate_is_not_stalemate_and_legal_king_escape_is_not_stalemate(self):
        mate = position({"a8": "bK", "c6": "wK", "b6": "wQ"}, "b")
        mate.sachovnica[2][1] = "--"  # remove b6 queen, checked separately below
        mate = position({"a8": "bK", "c7": "wK", "b7": "wQ"}, "b")
        self.assertTrue(mate.je_kral_v_sachu("b"))
        self.assertFalse(mate.je_pat())
        escape = position({"e1": "wK", "a8": "bK", "e8": "bR"}, "w")
        self.assertTrue(escape.je_kral_v_sachu("w"))
        self.assertFalse(escape.je_pat())

    def test_nonking_move_prevents_stalemate_and_pinned_sliders(self):
        movable = position({"a8": "bK", "c6": "wK", "b6": "wQ", "h2": "bR"}, "b")
        self.assertFalse(movable.je_pat())
        # A rook pinned diagonally cannot move on its orthogonal movement vectors.
        pinned_no_move = position({"a8": "bK", "b7": "bR", "c6": "wB", "c5": "wK", "b6": "wQ", "d7": "wN"}, "b")
        self.assertEqual(pinned_no_move._smery_vazby("b", 1, 1, 0, 0), ((1, 1), (-1, -1)))
        self.assertTrue(pinned_no_move.je_pat())
        # An orthogonally pinned rook can slide while continuing to shield its king.
        pinned_move = position({"e8": "bK", "e7": "bR", "e1": "wR", "a1": "wK"}, "b")
        self.assertEqual(pinned_move._smery_vazby("b", 4, 1, 4, 0), ((0, 1), (0, -1)))
        self.assertTrue(pinned_move._bezpecny_unik(4, 1, 4, 2))
        self.assertFalse(pinned_move.je_pat())

    def test_pinned_knight_and_pawn_pin_orientations(self):
        # The knight blocks a bishop's diagonal check and every knight move
        # either exposes the king or targets a king/occupied square.
        knight = position({"a8": "bK", "b7": "bN", "c6": "wB", "c5": "wK", "b6": "wQ", "d7": "wN"}, "b")
        self.assertEqual(knight._smery_vazby("b", 1, 1, 0, 0), ((1, 1), (-1, -1)))
        self.assertTrue(knight.je_pat())

        # Vertical pin: a forward step remains on the shielding line.
        vertical = position({"e8": "bK", "e7": "bP", "e1": "wR", "a1": "wK"}, "b")
        vertical_pin = vertical._smery_vazby("b", 4, 1, 4, 0)
        self.assertEqual(vertical_pin, ((0, 1), (0, -1)))
        self.assertTrue(vertical._pesiak_ma_tah("b", 4, 1, vertical_pin))
        self.assertFalse(vertical.je_pat())

        # Horizontal pin: the pawn's forward and capture moves leave the line.
        horizontal = position({"e4": "bK", "g4": "bP", "h4": "wR", "a1": "wK"}, "b")
        horizontal_pin = horizontal._smery_vazby("b", 6, 4, 4, 4)
        self.assertEqual(horizontal_pin, ((1, 0), (-1, 0)))
        self.assertFalse(horizontal._pesiak_ma_tah("b", 6, 4, horizontal_pin))

        # Diagonal pin: the pawn may capture the attacking bishop on c6.
        diagonal = position({"a8": "bK", "b7": "bP", "c6": "wB", "c5": "wK", "b6": "wQ"}, "b")
        diagonal_pin = diagonal._smery_vazby("b", 1, 1, 0, 0)
        self.assertEqual(diagonal_pin, ((1, 1), (-1, -1)))
        self.assertTrue(diagonal._pesiak_ma_tah("b", 1, 1, diagonal_pin))
        self.assertFalse(diagonal.je_pat())

        # Reverse-color diagonal pin with no forward capture of the attacker.
        reverse_diagonal = position({"a8": "wK", "b7": "wP", "c6": "bB", "h1": "bK"}, "w")
        reverse_pin = reverse_diagonal._smery_vazby("w", 1, 1, 0, 0)
        self.assertEqual(reverse_pin, ((1, 1), (-1, -1)))
        self.assertFalse(reverse_diagonal._pesiak_ma_tah("w", 1, 1, reverse_pin))

    def test_en_passant_available_and_discovered_attack_rejected_with_restore(self):
        available = position({"a8": "bK", "h1": "wK", "d5": "wP", "e5": "bP"}, "w", (2, 4))
        before = state(available)
        self.assertFalse(available.je_pat())
        self.assertEqual(vars(available), before)
        exposed = position({"a5": "bR", "h5": "wK", "g5": "wP", "f5": "bP", "a8": "bK"}, "w", (2, 5))
        before = state(exposed)
        self.assertFalse(exposed._legalny_en_passant("w"))
        self.assertEqual(vars(exposed), before)

    def test_promotion_is_an_available_move_without_mutation(self):
        g = position({"h8": "wK", "a8": "bR", "a1": "bK", "g7": "wP", "h7": "wR"}, "w")
        before = state(g)
        self.assertFalse(g.je_pat())
        self.assertEqual(vars(g), before)
        self.assertFalse(g.promocia_caka)

    def test_detection_restores_full_state_even_on_exception(self):
        g = position({"a8": "bK", "c6": "wK", "b6": "wQ"}, "b", (2, 4))
        g.en_passant_sa_deje = True
        g.rosada_sa_deje = True
        g.biela_prava_veza_rosada_zakazana = True
        before = state(g)
        self.assertTrue(g.je_pat())
        self.assertEqual(vars(g), before)
        with patch.object(g, "je_kral_v_sachu", side_effect=RuntimeError("detector")):
            with self.assertRaises(RuntimeError):
                g.je_pat()
        before.pop("je_kral_v_sachu", None)
        self.assertEqual(vars(g), before)

    def test_stalemate_after_real_move_sets_draw_and_rejects_later_moves(self):
        board = {"a8": "bK", "c6": "wK", "b5": "wQ"}
        # Before Qb6, Black can escape to a7. The queen move removes that escape
        # and leaves Black not in check with no legal move.
        before_move = position(board, "b")
        self.assertFalse(before_move.je_kral_v_sachu("b"))
        self.assertFalse(before_move.je_pat())
        g = position(board, "w")
        self.assertFalse(g.hra_skoncila)
        self.assertIsNone(g.vysledok_hry)
        g.tah("b5", "b6")
        self.assertTrue(g.hra_skoncila)
        self.assertEqual(g.vysledok_hry, "remiza")
        self.assertEqual(g.na_tahu, "b")
        before = state(g)
        g.tah("a8", "a7")
        self.assertEqual(vars(g), before)

    def test_checkmate_records_winner_and_terminal_move_is_rejected(self):
        g = StavHry()
        for start, end in (("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4")):
            g.tah(start, end)
        self.assertTrue(g.hra_skoncila)
        self.assertEqual(g.vysledok_hry, "b")
        before = state(g)
        g.tah("a2", "a3")
        self.assertEqual(vars(g), before)


if __name__ == "__main__":
    unittest.main()
