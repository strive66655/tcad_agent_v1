import csv
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tcad.data_io import clean_iv_csv, write_iv_csv
from tcad.loss import align_iv, calculate_loss, read_iv_csv
from tcad.optimizer import optimize_parameter
from tcad import simulator


class TestCore(unittest.TestCase):
    def test_clean(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            raw = p / "raw.csv"
            raw.write_text("x,y\n0,2e-15\n2.5,5e-5\n\n", encoding="utf-8")
            rows = clean_iv_csv(raw, p / "clean.csv")
            self.assertEqual(len(rows), 2)
            self.assertEqual(read_iv_csv(p / "clean.csv"), [(0., 2e-15), (2.5, 5e-5)])
            with self.assertRaises(ValueError):
                clean_iv_csv(raw, p / "other.csv", expected_vg_end=3.0)

    def test_loss(self):
        target = [(0, 0), (0.6, .18), (1.4, .42), (2.5, .75)]
        sim = [(0, 0), (1, .30), (2.5, .75)]
        self.assertEqual(calculate_loss(target, target), 0)
        self.assertAlmostEqual(calculate_loss(sim, target), 0)
        with self.assertRaises(ValueError):
            align_iv([(0,0),(2,1)], target)

    def test_optimizer(self):
        target = [(0, 0), (0.6, .18), (1.4, .42), (2.5, .75)]
        # 人工函数用于测试优化器，非实际 Sentaurus 结果。
        def fake(mu):
            return [(v, .3*v*mu/1200) for v in (0, .5, 1.5, 2.5)]
        best, history = optimize_parameter(fake, target)
        self.assertLess(abs(best["mu"]-1200), 15)
        self.assertLess(best["loss"], history[0]["loss"])

    def test_simulator_workflow(self):
        # 模拟 SSH/SCP 进程；任何系统均可运行，不连接虚拟机。
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            seen = []

            def fake_run(command, **kwargs):
                if command[0] == "ssh":
                    seen.append(command[-1])
                elif command[0] == "scp":
                    p = Path(kwargs["cwd"]) / command[-1]
                    p.write_text("x,y\n0,0\n2.5,1\n", encoding="utf-8")
                else:
                    raise AssertionError(command)

            with patch.object(simulator.subprocess, "run", side_effect=fake_run):
                for mu in (None, 1234):
                    rows = simulator.simulate(mu, output_dir=root)
                    self.assertEqual(rows[-1], [2.5, 1.0])
            self.assertNotIn("cat > calibration.par", seen[0])
            self.assertIn("mumax_As = 1234", seen[1])
            runs = list(root.iterdir())
            self.assertEqual(len(runs), 2)
            for run in runs:
                self.assertTrue((run / "iv.csv").is_file())
                self.assertTrue((run / "raw.csv").is_file())
                meta = json.loads((run / "metadata.json").read_text(encoding="utf-8"))
                self.assertEqual(meta["status"], "completed")


if __name__ == "__main__":
    unittest.main()
