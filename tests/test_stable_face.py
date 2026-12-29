import unittest
from modules import stable_face as face
from tests.test_acting_detail import disconnected, outline


class FaceTest(unittest.TestCase):
    def test_keys(self):
        for name,n in [('Drive',164),('Backline',85),('Midnight',340)]:
            keys=face.frames(name)
            self.assertEqual(len(keys),n)
            self.assertEqual(keys,sorted(set(keys)))
        self.assertFalse(set(range(114,131)).intersection(face.frames('Drive')))

    def test_anchor_and_silhouette(self):
        for shot,f in [('Backline',25),('Drive',73),('Drive',145),
                       ('Midnight',231),('Midnight',339),('Midnight',379)]:
            with self.subTest(shot=shot,frame=f):
                rows=face.cel(shot,f)
                self.assertEqual((len(rows),len(rows[0])),(288,192))
                normal=face.pedal.follow_pose(f) if shot=='Drive' and f==145 else face.m.pose(shot,f)
                self.assertEqual([r[::2] for r in rows[184::2]],normal[92:])
                self.assertLess(disconnected(outline(rows)),24)
                self.assertTrue(set(''.join(''.join(r) for r in rows))<=set(face.a.b.PAL)|{'.'})

