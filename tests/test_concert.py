"""Check Cut 03 cels without running Blender."""
import unittest
from modules import acting_portrait as art
from modules import concert_floor as pit
from modules import arena_players as band


class ConcertTests(unittest.TestCase):
    def test_reprise(self):
        self.assertEqual(art.refine('Return',1),art.refine('Window',191))

    def test_turn_and_collar(self):
        for f in (1,33,101,*range(173,204,2),235,247,281,299):
            with self.subTest(f=f):
                rows=art.refine('Window',f)
                self.assertEqual(len(rows),288)
                self.assertTrue(all(len(r)==192 and r[0]==r[-1]=='.' for r in rows))
                self.assertTrue(set(''.join(map(''.join,rows))) <= set(art.b.PAL)|{'.'})
                chest=''.join(''.join(r[87:127]) for r in rows[65:93])
                self.assertTrue(set('jko')<=set(chest))
                self.assertTrue(any(v!='.' for v in rows[275]))

    def test_profile_inset(self):
        for f in (189,191,193,195,199):
            rows=art.refine('Window',f)
            def edge(a,b):
                return max(x for r in rows[a:b] for x,c in enumerate(r) if c in 'cdefghs')
            self.assertGreater(edge(43,48),edge(49,53))
            self.assertGreater(edge(49,53),edge(56,60))

    def test_pit(self):
        for role in range(8):
            poses=[pit.cheer(role,i) for i in range(8)]
            self.assertGreater(len({b''.join(g) for g in poses}),3)
            for g in poses:
                self.assertEqual(len(g),160)
                self.assertTrue(all(len(r)==160 for r in g))
                self.assertEqual(set(g[0]),{46})

    def test_players(self):
        for fn in (band.bass,band.drums):
            frames=[b''.join(fn(i)) for i in range(16)]
            self.assertGreater(len(set(frames)),6)
            for data in frames:
                self.assertEqual(len(data),160*160)
                self.assertTrue(set(data)<=set(''.join(band.COLORS).encode())|{46})
