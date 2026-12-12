import unittest
from controller import Config,Controller,closed_fist,pinch_ratio
from audio import Audio

class ControllerTests(unittest.TestCase):
    def test_clamp_and_slew(self):
        c=Controller(initial_volume=0.2);c.update(0,0)
        for i in range(1,100):
            previous=c.volume;state=c.update(i/30,100)
            self.assertLessEqual(c.volume-previous,0.5/30+1e-9);self.assertLessEqual(state['volume'],1)
    def test_held_fist_toggles_once(self):
        c=Controller();events=[c.update(i/30,fist=True)['event'] for i in range(300)]
        self.assertEqual(events.count('mute-toggle'),1);self.assertTrue(c.muted)
    def test_open_hand_rearms(self):
        c=Controller()
        for i in range(60):c.update(i/30,fist=i<15 or i>=30)
        self.assertFalse(c.muted)
    def test_hand_loss_does_not_rearm(self):
        c=Controller()
        for i in range(60):c.update(i/30,fist=True,detected=not(15<=i<30))
        self.assertTrue(c.muted)
    def test_no_hand_no_commands(self):
        c=Controller();s=c.update(1,ratio=20,detected=False)
        self.assertFalse(s['emit']);self.assertEqual(c.volume,0.35)
    def test_paused_no_commands(self):
        c=Controller();self.assertFalse(c.update(0,ratio=20,paused=True)['emit'])
    def test_invalid_time_and_config(self):
        c=Controller();c.update(1)
        for bad in [0,float('nan')]:
            with self.assertRaises(ValueError):c.update(bad)
        for values in [dict(min_ratio=2,max_ratio=1),dict(smoothing_seconds=0),dict(deadband=1),dict(max_ratio=float('inf'))]:
            with self.assertRaises(ValueError):Config(**values)
    def test_scale_invariance(self):
        p=[(0,0)]*21;p[5]=(1,1);p[17]=(3,1);p[4]=(1,2);p[8]=(2,2)
        self.assertAlmostEqual(pinch_ratio(p),pinch_ratio([(x*5,y*5) for x,y in p]))
    def test_bad_geometry(self):
        with self.assertRaises(ValueError):pinch_ratio([(0,0)]*21)
    def test_fist_rotation(self):
        p=[(0,0)]*21
        for tip,pip in [(8,6),(12,10),(16,14),(20,18)]:p[tip]=(0,1);p[pip]=(0,2)
        self.assertTrue(closed_fist(p));self.assertTrue(closed_fist([(-y,x) for x,y in p]))
    def test_dry_run_adapter(self):
        audio=Audio();audio.apply(0.8,True);self.assertEqual(audio.volume,0.8);audio.restore()

if __name__=='__main__':unittest.main()
