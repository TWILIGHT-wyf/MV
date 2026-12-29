"""Exercise the actual B3 cels without Blender, a graphics card or cached renders."""
import unittest

from modules import acting_detail as art


def outline(rows):
    return {(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c!='.'}


def disconnected(points):
    """Eight-neighbour flood fill, allowing a diagonal 1 px outline."""
    unseen = set(points)
    stack = [unseen.pop()]
    while stack:
        x,y=stack.pop()
        for i in (x-1,x,x+1):
            for j in (y-1,y,y+1):
                if (i,j) in unseen:
                    unseen.remove((i,j))
                    stack.append((i,j))
    return len(unseen)


def row_span(row):
    indices=[i for i,c in enumerate(row) if c!='.']
    return min(indices),max(indices)


class ActingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        frames=(*range(1,117,2),*range(192,228,2))
        cls.stage={f:art.drive(f) for f in frames}

    def test_performance_is_connected_and_within_frame(self):
        for f,rows in self.stage.items():
            with self.subTest(frame=f):
                ink=outline(rows)
                self.assertTrue(all(0<x<95 and 0<y<=137 for x,y in ink))
                self.assertEqual(disconnected(ink),0)

    def test_step_then_stomp(self):
        # Both soles are measured on the rendered grid. A motionless or sliding
        # leg fails even if its shadow happens to have the correct keyframes.
        for f,rows in self.stage.items():
            sole={x-48 for x,c in enumerate(rows[137]) if c!='.'}
            left={x for x in sole if x<0}
            right=sole-left
            with self.subTest(frame=f):
                self.assertEqual(left, set(range(-22,-4)) if f<=5 else
                                 set() if f<15 else set(range(-40,-22)))
                self.assertEqual(right, set(range(5,26)) if f<=103 else
                                 set() if f<192 else set(range(11,32)))
                self.assertTrue(sole)

    def test_follow_through_is_not_whole_sprite_translation(self):
        # On the return from the pedal both feet hold, the knees open,
        # and the head travels across the pelvis and down into the next strike.
        back,down=self.stage[206],self.stage[220]
        self.assertEqual(back[131:],down[131:])
        self.assertGreater(row_span(down[100])[1]-row_span(back[100])[1],7)
        self.assertGreater(row_span(down[34])[0]-row_span(back[34])[0],16)
        top=lambda rows: min(y for x,y in outline(rows))
        self.assertGreater(top(down)-top(back),8)

    def test_foot_insert_cuts_on_an_exposure(self):
        self.assertEqual(self.stage[115],art.drive(191))
        self.assertNotEqual(self.stage[115],self.stage[192])
        self.assertEqual(self.stage[192],art.drive(193))
        self.assertEqual(self.stage[226],art.drive(227))

    def test_shoulders_turn_after_eyes_with_planted_feet(self):
        poses=[art.window(f) for f in range(173,205,2)]
        for rows in poses:
            self.assertEqual(rows[244:],poses[0][244:])
            self.assertEqual(disconnected(outline(rows)),0)
        self.assertNotEqual(poses[0][:60],poses[2][:60])
        width=lambda row: row_span(row)[1]-row_span(row)[0]
        self.assertGreater(width(poses[0][100])-width(poses[-1][100]),20)

    def test_seated_jacket_has_no_gap_when_arms_rise(self):
        for f in range(1,120,2):
            with self.subTest(frame=f):
                self.assertEqual(disconnected(outline(art.salary(f))),0)


if __name__=='__main__':
    unittest.main()
