# molab cells: train the LoRA

molab notebooks are marimo notebooks. Rules for writing these cells:
- One cell = one block below. Names that start with `_` stay inside their cell. marimo re-runs dependent cells, so the cells are kept independent on purpose (only `sh` is shared).
- Everything runs in the foreground. No `nohup`, `&`, `setsid`, tunnels or web UIs.
- Replace `NAME`, `TRIGGER` and `YOURNAME/REPO` before running.

Before cell 1: switch the GPU on (notebook specs button). In the Secrets panel add `HF_TOKEN` (a Hugging Face token with write access). In the side file browser upload: `dataset.zip`, `train.yaml`, `train_watch.py`, `eval_checkpoints.py`.

## Cell 0: helper (shared)

```python
import subprocess as _sp, sys as _sys
def sh(cmd):
    """Run a shell command in the foreground and show its output live."""
    _p = _sp.Popen(["bash", "-lc", cmd], stdout=_sp.PIPE, stderr=_sp.STDOUT, text=True, bufsize=1)
    for _line in _p.stdout:
        print(_line.rstrip()[-300:], flush=True)
    if _p.wait():
        raise RuntimeError(f"Command failed with exit code {_p.returncode}")
```

## Cell 1: check the GPU and memory

```python
sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; free -g | awk 'NR==2{print \"RAM GB:\", $2}'; df -h /root | tail -1")
```
Expect "RTX PRO 6000" and about 96 GB of VRAM. No GPU: switch it on and run again.

## Cell 2: install ai-toolkit (about 10 minutes)

```python
sh("""set -e
mkdir -p /root/lora && cd /root/lora
command -v uv || pip install -q uv
[ -d ai-toolkit ] || git clone --depth 1 https://github.com/ostris/ai-toolkit.git
cd ai-toolkit && git log -1 --format=%H
[ -x .venv/bin/python ] || uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -c "import torch;print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
echo INSTALL_DONE""")
```

## Cell 3: download the model and the training adapter (about 31 GB)

```python
sh("""cd /root/lora/ai-toolkit && .venv/bin/python -c '
from huggingface_hub import snapshot_download, hf_hub_download
print(snapshot_download("Tongyi-MAI/Z-Image-Turbo", max_workers=4))
print(hf_hub_download("ostris/zimage_turbo_training_adapter", "zimage_turbo_training_adapter_v2.safetensors"))
print("DL_DONE")'""")
```
On its first run ai-toolkit also downloads a further ~12 GB file. That is normal.

## Cell 4: move the uploaded files into place

```python
import marimo as _mo, shutil as _shutil, zipfile as _zip
from pathlib import Path as _P
_src, _dst = _P(_mo.notebook_dir()), _P("/root/lora")
for _f in ["train.yaml", "train_watch.py", "eval_checkpoints.py"]:
    _shutil.copy(_src / _f, _dst / _f)
_ds = _dst / "dataset"; _ds.mkdir(exist_ok=True)
with _zip.ZipFile(_src / "dataset.zip") as _z:
    for _m in _z.infolist():
        if _m.is_dir() or "__MACOSX" in _m.filename: continue
        (_ds / _P(_m.filename).name).write_bytes(_z.read(_m))
_imgs = [p for p in _ds.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
print(len(_imgs), "pictures,", len(list(_ds.glob("*.txt"))), "captions in", _ds)
```
The two numbers must match.

## Cell 5: load the Hugging Face token from Secrets (never print it)

```python
import os as _os
from pathlib import Path as _P2
import marimo as _mo2
for _env in [_P2(_mo2.notebook_dir()) / ".env", _P2.home() / ".env"]:
    if _env.exists():
        for _l in _env.read_text().splitlines():
            if "=" in _l and not _l.startswith("#"):
                _k, _v = _l.split("=", 1); _os.environ.setdefault(_k.strip(), _v.strip().strip("\"'"))
print("HF_TOKEN found" if _os.getenv("HF_TOKEN") else "HF_TOKEN missing: add it in the Secrets panel")
```

## Cell 6 (only after a crash): resume from the newest backup

```python
from huggingface_hub import HfApi as _Api, hf_hub_download as _dl
import os as _os3, shutil as _sh3
from pathlib import Path as _P3
_repo, _name = "YOURNAME/REPO", "NAME"
_run = _P3("/root/lora/output") / _name; _run.mkdir(parents=True, exist_ok=True)
_files = _Api(token=_os3.environ["HF_TOKEN"]).list_repo_files(_repo)
_ck = sorted(f for f in _files if f.startswith(_name + "_") and f.endswith(".safetensors"))[-1]
_step = _ck.rsplit("_", 1)[1].split(".")[0]
_sh3.copy(_dl(_repo, _ck, token=_os3.environ["HF_TOKEN"]), _run / _ck)
if f"optimizer_{_step}.pt" in _files:
    _sh3.copy(_dl(_repo, f"optimizer_{_step}.pt", token=_os3.environ["HF_TOKEN"]), _run / "optimizer.pt")
print("Resume from", _ck)
```

## Cell 7: train (foreground, 30–60 minutes)

```python
sh("cd /root/lora && ai-toolkit/.venv/bin/python train_watch.py --config /root/lora/train.yaml --name NAME --hf-repo YOURNAME/REPO")
```
Keep the tab open. Every 100 steps a checkpoint and 4 samples appear and are backed up to the private repo. Out of memory: make train.yaml again with `--gradient-checkpointing`, upload it, run cell 4 and this cell again.

## Cell 8: look at the newest samples

```python
import marimo as _mo8
from pathlib import Path as _P8
_s = sorted((_P8("/root/lora/output/NAME/samples")).glob("*.jpg"), key=lambda p: p.stat().st_mtime)[-4:]
_mo8.hstack([_mo8.image(str(p), width=256) for p in _s])
```

## Cell 9: compare checkpoints on new prompts

```python
sh("cd /root/lora && ai-toolkit/.venv/bin/python eval_checkpoints.py --run /root/lora/output/NAME --trigger TRIGGER --steps 1400,1600,1800,2000,2200")
```
Then show `/root/lora/output/NAME/eval/eval_*.jpg` like cell 8 and score each sheet against the hero image.

## Cell 10: download the chosen file

```python
import marimo as _mo10
_f = "/root/lora/output/NAME/NAME_000001800.safetensors"   # your pick
_mo10.download(data=open(_f, "rb").read(), filename="NAME.safetensors", label="Download my LoRA")
```
It is also in your private Hugging Face repo.
