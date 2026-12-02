"""Audit recorded results without model inference or network access."""
import hashlib
import json
import math
from pathlib import Path

import chess
import chess.pgn

ROOT = Path(__file__).resolve().parent


def close(actual, expected):
    assert math.isfinite(actual)
    assert math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12), (actual, expected)


def main():
    checked = set()
    for line in (ROOT / 'SHA256SUMS').read_text().splitlines():
        expected, name = line.split('  ', 1)
        assert Path(name).name == name and name not in checked
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
        checked.add(name)
    assert checked | {'SHA256SUMS'} == {p.name for p in ROOT.iterdir() if p.is_file()}
    data = json.loads((ROOT / 'probabilities.json').read_text())
    assert data['pgnSha256'] == hashlib.sha256((ROOT / 'game.pgn').read_bytes()).hexdigest()
    with (ROOT / 'game.pgn').open() as source:
        game = chess.pgn.read_game(source)
    assert game is not None and not game.errors and game.headers['Black'] == 'Maia 2600'
    board = game.board()
    positions = [board.fen()]
    target = None
    for node in game.mainline():
        assert node.move in board.legal_moves
        if board.turn == chess.BLACK and board.fullmove_number == 17:
            assert node.san() == 'Kg8' and positions[-1] == data['fen']
            target = board.copy()
            assert positions[-8:] == data['historyWindow']
            close(node.parent.parent.clock(), 74.188)
            close(node.parent.parent.clock() - node.clock(), 1.883)
        board.push(node.move)
        assert board.is_valid()
        positions.append(board.fen())
    assert board.is_checkmate() and board.result() == '1-0' and target is not None
    legal = {m.uci() for m in target.legal_moves}
    assert legal == {'f8e7', 'f8g8'}
    target.push_uci('f8e7')
    assert target.is_insufficient_material()
    assert target.result() == data['captureResult'] == '1/2-1/2'
    assert data['modelSha256'] == '3454b03ae78baa64a87b345fdb1a457265d912caec531039b074f07eda0d8010'
    assert data['modelBytes'] == 316034244
    assert data['upstreamHistoryTensorCasesPassed'] == 38
    assert len(data['referenceChecks']) == 4
    assert all(0 <= r['maximumLogitError'] < .000027 for r in data['referenceChecks'])
    assert len(data['runs']) == 42
    seen = set()
    lookup = {}
    for run in data['runs']:
        key = (run['history'], run['rating'])
        assert isinstance(run['history'], bool) and key not in seen
        seen.add(key)
        lookup[key] = run
        moves = run['moves']
        assert {m['uci'] for m in moves} == legal and len(moves) == 2
        for m in moves:
            assert chess.Board(data['fen']).san(chess.Move.from_uci(m['uci'])) == m['san']
        maximum = max(m['logit'] for m in moves)
        weights = {m['uci']: math.exp(m['logit'] - maximum) for m in moves}
        for m in moves:
            close(m['rawProbability'], weights[m['uci']] / sum(weights.values()))
        profiles = set()
        for profile in run['sampling']:
            t, p = profile['temperature'], profile['topP']
            assert (t, p) not in profiles
            profiles.add((t, p))
            if t == 0:
                winner = max(moves, key=lambda m: m['logit'])['uci']
                expected = {u: float(u == winner) for u in legal}
            else:
                values = {m['uci']: math.exp((m['logit'] - maximum) / t) for m in moves}
                retained = []
                mass = 0
                for u in sorted(values, key=values.get, reverse=True):
                    retained.append(u)
                    mass += values[u] / sum(values.values())
                    if p < 1 and mass >= p:
                        break
                expected = {u: values[u] / sum(values[v] for v in retained) if u in retained else 0 for u in legal}
            assert set(profile['probabilities']) == legal
            for u in legal:
                close(profile['probabilities'][u], expected[u])
        assert profiles == {(1, 1), (1, .95), (1, .9), (.8, .95), (.5, .95), (0, 1)}
    assert seen == {(h, r) for h in (False, True) for r in range(600, 2601, 100)}
    miss = lambda h, r: next(m['rawProbability'] for m in lookup[h, r]['moves'] if m['uci'] == 'f8g8')
    close(miss(False, 2600), .01893501005069629)
    close(miss(True, 2600), .32815296603992333)
    report = (ROOT / 'README.md').read_text()
    for rating in (600, 1000, 1500, 2000, 2300, 2600):
        assert f'| {rating} | {miss(False, rating) * 100:.4f}% | {miss(True, rating) * 100:.4f}% |' in report
    assert f'{(miss(True, 2600) - miss(False, 2600)) * 100:.4f}' in report
    print(json.dumps({'status': 'passed', 'checksummedFiles': len(checked), 'legalGameAndHistory': True, 'captureIsImmediateDraw': True, 'ratingModeCases': len(seen), 'samplingProfilesVerified': len(seen) * 6, 'reportValuesVerified': True}, indent=2))


if __name__ == '__main__':
    main()
