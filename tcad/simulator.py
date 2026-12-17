"""Windows 通过 SSH/SCP 调用 Linux 虚拟机中的 Sentaurus。"""
import json
import math
import shlex
import subprocess
import uuid
from pathlib import Path

from config import (
    HOST, USERNAME, PROJECT_DIR, BIN_DIR,
    BASELINE_DIR, PARAMETER_TEST_DIR, VG_END, VG_START,
)
from tcad.data_io import clean_iv_csv
from tcad.loss import validate_iv


def ssh_options(batch=False):
    options = [
        "-o", "HostKeyAlgorithms=+ssh-rsa",
        "-o", "StrictHostKeyChecking=yes",
        "-o", "ConnectTimeout=15",
    ]
    key = Path.home() / ".ssh" / "tcad_vm"
    if key.is_file():
        options += [
            "-i", str(key),
            "-o", "IdentitiesOnly=yes",
            "-o", "PubkeyAcceptedAlgorithms=+ssh-rsa",
        ]
    if batch:
        options += ["-o", "BatchMode=yes"]
    return options


def check_connection(batch=True):
    """测试到原有虚拟机的 SSH 连接。"""
    subprocess.run(
        ["ssh", *ssh_options(batch), f"{USERNAME}@{HOST}", "hostname"],
        check=True,
    )


def simulate(mu=None, output_dir=None, batch=False):
    """mu=None 使用原始默认参数；否则修改 mumax_As。
    每次仿真独立保存；返回清洗后的 [[Vg, Id], ...]。
    """
    if mu is not None:
        mu = float(mu)
        if not math.isfinite(mu) or mu <= 0:
            raise ValueError("迁移率参数必须是有限正数")

    if output_dir is None:
        output_dir = BASELINE_DIR if mu is None else PARAMETER_TEST_DIR
    output_dir = Path(output_dir).resolve()
    run_id = uuid.uuid4().hex[:12]
    local_dir = output_dir / run_id
    local_dir.mkdir(parents=True)
    run_dir = f"{PROJECT_DIR}/calibration_runs/{run_id}"

    quote = shlex.quote
    parameter_setup = ""
    if mu is not None:
        parameter_setup = f"""
sed -i '/^[[:space:]]*File[[:space:]]*{{/a\\   Parameter = "calibration.par"' pp25_des.cmd
grep -Fq 'Parameter = "calibration.par"' pp25_des.cmd
cat > calibration.par <<'EOF'
Material = "Silicon" {{
    PhuMob: {{
        mumax_As = {mu:.12g}
    }}
}}
EOF
"""

    remote_cmd = f"""
set -e
mkdir -p {quote(PROJECT_DIR + '/calibration_runs')}
mkdir {quote(run_dir)}
cd {quote(run_dir)}
cp {quote(PROJECT_DIR + '/n9_fps.tdr')} .
cp {quote(PROJECT_DIR + '/pp25_des.cmd')} .
cp {quote(PROJECT_DIR + '/export_iv.tcl')} .
if grep -Eq '^[[:space:]]*Parameter[[:space:]]*=' pp25_des.cmd; then
    echo 'Original pp25_des.cmd already contains Parameter; check template.' >&2
    exit 1
fi
{parameter_setup}
{quote(BIN_DIR + '/sdevice')} pp25_des.cmd > sdevice_stdout.txt 2>&1 || {{
    tail -n 60 sdevice_stdout.txt >&2
    exit 1
}}
test -s IdVg_n25_des.plt
{quote(BIN_DIR + '/svisual')} -b export_iv.tcl > svisual_stdout.txt 2>&1 || {{
    tail -n 60 svisual_stdout.txt >&2
    exit 1
}}
test -s IdVg_auto.csv
"""
    options = ssh_options(batch)
    metadata = {
        "run_id": run_id,
        "mumax_As": mu,
        "remote_dir": run_dir,
        "status": "started",
    }
    meta_file = local_dir / "metadata.json"

    def save_metadata():
        meta_file.write_text(json.dumps(metadata, indent=2, ensure_ascii=False),
                             encoding="utf-8")

    save_metadata()
    print(f"开始仿真: mu={mu if mu is not None else 'default'}", flush=True)
    print(f"虚拟机目录: {run_dir}", flush=True)
    try:
        subprocess.run(
            ["ssh", *options, f"{USERNAME}@{HOST}", remote_cmd],
            check=True,
        )
        subprocess.run(
            ["scp", *options,
             f"{USERNAME}@{HOST}:{run_dir}/IdVg_auto.csv", "raw.csv"],
            cwd=str(local_dir),
            check=True,
        )
        rows = clean_iv_csv(local_dir / "raw.csv", local_dir / "iv.csv",
                            expected_vg_end=VG_END)
        validate_iv(rows)
        if abs(rows[0][0] - VG_START) > 1e-6:
            raise ValueError("仿真没有覆盖预期的起始栅压")
        metadata["status"] = "completed"
        metadata["points"] = len(rows)
        save_metadata()
    except Exception as exc:
        metadata["status"] = "failed"
        metadata["error"] = str(exc)
        save_metadata()
        raise

    print(f"仿真完成，共 {len(rows)} 个点。结果: {local_dir / 'iv.csv'}",
          flush=True)
    return rows
