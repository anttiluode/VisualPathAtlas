"""python3.13 -m unittest -v test_atlas. Tiny random models on the CPU: checks the wiring, not the pictures."""
import json
import os
import tempfile
import unittest

import numpy as np
import torch

import atlas
import tiny


class Bridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.br = tiny.bridge()

    def reference(self, phrase):
        """What LooseQualia does: the whole template, padded to 512 and masked, read at layers 9/18/27 (scaled)."""
        enc, s, e = self.br.tokens(phrase, pad=True)
        with torch.no_grad():
            out = self.br.encoder(input_ids=enc['input_ids'], attention_mask=enc['attention_mask'],
                                  output_hidden_states=True, use_cache=False)
        return torch.cat([out.hidden_states[k][0, :e] for k in self.br.reads], -1).float(), e

    def test_running_only_up_to_the_last_word_is_exact(self):
        ref, e = self.reference('a lighthouse')
        got = self.br.encode('a lighthouse')['words']
        self.assertEqual(got.shape[0], e)
        torch.testing.assert_close(got, ref, rtol=1e-4, atol=1e-5)

    def test_an_edit_reaches_only_the_readers_after_it(self):
        clean = self.br.encode('a piano')['words']
        H = self.br.hidden
        zero = self.br.encode('a piano', edits=[(self.br.read_blocks[1], np.zeros(H))])['words']
        torch.testing.assert_close(zero, clean)
        v = np.ones(H, np.float32) * 3
        late = self.br.encode('a piano', edits=[(self.br.read_blocks[1], v)])['words']
        torch.testing.assert_close(late[:, :H], clean[:, :H])                      # block 8's reader is upstream
        self.assertGreater(float((late[-1, H:] - clean[-1, H:]).abs().max()), 1e-3)
        torch.testing.assert_close(late[:-1], clean[:-1])                          # only the last word slot moves

    def test_mixing_readers(self):
        a, b = torch.zeros(3, 6), torch.ones(3, 6)
        m = self.br.mix_streams(a, b, [1])
        self.assertEqual(m[:, :2].sum().item(), 0)
        self.assertEqual(m[:, 2:4].sum().item(), 6)
        self.assertEqual(m[:, 4:].sum().item(), 0)

    def test_flux_is_resident_when_it_paints_even_on_the_first_picture(self):
        br = tiny.bridge()                        # fresh: the sealed slots have never been computed
        seen = []
        real = br.pipe.__class__.__call__

        def spy(pipe, *a, **k):
            seen.append(br.swap.resident is br.pipe.transformer)
            return real(pipe, *a, **k)
        br.pipe.__class__.__call__ = spy
        try:
            br.paint(br.encode('a bicycle')['words'], 64, 1)
        finally:
            br.pipe.__class__.__call__ = real
        self.assertEqual(seen, [True])

    def test_sealed_slots_fill_512(self):
        w = self.br.encode('a teapot')['words']
        self.assertEqual(tuple(self.br.embeds(w).shape), (512, 3 * self.br.hidden))


class EndToEnd(unittest.TestCase):
    def test_the_whole_atlas_runs_and_every_picture_is_on_the_page(self):
        with tempfile.TemporaryDirectory() as d:
            out = atlas.main(['--tiny', '--quick', '--out', d])
            for name in ('atlas.html', 'report.txt', 'results.json', 'ops.npz', 'gifs/ancient.gif'):
                self.assertTrue(os.path.exists(os.path.join(out, name)), name)
            res = json.load(open(os.path.join(out, 'results.json')))
            self.assertTrue(all(os.path.exists(os.path.join(out, it['img'])) for it in res['items']))
            kinds = {it['kind'] for it in res['items']}
            for k in ('base', 'text', 'native', 'raw', 'transported', 'stream', 'undo', 'negative', 'AB', 'BA',
                      'sum', 'combo_text', 'unnamed', 'random_unnamed', 'gain', 'native2', 'random', 'oracle'):
                self.assertIn(k, kinds)
            lib = np.load(os.path.join(out, 'ops.npz'))
            self.assertIn(f"ancient@{res['src']}", lib.files)
            self.assertFalse(any(np.isnan(lib[k]).any() for k in lib.files if not k.startswith('_')))


if __name__ == '__main__':
    unittest.main()
