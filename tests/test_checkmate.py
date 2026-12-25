import copy
import unittest
from unittest.mock import patch

from chess import StavHry


def game(pieces, turn="w", en_passant=None):
    result = StavHry()
    result.sachovnica = [["--"] * 8 for _ in range(8)]
    result.na_tahu = turn
    result.en_passant_possible = en_passant
    for square, piece in pieces.items():
        x, y = ord(square[0]) - 97, 8 - int(square[1])
        result.sachovnica[y][x] = piece
        if piece == "wK":
            result.pozicia_bieleho_krala = (x, y)
        elif piece == "bK":
            result.pozicia_cierneho_krala = (x, y)
    result.bielych = sum(p[0] == "w" for row in result.sachovnica for p in row)
    result.ciernych = sum(p[0] == "b" for row in result.sachovnica for p in row)
    result.historia_pozicii = {result._kluc_pozicie(): 1}
    return result


def state(position):
    return copy.deepcopy(vars(position))


class CheckmateTests(unittest.TestCase):
    def test_initial_position_and_boolean_or_detailed_attack_results(self):
        position = StavHry()
        self.assertFalse(position.je_sachmat("w"))
        self.assertEqual(position.je_kral_v_sachu("w", detail=True), [])
        position = game({"a1": "wK", "h8": "bK", "a8": "bR", "h1": "bR"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        attackers = position.je_kral_v_sachu("w", detail=True)
        self.assertEqual(len(attackers), 2)
        self.assertTrue(all(isinstance(p, tuple) and len(p) == 2 for p in attackers))

    def test_fools_mate_ends_game_rejects_later_moves_and_marks_loser_on_turn(self):
        position = StavHry()
        for start, end in (("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4")):
            position.tah(start, end)
        self.assertTrue(position.hra_skoncila)
        self.assertTrue(position.ukoncit_hru())
        self.assertEqual(position.na_tahu, "w")
        before = state(position)
        position.tah("a2", "a3")
        self.assertEqual(vars(position), before)

    def test_scholars_mate(self):
        position = StavHry()
        for start, end in (("e2", "e4"), ("e7", "e5"), ("d1", "h5"), ("b8", "c6"),
                           ("f1", "c4"), ("g8", "f6"), ("h5", "f7")):
            position.tah(start, end)
        self.assertTrue(position.hra_skoncila)
        self.assertEqual(position.na_tahu, "b")
        self.assertTrue(position.je_sachmat("b"))

    def test_check_with_legal_king_escape_is_not_mate(self):
        position = game({"e1": "wK", "a8": "bK", "e8": "bR"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        before = state(position)
        self.assertFalse(position.je_sachmat("w"))
        self.assertEqual(vars(position), before)

    def test_king_cannot_escape_onto_a_defended_square_or_through_friendly_pieces(self):
        position = game({"e1": "wK", "a8": "bK", "e2": "bR", "f8": "bR", "d3": "bQ",
                         "d1": "wR", "f1": "wR", "d2": "wB", "f2": "wB"})
        self.assertTrue(position.je_sachmat("w"))

    def test_legal_capture_of_single_attacker_avoids_mate(self):
        position = game({"e1": "wK", "a8": "bK", "e8": "bR", "c7": "wN"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        self.assertFalse(position.je_sachmat("w"))

    def test_pinned_piece_cannot_capture_checker_and_expose_king(self):
        position = game({"e1": "wK", "a8": "bK", "f3": "bN", "e8": "bR", "e2": "wP",
                         "d1": "wP", "f1": "wP", "d2": "wP", "f2": "wP"})
        # The e2 pawn can geometrically capture the knight, but leaving e2
        # uncovers the rook's e-file attack on the king.
        self.assertTrue(position.je_kral_v_sachu("w"))
        self.assertFalse(position._bezpecny_unik(4, 6, 5, 5))
        self.assertTrue(position.je_sachmat("w"))

    def test_horizontal_vertical_and_diagonal_blocks(self):
        cases = (
            ({"e4": "wK", "a8": "bK", "h4": "bR", "g2": "wR"}, (6, 6, 6, 4)),
            ({"e1": "wK", "a8": "bK", "e8": "bR", "a4": "wR"}, (0, 4, 4, 4)),
            ({"d4": "wK", "a8": "bK", "h8": "bB", "e1": "wR"}, (4, 7, 4, 3)),
        )
        for pieces, coords in cases:
            with self.subTest(pieces=pieces):
                position = game(pieces)
                self.assertTrue(position.je_kral_v_sachu("w"))
                self.assertFalse(position.je_sachmat("w"))

    def test_pawn_single_step_can_block_diagonal_check(self):
        position = game({"d4": "wK", "a8": "bK", "h8": "bB", "e4": "wP"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        self.assertFalse(position.je_sachmat("w"))

    def test_pawn_double_step_can_block_diagonal_check(self):
        position = game({"d3": "wK", "a8": "bK", "h7": "bB", "e2": "wP"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        self.assertFalse(position.je_sachmat("w"))

    def test_empty_diagonal_pawn_capture_is_not_a_block(self):
        position = game({"d4": "wK", "a8": "bK", "h8": "bB", "f4": "wP"})
        self.assertFalse(position._unik_na_pole("w", 4, 3, zajatie=False))

    def test_knight_check_has_no_blocking_escape(self):
        position = game({"e1": "wK", "a8": "bK", "f3": "bN", "e8": "bR", "e2": "wP",
                         "d1": "wP", "f1": "wP", "d2": "wP", "f2": "wP"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        self.assertTrue(position.je_sachmat("w"))

    def test_pawn_check_cannot_be_blocked_by_an_unrelated_piece(self):
        position = game({"e4": "wK", "d5": "bP", "d8": "bR", "a8": "bK",
                         "d3": "wP", "e3": "wP", "f3": "wP", "d4": "wP",
                         "f4": "wP", "e5": "wP", "f5": "wP"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        self.assertTrue(position.je_sachmat("w"))

    def test_double_check_with_king_escape_is_not_mate(self):
        position = game({"e1": "wK", "a8": "bK", "e8": "bR", "b4": "bB"})
        self.assertEqual(len(position.je_kral_v_sachu("w", detail=True)), 2)
        self.assertFalse(position.je_sachmat("w"))

    def test_double_check_without_king_escape_is_mate(self):
        position = game({"e1": "wK", "a8": "bK", "e2": "bR", "f3": "bN", "d3": "bQ",
                         "d1": "wB", "f1": "wB", "d2": "wN", "f2": "wN"})
        self.assertEqual(len(position.je_kral_v_sachu("w", detail=True)), 2)
        self.assertTrue(position.je_sachmat("w"))

    def test_en_passant_can_remove_the_checking_pawn(self):
        position = game({"e3": "wK", "h8": "bK", "d4": "bP", "e2": "wP", "d2": "wB",
                         "f2": "wB", "d3": "wN", "e4": "wN", "f3": "wR"}, en_passant=(5, 3))
        self.assertTrue(position.je_kral_v_sachu("w"))
        before = state(position)
        self.assertFalse(position.je_sachmat("w"))
        self.assertEqual(vars(position), before)

    def test_promotion_capture_can_resolve_check_without_opening_promotion_ui(self):
        position = game({"e1": "wK", "a8": "bK", "e8": "bR", "d7": "wP"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        before = state(position)
        self.assertFalse(position.je_sachmat("w"))
        self.assertEqual(vars(position), before)
        self.assertFalse(position.promocia_caka)

    def test_promotion_move_can_block_check_without_opening_promotion_ui(self):
        position = game({"h8": "wK", "a8": "bR", "a1": "bK", "g7": "wP", "h7": "wR"})
        self.assertTrue(position.je_kral_v_sachu("w"))
        before = state(position)
        self.assertFalse(position.je_sachmat("w"))
        self.assertEqual(vars(position), before)
        self.assertFalse(position.promocia_caka)

    def test_promotion_can_deliver_checkmate(self):
        position = game({"a8": "bK", "b7": "wP", "c6": "wK", "c5": "wB", "b1": "wR"})
        position.tah("b7", "b8")
        self.assertTrue(position.promocia_caka)
        self.assertFalse(position.hra_skoncila)
        position.dokonci_promociu("wQ")
        self.assertTrue(position.hra_skoncila)
        self.assertEqual(position.na_tahu, "b")

    def test_castling_can_deliver_checkmate(self):
        position = game({"e1": "wK", "h1": "wR", "f8": "bK", "c4": "wB", "e2": "wQ", "g2": "wR"})
        position.tah("e1", "g1")
        self.assertEqual(position.sachovnica[7][6], "wK")
        self.assertEqual(position.sachovnica[7][5], "wR")
        self.assertTrue(position.hra_skoncila)
        self.assertEqual(position.na_tahu, "b")

    def test_stalemate_is_not_checkmate(self):
        position = game({"a8": "bK", "c6": "wK", "b6": "wQ"}, turn="b")
        self.assertFalse(position.je_kral_v_sachu("b"))
        self.assertFalse(position.je_sachmat("b"))

    def test_checkmate_simulations_restore_complete_state_and_exception_path(self):
        position = game({"e1": "wK", "a8": "bK", "e8": "bR", "c7": "wN"}, en_passant=(2, 4))
        position.en_passant_sa_deje = True
        position.rosada_sa_deje = True
        before = state(position)
        self.assertFalse(position.je_sachmat("w"))
        self.assertEqual(vars(position), before)
        with patch.object(position, "je_kral_v_sachu", side_effect=[True, RuntimeError("detector")]):
            with self.assertRaises(RuntimeError):
                position.je_sachmat("w")
        before.pop("je_kral_v_sachu", None)
        self.assertEqual(vars(position), before)

        mated = game({"e1": "wK", "a8": "bK", "e2": "bR", "f8": "bR", "d3": "bQ",
                      "d1": "wR", "f1": "wR", "d2": "wB", "f2": "wB"})
        before_mate = state(mated)
        self.assertTrue(mated.je_sachmat("w"))
        self.assertEqual(vars(mated), before_mate)


if __name__ == "__main__":
    unittest.main(verbosity=2)
