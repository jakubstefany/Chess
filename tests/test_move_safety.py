"""Independent ordinary-move safety tests. En passant and castling excluded."""
import copy
import unittest
from unittest.mock import patch

from chess import StavHry


def square(s, color):
    return s if color == "w" else s[0] + str(9 - int(s[1]))


def coords(s):
    return ord(s[0]) - ord("a"), 8 - int(s[1])


def position(pieces, color):
    game = StavHry()
    game.sachovnica = [["--"] * 8 for _ in range(8)]
    game.na_tahu = color
    for s, piece in pieces.items():
        x, y = coords(square(s, color))
        if color == "b":
            piece = ("b" if piece[0] == "w" else "w") + piece[1:]
        game.sachovnica[y][x] = piece
        if piece == "wK":
            game.pozicia_bieleho_krala = (x, y)
        elif piece == "bK":
            game.pozicia_cierneho_krala = (x, y)
    game.bielych = sum(p[0] == "w" for row in game.sachovnica for p in row)
    game.ciernych = sum(p[0] == "b" for row in game.sachovnica for p in row)
    game.historia_pozicii = {game._kluc_pozicie(): 1}
    return game


class MoveSafetyTests(unittest.TestCase):
    def cases(self, pieces, start, end, safe, promotion=False):
        for color in "wb":
            with self.subTest(color=color, start=start, end=end):
                game = position(pieces, color)
                s, d = square(start, color), square(end, color)
                sx, sy = coords(s)
                dx, dy = coords(d)
                before = copy.deepcopy(vars(game))
                moving = game.sachovnica[sy][sx]
                target = game.sachovnica[dy][dx]
                enemy = "b" if color == "w" else "w"
                # Confirm that the fixture reaches the safety gate, not a geometry rejection.
                self.assertTrue(game.validate_start_position(sy, sx))
                self.assertTrue(game.nevymazat_vlastneho(sy, sx, dy, dx))
                self.assertTrue(game.dokaze_figurka_ten_tah(sy, sx, dy, dx))
                self.assertEqual(game.validuj_bezpecnost_tahu(sx, sy, dx, dy), safe)
                self.assertEqual(vars(game), before)
                game.tah(s, d)
                if not safe:
                    self.assertEqual(vars(game), before)
                    continue
                if promotion:
                    self.assertTrue(game.promocia_caka)
                    self.assertEqual(game.sachovnica, before["sachovnica"])
                    self.assertEqual(game.na_tahu, color)
                    self.assertEqual((game.bielych, game.ciernych),
                                     (before["bielych"], before["ciernych"]))
                    game.dokonci_promociu(color + "Q")
                    moving = color + "Q"
                    self.assertFalse(game.promocia_caka)
                self.assertEqual(game.sachovnica[sy][sx], "--")
                self.assertEqual(game.sachovnica[dy][dx], moving)
                self.assertEqual(game.na_tahu, enemy)
                self.assertFalse(game.je_kral_v_sachu(color))
                self.assertEqual(game.bielych, before["bielych"] - int(target[0] == "w"))
                self.assertEqual(game.ciernych, before["ciernych"] - int(target[0] == "b"))
                if moving[1] == "K":
                    attr = "pozicia_bieleho_krala" if color == "w" else "pozicia_cierneho_krala"
                    self.assertEqual(getattr(game, attr), (dx, dy))

    def test_rook_pin(self):
        self.cases({"e1":"wK","h8":"bK","e2":"wR","e8":"bR"}, "e2","d2",False)

    def test_diagonal_pin_bishop_and_queen(self):
        for p in "BQ":
            with self.subTest(attacker=p):
                self.cases({"c1":"wK","h8":"bK","d2":"wR","g5":"b"+p}, "d2","d3",False)

    def test_pinned_piece_can_slide_along_line(self):
        self.cases({"e1":"wK","h8":"bK","e2":"wR","e8":"bR"}, "e2","e4",True)

    def test_normal_legal_move(self):
        self.cases({"e1":"wK","h8":"bK","b1":"wN"}, "b1","c3",True)

    def test_king_enters_rook_attack(self):
        self.cases({"e1":"wK","h8":"bK","f8":"bR"}, "e1","f1",False)

    def test_king_escapes_check(self):
        self.cases({"e1":"wK","h8":"bK","e8":"bR"}, "e1","d1",True)

    def test_king_enters_pawn_attack(self):
        self.cases({"e3":"wK","h8":"bK","g5":"bP"}, "e3","f4",False)

    def test_king_enters_knight_attack(self):
        self.cases({"e1":"wK","h8":"bK","h2":"bN"}, "e1","f1",False)

    def test_king_enters_opposing_king_attack(self):
        self.cases({"e1":"wK","g2":"bK"}, "e1","f1",False)

    def test_king_cannot_capture_protected_piece(self):
        self.cases({"e1":"wK","h8":"bK","f2":"bP","f8":"bR"}, "e1","f2",False)

    def test_king_can_capture_unprotected_checker(self):
        self.cases({"e1":"wK","h8":"bK","e2":"bR"}, "e1","e2",True)

    def test_unrelated_move_when_in_check(self):
        self.cases({"e1":"wK","h8":"bK","e8":"bR","a2":"wP"}, "a2","a3",False)

    def test_block_existing_check(self):
        self.cases({"e1":"wK","h8":"bK","e8":"bR","a2":"wR"}, "a2","e2",True)

    def test_capture_checking_piece(self):
        self.cases({"e1":"wK","h8":"bK","e8":"bR","a8":"wR"}, "a8","e8",True)

    def test_capture_exposes_own_king(self):
        self.cases({"e1":"wK","h8":"bK","e2":"wR","e8":"bR","d2":"bN"}, "e2","d2",False)

    def test_double_check_cannot_be_resolved_by_blocking_one(self):
        self.cases({"e1":"wK","h8":"bK","e8":"bR","h4":"bB","a2":"wR"}, "a2","e2",False)

    def test_legal_promotion(self):
        self.cases({"e1":"wK","h6":"bK","a7":"wP"}, "a7","a8",True,True)

    def test_legal_capture_promotion(self):
        self.cases({"e1":"wK","h6":"bK","a7":"wP","b8":"bR"}, "a7","b8",True,True)

    def test_illegal_promotion_exposes_king(self):
        self.cases({"a6":"wK","h6":"bK","b7":"wP","c8":"bB"}, "b7","b8",False,True)

    def test_illegal_capture_promotion_exposes_king(self):
        self.cases({"e1":"wK","h6":"bK","e7":"wP","e8":"bR","d8":"bN"}, "e7","d8",False,True)

    def test_restore_when_detection_raises(self):
        for color in "wb":
            with self.subTest(color=color):
                game = position({"e1":"wK","h8":"bK","e2":"bR"}, color)
                before = copy.deepcopy(vars(game))
                start = coords(square("e1", color))
                end = coords(square("e2", color))
                with patch.object(game, "je_kral_v_sachu", side_effect=RuntimeError("test")):
                    with self.assertRaises(RuntimeError):
                        game.validuj_bezpecnost_tahu(*start, *end)
                self.assertEqual(vars(game), before)

    def test_rejected_move_preserves_en_passant_metadata(self):
        for color in "wb":
            with self.subTest(color=color):
                game = position({"e1":"wK","h8":"bK","e2":"wR","e8":"bR"}, color)
                game.en_passant_possible = (2, 0)
                before = copy.deepcopy(vars(game))
                game.tah(square("e2", color), square("d2", color))
                self.assertEqual(vars(game), before)

    def test_fools_mate_rejects_unrelated_move(self):
        game = StavHry()
        for start, end in (("f2","f3"),("e7","e5"),("g2","g4"),("d8","h4")):
            game.tah(start, end)
        self.assertTrue(game.je_kral_v_sachu("w"))
        before = copy.deepcopy(vars(game))
        game.tah("a2","a3")
        self.assertEqual(vars(game), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
