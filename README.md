# Mobile Maia research

Independent research supporting design decisions in [Mobile Maia](https://github.com/Dash1971/maia-chess-android) and [Mobile Maia Preview](https://github.com/Dash1971/maia-chess-android-preview).

Research reports, datasets and reproduction tools live in this repository, separate from application source and release distributions. App READMEs contain brief decision summaries and links here.

## Visual guide

[Updated research into best playing settings for Mobile Maia](guides/choosing-maia-settings/README.md)

A visual argument for opening variety on, Temperature 1.0 and Top-P 0.95:
keep the opening mix, reduce the chance of costly mistakes, and improve later
play. Includes a worked Top-P example, opening comparisons, move-quality
results and match scores, with links to the full study and recorded data.

## Studies

### Open Board Scanner: our own 3.5 MB board reader — November 29, 2026

[Visual report and model comparison](https://github.com/Dash1971/open-board-scanner/blob/main/REPORT.md) · [Models](https://github.com/Dash1971/open-board-scanner/releases/tag/models-v4) · [How it was built and every result](https://github.com/Dash1971/open-board-scanner/blob/main/README.md)

We trained our own offline model for printed diagrams and screen boards and
compared it with ChessQ Lite V4, Fenshot and Fenify, each given the same
cut-out board. Of 454 diagrams from 22 books kept out of its training it read
449 exactly; ChessQ Lite V4 418, Fenify 397, Fenshot 246. Of 976 diagrams on
pages held back from books it did train on it read 916; ChessQ Lite V4 755,
Fenify 611, Fenshot 459. Of 1,650 clean screen boards it read 1,626; Fenshot
1,498. The 22 unseen books are mostly ordinary modern print, so they do not
show how it reads an unusual style it has never met. For the held-back pages
it had trained on other pages of the same books, and for the screen boards on
the same piece artwork. Its models are trained partly on noncommercial artwork
and on pages of books in copyright, and inclusion in Mobile Maia is pending a
licensing review. First published November 23 with an earlier reader; these
numbers are for BoardNet v7, released November 29. The report and its code
live in the
[Open Board Scanner repository](https://github.com/Dash1971/open-board-scanner).

### Finding more brilliant moves — November 28, 2026

[Visual report](studies/famous-brilliants-2026-11-28/REPORT.md) · [Interactive boards](https://mobilemaia.org/research/brilliant-moves/) · [Data and reproduction](studies/famous-brilliants-2026-11-28/README.md)

Why Mobile Maia is adopting Open Brilly Finder for 2.7. The report explains the
existing En Croissant-derived rules and the new model, then compares nine
classics and 42 online games. Recorded online Brilliants found rise from 11 to
44 out of 51, with two illustrated Chessbrah games. The classics improve more
modestly; the remaining misses and sample limits are included.


### Offline board recognition — updated November 15, 2026

[Visual report and model comparison](studies/offline-board-recognition-2026-11-13/REPORT.md) · [Evidence and reproduction guide](studies/offline-board-recognition-2026-11-13/README.md)

Follow-up: we then trained our own 3.5 MB model. See
[Open Board Scanner, November 29, 2026](#open-board-scanner-our-own-35-mb-board-reader--november-29-2026) above.

The original model search shelved offline scanning. Follow-up tests now find
**ChessQ Lite V4 INT8 accuracy acceptable on our twelve-photo test set**:
10/12 exact full positions, matching the 63.1 MB V4 model in a 41.4 MB ONNX file.
V5 INT8 performed worse. **Shipping remains undecided while we weigh APK size
and the published noncommercial license**, including distribution/F-Droid
implications and Android validation. The plan does not depend on obtaining a
more permissive license. The visual report preserves the original investigation
and adds the measured follow-up, remaining errors and size estimates.

### Screenshot and diagram import — 28 October 2026

[Read the report](studies/board-image-import-2026-10-28/REPORT.md) · [Evidence and reproduction guide](studies/board-image-import-2026-10-28/README.md)

The pinned 0.84 MB MIT classifier recognized ordinary screenshots better than many book fonts. Whole-board results varied sharply despite high square accuracy, and analysis arrows could be mistaken for pieces. The study records 190 input files, deduplicated summaries, crop diagnostics and a native ONNX Runtime cross-check for Preview issue #179.

### Maia score reliability — 27 October 2026

[Read the report](studies/score-reliability-2026-10-27/REPORT.md) · [Evidence and reproduction guide](studies/score-reliability-2026-10-27/README.md)

The expected-score percentage was useful as a broad guide to human results in
500 normal-ending games near 1600 and 500 near 2600, with all time forfeits
excluded. Exact position-to-position estimates were less dependable: on the
same 100 positions, disagreements above 10 percentage points occurred in 9
cases at 1600 and 15 at 2600. History on/off gave similar outcome-prediction
results. At 2600, one group averaged a 31% forecast but scored only 19%;
the visual guide explains this and walks through a concrete consistency check.


### Opening variety and Top-P 0.95 — 18 October 2026

[Read the report](studies/opening-variety-2026-10-18/REPORT.md) · [Evidence and reproduction guide](studies/opening-variety-2026-10-18/README.md)

The 79M comparison covers 3,000 full games, 5,400 opening rollouts and 180
quality positions at rating inputs 600, 1600 and 2400. Top-P 0.95 with full
sampling through the first five moves improves the primary match score and
preserves the measured broad opening mix. It is recommended as a balanced
default candidate in a separate app change; finer opening variation and
human-move fidelity remain unresolved. Application defaults are unchanged.

### Temperature and Top-P sampling

[Read the report](studies/maia3-sampling/REPORT.md) · [Evidence and reproduction guide](studies/maia3-sampling/README.md)

Lower sampling settings made Maia stronger in the tested matches but reduced opening variety. The report covers the original 1.0/1.0, 0.5/0.9 and greedy comparisons, plus the 1.0/0.95 follow-up. Recorded games, human opening references, diagnostics, figures and reproduction tools are included. Results describe these experiments, rather than a universal Elo guarantee or an upstream recommendation.

The original app-repository publication remains available for older app versions.

### Move-history input — 9 October 2026

[Read the report](studies/move-history-2026-10-09/REPORT.md) · [Evidence and reproduction guide](studies/move-history-2026-10-09/README.md)

History improved average human-move prediction but strongly reinforced copying in a low-Elo Stonewall test. The recommendation is to keep history off by default; an [experimental opt-in setting](https://github.com/Dash1971/maia-chess-android-preview/issues/101) is proposed separately.

The study includes 20,160 main human-game positions, 4,000 opening positions, 384 tactical diagnostics and 1,000 targeted Stonewall opening trials. It does not establish a change in full-game Elo or claim an explicit upstream recommendation against history.

Follow-up, 2 December 2026: a [missed queen capture in an endgame drill](studies/move-history-2026-10-09/followups/queen-capture-2026-12-02/README.md).
At equal 2600 rating inputs, actual history raises the reconstructed raw miss
probability from 1.89% to 32.82%. The supplied PGN, rating/sampling sensitivity,
reproduction tools and unconfirmed premove hypothesis are included. This is a
single-position diagnostic; original game settings remain unknown.

<a id="how-we-rate-the-bots-in-mute-chess"></a>
<a id="original-bot-rating-calibration-dataset--31-october-2026"></a>

## Related research

Mute Chess bot ratings and calibration: [reports, data and reproduction](https://github.com/Dash1971/mute-chess-research/tree/main/studies/elo-seeding).

## Attribution and license

This is independent Mobile Maia research, not an official Maia-team publication. Sources, model hashes and methodological limits are documented per study. Original code and documentation are licensed under [AGPL-3.0-only](LICENSE); third-party models, datasets and software retain their upstream terms.
