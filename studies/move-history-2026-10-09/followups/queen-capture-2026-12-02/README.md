# A missed queen capture with move history

Retrospective case study · **2 December 2026** · Maia-3 79M

In an actual Mobile Maia Lucena endgame drill against Maia 2600, White played
**17.Qe7+**, leaving the queen undefended. Black replied **17…Kg8** instead of
**17…Kxe7**, which would immediately draw by insufficient material. White then
won with `18.Kf6 Kh8 19.Qg7#`. The supplied [game](game.pgn) is preserved byte
for byte, including its initial FEN and clocks. Black had 74.188 seconds before
the missed capture; its reply used 1.883 seconds.

The original game's history and sampling settings were **not recovered**.
The PGN identifies Maia 2600, but contains neither those settings nor the
installed app version or random draw. The following results compare controlled
reconstructions, rather than establish which configuration generated the game.

## The fixed position and measured effect

After `17.Qe7+`, the complete legal move set is `Kxe7` and `Kg8`:

```text
5k2/4Q3/8/4K3/8/8/8/8 b - - 18 17
```

We replayed the supplied PGN from its custom start and compared the same
hash-pinned 79M model with the current board repeated eight times (history off)
and the actual last eight boards, including the current board (history on).
Each board uses its own side-to-move orientation. Both rating inputs are 2600.
Weights, legal moves, indexing and zero ponder input are held fixed.

| Input and sampling | Capture: `Kxe7` | Miss: `Kg8` |
| --- | ---: | ---: |
| History off; Temperature 1, Top-P 1 | 98.1065% | 1.8935% |
| History on; Temperature 1, Top-P 1 | 67.1847% | 32.8153% |
| History off; Temperature 1, Top-P 0.95 | 100% | 0% |
| History on; Temperature 1, Top-P 0.95 | 67.1847% | 32.8153% |

Actual history raises raw probability on the missed capture by **30.9218
percentage points**, approximately **17.3 times**, from about one in 53 to one
in three at this exact position. Top-P includes the move that crosses the
threshold. With history off, `Kxe7` alone exceeds 0.95, so `Kg8` is excluded;
with history on, both moves are needed. These are conditional model/sampler
probabilities, not observed human mistake frequencies or winning chances.

### Rating sensitivity

All rows below use Temperature 1, Top-P 1 and equal self/opponent ratings.

| Rating inputs | Miss with history off | Miss with history on |
| --- | ---: | ---: |
| 600 | 13.0857% | 20.2695% |
| 1000 | 20.9456% | 43.1558% |
| 1500 | 13.7973% | 51.4883% |
| 2000 | 6.5407% | 46.6843% |
| 2300 | 3.3697% | 39.1404% |
| 2600 | 1.8935% | 32.8153% |

[Recorded results](probabilities.json) contain all 21 rating inputs from 600 to
2600 in 100-point steps, both modes, both legal logits and six sampling
profiles. This is **one position**, not 42 independent tactical observations.
The rating sweep was exploratory after the incident. At 1500 with history on,
the retreat is even the top prediction, so greedy sampling would choose it;
reducing randomness is not a universal remedy for model mistakes.

## Could learned premoving explain it?

The user proposed that previous queen checks could cue a familiar king-evasion
sequence learned from human premoves. This is a plausible hypothesis to test,
not an identified mechanism. Our experiment changes the model's board-history
input; it supplies no premove label, mouse interaction or move-duration input.
The inspected app selects Maia's reply from the updated current board, so a
learned association with premoving is distinct from Maia literally executing a
queued premove in this game.

The user's recollection about time-pressure filtering is supported by the
[Maia-3 paper, Section 4.1](https://arxiv.org/html/2605.19091v1#S4.SS1): it
describes truncating data after a player first falls below 30 seconds and
applying the same time-pressure exclusion during training, while retaining
opening moves in training. That clock threshold does not itself identify or
exclude premoves made above the threshold. This is an inference about the
filter's scope; the inspected paper does **not** describe a separate premove
exclusion. We have not audited the original training records or established how
often this pattern occurs in them.

Other explanations remain open: history may reinforce continued king evasion,
or this sparse queen-versus-king position may expose a more general model
limitation. The measured increase alone cannot distinguish these explanations.
The drill's clock tags do not reveal the provenance of training examples.

A useful next study would compare matched legal histories ending at the same
position, then repeat across multiple independently selected hanging-queen
endgames and rating bands. Testing the premove mechanism would additionally
need human source games with clock/elapsed-time evidence and clear handling of
increment and timestamp precision; a short recorded think time alone does not
prove that a move was queued. No such corpus study was performed here.

## Validation and limitations

- The complete PGN replays legally. Capturing the queen leaves only the kings
  and produces `1/2-1/2`; the supplied continuation ends in checkmate.
- The model is the original study's 316,034,244-byte ONNX export, SHA-256
  `3454b03ae78baa64a87b345fdb1a457265d912caec531039b074f07eda0d8010`.
- The independent Python encoder matches all **38 upstream history tensors**
  retained in the app fixture. Four pinned upstream PyTorch reference cases,
  including Black and promotions, agree within **0.000027 logit**.
- Measurements used Python 3.14.4, ONNX Runtime CPU **1.31.1**, NumPy **2.5.4**
  and python-chess **1.11.2**. Android uses ONNX Runtime 1.24.3; these are host
  reconstructions, not captured on-device policy vectors. Small numerical
  differences on another backend should be reported, not treated as new human
  observations.
- This incident was selected because the miss was noticed. It establishes a
  substantial adverse change on one path, not average tactical degradation,
  training-set contamination, a causal premove mechanism or a full-game Elo
  change. The original broad study and its uncertainty remain intact.
- If the actual game used history off, Temperature 1 and Top-P 0.95, this
  reconstruction does not explain the observed move. Original sampling/session
  evidence would then be needed before attributing it to history or an app bug.

## Reproduction and source pins

Use the existing model with the hash above; no model weights or environment
are included. With `chess==1.11.2`, `numpy==2.5.4` and
`onnxruntime==1.31.1` installed, work from this follow-up directory:

```sh
python verify.py
python probe.py --model "$MAIA_MODEL" --pgn game.pgn \
  --reference app-reference.dart --history-reference history-reference.json \
  --output /tmp/queen-capture-recomputed.json
```

`verify.py` audits recorded checksums, PGN legality, history window, logits,
probabilities, all sampling profiles and the quoted values without loading a
model. `probe.py` performs fresh inference and parity checks; it never samples
random moves or downloads a model. Fresh output intentionally lacks the
publication-only provenance block added to the recorded JSON.

The measurement script is preserved from the investigation. The two small
validation fixtures are copied without modification from the inspected app
source at
[`b79e4a0e268168dd11e4cbd504914140b17cab7e`](https://github.com/Dash1971/maia-chess-android-preview/tree/b79e4a0e268168dd11e4cbd504914140b17cab7e):
[policy references](https://github.com/Dash1971/maia-chess-android-preview/blob/b79e4a0e268168dd11e4cbd504914140b17cab7e/integration_test/fixtures/maia3_reference.dart)
and
[history tensors](https://github.com/Dash1971/maia-chess-android-preview/blob/b79e4a0e268168dd11e4cbd504914140b17cab7e/test/fixtures/maia_history_upstream.json).
They derive from
[`CSSLab/maia3` at `1e13597c42d4858b7cfd7cfdae01e297263364b2`](https://github.com/CSSLab/maia3/tree/1e13597c42d4858b7cfd7cfdae01e297263364b2).
The inspected move-selection implementation agrees with published Preview
beta.5 source
[`a44066147893007a864065ea4379da47de26031d`](https://github.com/Dash1971/maia-chess-android-preview/tree/a44066147893007a864065ea4379da47de26031d)
on the relevant policy, sampling and drill-history behavior; this does not
identify the original game's installed version.

This addendum leaves app settings, models and releases unchanged. The existing
[study recommendation](../../REPORT.md#decision) remains history off by default,
with its measured human-prediction tradeoff acknowledged.
