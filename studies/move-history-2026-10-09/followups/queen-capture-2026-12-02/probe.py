"""Read-only Maia policy probe; no sampling, downloads or app changes."""
import argparse
import hashlib
import json
import pathlib
import re

import chess
import chess.pgn
import numpy as np
import onnxruntime as ort

EXPECTED = '3454b03ae78baa64a87b345fdb1a457265d912caec531039b074f07eda0d8010'


def tokenize(board):
    if board.turn == chess.BLACK:
        board = board.mirror()
    result = np.zeros((64, 12), dtype=np.float32)
    for square, piece in board.piece_map().items():
        result[square, piece.piece_type - 1 + (0 if piece.color else 6)] = 1
    return result


def encode(boards, history):
    window = boards[-8:] if history else boards[-1:]
    window = [window[0]] * (8 - len(window)) + window
    return np.concatenate([tokenize(b) for b in window] + [np.zeros((64, 1), np.float32)], axis=1)[None]


def move_index(move, black):
    source, target = move.from_square, move.to_square
    if black:
        source, target = chess.square_mirror(source), chess.square_mirror(target)
    if move.promotion:
        return 4096 + (chess.square_file(source) * 8 + chess.square_file(target)) * 4 + 'qrbn'.index(chess.piece_symbol(move.promotion))
    return source * 64 + target


def distribution(logits, temperature, top_p):
    if temperature == 0:
        result = np.zeros(len(logits))
        result[np.argmax(logits)] = 1
        return result
    values = np.asarray(logits, dtype=np.float64) / max(0.001, min(1, temperature))
    weights = np.exp(values - values.max())
    probabilities = weights / weights.sum()
    order = np.argsort(-probabilities, kind='stable')
    retained = []
    cumulative = 0
    for index in order:
        retained.append(index)
        cumulative += probabilities[index]
        if top_p < 1 and cumulative >= top_p:
            break
    result = np.zeros(len(logits))
    result[retained] = weights[retained] / weights[retained].sum()
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', type=pathlib.Path, required=True)
    parser.add_argument('--pgn', type=pathlib.Path, required=True)
    parser.add_argument('--reference', type=pathlib.Path, required=True)
    parser.add_argument('--history-reference', type=pathlib.Path, required=True)
    parser.add_argument('--output', type=pathlib.Path, required=True)
    args = parser.parse_args()
    digest = hashlib.file_digest(args.model.open('rb'), 'sha256').hexdigest()
    assert digest == EXPECTED, digest
    ort.disable_telemetry_events()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    session = ort.InferenceSession(str(args.model), options, providers=['CPUExecutionProvider'])

    history_cases = json.loads(args.history_reference.read_text())
    assert len(history_cases) == 38
    for item in history_cases:
        actual = encode([chess.Board(fen) for fen in item['history']], item['mode'] == 'H').reshape(-1)
        expected_tensor = np.zeros(64 * 97, dtype=np.float32)
        expected_tensor[item['ones']] = 1
        assert np.array_equal(actual, expected_tensor), (item['id'], item['mode'])

    def predict(boards, rating, history, opponent=None):
        return session.run(['move_logits'], {
            'tokens': encode(boards, history),
            'self_elo': np.array([rating], dtype=np.int64),
            'opponent_elo': np.array([opponent or rating], dtype=np.int64),
        })[0][0]

    # Check this independent Python encoder/indexing against all four pinned
    # upstream PyTorch reference cases, including Black and underpromotions.
    validation = []
    for block in args.reference.read_text().split('  Maia3ReferenceCase(')[1:]:
        get = lambda key: re.search(rf"{key}: '([^']+)'", block).group(1)
        board = chess.Board(get('fen'))
        self_elo = int(re.search(r'selfElo: (\d+)', block).group(1))
        opponent = int(re.search(r'opponentElo: (\d+)', block).group(1))
        policy = predict([board], self_elo, False, opponent)
        expected = dict((uci, float(value)) for uci, value in re.findall(r"'([a-h][1-8][a-h][1-8][qrbn]?)': ([-\d.]+)", block))
        assert set(expected) == {m.uci() for m in board.legal_moves}
        maximum_error = max(abs(float(policy[move_index(chess.Move.from_uci(u), not board.turn)]) - value) for u, value in expected.items())
        assert maximum_error < 1e-3, (get('name'), maximum_error)
        validation.append({'name': get('name'), 'maximumLogitError': maximum_error})

    game = chess.pgn.read_game(args.pgn.open())
    assert not game.errors
    board = game.board()
    boards = [board.copy()]
    target = None
    for move in game.mainline_moves():
        san = board.san(move)
        board.push(move)
        assert board.is_valid()
        boards.append(board.copy())
        if san == 'Qe7+' and board.fullmove_number == 17:
            target = list(boards)
    assert board.is_checkmate() and target is not None
    position = target[-1]
    capture = chess.Move.from_uci('f8e7')
    assert capture in position.legal_moves
    after_capture = position.copy()
    after_capture.push(capture)
    assert after_capture.is_insufficient_material()
    legal = list(position.legal_moves)
    assert {m.uci() for m in legal} == {'f8g8', 'f8e7'}
    runs = []
    profiles = [(1, 1), (1, .95), (1, .9), (.8, .95), (.5, .95), (0, 1)]
    for history in (False, True):
        for rating in range(600, 2601, 100):
            policy = predict(target, rating, history)
            logits = [float(policy[move_index(m, not position.turn)]) for m in legal]
            raw = distribution(logits, 1, 1)
            runs.append({
                'rating': rating, 'history': history,
                'moves': [{'san': position.san(m), 'uci': m.uci(), 'logit': logit, 'rawProbability': float(p)} for m, logit, p in zip(legal, logits, raw)],
                'sampling': [{'temperature': t, 'topP': p, 'probabilities': {m.uci(): float(prob) for m, prob in zip(legal, distribution(logits, t, p))}} for t, p in profiles],
            })
    result = {
        'modelSha256': digest, 'modelBytes': args.model.stat().st_size,
        'runtime': ort.__version__, 'numpy': np.__version__, 'chess': chess.__version__,
        'provider': session.get_providers(), 'referenceChecks': validation,
        'upstreamHistoryTensorCasesPassed': len(history_cases),
        'pgnSha256': hashlib.sha256(args.pgn.read_bytes()).hexdigest(),
        'fen': position.fen(), 'captureResult': after_capture.result(),
        'historyWindow': [b.fen() for b in target[-8:]],
        'runs': runs,
    }
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    for run in runs:
        if run['rating'] in (600, 1000, 1500, 2000, 2300, 2600):
            print(json.dumps(run), flush=True)
    print('Reference checks:', validation, flush=True)


if __name__ == '__main__':
    main()
