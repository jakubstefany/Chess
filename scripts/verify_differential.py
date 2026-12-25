import copy
import importlib.util
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
old_path = sys.path[:]
sys.path = [entry for entry in sys.path if Path(entry or ".").resolve() != ROOT]
try:
    import chess  # python-chess, isolated from the project's chess.py
finally:
    sys.path = old_path
if Path(chess.__file__).resolve().is_relative_to(ROOT):
    raise RuntimeError("python-chess was shadowed by the project chess.py")

PROJECT = ROOT / "chess.py"
spec = importlib.util.spec_from_file_location("project_backend", PROJECT)
project = importlib.util.module_from_spec(spec)
spec.loader.exec_module(project)
StavHry = project.StavHry

PROMOTIONS = "qrbn"
PIECES = {"p": "P", "r": "R", "n": "N", "b": "B", "q": "Q", "k": "K"}


def project_name(square):
    return chess.square_name(square)


def to_project_piece(piece):
    if piece is None:
        return "--"
    return ("w" if piece.color else "b") + PIECES[piece.symbol().lower()]


def from_fen(fen):
    board = chess.Board(fen)
    game = StavHry()
    game.sachovnica = [["--"] * 8 for _ in range(8)]
    for square, piece in board.piece_map().items():
        file_index = chess.square_file(square)
        rank_index = chess.square_rank(square)
        game.sachovnica[7 - rank_index][file_index] = to_project_piece(piece)
        if piece.piece_type == chess.KING:
            if piece.color:
                game.pozicia_bieleho_krala = (file_index, 7 - rank_index)
            else:
                game.pozicia_cierneho_krala = (file_index, 7 - rank_index)
    game.na_tahu = "w" if board.turn else "b"
    game.bielych = len(board.pieces(chess.KING, chess.WHITE)) + sum(
        len(board.pieces(pt, chess.WHITE)) for pt in range(chess.PAWN, chess.KING)
    )
    game.ciernych = len(board.pieces(chess.KING, chess.BLACK)) + sum(
        len(board.pieces(pt, chess.BLACK)) for pt in range(chess.PAWN, chess.KING)
    )
    game.biely_kral_pohyb = not bool(board.castling_rights & (chess.BB_H1 | chess.BB_A1))
    game.cierny_kral_pohyb = not bool(board.castling_rights & (chess.BB_H8 | chess.BB_A8))
    game.biela_lava_veza_rosada_zakazana = not board.has_queenside_castling_rights(chess.WHITE)
    game.biela_prava_veza_rosada_zakazana = not board.has_kingside_castling_rights(chess.WHITE)
    game.cierna_lava_veza_rosada_zakazana = not board.has_queenside_castling_rights(chess.BLACK)
    game.cierna_prava_veza_rosada_zakazana = not board.has_kingside_castling_rights(chess.BLACK)
    game.en_passant_possible = None
    if board.ep_square is not None:
        game.en_passant_possible = (7 - chess.square_rank(board.ep_square), chess.square_file(board.ep_square))
    game.en_passant_sa_deje = False
    game.rosada_sa_deje = False
    game.promocia_y_start = game.promocia_x_start = None
    game.promocia_y_ciel = game.promocia_x_ciel = None
    game.hra_skoncila = False
    game.vysledok_hry = None
    game.pocet_poltahov = board.halfmove_clock
    game.historia_pozicii = {}
    game.historia_pozicii[game._kluc_pozicie()] = 1
    return board, game


def board_from_project(game):
    pieces = {}
    for y, row in enumerate(game.sachovnica):
        for x, item in enumerate(row):
            if item != "--":
                square = chess.square(x, 7 - y)
                pieces[square] = chess.Piece.from_symbol(item[1].lower() if item[0] == "b" else item[1])
    return pieces


def snapshot(game):
    return copy.deepcopy(vars(game))


def project_legal_moves(game):
    moves = set()
    for y_start in range(8):
        for x_start in range(8):
            piece = game.sachovnica[y_start][x_start]
            if piece == "--" or piece[0] != game.na_tahu:
                continue
            start = chr(97 + x_start) + str(8 - y_start)
            for y_end in range(8):
                for x_end in range(8):
                    if (x_start, y_start) == (x_end, y_end):
                        continue
                    target = game.sachovnica[y_end][x_end]
                    if target != "--" and (target[0] == game.na_tahu or target[1] == "K"):
                        continue
                    old_ep_flag = game.en_passant_sa_deje
                    old_castle_flag = game.rosada_sa_deje
                    try:
                        if not game.dokaze_figurka_ten_tah(y_start, x_start, y_end, x_end):
                            continue
                        is_castle = piece[1] == "K" and y_start == y_end and abs(x_end - x_start) == 2
                        if not is_castle and not game.validuj_bezpecnost_tahu(
                            x_start, y_start, x_end, y_end
                        ):
                            continue
                        move = start + chr(97 + x_end) + str(8 - y_end)
                        if piece[1] == "P" and y_end in (0, 7):
                            moves.update(move + suffix for suffix in PROMOTIONS)
                        else:
                            moves.add(move)
                    finally:
                        game.en_passant_sa_deje = old_ep_flag
                        game.rosada_sa_deje = old_castle_flag
    return moves


def compare_position(board, game, sequence, move_compare=True):
    issues = []
    before = snapshot(game)
    ref_pieces = board.piece_map()
    got_pieces = board_from_project(game)
    if ref_pieces != got_pieces:
        issues.append({"kind": "board", "expected": board.fen(), "actual": repr(got_pieces)})
    if game.na_tahu != ("w" if board.turn else "b"):
        issues.append({"kind": "turn", "expected": board.turn, "actual": game.na_tahu})
    for color, name in ((chess.WHITE, "w"), (chess.BLACK, "b")):
        king = board.king(color)
        expected = king is not None and board.is_attacked_by(not color, king)
        actual = game.je_kral_v_sachu(name)
        if expected != actual:
            issues.append({"kind": "check", "color": name, "expected": expected, "actual": actual})
    expected_mate = board.is_checkmate()
    actual_mate = game.je_sachmat(game.na_tahu)
    if expected_mate != actual_mate:
        issues.append({"kind": "checkmate", "expected": expected_mate, "actual": actual_mate})
    expected_stalemate = board.is_stalemate()
    actual_stalemate = game.je_pat()
    if expected_stalemate != actual_stalemate:
        issues.append({"kind": "stalemate", "expected": expected_stalemate, "actual": actual_stalemate})

    if move_compare:
        expected_moves = {move.uci() for move in board.legal_moves}
        actual_moves = project_legal_moves(game)
        if expected_moves != actual_moves:
            issues.append({
                "kind": "legal_moves", "expected_only": sorted(expected_moves - actual_moves),
                "actual_only": sorted(actual_moves - expected_moves),
            })

    # Public check/mate/stalemate and legal-move probes above must be speculative.
    if vars(game) != before:
        issues.append({"kind": "state_restoration", "changed_fields": sorted(
            k for k in before if vars(game).get(k) != before[k]
        )})
    return issues


def apply_move(board, game, move):
    old_board = board.copy(stack=False)
    old_project = snapshot(game)
    san = board.san(move)
    uci = move.uci()
    game.tah(project_name(move.from_square), project_name(move.to_square))
    if move.promotion is not None:
        if not game.promocia_caka:
            return {"kind": "promotion_not_pending", "uci": uci, "fen": board.fen()}
        piece = chess.piece_symbol(move.promotion).upper()
        color_piece = ("w" if game.na_tahu == "w" else "b") + piece
        game.dokonci_promociu(color_piece)
    elif game.promocia_caka:
        return {"kind": "unexpected_promotion_pending", "uci": uci, "fen": board.fen()}
    board.push(move)
    got = board_from_project(game)
    if got != board.piece_map() or game.na_tahu != ("w" if board.turn else "b"):
        return {"kind": "post_move_state", "sequence_move": san, "uci": uci,
                "fen": board.fen(), "board_match": got == board.piece_map(),
                "expected_turn": board.turn, "actual_turn": game.na_tahu}
    return None


def random_differential(target=1000):
    sampled = set()
    move_count = 0
    legal_move_count = 0
    issues = []
    seed = 0xC0FFEE
    for game_number in range(200):
        rng = random.Random(seed + game_number)
        board = chess.Board()
        game = StavHry()
        sequence = []
        for ply in range(220):
            fen = board.fen()
            if fen not in sampled:
                sampled.add(fen)
                found = compare_position(board, game, sequence)
                legal_move_count += len(list(board.legal_moves))
                if found:
                    issues.append({"seed": seed + game_number, "sequence": sequence[:],
                                   "fen": fen, "findings": found})
                    if len(issues) >= 20:
                        return len(sampled), move_count, legal_move_count, issues
            if len(sampled) >= target or board.is_game_over(claim_draw=False) or game.hra_skoncila:
                break
            legal = list(board.legal_moves)
            move = rng.choice(legal)
            problem = apply_move(board, game, move)
            if problem:
                issues.append({"seed": seed + game_number, "sequence": sequence[:],
                               "fen": fen, "findings": [problem]})
                if len(issues) >= 20:
                    return len(sampled), move_count, legal_move_count, issues
            sequence.append(move.uci())
            move_count += 1
        if len(sampled) >= target:
            break
    return len(sampled), move_count, legal_move_count, issues


SPECIAL_FENS = {
    "all_castles": "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
    "all_castles_black_turn": "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1",
    "legal_en_passant": "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1",
    "en_passant_exposes_king": "k7/8/8/rpP4K/8/8/8/8 w - b6 0 1",
    "all_promotions": "4k3/P7/8/8/8/8/8/4K3 w - - 0 1",
    "pinned_rook": "k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1",
    "double_check": "k3r3/8/8/8/1b6/8/8/4K3 w - - 0 1",
    "checkmate": "7k/6Q1/5K2/8/8/8/8/8 b - - 0 1",
    "stalemate": "7k/5K2/6Q1/8/8/8/8/8 b - - 0 1",
    "king_bishop_king": "7k/8/8/8/8/8/8/2B1K3 w - - 0 1",
    "king_king": "7k/8/8/8/8/8/8/4K3 w - - 0 1",
    "king_knight_king": "7k/8/8/8/8/8/8/2N1K3 w - - 0 1",
    "same_color_bishops": "7k/8/8/8/8/8/8/2B1K1B1 w - - 0 1",
    "opposite_color_bishops": "7k/8/8/8/8/8/8/2B1K2B w - - 0 1",
    "mixed_bishop_knight": "7k/8/8/8/8/8/8/2B1KN2 w - - 0 1",
    "two_knights_vs_king": "7k/8/8/8/8/8/8/2N1KN2 w - - 0 1",
}


def special_differential():
    output = {}
    for name, fen in SPECIAL_FENS.items():
        board, game = from_fen(fen)
        findings = compare_position(board, game, [], move_compare=True)
        output[name] = {"fen": board.fen(), "findings": findings,
                        "reference_legal_moves": len(list(board.legal_moves)),
                        "project_insufficient": game.je_nedostatok_materialu(),
                        "reference_insufficient": board.is_insufficient_material()}
    return output


def targeted_sequences():
    cases = {
        "king_moves_out_and_back_loses_castling": (
            "k7/8/8/8/8/8/8/4K2R w K - 0 1", ("e1e2", "a8b8", "e2e1"),
        ),
        "rook_moves_out_and_back_loses_castling": (
            "k7/8/8/8/8/8/8/4K2R w K - 0 1", ("h1h2", "a8b8", "h2h1"),
        ),
        "original_rook_capture": (
            "4k2r/6B1/8/8/8/8/8/K7 b k - 0 1", ("e8e7", "g7h8"),
        ),
    }
    output = {}
    for name, (fen, moves) in cases.items():
        board, game = from_fen(fen)
        findings = []
        sequence = []
        for uci in moves:
            found = compare_position(board, game, sequence)
            if found:
                findings.extend(found)
                break
            move = chess.Move.from_uci(uci)
            if move not in board.legal_moves:
                findings.append({"kind": "fixture_illegal_reference_move", "uci": uci, "fen": board.fen()})
                break
            problem = apply_move(board, game, move)
            if problem:
                findings.append(problem)
                break
            sequence.append(uci)
            if name == "original_rook_capture" and uci == "g7h8":
                if game.cierna_prava_veza_rosada_zakazana is not True:
                    findings.append({"kind": "captured_rook_right_not_disabled", "uci": uci})
        output[name] = {"initial_fen": fen, "sequence": sequence,
                        "final_fen": board.fen(), "findings": findings}

    promotion = {}
    fen = SPECIAL_FENS["all_promotions"]
    for suffix in PROMOTIONS:
        board, game = from_fen(fen)
        move = chess.Move.from_uci("a7a8" + suffix)
        findings = []
        if move not in board.legal_moves:
            findings.append({"kind": "fixture_illegal_reference_move", "uci": move.uci()})
        else:
            problem = apply_move(board, game, move)
            if problem:
                findings.append(problem)
        promotion[suffix] = {"final_fen": board.fen(), "findings": findings}
    output["promotion_choices"] = promotion
    return output


if __name__ == "__main__":
    positions, moves, legal_moves, findings = random_differential(1000)
    print(json.dumps({"python_chess_version": chess.__version__,
                      "random_seed_base": "0xC0FFEE", "random_positions": positions,
                      "legal_moves_compared": legal_moves,
                      "moves_applied_and_postchecked": moves, "random_findings": findings,
                      "special": special_differential(), "targeted_sequences": targeted_sequences()}, indent=2))
