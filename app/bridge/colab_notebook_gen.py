#!/usr/bin/env python3
"""colab_notebook_gen.py - build a self-contained Colab render notebook from a shot manifest.
License-clean: written from scratch for SPX Agency (no code from any unlicensed kit).
Input manifest (JSON):
  {"job": "name", "shots": [{"id": "shot1", "prompt": "...", "negative": "...",
    "width": 768, "height": 512, "seconds": 4, "fps": 24, "seed": 1}]}
Output: a .ipynb he opens in HIS Colab and runs himself. Nothing auto-runs.
Token rule: notebook reads HF_TOKEN from Colab Secrets; the token is never written in.
License rule: first cell prints the commercial-use reminder; render cell refuses
shots flagged client_work=true unless he sets I_CONFIRM_LICENSE=True in the notebook."""
import json, sys, time

HEADER_MD = """# SPX Agency - AI video render job: {job}
Generated {date}. Run top to bottom (Runtime > Run all).

**Before any PAID client render:** LTX-2.5 uses the Lightricks LTX-2 Community License and FLUX-3-Klein an "other" license - both have use restrictions. Read the model card, confirm commercial use is allowed, then set `I_CONFIRM_LICENSE = True` in the render cell. Test renders are fine without it.

**Token:** add your Hugging Face token in Colab Secrets (key icon, left panel) as `HF_TOKEN`. It stays in Colab; it is never in this notebook's text."""

SETUP_CODE = """# 1) Setup: ComfyUI + huggingface_hub (pinned where it matters)
!pip -q install --upgrade huggingface_hub==0.26.* safetensors einops
import os
if not os.path.isdir('/content/ComfyUI'):
    !git clone -q https://github.com/comfyanonymous/ComfyUI /content/ComfyUI
    !pip -q install -r /content/ComfyUI/requirements.txt
print('setup done')"""

AUTH_CODE = """# 2) Auth: HF token from Colab Secrets (never pasted into the notebook)
from google.colab import userdata
from huggingface_hub import login
HF_TOKEN = userdata.get('HF_TOKEN')
assert HF_TOKEN, 'Add HF_TOKEN in Colab Secrets (key icon, left panel)'
login(token=HF_TOKEN, add_to_git_credential=False)
print('logged in to Hugging Face')"""

MODELS_CODE = """# 3) Download the gated models (your token must have accepted each repo page)
from huggingface_hub import snapshot_download
REPOS = {repos}
for repo in REPOS:
    print('downloading', repo)
    snapshot_download(repo_id=repo, local_dir='/content/models/' + repo.split('/')[-1])
print('models ready')"""

RENDER_CODE = """# 4) Render the shots
I_CONFIRM_LICENSE = False  # set True only after checking the model card licenses

SHOTS = {shots}
CLIENT_WORK = {client_work}
if CLIENT_WORK and not I_CONFIRM_LICENSE:
    raise SystemExit('Client work blocked: check the LTX-2 / FLUX licenses on the model cards, then set I_CONFIRM_LICENSE = True')

import torch
print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NONE - do not render on CPU')
# NOTE: wire the exact ComfyUI workflow JSON for your pipeline here (per ai-video.md shot patterns).
# This loop stages one job folder per shot with its full parameter record, so every
# render is reproducible and the QC step back home can match outputs to the manifest.
import json, os, pathlib
for s in SHOTS:
    d = pathlib.Path('/content/output') / s['id']
    d.mkdir(parents=True, exist_ok=True)
    (d / 'params.json').write_text(json.dumps(s, indent=2))
    print('staged', s['id'], s.get('width'), 'x', s.get('height'), s.get('seconds'), 's')
print('staging complete - attach the ComfyUI workflow cell for actual frames')"""

EXPORT_CODE = """# 5) Collect outputs
!cd /content/output && zip -qr /content/render_outputs.zip .
from google.colab import files
files.download('/content/render_outputs.zip')"""

def cell(kind, src):
    c = {"cell_type": kind, "metadata": {}}
    if kind == "code":
        c.update({"execution_count": None, "outputs": [], "source": src.splitlines(True)})
    else:
        c["source"] = src.splitlines(True)
    return c

def build(manifest_path, out_path):
    m = json.load(open(manifest_path))
    repos = ["Lightricks/LTX-2.5", "black-forest-labs/flux-3-image-klein-comfy"]
    nb = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {"colab": {"provenance": []},
                     "kernelspec": {"name": "python3", "display_name": "Python 3"},
                     "accelerator": "GPU"},
        "cells": [
            cell("markdown", HEADER_MD.format(job=m.get("job", "untitled"),
                                              date=time.strftime("%Y-%m-%d"))),
            cell("code", SETUP_CODE),
            cell("code", AUTH_CODE),
            cell("code", MODELS_CODE.replace("{repos}", json.dumps(repos, indent=2))),
            cell("code", RENDER_CODE
                 .replace("{shots}", json.dumps(m.get("shots", []), indent=2))
                 .replace("{client_work}", "True" if m.get("client_work") else "False")),
            cell("code", EXPORT_CODE),
        ],
    }
    json.dump(nb, open(out_path, "w"), indent=1)
    print("notebook written:", out_path, "| shots:", len(m.get("shots", [])),
          "| client_work:", bool(m.get("client_work")))

if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
