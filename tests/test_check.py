import unittest

from chess import StavHry


class CheckDetectionTests(unittest.TestCase):
    def position(self, color="w", king=(3, 3), attacker=None):
        game = StavHry()
        game.sachovnica = [["--" for _ in range(8)] for _ in range(8)]
        game.pozicia_bieleho_krala = king if color == "w" else (0, 7)
        game.pozicia_cierneho_krala = king if color == "b" else (7, 0)
        if attacker is not None:
            x, y, piece = attacker
            game.sachovnica[y][x] = piece
        game.historia_pozicii = {game._kluc_pozicie(): 1}
        return game

    def test_cached_king_attributes_and_initial_squares(self):
        game = StavHry()
        self.assertEqual(game.pozicia_bieleho_krala, (4, 7))
        self.assertEqual(game.pozicia_cierneho_krala, (4, 0))
        self.assertTrue(all(isinstance(v, tuple) and len(v) == 2
                            for v in (game.pozicia_bieleho_krala, game.pozicia_cierneho_krala)))

    def test_both_colors_all_eight_rays_and_sliding_types(self):
        directions = ((1, 0), (-1, 0), (0, 1), (0, -1),
                      (1, 1), (1, -1), (-1, 1), (-1, -1))
        for color in "wb":
            for dx, dy in directions:
                with self.subTest(color=color, direction=(dx, dy)):
                    # Place each king in the center; valid sliders cover their matching rays.
                    for piece in ("R", "B", "Q"):
                        game = self.position(color=color, king=(3, 3))
                        is_diag = dx != 0 and dy != 0
                        if piece == "R" and is_diag:
                            continue
                        if piece == "B" and not is_diag:
                            continue
                        enemy = "b" if color == "w" else "w"
                        game.sachovnica[3 + dy][3 + dx] = enemy + piece
                    self.assertTrue(game.je_kral_v_sachu(color), (color, (dx, dy), piece))

    def test_rays_blocked_by_either_color_and_wrong_slider(self):
        for color in "wb":
            enemy = "b" if color == "w" else "w"
            friendly = color
            cases = (("R", 1, 0, "B"), ("B", 1, 1, "R"))
            for attacker_type, dx, dy, blocker_type in cases:
                for blocker_color in (color, enemy):
                    with self.subTest(color=color, ray=(dx, dy), blocker=blocker_color):
                        game = self.position(color=color, king=(2, 2))
                        game.sachovnica[2 + dy][2 + dx] = blocker_color + blocker_type
                        game.sachovnica[2 + 2 * dy][2 + 2 * dx] = enemy + attacker_type
                        self.assertFalse(game.je_kral_v_sachu(color))

    def test_enemy_king_adjacent_and_nonadjacent(self):
        for color in "wb":
            enemy = "b" if color == "w" else "w"
            game = self.position(color=color, king=(3, 3), attacker=(4, 4, enemy + "K"))
            self.assertTrue(game.je_kral_v_sachu(color))
            game.sachovnica[4][4] = "--"
            game.sachovnica[5][5] = enemy + "K"
            self.assertFalse(game.je_kral_v_sachu(color))

    def test_enemy_pawn_attacks_from_its_forward_diagonal(self):
        # White pawns move toward row 0; black pawns move toward row 7.
        for color, king, pawn_y in (("w", (3, 3), 2), ("b", (3, 4), 5)):
            enemy = "b" if color == "w" else "w"
            for pawn_x in (king[0] - 1, king[0] + 1):
                with self.subTest(color=color, pawn_x=pawn_x):
                    game = self.position(color=color, king=king, attacker=(pawn_x, pawn_y, enemy + "P"))
                    self.assertTrue(game.je_kral_v_sachu(color))
            wrong_y = king[1] + 1 if color == "w" else king[1] - 1
            game = self.position(color=color, king=king, attacker=(king[0] + 1, wrong_y, enemy + "P"))
            self.assertFalse(game.je_kral_v_sachu(color))

    def test_knights_all_offsets_for_both_colors_and_edges(self):
        offsets = ((1, 2), (1, -2), (-1, 2), (-1, -2),
                   (2, 1), (2, -1), (-2, 1), (-2, -1))
        for color in "wb":
            enemy = "b" if color == "w" else "w"
            for offset in offsets:
                game = self.position(color=color, king=(3, 3),
                                     attacker=(3 + offset[0], 3 + offset[1], enemy + "N"))
                with self.subTest(color=color, offset=offset):
                    self.assertTrue(game.je_kral_v_sachu(color))
            for king in ((0, 0), (7, 0), (0, 7), (7, 7)):
                for dx, dy in offsets:
                    x, y = king[0] + dx, king[1] + dy
                    if 0 <= x < 8 and 0 <= y < 8:
                        game = self.position(color=color, king=king, attacker=(x, y, enemy + "N"))
                        self.assertTrue(game.je_kral_v_sachu(color))

    def test_no_attacker(self):
        for color in "wb":
            self.assertFalse(self.position(color=color, king=(3, 3)).je_kral_v_sachu(color))

    def test_detection_does_not_mutate_game_state(self):
        game = self.position(color="w", king=(3, 3), attacker=(3, 0, "bR"))
        game.na_tahu = "b"
        game.bielych, game.ciernych = 9, 11
        game.promocia_y_start, game.promocia_x_start = 1, 2
        game.promocia_y_ciel, game.promocia_x_ciel = 0, 2
        game.en_passant_possible = (2, 4)
        game.en_passant_sa_deje = True
        before = (tuple(tuple(row) for row in game.sachovnica), game.na_tahu,
                  game.bielych, game.ciernych, game.pozicia_bieleho_krala,
                  game.pozicia_cierneho_krala, game.en_passant_possible,
                  game.en_passant_sa_deje, game.promocia_y_start,
                  game.promocia_x_start, game.promocia_y_ciel, game.promocia_x_ciel)
        self.assertTrue(game.je_kral_v_sachu("w"))
        after = (tuple(tuple(row) for row in game.sachovnica), game.na_tahu,
                 game.bielych, game.ciernych, game.pozicia_bieleho_krala,
                 game.pozicia_cierneho_krala, game.en_passant_possible,
                 game.en_passant_sa_deje, game.promocia_y_start,
                 game.promocia_x_start, game.promocia_y_ciel, game.promocia_x_ciel)
        self.assertEqual(after, before)

    def test_committed_ordinary_king_moves_update_only_moving_king(self):
        game = StavHry()
        game.sachovnica[6][4] = "--"
        game.sachovnica[1][4] = "--"
        game.tah("e1", "e2")
        self.assertEqual(game.pozicia_bieleho_krala, (4, 6))
        self.assertEqual(game.pozicia_cierneho_krala, (4, 0))
        game.tah("e8", "e7")
        self.assertEqual(game.pozicia_cierneho_krala, (4, 1))

    def test_rejected_ordinary_king_moves_leave_cached_positions_unchanged(self):
        game = StavHry()
        game.tah("e1", "e3")  # illegal two-square king move
        self.assertEqual(game.pozicia_bieleho_krala, (4, 7))
        self.assertEqual(game.na_tahu, "w")
        game.tah("e1", "e1")  # same-square move rejected by own-piece destination rule
        self.assertEqual(game.pozicia_bieleho_krala, (4, 7))
        self.assertEqual(game.na_tahu, "w")
        game.tah("e1", "e2")
        game.tah("e8", "e7")
        before_white = game.pozicia_bieleho_krala
        before_black = game.pozicia_cierneho_krala
        game.tah("e2", "e4")  # rejected king move, wrong geometry
        self.assertEqual(game.pozicia_bieleho_krala, before_white)
        self.assertEqual(game.pozicia_cierneho_krala, before_black)


if __name__ == "__main__":
    unittest.main()
