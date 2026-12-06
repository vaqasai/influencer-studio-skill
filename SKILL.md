---
name: zimage-influencer-lora
description: Set up and run an invented AI influencer pipeline on Z-Image Turbo. Covers the project folder, the Google Colab CLI (install, headless login), dataset and captions, LoRA training with ai-toolkit on a free molab GPU, then whole batches of pictures with the LoRA (plus an optional realism LoRA) in WanGP on a free Colab T4. Use when the student wants to set up their workspace or the Colab CLI, log in to Colab, prepare or check a LoRA dataset, write captions, train or resume a LoRA, pick the best checkpoint, render pictures with their LoRA, stack a style LoRA, or tune LoRA strengths because the face drifts.
---

# Z-Image Turbo influencer LoRA: dataset → molab training → Colab batches

You are helping a beginner student of VaqasAI Studio (Lecture 5, tabs 3–5, and Lecture 6). Explain each step in one plain sentence. The student chooses the pictures and the final checkpoint; you do the typing, checking and file handling.

Everything here was run for real in December 2026: 43 pictures, molab NVIDIA RTX Pro 6000 (96 GB), ai-toolkit, then WanGP on a free Colab T4. Keep these tested values unless something fails.

## Files in this skill

| File | Runs on | What it does |
|---|---|---|
| `scripts/setup_colab_cli.sh` | student's computer or server | Installs the Colab CLI only if it is missing |
| `scripts/colab_login.sh` | student's computer or server | Colab login run by the agent: status, start (prints the Google link), finish CODE |
| `scripts/colab_gpu.sh` | student's computer or server | Starts a Colab GPU, trying each logged-in account (normal login, then `~/.colab-acct*`) |
| `scripts/colab_studio.sh` | student server | Starts, checks and stops the Colab prompt tester and Cloudflare tunnel |
| `scripts/colab/studio_run.sh` + `studio_app.py` + `studio_reference.py` | Colab T4 | Installs WanGP and serves the Gradio studio with optional reference guidance |
| `references/reference-images.md` | – | ControlNet setup, pose/depth/edge guides, shape matching and verification |
| `scripts/check_setup.sh` | student's computer or server | Read-only OK / MISSING check of everything Lecture 6 needs |
| `references/civitai-stacking.md` | – | Civitai key storage, compatible versions, verified downloads and extra LoRAs in the studio |
| `references/setup.md` | – | Setup steps: folder, skill, Colab CLI login, Colab rules, phone access |
| `scripts/check_dataset.py` | student's computer | Checks pairs, size, trigger word, trait words in captions, near-duplicates, outfit and place repetition |
| `scripts/make_train_yaml.py` + `templates/train.yaml` | student's computer | Writes the ai-toolkit config with the tested settings |
| `scripts/train_watch.py` | molab | Runs training in the foreground of a cell and backs up every checkpoint to a private Hugging Face repo |
| `scripts/eval_checkpoints.py` | molab | One comparison sheet per checkpoint on 6 new prompts x 2 seeds |
| `scripts/colab_batch.py` + `scripts/batch_review.py` | Colab T4 or server (upload-only) | Validates and resumes batches, saves per-image settings, shares review sheets and ZIPs on request |
| `references/batch-processing.md` | – | Fifty-prompt planning, student scenes, pilots, progressive sharing and local backups |
| `scripts/make_strength_jobs.py` | anywhere | Expands prompts into a strength test (same seeds, different weights) |
| `scripts/grid.py` | anywhere | Labelled contact sheet of a folder |
| `references/molab-cells.md` | – | The molab notebook cells, in order |
| `references/colab-cells.md` | – | The Colab notebook cells, in order |
| `templates/prompts.example.json` | – | Batch format |

## Folder layout (student's project)

```
my-influencer/
  character-bible.md  look-block.md  images/   (from Lecture 5, tabs 1-2)
  lora/
    dataset/      01.png 01.txt ...
    train.yaml
    checkpoints/  (downloaded copies)
    picks.md      (chosen copy + reasons, strength test result)
  prompts.json
  out/            (Colab results)
```

## Phase 0: setup (Lecture 6, tab 1)

Follow `references/setup.md`. Short version:

1. The student works in one folder, e.g. `~/my-influencer`, and starts `agy` there. On a server, inside `tmux`.
2. This skill lives in `.agents/skills/zimage-influencer-lora/` (git clone of github.com/vaqasai/influencer-studio-skill). Update with `git pull`. Never edit the skill folder.
3. Colab CLI. You do all of it; the student only clicks a link and sends you a code:
   - `bash scripts/colab_login.sh status`: shows which accounts are already logged in. If account 1 is logged in, skip the install and login.
   - `colab` missing: run `scripts/setup_colab_cli.sh`.
   - Login: `bash scripts/colab_login.sh start` prints a Google link. Give it to the student. When they send the code, run `bash scripts/colab_login.sh finish CODE`. On failure, start again (codes work once).
   - Extra account (only if the student asks): `start 2` / `finish CODE 2` (uses `~/.colab-acct2`). Tell them to pick the other Google account on the page.
4. Run `scripts/check_setup.sh`. Fix each MISSING line, one at a time.
5. Create the project folders that are missing (`images/hero`, `images/sheet`, `images/scenes`, `images/rejected`, `lora/`, `out/`). Do not touch existing files.

Start a GPU with `bash scripts/colab_gpu.sh studio T4`. It tries every logged-in account and prints `USE: <prefix>`; use that prefix for all later commands of that session. For the interactive prompt tester, follow Phase 0b below. Batch generation is covered in Phase 4. Always stop the runtime when finished.

## Phase 0b: first pictures (Lecture 6, tab 2)

You do every command. The student pastes one prompt, opens the studio link and tests pictures.

1. Update this skill with git pull. Use the existing Colab login from Phase 0.
2. Download the demo LoRA from https://vaqasai.in/media/loras/vqx_maya_zimage_v2.safetensors to the project's `lora/` folder. Maya's trigger is `vqx_maya woman`. Keep any existing file.
3. From the skill folder, run `bash scripts/colab_studio.sh start`. It selects a T4 account, uploads the Colab setup, app and reference helper scripts, installs WanGP and Z-Image Turbo, loads Maya and starts Gradio with a Cloudflare tunnel. Keep watching until both STUDIO_URL and MODEL READY appear. If MODEL FAILED appears, read `bash scripts/colab_studio.sh log` and fix the reported error.
4. Give the student the public studio link and explain the model, character strength and seed in one sentence each. The public link lasts only while this runtime and tunnel run.
5. The student tries prompts at the default 512x512 fast preview size, then picks a larger size for final pictures. To keep results locally, use the selected account to download the PNGs from `/content/studio/out/` to the project's `images/` folder. Read the CLI download help for its exact arguments.
6. When the student finishes, save the chosen pictures, then run `bash scripts/colab_studio.sh stop`.

Check progress with `bash scripts/colab_studio.sh status`. Reuse the selected account for this session. A rerun must reuse the running app instead of starting a second setup.

## Phase 0c: Civitai and studio stacking (Lecture 6, tab 3)

Follow [references/civitai-stacking.md](references/civitai-stacking.md) when the student wants to find or install an extra LoRA. It covers private Civitai key storage, exact ZImageTurbo version selection, hash verification, installing into the existing runtime and refreshing the custom app while preserving its pictures and tunnel. The app supports Maya plus two optional extra LoRAs, each with independent strength and trigger words. Start with one extra and keep 512x512 selected for comparisons.

## Phase 0d: bulk pictures and review links (Lecture 6, tab 4)

Follow [references/batch-processing.md](references/batch-processing.md) when the student asks for bulk images, a 50-prompt draft, their own scene list, or progressive review links. Approve the prompt plan and stack, test five at the chosen full size (1024x1024 square or 768x1344 tall by default), then resume the full approved batch. Sharing defaults to off; the lecture prompt selects tmpfiles.org and permits Filebin fallback. Save local copies during the run. Stop the Gradio app before loading the batch model on the same GPU.

## Phase 0e: reference images and ControlNet (Lecture 6, tab 5)

Follow [references/reference-images.md](references/reference-images.md) for reference-guided pose, layout or outlines in the custom studio. The app uses compatible Z-Image Turbo Fun ControlNet 2.1 with a visible prepared guide, independent reference strength and the existing character/style stack. Inspect the guide and test an actual generation before claiming it works. Save the source and guide alongside the result.

## Phase 1: dataset (student's computer)

1. Gather 20–50 approved pictures of the SAME face from `images/`. Compare each with the hero image. Make a table: file, same face y/n, framing, angle, outfit, place, light, problems. Propose drops and 5–10 new scenes to fill gaps. **Do not delete or move files without a yes.**
2. Variety rule: the LoRA learns everything that repeats. No outfit, background or light in more than a quarter of the set. Mix close-up / half body / full body and front / side / three-quarter. Short side ≥ 1024 px. Drop blur, extra people, text, watermarks, bad hands, near-duplicates.
   - Real lesson: our v1 had one top in 25 of 35 pictures and one grey studio in 27; at high steps that top leaked into new prompts. v2 added ~12 varied pictures and dropped 4 near-duplicates.
3. Copy the chosen pictures to `lora/dataset/` as `01.png`, `02.png`, …
4. Trigger word: a made-up token, e.g. `zz_alina`. Record it in `character-bible.md`.
5. Captions, one `.txt` per picture, same name. Pattern: `TRIGGER woman, framing and pose, outfit, place, light, candid phone photo`. Describe only what CHANGES. Never describe face, eyes, hair, skin, freckles or body: the trigger word must absorb those. Under 50 words. Show 5 first, then write the rest after approval.
6. Run `python scripts/check_dataset.py lora/dataset --trigger TRIGGER`. Fix every PROBLEM. Go through CHECK BY EYE items with the student (an action like "pushing her hair back" is fine).
7. Zip `lora/dataset` as `dataset.zip`.

## Phase 2: train on molab

Write the config locally:

```
python scripts/make_train_yaml.py --name NAME_zimage_v1 --trigger TRIGGER --out lora/train.yaml \
  --sample "4 NEW scenes not in the captions, without the trigger word" (repeat --sample 4 times)
```

Tested settings (in the template): rank 16 / alpha 16, lr 1e-4, batch 2, resolutions 512/768/1024, 2,700 steps, save + sample every 100, caption dropout 0.05, adamw8bit, bf16, no quantize, Ostris `zimage_turbo_training_adapter_v2` (keeps Turbo's 8-step speed), sample 8 steps guidance 1. Speed ≈ 1 step/s on the RTX Pro 6000.

Then follow `references/molab-cells.md` cell by cell. Give the student one cell at a time with a one-line explanation, and wait for its output before the next.

**molab rules (from Lecture 3, tab 6). Never break them:**
- No detached or background jobs, no public links, no web UIs. Training runs in the foreground of a cell (`train_watch.py` does this).
- The notebook is public-by-link. Tokens go only in the Secrets panel, never in cell text or chat.
- The disk lives in memory. Model downloads are about 40 GB. Keep nothing extra. If the session dies with "sandbox terminated", memory ran out.
- molab stops after 90 minutes with no activity and can end any time. `train_watch.py --hf-repo` backs up every checkpoint, its samples and `optimizer.pt` to the student's PRIVATE Hugging Face repo. Without a repo, tell the student to download each new checkpoint by hand.

**If it fails:**
- Out of memory: re-make the config with `--gradient-checkpointing` (or `--batch 1`), upload, run the training cell again. It continues from the last saved copy.
- Session died: new session, run cells 1–5, then the resume cell (downloads the newest checkpoint + optimizer into the run folder), then train again.
- Anything else: show the last 30 lines of `/root/lora/NAME.log` and fix that one error. Do not guess-change several settings at once.

## Phase 3: pick the best checkpoint

1. Watch the samples every 100 steps: stranger → her face → overtraining.
2. Run `eval_checkpoints.py` on 4–5 candidate steps (molab cell 8). It uses 6 new prompts x 2 seeds.
3. Score each step 1–5 against the hero image: same face, follows the new outfit and place, no training outfit or background leaking in, natural body and skin. Recommend a main copy and a slightly earlier backup. Write it to `lora/picks.md`. **The student makes the final choice by eye.**
   - Our result (43 pictures): steps 1,400–1,800 held identity on unseen prompts. From 2,200 the body got exaggerated and the training top leaked in. We picked 1,800, with 1,600 as backup.
4. Rename the pick, e.g. `alina_zimage_v1.safetensors`, and keep it in two places (computer + private HF repo).

## Phase 4: batches on a free Colab T4

Follow `references/batch-processing.md` for the agent/CLI batch workflow with progress links and backups. `references/colab-cells.md` is the notebook alternative. For the interactive custom studio use Phase 0b and, for extra LoRAs, Phase 0c.

1. Write `prompts.json` (see `templates/prompts.example.json`): every prompt starts with `TRIGGER woman,` and follows the realism recipe from Lecture 5, tab 2: action mid-movement, a real place and time of day, outfit, phone-photo framing, the light. Do not describe her face, hair or body. Use 768x1344 for Reels and Stories, 1024x1024 for the feed. Give each line its own seed. Keep it safe for work.
2. Make the first picture once WITHOUT the LoRA, with the same seed, as a baseline. Show the two side by side.
3. Render with `colab_batch.py --loras FILE --weights 1.0`. The first picture takes ~8 min (model download), then ~40–60 s each. Re-running skips finished pictures.
4. Check the batch like an editor (Lecture 5, tab 2 checklist). Move failures to `images/rejected`. Good keepers can go into a v2 dataset.

## Phase 5: stacking and strength (drift control)

- A style/realism LoRA (e.g. Lenovo UltraReal from Lecture 3, or a phone-snapshot realism LoRA from Civitai) must be made for **Z-Image**. Read its licence first. It goes in `loras/z_image/` too.
- Order matters: `--loras CHARACTER STYLE --weights "1.0 0.4"`.
- Our T4 results: 1.0/0 face OK but smooth skin · **0.8/0.65 drift: blonde hair, a different face** · 1.0/0.3 face held · **1.0/0.4 our pick, a 48-picture batch** · 1.0/0.45 still held.
- Rules: character LoRA stays at 1.0 (0.9 minimum if the face looks burned or stiff). Style starts at 0.3 and goes up in steps of 0.1. Stop at the first value where the face, hair colour or age changes. Test each style LoRA separately first. For an optional second extra in the custom studio, follow Phase 0c. Keep Turbo defaults: 8 steps, guidance 0/1.
- Strength test: `python scripts/make_strength_jobs.py prompts.json --char CHAR --style STYLE --take 4 --out strength.json`, render it with `colab_batch.py strength.json`, then `python scripts/grid.py /content/out --cols 4 --match w --out strength_grid.jpg`. Compare every row with the hero image and record the highest safe style weight in `lora/picks.md`.
- Reference-guided pose/layout is covered in Phase 0e and `references/reference-images.md`. It guides structure; do not promise an exact pose or identity copy.

## Hard rules

- Invented faces only. Never train on a real person's photos without their written permission. If a result looks like a real, famous person, discard it.
- Safe-for-work prompts and datasets only.
- Never print, paste or commit tokens or passwords. Hugging Face tokens live in molab Secrets / Colab Secrets. Never read or show `~/.config/colab-cli/`, `~/.local/share/python_keyring/` or `~/.colab-acct*` files.
- Ask before deleting or overwriting any student file.
