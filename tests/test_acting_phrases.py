"""Cut 02. Verify the image cues and foot contacts, with no Blender dependency."""
import unittest

from modules import acting_phrases as phr
from tests.test_acting_detail import outline,disconnected


class MusicCues(unittest.TestCase):
    def test_marshall_opens_on_the_strings(self):
        self.assertEqual(phr.ATTACKS['Backline'][0],1)
        self.assertEqual(phr.wrist('Backline',1),0)
        first=phr.pose('Backline',1)
        down=phr.pose('Backline',3)
        def hand_bottom(g):
            return max(y for y in range(52,85) for x in range(16,46) if g[y][x] in 'fgh')
        self.assertEqual(hand_bottom(down)-hand_bottom(first),5)
        self.assertLess(hand_bottom(phr.pose('Backline',8)),hand_bottom(first))
        # Inspect the actual bridge and sleeve, not just the keys.
        delta=sum(a!=b for u,v in zip(first[55:84],down[55:84])
                  for a,b in zip(u[14:45],v[14:45]))
        self.assertGreater(delta,65)

    def test_accents_are_exposed_on_both_sides_of_the_stroke(self):
        for name,hits in phr.ATTACKS.items():
            frames=phr.exposures(name)
            self.assertEqual(frames[0],1)
            self.assertEqual(frames,sorted(set(frames)))
            for f in hits:
                with self.subTest(name=name,frame=f):
                    self.assertIn(f,frames)
                    self.assertEqual(phr.wrist(name,f),0)
                    self.assertIn(f+1,frames)
                    self.assertGreater(phr.wrist(name,f+1),0)
                    if f>1 and not (name=='Drive' and f==182):
                        self.assertIn(f-1,frames)
                        self.assertLess(phr.wrist(name,f-1),0)

    def test_pedal_insert_has_a_clean_exit(self):
        self.assertNotIn(151,phr.exposures('Drive'))
        self.assertIn(182,phr.exposures('Drive'))
        self.assertGreater(phr.gesture('Drive',116)[1].lift_r,0)
        self.assertEqual(phr.gesture('Drive',182)[1].lift_r,0)

    def test_jump_lands_before_the_follow_through(self):
        travel=[phr.gesture('Midnight',f)[-1] for f in range(225,237)]
        self.assertEqual(travel,travel[::-1])
        self.assertEqual(travel[0],0)
        self.assertGreater(min(travel[1:-1]),0)
        self.assertGreater(max(travel),16)
        ground=phr.gesture('Midnight',236)[1]
        self.assertEqual(ground.lift_r,0)
        self.assertGreater(phr.gesture('Midnight',239)[1].sink,ground.sink)
        for f in range(225,242):
            g=phr.pose('Midnight',f)
            phr.clean_tips(g)
            self.assertEqual(disconnected(outline(g)),0)
            self.assertEqual(set(g[0]+g[-1]),{'.'})

    def test_stage_phrases_have_distinct_footprints(self):
        poses=[phr.gesture('Midnight',f)[1] for f in (12,149,221,300)]
        widths={p.right-p.left for p in poses}
        self.assertGreaterEqual(len(widths),3)
        self.assertGreater(phr.gesture('Midnight',339)[2],30)
        # Hold the final gesture, with no extra wrist loop added under the fade.
        self.assertEqual(phr.ATTACKS['Midnight'][-1],451)
        self.assertEqual(phr.wrist('Midnight',465),2)


if __name__=='__main__':
    unittest.main()
