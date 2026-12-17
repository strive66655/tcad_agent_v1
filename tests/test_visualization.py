import json
import math
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from scripts import run_calibration
from tcad.data_io import write_iv_csv
from tcad.visualization import generate_plots


@unittest.skipUnless(find_spec("matplotlib"), "绘图测试需要 Matplotlib")
class TestVisualization(unittest.TestCase):
    def test_calibration_creates_plots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "input.csv"
            write_iv_csv([(0, 0), (1, -1.2e-6), (2.5, -3e-6)], target)

            def simulate(mu, **kwargs):
                return [(0, 0), (2.5, -3e-6 * (mu / 1200))]

            args = ["run_calibration", "--target", str(target), "--manual-password",
                    "--points", "3", "--rounds", "1", "--lower", "900",
                    "--upper", "1500", "--initial", "1000"]
            with patch.object(run_calibration, "CALIBRATION_DIR", root), \
                    patch("tcad.simulator.simulate", side_effect=simulate), \
                    patch("sys.argv", args):
                run_calibration.main()
            run = next(root.glob("*/summary.json")).parent
            for name in ("initial_iv.csv", "best_iv.csv", "target_iv.csv"):
                self.assertTrue((run / name).is_file())
            plots = run / "plots"
            self.assertEqual({p.name for p in plots.iterdir()}, {
                "iv_comparison.png", "iv_comparison_log.png",
                "error_convergence.png", "parameter_history.png",
            })
            for path in plots.iterdir():
                self.assertTrue(path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_legacy_run_and_plot_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            target = run / "original.csv"
            write_iv_csv([(0, 0), (1, -1e-6)], target)
            write_iv_csv([(0, 0), (1, -1e-6)], run / "best_iv.csv")
            sim = run / "simulations" / "first"
            write_iv_csv([(0, 0), (1, -0.5e-6)], sim / "iv.csv")
            (sim / "metadata.json").write_text(json.dumps({
                "status": "completed", "mumax_As": 1000}))
            (run / "summary.json").write_text(json.dumps({"target_file": str(target)}))
            (run / "history.csv").write_text(
                "round,mumax_As,NRMSE\n0,1000,0.3535533905932738\n1,1200,0\n1,1400,0.2\n")
            with patch("tcad.visualization._save") as save:
                generate_plots(run)
            linear, log, error, param = [call.args[0] for call in save.call_args_list]
            self.assertEqual(linear.lines[1].get_ydata()[1], -0.5)
            self.assertEqual(log.get_yscale(), "log")
            self.assertTrue(math.isnan(log.lines[0].get_ydata()[0]))
            self.assertEqual(log.lines[1].get_ydata()[1], 0.5e-6)
            self.assertEqual(list(error.lines[0].get_xdata()), [1, 2, 3])
            self.assertEqual(error.lines[0].get_ydata()[-1], 20)
            self.assertEqual(error.lines[1].get_ydata()[-1], 0)
            self.assertEqual(list(param.lines[0].get_ydata()), [1000, 1200, 1400])
            write_iv_csv([(0, 0), (1, -2e-6)], target)
            with self.assertRaisesRegex(ValueError, "误差不符"):
                generate_plots(run)
