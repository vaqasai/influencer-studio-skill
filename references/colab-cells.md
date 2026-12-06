# Colab cells: render batches with the LoRA (free T4)

This notebook alternative runs the batch from code cells. For the agent/CLI workflow with progressive review links, use `references/batch-processing.md`. Pause the custom Gradio app first if it is using the same GPU. Before cell 1: Runtime → Change runtime type → T4 GPU. In Colab Secrets (key icon) add `HF_TOKEN` and switch on notebook access. In the Files panel upload `colab_batch.py`, `batch_review.py`, `grid.py`, `prompts.json` (and `strength.json` for the strength test) to `/content`.

## Cell 1: check the GPU

```python
!nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
```

## Cell 2: install WanGP (tested on a T4, Dec 2026, about 10 minutes)

```python
%%bash
set -euo pipefail
cd /content
command -v uv >/dev/null || python -m pip install -q uv
[ -d /content/WanGP ] || git clone --depth 1 https://github.com/deepbeepmeep/Wan2GP.git /content/WanGP
cd /content/WanGP && git rev-parse HEAD
[ -x .venv/bin/python ] || uv venv --python 3.11 --managed-python .venv
uv pip install --python .venv/bin/python torch==2.10.0 torchvision==0.25.0 torchaudio==2.10.0 --index-url https://download.pytorch.org/whl/cu130
uv pip install --python .venv/bin/python -r requirements.txt
mkdir -p loras/z_image
echo INSTALL_DONE
```

## Cell 3: get your LoRA (and a style LoRA)

```python
from google.colab import userdata
from huggingface_hub import hf_hub_download
import shutil
REPO, CK = "YOURNAME/REPO", "NAME_000001800.safetensors"   # your pick
shutil.copy(hf_hub_download(REPO, CK, token=userdata.get("HF_TOKEN")), "/content/WanGP/loras/z_image/NAME.safetensors")
# Style LoRA made for Z-Image: upload it in the Files panel, then:
# shutil.move("/content/snapshot.safetensors", "/content/WanGP/loras/z_image/snapshot.safetensors")
!ls -la /content/WanGP/loras/z_image/
```

## Cell 4: baseline (same seed, no LoRA)

```python
import json
first = json.load(open("/content/prompts.json"))[0]
json.dump([dict(first, id="baseline_" + first["id"], loras=[], lora_w="")], open("/content/baseline.json", "w"))
!cd /content/WanGP && PYTHONPATH=/content/WanGP .venv/bin/python /content/colab_batch.py /content/baseline.json
```
The first picture takes about 8 minutes (the model downloads).

## Cell 5: the whole batch

```python
!cd /content/WanGP && PYTHONPATH=/content/WanGP .venv/bin/python /content/colab_batch.py /content/prompts.json --loras NAME.safetensors --weights 1.0
```
With a style LoRA: `--loras NAME.safetensors snapshot.safetensors --weights "1.0 0.4"`. About 40–60 s per picture. If the runtime stops, run cells 2–3 again (fast if files remain) and this cell: pictures with matching saved settings are skipped. Keep the PNG/JSON pairs and restore them if the runtime lost its files.

## Cell 6: contact sheet and download

```python
!python /content/grid.py /content/out --cols 5 --out /content/out/grid.jpg
from IPython.display import Image, display; display(Image("/content/out/grid.jpg"))
!cd /content && zip -qr out.zip out -x "out/raw/*"
from google.colab import files; files.download("/content/out.zip")
```

## Cell 7: strength test

Make `strength.json` on your computer with `make_strength_jobs.py`, upload it, then:

```python
!cd /content/WanGP && PYTHONPATH=/content/WanGP .venv/bin/python /content/colab_batch.py /content/strength.json
!python /content/grid.py /content/out --cols 4 --match w --out /content/out/strength_grid.jpg
from IPython.display import Image, display; display(Image("/content/out/strength_grid.jpg"))
```
One row per strength. Find the first row where the face, hair colour or age changes. The safe value is the row before it.
