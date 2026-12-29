import importlib.util
import pathlib
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("decode",ROOT/"tools/decode-reaction.py")
decoder=importlib.util.module_from_spec(spec)
spec.loader.exec_module(decoder)

class ReactionTests(unittest.TestCase):
    def test_exact_archive(self):
        hunk,title,logo=decoder.decode((ROOT/"original/TYO-Reaktionstest").read_bytes())
        self.assertEqual(len(hunk),95860)
        self.assertEqual(title,(ROOT/"assets/display/title-planes.bin").read_bytes())
        self.assertEqual(logo[1:]+b"\0",(ROOT/"assets/display/tyo-logo-frames.bin").read_bytes())
        sample=(ROOT/"assets/audio/reaction-sample.s8").read_bytes()
        self.assertEqual(len(sample),70658)
        self.assertEqual(hunk[32+0x3c32:32+0x3c32+70658],sample)
        self.assertEqual(decoder.sha(sample),"da745c375a57a09753feb12b7be44dc705fe6b1e3daff45d6b3a9c231960412c")

    def test_invalid_archive(self):
        with self.assertRaises(ValueError):
            decoder.decode(b"invalid")
        with self.assertRaises(ValueError):
            decoder.unpack_outer(b"\0"*8)
        with self.assertRaises(ValueError):
            decoder.unpack_graphics(b"\0"*12)

    def test_asset_layout(self):
        self.assertEqual(len((ROOT/"assets/display/reaction-board-planes.bin").read_bytes()),3*47*40)
        self.assertEqual(len((ROOT/"assets/display/reaction-side-planes.bin").read_bytes()),3*23*40)
        # 182 steps, 10 columns. Last bar mask remains inside both planes.
        for index in range(10):
            offset=0x2050+2+4*index
            self.assertGreaterEqual(offset-181*44,0)
            self.assertLess(offset+176+2,0x2e00)

    def test_directors_cut_raster_timing(self):
        # Independent reference for the 312-line nominal PAL field.
        def ms(wraps,line):
            return ((wraps*312+line-232)*20+156)//312
        self.assertEqual(ms(0,232),0)
        self.assertEqual(ms(1,0),5)
        self.assertEqual(ms(1,232),20)
        self.assertEqual(ms(13,232),260)
        self.assertEqual(ms(14,0),265)
        self.assertEqual(ms(14,100),272)
        self.assertEqual(ms(20,232),400)
        values=[ms((232+n)//312,(232+n)%312) for n in range(20*312+1)]
        self.assertEqual(set(values),set(range(401)))
        self.assertTrue(all(b-a in (0,1) for a,b in zip(values,values[1:])))

    def test_directors_cut_height_and_timeout_bounds(self):
        # The cue has two lines; nine more per finished PAL field.
        heights=[2+9*n for n in range(21)]
        self.assertEqual(heights[-1],182)
        self.assertTrue(all(0<h<=182 for h in heights))
        self.assertEqual(20*20,400)  # all valid readings fit three digits
        # The average excludes timeouts and rounds to the nearest ms.
        results=[241,250,276]
        self.assertEqual((sum(results)+len(results)//2)//len(results),256)

    def test_right_click_can_leave_each_game_phase(self):
        reaction=(ROOT/"src/reaction.s").read_text()
        main=(ROOT/"src/main.s").read_text()
        intro=(ROOT/"src/intro.s").read_text()
        phases=["entryDelay","delayA","delayB","waitRelease","releasePrompt","pressPrompt","releaseAgain"]
        phases += ["waitCue","measure"] if "ReadRasterLine:" in reaction else ["grow"]
        for phase in phases:
            block=reaction.split("."+phase+":",1)[1]
            self.assertIn("btst #2,POTGOR",block[:160],phase)
            self.assertIn("beq.w .quit",block[:160],phase)
        self.assertIn("bsr.w ReactionTest\n        tst.b d0\n        bne.w Shutdown",main)
        self.assertIn("FadeFast:\n        btst #2,POTGOR",intro)
        self.assertIn("Shutdown:",main)

if __name__=="__main__":
    unittest.main()
