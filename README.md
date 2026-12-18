# VisualPathAtlas

![pic](pic.png)

**What operations inside a language model do to an imagined world.**

FLUX.2 klein does not read words. It reads its text encoder, Qwen3-4B, after blocks 8, 17 and 26. So a change made
*inside* Qwen, with no word changed, is painted. This atlas adds operations to Qwen's residual stream at every depth
and watches what FLUX paints:

- named operations: ancient, night, snow, miniature, underwater, golden, abandoned, overgrown
- operations nobody named, found as the main ways ordinary modifiers change a thing

It writes one page you open in a browser. Every tile slides between the clean painting and the changed one on the
same noise seed: the PaintBySlidingConcepts reset, one thing at a time.

## Results: run `20261218-192442` (RTX 3060, 1,396 pictures, 50 min, ~2 s each)

**Only the words move the picture.** An operation added to the noun's slot inside Qwen, at any block, does
not paint the operation. The control that decides it is the **oracle**: each thing's own exact change
("an ancient lighthouse" − "a lighthouse") written into the noun's slot also fails.

| | shift toward the words (d) | hit |
|---|---|---|
| said in words | 0.022–0.126 | 100% for all 8 |
| inside Qwen, best block | 0.000–0.007 | 0–50% (6 things; best block chosen on them) |
| inside, new seed | | 0–50% |
| **oracle** (exact change, noun slot) | | **0–33%** |
| random push, same size | | 0–17% |

- **The pictures do change:** about 0.05 in SigLIP distance, about the same as a random push. They become different
  photos, not ancient ones.
- **Nothing rescues the noun-slot edit.**
  - No block works: the best mean d is 0.007 (miniature at 17).
  - Transport from 8 and the raw vector are no better than native.
  - None of the three readers carries the operation.
- **Algebra:** both operations hit 100% in words and 0–33% inside, in every order.
- **Undo:** it shrinks the change a little (e.g. 0.047 → 0.034). The first reader still sees A.
- **Unnamed:** one direction (u8−, 0.046) beats the best random push (0.039), barely. Treat it as nothing.
- **What the negative of an operation looks like** (SigLIP's guess): −underwater gives "windy, sunny, cloudy"
  and −abandoned gives "red, rainy, daytime", but the shifts are as small as everything else here.

**What it means:** FLUX seems to read Qwen token by token. In "an ancient lighthouse" the word "ancient" has its
own slot, and FLUX apparently takes the operation from that slot rather than from what the noun's state absorbed.
The language head is the opposite: it reads from the last slot, which is why every earlier repo could compile
operations there. So the "seems" needs testing. This also fits LooseQualia, whose spots paint well: each is
written into a slot of its own.

**Not yet tested:** that the adjective's slot really carries it. v2 does this directly by painting "an ancient
lighthouse" with the adjective slot reset to neutral, and with the noun slot reset, and then moves operations into
slots of their own.

Earlier fixes from review (in before this run): SigLIP on the CPU; algebra after the first reader; distinct random
seeds per operation.

```
python3.13 -m pip install -r requirements.txt
python3.13 atlas.py            # full atlas, ~1,400 pictures; my guess 25-40 min on an RTX 3060
python3.13 atlas.py --quick    # 6 blocks, 4 things: a first look
```

It writes `runs/<time>/`:

| file | what |
|---|---|
| `atlas.html` | the page; open it directly, no server |
| `report.txt` | every number in plain text |
| `results.json` | the same, plus every picture's tags and scores |
| `ops.npz` | **the operation library**: every vector, its block, the transported versions, the unnamed ones, provenance |
| `gifs/<op>.gif` | each operation sliding over six things, for videos |
| `img/` | every picture |
| `log.txt` | the run's own log, with `device:` on the first line |

The first line should read `device: cuda (... RTX 3060)`. Stop LooseQualia or PaintBySlidingConcepts first: they
won't fit on the card together.

## What an operation is

`d(op, block)` is the mean over eight FIT things of
`state("a photograph of an ancient castle") − state("a photograph of a castle")`, taken at the last word slot after
that block. To apply it, add `d` at the same place while Qwen reads "a photograph of a lighthouse". Lighthouse,
bicycle, piano, teapot, windmill and violin never appear in the fitting.

The operation words are all prefixes ("an *ancient* X", "a *nighttime* X"). The last word slot has to come after the
operation word so that it has seen it.

## How it's graded

The eye is SigLIP base. **d** is how far the painting moved toward "a photograph of an ancient lighthouse" and away
from "a photograph of a lighthouse", minus the same quantity for the clean painting on the same seed.

A **hit** needs both of these:
- d is above the 95th percentile of **random pushes of the same size**. These lie in the top 64 principal directions
  of real word states at that block, the fair control from loose2.py.
- SigLIP still names the thing among 14 candidates.

Every operation is shown next to:

| control | what it is |
|---|---|
| **words** | the operation said out loud in the prompt: the language ceiling |
| **random** | the same-size push in word space |
| **oracle** | the test thing's own exact change at that block: the best a single-slot write can do |
| **new seed** | the operation repeated on a second noise seed |

## The panels

1. **The table.** Operation × held-out thing at each operation's best block, sliding through gains ½–2. Switch to
   words / random / oracle.
2. **Microscope.** Mean d for every operation at every block, as a heatmap. FLUX's three read blocks are marked.
   Click a cell or drag the slider to push the operation through the depth of the model. It also shows:
   - **transported:** the block-8 operation carried to later blocks through a ridge map fitted only on ordinary
     phrases (the ComputationalPathAtlas transport)
   - **raw:** the block-8 vector added unchanged at the later block
3. **Three readers.** The operation is added at block 8, but only one of FLUX's three read states gets the changed
   version. Which reader carries it?
4. **Algebra.**
   - Order: A at block 11 then B at block 17, the reverse, both together at 11, and both in words. The order gap
     is how different the two orders look. Both blocks come after FLUX's first reader, so the two orders differ only
     inside Qwen. Gemini spotted that the first version put A at block 8, where the first reader saw only A.
   - Undo: A at 8, then its transported negative at 17. The reader after block 8 still sees A, so compare the
     leftover with "only after 8" in Three readers.
   - Negative gain: what −A looks like, by SigLIP's guess.
5. **Unnamed operations.** The 16 main directions of how 60 ordinary modifiers (rusty, foggy, toy...) change a
   thing at block 8, pushed both ways on four things.
   - **Consistency:** do the four pictures change in the same direction in SigLIP space?
   - Compared against 8 random pushes and against the named operations.
   - SigLIP's guess at what each looks like is a guess, not a name.
6. **Fingerprints.** One row per operation: language, inside, fraction of the words' shift, hit, second seed,
   random, oracle, transported vs raw, strongest reader, undo, what SigLIP sees.

## Ledger (what this can and can't say)

- ✓ Operations are fitted on 8 things and scored on 6 others.
- ✓ Random controls are the same size and in word space. A second seed repeats the best block.
- ○ The best block is chosen on the same 6 things it is shown on; the second seed is the fresher check.
- ○ SigLIP is the only judge. A big change can be meaningless and a small one exactly right, so look at the
  pictures.
- ○ Unnamed operations use a fixed gain (1.5 × the median operation size) and only 4 things.
- ○ Nothing learns here yet: no adapter, no sleep. This maps what can be done before anything learns to do it.
  The spellbook creature (verbs discovered, consolidated during sleep into removable cards) comes after.

## Why this is the first step

- **ComputationalPathAtlas (Qwen3-1.7B)** found that operations work from block ~17 and that transport carries them
  past their native window: capital at block 20 went from 12% to 58%.
- **Qwen3-4B** has 36 blocks and FLUX stops reading at 26. Where the operations live in it is unknown, and nobody
  should guess it by scaling depth. This sweep measures it.
- **The LM head is not FLUX.** Every earlier repo graded by Qwen's next word. Here the grader is the picture, so an
  operation that fails as a word may still work as a painting. The reverse can be true too.

Lineage: [LooseQualia3](https://github.com/anttiluode/LooseQualia3) (the bridge and the eye) ·
[PaintBySlidingConcepts](https://github.com/anttiluode/PaintBySlidingConcepts) (the reset-and-slide) ·
[ReusableThoughtCompiler](https://github.com/anttiluode/ReusableThoughtCompiler) (operations as vectors) ·
[ComputationalPathAtlas](https://github.com/anttiluode/ComputationalPathAtlas) (sweeps and transport) ·
[ConsolidatingBrain](https://github.com/anttiluode/ConsolidatingBrain) (sleep, next) ·
[Genealogy](https://github.com/anttiluode/Genealogy).

Tests: `python3.13 -m unittest -v test_atlas`. These use random tiny models: running only up to the last word is
exact, edits reach only later readers, the reader mix works, and the whole atlas runs. About 45 s.
