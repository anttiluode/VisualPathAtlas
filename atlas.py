"""VisualPathAtlas: what operations inside Qwen3-4B do to what FLUX.2 klein paints.

    python3.13 atlas.py              # the full atlas on Qwen3-4B + FLUX.2 klein (12 GB card), ~20-40 min
    python3.13 atlas.py --quick      # fewer blocks and concepts, a first look in ~10 min
    python3.13 atlas.py --tiny       # random tiny models on the CPU: plumbing only, the pictures mean nothing

Writes runs/<time>/atlas.html (open it in a browser, no server), report.txt, results.json, ops.npz (the operation
library), img/ and gifs/.

An operation is a vector added to Qwen's residual stream after one block, at the last word slot of
"a photograph of a <thing>". Named operations are the mean change that a prefix word makes there
("an ancient castle" minus "a castle"), measured on FIT things and tested on held-out TEST things. The eye is
SigLIP: did the painting move toward "a photograph of an ancient lighthouse" and away from
"a photograph of a lighthouse", compared with the clean painting on the same noise seed, and is it still a
lighthouse? Every number has a control beside it: the same words said out loud, a random push of the same size
in the space where words live, and the thing's own exact change (the oracle).
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import torch

import bridge

HERE = os.path.dirname(os.path.abspath(__file__))

# name, article, prefix words. Prefixes only: the last word slot must come after the operation word to have seen it.
OPS = [('ancient', 'an', 'ancient'), ('night', 'a', 'nighttime'), ('snow', 'a', 'snowy'),
       ('miniature', 'a', 'tiny miniature'), ('underwater', 'an', 'underwater'), ('golden', 'a', 'golden'),
       ('abandoned', 'an', 'abandoned'), ('overgrown', 'an', 'overgrown')]
FIT = ['castle', 'house', 'car', 'tree', 'bridge', 'boat', 'chair', 'church']
TEST = ['lighthouse', 'bicycle', 'piano', 'teapot', 'windmill', 'violin']
PAIRS = [('ancient', 'snow'), ('night', 'golden'), ('miniature', 'underwater'), ('abandoned', 'overgrown')]
# background: modifiers and things never used above; their changes give the transport maps and unnamed operations
BG_NOUNS = ['clock', 'lamp', 'barn', 'train', 'guitar', 'kettle', 'tower', 'tent', 'cottage', 'bench', 'cart',
            'mill', 'statue', 'fountain', 'lantern', 'camera', 'drum', 'bus', 'garden', 'ship', 'kite', 'vase',
            'cabin', 'temple', 'wagon', 'bell', 'fence', 'harbour', 'factory', 'market']
BG_ADJ = ['red', 'blue', 'green', 'white', 'black', 'purple', 'rusty', 'wooden', 'stone', 'metal', 'paper',
          'plastic', 'wet', 'dusty', 'frozen', 'foggy', 'rainy', 'sunny', 'cloudy', 'windy', 'burnt', 'broken',
          'shiny', 'glowing', 'neon', 'painted', 'striped', 'futuristic', 'medieval', 'modern', 'victorian',
          'giant', 'huge', 'small', 'round', 'tall', 'crooked', 'floating', 'flying', 'melting', 'crystal',
          'woolen', 'cardboard', 'toy', 'cartoon', 'pixelated', 'blurry', 'dark', 'bright', 'pastel', 'colourful',
          'empty', 'crowded', 'quiet', 'ruined', 'haunted', 'magical', 'sacred', 'cheap', 'luxurious']
GUESS = sorted(set(BG_ADJ + [a for _, _, a in OPS] + ['old', 'new', 'young', 'daytime', 'summer', 'dry', 'big',
                                                     'tiny', 'silver', 'glass', 'clean', 'tidy', 'bare']))
for _w in TEST + FIT + BG_NOUNS:
    assert _w[0] not in 'aeiou', _w                   # every plain phrase is "a <thing>"

OP = {n: (art, adj) for n, art, adj in OPS}


def plain(x):
    return f'a {x}'


def opphrase(o, x):
    art, adj = OP[o]
    return f'{art} {adj} {x}'


def combo(a, b, x):
    art, adj = OP[a]
    return f'{art} {adj} {OP[b][1]} {x}'


def unit(v):
    return v / max(np.linalg.norm(v), 1e-12)


# ---------------------------------------------------------------------------------------------------------------
class Atlas:
    def __init__(self, br, eye, out, size=384, steps=4, seeds=(11, 23), quick=False, log=print):
        self.br, self.eye, self.out, self.size, self.steps, self.seeds = br, eye, out, size, steps, seeds
        self.log = log
        clip = br.read_blocks[-1]
        n = 6 if quick else 9
        self.blocks = sorted(set(int(round(b)) for b in np.linspace(min(2, clip // 4), clip, n)))
        self.src = br.read_blocks[0]                    # block 8: where LooseQualia's spots live
        if self.src not in self.blocks:
            self.blocks = sorted(self.blocks + [self.src])
        self.late = min(self.blocks, key=lambda b: abs(b - br.read_blocks[1]))
        # algebra lives after the first reader, so that reader sees neither operation in either order
        self.a1 = min([b for b in self.blocks if self.src < b < self.late] or [self.late])
        self.test = TEST[:4] if quick else TEST
        self.sub = self.test[:3]                        # the smaller set for the costlier panels
        self.ops = [n for n, _, _ in OPS]
        self.items, self.pending = [], []
        os.makedirs(os.path.join(out, 'img'), exist_ok=True)
        os.makedirs(os.path.join(out, 'gifs'), exist_ok=True)
        self.t0 = time.time()

    # ------------------------------------------------------------------ jobs
    def job(self, kind, words, concept, seed, **tags):
        item = dict(id=len(self.items) + len(self.pending), kind=kind, concept=concept, seed=int(seed), **tags)
        self.pending.append((item, words.half()))
        return item

    def render(self, label):
        """Paint everything pending (FLUX on the card), then grade it (SigLIP), keeping only the embeddings."""
        jobs, self.pending = self.pending, []
        self.log(f'{label}: painting {len(jobs)} pictures at {self.size}px')
        t, embs, batch = time.time(), [], []
        for i, (item, words) in enumerate(jobs):
            img = self.br.paint(words.float(), self.size, item['seed'], self.steps)
            img.save(os.path.join(self.out, 'img', f"{item['id']}.jpg"), quality=88)
            item['img'] = f"img/{item['id']}.jpg"
            batch.append(img)
            if len(batch) == 16 or i == len(jobs) - 1:
                embs.append(self.eye.images(batch))
                batch = []
            if i in (4, 49) or (i + 1) % 200 == 0:
                per = (time.time() - t) / (i + 1)
                self.log(f'  {i + 1}/{len(jobs)}  {per:.2f} s each, this round ends in ~{per * (len(jobs) - i - 1) / 60:.1f} min')
        E = np.concatenate(embs) if embs else np.zeros((0, 1))
        for (item, _), e in zip(jobs, E):
            item['e'] = e
            self.items.append(item)

    def find(self, **kw):
        return [it for it in self.items if all(it.get(k) == v for k, v in kw.items())]

    def one(self, **kw):
        got = self.find(**kw)
        return got[0] if got else None

    # ------------------------------------------------------------------ round 0: measure the operations in Qwen
    def derive(self):
        br, B = self.br, self.blocks
        br.empty_tail()                                 # the sealed slots, computed once while Qwen is on the card
        self.log(f'blocks swept: {B}; FLUX reads after {br.read_blocks}; source block {self.src}, late block {self.late}')
        self.d, self.align, self.norm = {}, {}, {}
        self.oracle = {}
        cap = sorted(set(B))
        for o in self.ops:
            per = {b: [] for b in cap}
            for x in FIT:
                a, c = br.encode(plain(x), capture=cap)['cap'], br.encode(opphrase(o, x), capture=cap)['cap']
                for b in cap:
                    per[b].append(c[b] - a[b])
            self.d[o] = {b: np.mean(per[b], 0) for b in cap}
            self.align[o] = {b: float(np.mean([unit(v) @ unit(self.d[o][b]) for v in per[b]])) for b in cap}
            self.norm[o] = {b: float(np.linalg.norm(self.d[o][b])) for b in cap}
            for x in self.test:
                a, c = br.encode(plain(x), capture=cap)['cap'], br.encode(opphrase(o, x), capture=cap)['cap']
                self.oracle[o, x] = {b: c[b] - a[b] for b in cap}
        # background: states of many "a <thing>" and "a <modifier> <thing>"
        rng = np.random.default_rng(0)
        pairs = [(a, n) for a in BG_ADJ for n in BG_NOUNS]
        pick = [pairs[i] for i in rng.choice(len(pairs), size=min(len(pairs), 480), replace=False)]
        base = {n: br.encode(plain(n), capture=cap)['cap'] for n in BG_NOUNS}
        X = {b: [] for b in cap}          # last-slot states, for transport and the random control
        D = []                            # modifier changes at the source block, for unnamed operations
        for a, n in pick:
            c = br.encode(f'a {a} {n}', capture=cap)['cap']
            for b in cap:
                X[b].append(c[b])
            D.append(c[self.src] - base[n][self.src])
        for n in BG_NOUNS:
            for b in cap:
                X[b].append(base[n][b])
        self.X = {b: np.asarray(v, np.float64) for b, v in X.items()}
        self.log(f'  operations measured on {len(FIT)} things, background {len(pick)} phrases '
                 f'({time.time() - self.t0:.0f} s)')
        # the random control lives in the top principal directions of real word states at each block
        self.sub_basis = {}
        for b in cap:
            Xc = self.X[b] - self.X[b].mean(0)
            _, _, vt = np.linalg.svd(Xc, full_matrices=False)
            self.sub_basis[b] = vt[:min(64, vt.shape[0] - 1)]
        # transport: ridge maps from the source block to each later block, fitted on background states only
        self.M = {}
        Xs = self.X[self.src] - self.X[self.src].mean(0)
        G = Xs.T @ Xs
        lam = 0.1 * np.trace(G) / G.shape[0]
        inv = np.linalg.solve(G + lam * np.eye(G.shape[0]), Xs.T)
        for b in cap:
            if b > self.src:
                Yb = self.X[b] - self.X[b].mean(0)
                self.M[b] = inv @ Yb
                pred = Xs @ self.M[b]
                self.log(f'  transport {self.src}->{b}: R2 on its own fitting states '
                         f'{1 - ((pred - Yb) ** 2).sum() / (Yb ** 2).sum():.3f}')
        # unnamed candidates: principal directions of how modifiers change a thing at the source block
        Dc = np.asarray(D, np.float64)
        _, sv, vt = np.linalg.svd(Dc - Dc.mean(0), full_matrices=False)
        self.cand = vt[:min(16, vt.shape[0])]
        self.cand_var = (sv[:len(self.cand)] ** 2 / (sv ** 2).sum()).tolist()

    def random_dir(self, b, norm, seed):
        r = np.random.default_rng(seed).standard_normal(self.sub_basis[b].shape[0])
        return unit(r @ self.sub_basis[b]) * norm

    def transported(self, o, b):
        return self.d[o][self.src] @ self.M[b]

    # ------------------------------------------------------------------ round 1
    def round1(self):
        br, s1, s2 = self.br, self.seeds[0], self.seeds[1]
        self.clean = {x: br.encode(plain(x))['words'] for x in self.test}
        for x in self.test:
            for sd in self.seeds:
                self.job('base', self.clean[x], x, sd)
            for o in self.ops:
                self.job('text', br.encode(opphrase(o, x))['words'], x, s1, op=o)
                for b in self.blocks:
                    self.job('native', br.encode(plain(x), edits=[(b, self.d[o][b])])['words'], x, s1, op=o, block=b)
        for x in self.sub:
            for o in self.ops:
                for b in self.M:
                    self.job('raw', br.encode(plain(x), edits=[(b, self.d[o][self.src])])['words'], x, s1, op=o, block=b)
                    self.job('transported', br.encode(plain(x), edits=[(b, self.transported(o, b))])['words'], x, s1,
                             op=o, block=b)
                changed = br.encode(plain(x), edits=[(self.src, self.d[o][self.src])])['words']
                for k in range(3):
                    self.job('stream', br.mix_streams(self.clean[x], changed, [k]), x, s1, op=o, block=self.src,
                             stream=k)
                # undo: the operation at the source block, then its transported opposite at the late block
                if self.late in self.M:
                    self.job('undo', br.encode(plain(x), edits=[(self.src, self.d[o][self.src]),
                                                                (self.late, -self.transported(o, self.late))])['words'],
                             x, s1, op=o)
                self.job('negative', br.encode(plain(x), edits=[(self.src, -self.d[o][self.src])])['words'], x, s1, op=o)
            for a, b in PAIRS:
                lt, a1 = self.late, self.a1
                self.job('AB', br.encode(plain(x), edits=[(a1, self.d[a][a1]), (lt, self.d[b][lt])])['words'],
                         x, s1, pair=f'{a}+{b}')
                self.job('BA', br.encode(plain(x), edits=[(a1, self.d[b][a1]), (lt, self.d[a][lt])])['words'],
                         x, s1, pair=f'{a}+{b}')
                self.job('sum', br.encode(plain(x), edits=[(a1, self.d[a][a1] + self.d[b][a1])])['words'],
                         x, s1, pair=f'{a}+{b}')
                self.job('combo_text', br.encode(combo(a, b, x))['words'], x, s1, pair=f'{a}+{b}')
        # unnamed: principal directions of modifier change, both signs, against random pushes of the same size
        gain = 1.5 * float(np.median([self.norm[o][self.src] for o in self.ops]))
        self.disc_gain = gain
        cands = [(f'u{i + 1}{sg}', (1 if sg == '+' else -1) * self.cand[i] * gain)
                 for i in range(len(self.cand)) for sg in '+-']
        cands += [(f'r{i + 1}', self.random_dir(self.src, gain, 900 + i)) for i in range(8)]
        self.cand_vecs = dict(cands)
        for x in self.test[:4]:
            for name, v in cands:
                self.job('unnamed' if name[0] == 'u' else 'random_unnamed',
                         br.encode(plain(x), edits=[(self.src, v)])['words'], x, s1, cand=name)
        self.log(f'round 1 encoded ({time.time() - self.t0:.0f} s)')
        self.render('round 1')

    # ------------------------------------------------------------------ grading
    def texts(self):
        if hasattr(self, 'T'):
            return
        tl = [f'{bridge.CARRIER} {plain(x)}' for x in TEST + FIT]
        idx = {('plain', x): i for i, x in enumerate(TEST + FIT)}
        for o in self.ops:
            for x in self.test:
                idx['op', o, x] = len(tl)
                tl.append(f'{bridge.CARRIER} {opphrase(o, x)}')
        for g in GUESS:
            idx['guess', g] = len(tl)
            tl.append(f'{bridge.CARRIER} something {g}')
        idx['something'] = len(tl)
        tl.append(f'{bridge.CARRIER} something')
        self.T, self.Tidx = self.eye.text(tl), idx
        self.ident_rows = [idx['plain', x] for x in TEST + FIT]
        G = self.T[[idx['guess', g] for g in GUESS]] - self.T[idx['something']]
        self.Guess = G / np.linalg.norm(G, axis=1, keepdims=True)

    def base(self, x, seed):
        return self.one(kind='base', concept=x, seed=seed)

    def delta(self, it, o):
        """How far the picture moved toward '<op> <thing>' and away from '<thing>', beyond the clean picture."""
        x, T, ix = it['concept'], self.T, self.Tidx
        f = lambda e: e @ T[ix['op', o, x]] - e @ T[ix['plain', x]]
        return float(f(it['e']) - f(self.base(x, it['seed'])['e']))

    def keeps(self, it):
        return (TEST + FIT)[int(np.argmax(self.T[self.ident_rows] @ it['e']))] == it['concept']

    def change(self, it):
        return float(1 - it['e'] @ self.base(it['concept'], it['seed'])['e'])

    def guess(self, items, k=3):
        dv = np.mean([it['e'] - self.base(it['concept'], it['seed'])['e'] for it in items], 0)
        sc = self.Guess @ unit(dv)
        return [GUESS[i] for i in np.argsort(-sc)[:k]]

    def choose(self):
        self.texts()
        self.best = {}
        for o in self.ops:
            score = {b: np.mean([self.delta(it, o) * self.keeps(it) for it in self.find(kind='native', op=o, block=b)])
                     for b in self.blocks}
            self.best[o] = max(score, key=score.get)
        self.log('best block per operation (round 1, these test things): '
                 + ', '.join(f'{o} {b}' for o, b in self.best.items()))

    # ------------------------------------------------------------------ round 2: at each operation's best block
    def round2(self):
        br, s1, s2 = self.br, self.seeds[0], self.seeds[1]
        for o in self.ops:
            b = self.best[o]
            for i, x in enumerate(self.test):
                for g in (0.5, 1.5, 2.0):
                    self.job('gain', br.encode(plain(x), edits=[(b, g * self.d[o][b])])['words'], x, s1, op=o, block=b,
                             gain=g)
                self.job('native2', br.encode(plain(x), edits=[(b, self.d[o][b])])['words'], x, s2, op=o, block=b)
                self.job('random', br.encode(plain(x), edits=[(b, self.random_dir(b, self.norm[o][b], 100 * i + self.ops.index(o)))])[
                    'words'], x, s1, op=o, block=b)
                self.job('oracle', br.encode(plain(x), edits=[(b, self.oracle[o, x][b])])['words'], x, s1, op=o, block=b)
        self.render('round 2')

    # ------------------------------------------------------------------ numbers
    def summarise(self):
        self.texts()
        ops, R = self.ops, {}
        # the random control's spread toward each operation's words sets that operation's bar
        rand = self.find(kind='random')
        self.tau = {o: float(np.percentile([self.delta(it, o) for it in rand], 95)) if rand else 0.0 for o in ops}
        hit = lambda it, o: bool(self.delta(it, o) > self.tau[o] and self.keeps(it))
        rate = lambda its, o: float(np.mean([hit(it, o) for it in its])) if its else None
        mean = lambda its, o: float(np.mean([self.delta(it, o) for it in its])) if its else None
        for it in self.items:
            o = it.get('op')
            if o and it['kind'] not in ('base',):
                it['d'] = round(self.delta(it, o), 4)
                it['hit'] = hit(it, o)
            it['keep'] = bool(self.keeps(it))
            if it['kind'] != 'base':
                it['chg'] = round(self.change(it), 4)
        for o in ops:
            b = self.best[o]
            text = self.find(kind='text', op=o)
            r = dict(best=b, tau=round(self.tau[o], 4),
                     text=dict(d=mean(text, o), hit=rate(text, o)),
                     native=dict(d=mean(self.find(kind='native', op=o, block=b), o),
                                 hit=rate(self.find(kind='native', op=o, block=b), o)),
                     seed2=dict(d=mean(self.find(kind='native2', op=o), o), hit=rate(self.find(kind='native2', op=o), o)),
                     random=dict(d=mean(self.find(kind='random', op=o), o), hit=rate(self.find(kind='random', op=o), o)),
                     oracle=dict(d=mean(self.find(kind='oracle', op=o), o), hit=rate(self.find(kind='oracle', op=o), o)),
                     guess=self.guess(self.find(kind='native', op=o, block=b)),
                     text_guess=self.guess(text))
            r['of_words'] = (r['native']['d'] / r['text']['d']) if r['text']['d'] and r['text']['d'] > 0 else None
            r['sweep'] = {str(bb): dict(d=mean(self.find(kind='native', op=o, block=bb), o),
                                        hit=rate(self.find(kind='native', op=o, block=bb), o),
                                        keep=float(np.mean([self.keeps(it) for it in self.find(kind='native', op=o, block=bb)])),
                                        align=round(self.align[o][bb], 3), norm=round(self.norm[o][bb], 2))
                          for bb in self.blocks}
            # transport, compared with native on the same three things
            r['transport'] = {}
            for bb in self.M:
                nat = [it for it in self.find(kind='native', op=o, block=bb) if it['concept'] in self.sub]
                r['transport'][str(bb)] = {k: dict(d=mean(v, o), hit=rate(v, o)) for k, v in
                                           (('native', nat), ('raw', self.find(kind='raw', op=o, block=bb)),
                                            ('transported', self.find(kind='transported', op=o, block=bb)))}
            src_all = [it for it in self.find(kind='native', op=o, block=self.src) if it['concept'] in self.sub]
            r['streams'] = {'all': dict(d=mean(src_all, o), hit=rate(src_all, o))}
            for k, bk in enumerate(self.br.read_blocks):
                its = self.find(kind='stream', op=o, stream=k)
                r['streams'][f'only {bk}'] = dict(d=mean(its, o), hit=rate(its, o))
            gains = {'0': dict(d=0.0, chg=0.0)}
            for g in (0.5, 1.0, 1.5, 2.0):
                its = self.find(kind='native', op=o, block=b) if g == 1.0 else self.find(kind='gain', op=o, gain=g)
                gains[str(g)] = dict(d=mean(its, o), hit=rate(its, o),
                                     chg=float(np.mean([self.change(it) for it in its])) if its else None)
            r['gains'] = gains
            undo, alone = self.find(kind='undo', op=o), src_all
            r['undo'] = dict(change_alone=float(np.mean([self.change(it) for it in alone])) if alone else None,
                             change_after_undo=float(np.mean([self.change(it) for it in undo])) if undo else None,
                             d_after_undo=mean(undo, o))
            neg = self.find(kind='negative', op=o)
            r['negative'] = dict(d=mean(neg, o), guess=self.guess(neg) if neg else [])
            R[o] = r
        comp = {}
        for a, b in PAIRS:
            p = f'{a}+{b}'
            comp[p] = {}
            for kind in ('AB', 'BA', 'sum', 'combo_text'):
                its = self.find(kind=kind, pair=p)
                comp[p][kind] = dict(d_a=mean(its, a), d_b=mean(its, b),
                                     both=float(np.mean([hit(it, a) and hit(it, b) for it in its])) if its else None)
                for it in its:
                    it['da'], it['db'] = round(self.delta(it, a), 4), round(self.delta(it, b), 4)
                    it['both'] = bool(hit(it, a) and hit(it, b))
            ab, ba = self.find(kind='AB', pair=p), self.find(kind='BA', pair=p)
            comp[p]['order_gap'] = float(np.mean([1 - x['e'] @ y['e'] for x, y in zip(ab, ba)])) if ab else None
            comp[p]['change'] = float(np.mean([self.change(x) for x in ab])) if ab else None
        # unnamed operations: does the same direction change different things in the same way?
        un = {}
        for name in self.cand_vecs:
            its = self.find(cand=name)
            if not its:
                continue
            dv = np.array([it['e'] - self.base(it['concept'], it['seed'])['e'] for it in its])
            u = dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-12)
            cons = float(np.mean([u[i] @ u[j] for i in range(len(u)) for j in range(i + 1, len(u))]))
            un[name] = dict(consistency=cons, change=float(np.mean([self.change(it) for it in its])),
                            keep=float(np.mean([self.keeps(it) for it in its])), guess=self.guess(its),
                            random=name.startswith('r'),
                            var=self.cand_var[int(name[1:-1]) - 1] if name.startswith('u') else None)
        rc = [v['consistency'] for v in un.values() if v['random']]
        bar = float(np.max(rc)) if rc else 0.0
        moved = float(np.median([v['change'] for v in un.values() if v['random']])) if rc else 0.0
        for v in un.values():      # same direction on every thing, and the pictures really moved
            v['beats_random'] = bool(not v['random'] and v['consistency'] > bar and v['change'] >= moved)
        # the same consistency for the named operations at the source block, as a yardstick
        named_cons = {}
        for o in ops:
            its = [it for it in self.find(kind='native', op=o, block=self.src) if it['concept'] in self.test[:4]]
            dv = np.array([it['e'] - self.base(it['concept'], it['seed'])['e'] for it in its])
            u = dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-12)
            named_cons[o] = float(np.mean([u[i] @ u[j] for i in range(len(u)) for j in range(i + 1, len(u))]))
        self.results = dict(ops=R, composition=comp, unnamed=un, unnamed_random_max=bar, named_consistency=named_cons,
                            blocks=self.blocks, src=self.src, late=self.late, a1=self.a1, reads=list(self.br.read_blocks),
                            test=self.test, sub=self.sub, fit=FIT, pairs=[f'{a}+{b}' for a, b in PAIRS],
                            disc_gain=self.disc_gain, size=self.size, steps=self.steps, seeds=list(self.seeds),
                            minutes=round((time.time() - self.t0) / 60, 1), seconds=self.br.seconds,
                            n_images=len(self.items))
        return self.results

    # ------------------------------------------------------------------ files
    def save(self, meta):
        res = dict(self.results, **meta)
        items = [{k: v for k, v in it.items() if k != 'e'} for it in self.items]
        with open(os.path.join(self.out, 'results.json'), 'w') as f:
            json.dump(dict(res, items=items), f, indent=1, default=float)
        lib = {}
        for o in self.ops:
            for b in self.blocks:
                lib[f'{o}@{b}'] = self.d[o][b].astype(np.float32)
            for b in self.M:
                lib[f'{o}@{b}_transported_from_{self.src}'] = self.transported(o, b).astype(np.float32)
        for name, v in self.cand_vecs.items():
            lib[f'unnamed_{name}@{self.src}'] = np.asarray(v, np.float32)
        lib['_provenance'] = np.array(json.dumps(dict(
            model=meta.get('model'), how='mean over FIT things of state(<op> <thing>) - state(<thing>) at the last '
            'word slot after the block; add it there to apply', fit=FIT, carrier=bridge.CARRIER,
            best=self.best, unnamed_gain=self.disc_gain)))
        np.savez(os.path.join(self.out, 'ops.npz'), **lib)
        self.gifs()
        import page
        page.write(self.out, res, items)
        with open(os.path.join(self.out, 'report.txt'), 'w', encoding='utf-8') as f:
            f.write(report(res))

    def gifs(self):
        from PIL import Image
        side = 192
        for o in self.ops:
            frames = []
            for g in (0.0, 0.5, 1.0, 1.5, 2.0):
                sheet = Image.new('RGB', (side * 3, side * 2), (8, 10, 16))
                for i, x in enumerate(self.test[:6]):
                    if g == 0:
                        it = self.base(x, self.seeds[0])
                    elif g == 1.0:
                        it = self.one(kind='native', op=o, block=self.best[o], concept=x)
                    else:
                        it = self.one(kind='gain', op=o, gain=g, concept=x)
                    if it:
                        im = Image.open(os.path.join(self.out, it['img'])).resize((side, side))
                        sheet.paste(im, ((i % 3) * side, (i // 3) * side))
                frames.append(sheet)
            seq = frames + frames[-2:0:-1]
            seq[0].save(os.path.join(self.out, 'gifs', f'{o}.gif'), save_all=True, append_images=seq[1:],
                        duration=[900 if k in (0, len(frames) - 1) else 350 for k in range(len(seq))], loop=0)


def fmt(v, p=3):
    return '  -  ' if v is None else f'{v:.{p}f}'


def report(r):
    L = [f"VisualPathAtlas  {r.get('model', '')}  {r['minutes']} min  {r['n_images']} pictures  device {r.get('device')}",
         f"FLUX reads after blocks {r['reads']}; operations derived on {', '.join(r['fit'])}; tested on {', '.join(r['test'])}",
         '', 'd = how far the picture moved toward "<op> <thing>" and away from "<thing>" (SigLIP cosine, minus the '
         'clean picture).', 'hit = d above the 95th percentile of random pushes of the same size, and SigLIP still '
         'names the thing.', '',
         'op          best  words d / hit   inside d / hit  seed2 hit  random hit  oracle hit  of words  SigLIP guess']
    for o, v in r['ops'].items():
        L.append(f"{o:11s} {v['best']:4d}  {fmt(v['text']['d'])} / {fmt(v['text']['hit'], 2)}   "
                 f"{fmt(v['native']['d'])} / {fmt(v['native']['hit'], 2)}   {fmt(v['seed2']['hit'], 2)}       "
                 f"{fmt(v['random']['hit'], 2)}        {fmt(v['oracle']['hit'], 2)}        {fmt(v['of_words'], 2)}    "
                 f"{', '.join(v['guess'])}")
    L += ['', 'layer sweep, mean d (native, gain 1):', 'op          ' + ' '.join(f'{b:>6d}' for b in r['blocks'])]
    for o, v in r['ops'].items():
        L.append(f'{o:11s} ' + ' '.join(f"{fmt(v['sweep'][str(b)]['d']):>6s}" for b in r['blocks']))
    L += ['', f"transport from block {r['src']} (3 things): native / raw / transported mean d"]
    for o, v in r['ops'].items():
        L.append(f'{o:11s} ' + '  '.join(f"{b}: {fmt(t['native']['d'])}/{fmt(t['raw']['d'])}/{fmt(t['transported']['d'])}"
                                         for b, t in v['transport'].items()))
    L += ['', f"three readers (operation at block {r['src']}, kept in one read state only): mean d"]
    for o, v in r['ops'].items():
        L.append(f'{o:11s} ' + '  '.join(f"{k}: {fmt(s['d'])}" for k, s in v['streams'].items()))
    L += ['', f"algebra (A at block {r['a1']}, B at block {r['late']}): both hit  AB / BA / sum / words   order gap"]
    for p, v in r['composition'].items():
        L.append(f"{p:22s} {fmt(v['AB']['both'], 2)} / {fmt(v['BA']['both'], 2)} / {fmt(v['sum']['both'], 2)} / "
                 f"{fmt(v['combo_text']['both'], 2)}   {fmt(v['order_gap'])} (change {fmt(v['change'])})")
    L += ['', 'undo (A at the source block, then its transported opposite later; the reader after the source block still '
          'sees A, so compare with "only 8" above): picture change alone -> after undo']
    for o, v in r['ops'].items():
        u = v['undo']
        L.append(f"{o:11s} {fmt(u['change_alone'])} -> {fmt(u['change_after_undo'])}    negative gain looks like: "
                 f"{', '.join(v['negative']['guess'])}")
    un = sorted(r['unnamed'].items(), key=lambda kv: -kv[1]['consistency'])
    L += ['', f"unnamed operations at block {r['src']} (consistency = mean cosine of the picture changes across 4 "
          f"things; best random {fmt(r['unnamed_random_max'])}; named ops: "
          + ', '.join(f'{o} {c:.2f}' for o, c in r['named_consistency'].items()) + ')']
    for n, v in un[:12]:
        L.append(f"{n:5s} consistency {fmt(v['consistency'])}  change {fmt(v['change'])}  keeps the thing "
                 f"{fmt(v['keep'], 2)}  {'BEATS RANDOM ' if v['beats_random'] else ''}SigLIP guess: {', '.join(v['guess'])}")
    return '\n'.join(L) + '\n'


# ---------------------------------------------------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--tiny', action='store_true', help='random tiny models on the CPU: plumbing only')
    p.add_argument('--quick', action='store_true', help='6 blocks and 4 things: a first look')
    p.add_argument('--size', type=int, default=384)
    p.add_argument('--steps', type=int, default=4)
    p.add_argument('--out', default=os.path.join(HERE, 'runs'))
    a = p.parse_args(argv)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    out = os.path.join(a.out, stamp + ('_tiny' if a.tiny else ''))
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, 'log.txt'), 'w', encoding='utf-8')

    def log(msg):
        line = f'{time.strftime("%H:%M:%S")} {msg}'
        print(line, flush=True)
        logf.write(line + '\n')
        logf.flush()

    torch.manual_seed(0)
    if a.tiny:
        import tiny
        br, eye, model, size = tiny.bridge(), tiny.eye(), 'tiny random stand-ins', 64
    else:
        dev = 'cuda' if torch.cuda.is_available() else 'cpu'
        log(f'device: {dev}' + (f' ({torch.cuda.get_device_name(0)})' if dev == 'cuda' else
                                '  <- no CUDA: torch cannot see the card, this will be very slow'))
        log('loading FLUX.2 klein 4B and its Qwen3-4B ...')
        br = bridge.load(dev)
        log('loading SigLIP ...')
        eye = bridge.load_eye('cpu')      # keeps the whole card for FLUX; 16 pictures at 224 px are quick on a CPU
        model, size = bridge.MODEL_ID, a.size
    log(f'{len(br.layers)} encoder blocks; FLUX reads after blocks {br.read_blocks}')
    at = Atlas(br, eye, out, size=size, steps=a.steps, quick=a.quick, log=log)
    at.derive()
    at.round1()
    at.choose()
    at.round2()
    br.swap.release()
    at.summarise()
    at.save(dict(model=model, device=str(br.device), argv=' '.join(sys.argv[1:])))
    log(f'done in {(time.time() - at.t0) / 60:.1f} min: {os.path.join(out, "atlas.html")}')
    logf.close()
    with open(os.path.join(out, 'report.txt'), encoding='utf-8') as f:
        print(f.read())
    return out


if __name__ == '__main__':
    main()
