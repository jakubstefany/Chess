"""Tests for the developer's proposed code; no real display or image assets needed."""
import copy
import sys
import types
import unittest

from chess import StavHry

try:
    import tkinter
except ImportError:
    sys.modules["tkinter"] = types.ModuleType("tkinter")
from chess_frontend import SachovyFrontend


def position(color, capture=False, column=0):
    game = StavHry()
    game.sachovnica = [["--"] * 8 for _ in range(8)]
    start_y, end_y = (1, 0) if color == "w" else (6, 7)
    opponent = "b" if color == "w" else "w"
    game.sachovnica[start_y][column] = color + "P"
    game.sachovnica[7][7] = "wK"
    game.sachovnica[0][7] = "bK"
    game.pozicia_bieleho_krala = (7, 7)
    game.pozicia_cierneho_krala = (7, 0)
    if capture:
        game.sachovnica[end_y][column + 1] = opponent + "R"
    game.bielych = sum(s.startswith("w") for row in game.sachovnica for s in row)
    game.ciernych = sum(s.startswith("b") for row in game.sachovnica for s in row)
    game.na_tahu = color
    game.en_passant_possible = (2, 6)
    game.historia_pozicii = {game._kluc_pozicie(): 1}
    return game, start_y, end_y, opponent


class FakeCanvas:
    def __init__(self):
        self.items = []

    def delete(self, *args):
        self.items.clear()

    def create_rectangle(self, *args, **kwargs):
        self.items.append(("rectangle", args, kwargs))

    def create_image(self, *args, **kwargs):
        self.items.append(("image", args, kwargs))


def click(frontend, x, y):
    frontend.klik_mysou(types.SimpleNamespace(x=x * 64 + 32, y=y * 64 + 32))


class PromotionTests(unittest.TestCase):
    def check_backend(self, color, capture, piece):
        game, sy, dy, opponent = position(color, capture)
        start = "a" + str(8 - sy)
        destination = ("b" if capture else "a") + str(8 - dy)
        before = copy.deepcopy(game.sachovnica)
        counts = game.bielych, game.ciernych
        game.tah(start, destination)
        self.assertTrue(game.promocia_caka)
        self.assertEqual(game.sachovnica, before)
        self.assertEqual((game.bielych, game.ciernych), counts)
        self.assertEqual(game.na_tahu, color)
        self.assertEqual(game.moznosti_promocie, tuple(color + p for p in "QRBN"))
        game.tah(start, destination)
        game.dokonci_promociu(opponent + piece)
        game.dokonci_promociu(color + "K")
        self.assertTrue(game.promocia_caka)
        self.assertEqual(game.sachovnica, before)
        game.dokonci_promociu(color + piece)
        self.assertFalse(game.promocia_caka)
        self.assertEqual(game.moznosti_promocie, ())
        self.assertTrue(all(getattr(game, field) is None for field in (
            "promocia_y_start", "promocia_x_start", "promocia_y_ciel", "promocia_x_ciel")))
        self.assertEqual(game.sachovnica[dy][int(capture)], color + piece)
        self.assertEqual(game.sachovnica[sy][0], "--")
        self.assertEqual(game.na_tahu, opponent)
        self.assertIsNone(game.en_passant_possible)
        self.assertEqual((game.bielych, game.ciernych), (
            counts[0] - int(capture and opponent == "w"),
            counts[1] - int(capture and opponent == "b")))
        after = copy.deepcopy(game.sachovnica)
        game.dokonci_promociu(color + piece)
        self.assertEqual(game.sachovnica, after)
        self.assertEqual(game.na_tahu, opponent)

    def check_simulated_frontend(self, color, piece_index):
        game, sy, dy, opponent = position(color)
        frontend = SachovyFrontend.__new__(SachovyFrontend)
        frontend.engine = game
        frontend.canvas = FakeCanvas()
        frontend.vybrany_start = None
        frontend.obrazky = {c + p: c + p for c in "wb" for p in "PRNBQK"}
        click(frontend, 0, sy)
        click(frontend, 0, dy)
        self.assertTrue(game.promocia_caka)
        self.assertIsNone(frontend.vybrany_start)
        images = [item[2]["image"] for item in frontend.canvas.items
                  if item[0] == "image" and item[1][0] >= 512]
        self.assertEqual(images, [color + p for p in "QRBN"])
        click(frontend, 1, 1)
        click(frontend, 8, 7)
        self.assertTrue(game.promocia_caka)
        click(frontend, 8, piece_index)
        self.assertFalse(game.promocia_caka)
        self.assertEqual(game.sachovnica[dy][0], color + "QRBN"[piece_index])
        self.assertEqual(game.na_tahu, opponent)
        self.assertFalse(any(i[0] == "image" and i[1][0] >= 512
                             for i in frontend.canvas.items))

    def test_normal_move(self):
        game = StavHry()
        game.tah("e2", "e4")
        self.assertEqual(game.sachovnica[4][4], "wP")
        self.assertEqual(game.na_tahu, "b")
        self.assertFalse(game.promocia_caka)

    def test_invalid_promotion(self):
        game, sy, dy, opponent = position("w")
        game.sachovnica[dy][0] = opponent + "R"
        before = copy.deepcopy(game.sachovnica)
        game.tah("a7", "a8")
        self.assertFalse(game.promocia_caka)
        self.assertEqual(game.sachovnica, before)

    def test_two_successive_promotions(self):
        game, sy, dy, opponent = position("w")
        # Keep the second promotion fixture legal: the white queen on a8
        # attacks h8, so move the black king to h6 and update its cache.
        game.sachovnica[0][7] = "--"
        game.sachovnica[2][7] = "bK"
        game.pozicia_cierneho_krala = (7, 2)
        game.sachovnica[6][2] = "bP"
        game.ciernych += 1
        game.tah("a7", "a8")
        game.dokonci_promociu("wQ")
        game.tah("c2", "c1")
        self.assertTrue(game.promocia_caka)
        game.dokonci_promociu("bN")
        self.assertEqual(game.sachovnica[0][0], "wQ")
        self.assertEqual(game.sachovnica[7][2], "bN")
        self.assertEqual(game.na_tahu, "w")


# Each combination becomes a separately reported unittest.
for color in "wb":
    for capture in (False, True):
        for piece in "QRBN":
            def test(self, c=color, cap=capture, p=piece):
                self.check_backend(c, cap, p)
            setattr(PromotionTests, f"test_backend_{color}_{'capture' if capture else 'move'}_{piece}", test)
    for index, piece in enumerate("QRBN"):
        def test(self, c=color, i=index):
            self.check_simulated_frontend(c, i)
        setattr(PromotionTests, f"test_simulated_frontend_{color}_{piece}", test)


if __name__ == "__main__":
    unittest.main(verbosity=2)
