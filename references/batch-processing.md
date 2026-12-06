# Bulk pictures with progressive review links

Lecture 6, tab 4. Use the existing studio's character and approved LoRA stack. Let the student choose the scenes, replace prompts, or supply full prompts verbatim. Fifty is a teaching batch size, not a tool limit. Do not generate a new dataset or train a model for this workflow.

## Plan and pilot

1. Read `character-bible.md` and `look-block.md` if present. For the Maya demo use `vqx_maya woman`; include any required style triggers explicitly in every batch prompt. The batch script does not insert triggers like the interactive UI does.
2. Draft exactly 50 distinct prompts if requested. Use permanent safe IDs p01–p50, different recorded seeds, and varied actions, places, outfits, light and framing. Keep identity features to the character LoRA. Show a table of IDs, scene ideas and full prompts before rendering. Accept the student's own scenes or full prompts, respect requested wording, and ask before changing their list.
3. Save approved jobs to `prompts.json`, following `templates/prompts.example.json`. Set `w` and `h` explicitly to the chosen full-size output: 1024x1024 for square feed images or 768x1344 for tall Reels and Stories by default. Use these same full-size settings for the five-image pilot and the remaining batch. Each job needs `id`, `prompt`, `seed`, `w`, `h`; optional `loras` and `lora_w` override the shared stack. Seeds are fixed nonnegative integers; no random -1 seeds. Use exact installed `.safetensors` basenames with one strength per file. Validate locally with `python scripts/colab_batch.py prompts.json --loras CHARACTER STYLE --weights "1.0 0.3" --validate-only` (use the actual chosen strengths).
4. Pilot the first five with `--limit 5`, share the review links, copy images/settings locally and wait for student feedback. Once approved, run the same full jobs file and output directory without `--limit`. It skips matching completed jobs. New IDs/output directories are required for changed prompts, sizes or stacks.

## Colab execution

- Reuse the same account/runtime selected by `scripts/colab_studio.sh`. Restore Phase 0b setup and the approved LoRA files if the runtime expired. Preserve `/content/studio/out/`.
- Stop only the custom Gradio **Python app** before loading the batch API; do not run two model processes on the T4. Leave the Colab runtime alive. Confirm the app process has ended before batch startup. The old Gradio link will not serve while its app is paused; review links are used during the batch.
- Upload `scripts/colab_batch.py` and **`scripts/batch_review.py` beside it**, plus approved `prompts.json`. Upload any missing approved LoRAs to `/content/WanGP/loras/z_image/`.
- Choose a new run folder such as `/content/batches/maya-2026-12-06-01`. Record the jobs file, stack and output path locally. Never reuse an unrelated output directory.
- Run in WanGP's venv with `PYTHONPATH=/content/WanGP`, clearing Colab's `MPLBACKEND`. For example, using the actual selected filenames:

```bash
cd /content/WanGP
PYTHONPATH=/content/WanGP .venv/bin/python /content/colab_batch.py /content/prompts.json \
  --loras vqx_maya_zimage_v2.safetensors lenovo_z.safetensors --weights "1.0 0.3" \
  --out /content/batches/maya-01 --limit 5 \
  --share tmpfiles --fallback filebin --share-every 5
```

Only include Lenovo or another extra when it is actually approved and installed. For Maya alone, pass only Maya and `--weights 1.0`. To continue all jobs, repeat the command without `--limit 5`, with the exact same jobs and output folder.

For long CLI runs launch the batch as one background process and log to the run folder, then poll its log and `progress.json`. Use the Colab CLI's supported exec/upload/download options (check help for syntax), rather than a single exec call that times out while blocking all progress updates. Record the PID to avoid starting a second batch by mistake. Do not return "started" and abandon the job: keep monitoring until it finishes, is stopped, or a specific blocker needs the student.

## Progressive sharing

The student must have requested sharing and the chosen host(s). Lecture 6's copyable prompts explicitly choose **tmpfiles.org with Filebin as an allowed fallback**. Outside that request, do not silently choose a public host. CLI sharing defaults to off.

- `--share tmpfiles --fallback filebin --share-every 5` makes labelled JPG sheets and ZIPs after each group of five jobs, with completed originals and individual settings only. The final group can contain fewer images. On generation failures, available partial groups are shared at the end.
- A final sheet/ZIP of all ready images is also created. Files above 95 MB are kept locally instead of uploaded; smaller group ZIPs still cover the originals. Uploads never contain API keys, LoRA weights, arbitrary project folders or raw engine output.
- Tmpfiles API: https://tmpfiles.org/api. It accepts multipart `file` and optional `expire` (60–172800 seconds, default 3600). The helper requests 21600 seconds (six hours). Use its returned HTTPS **view page** link, not a guessed `/dl/` path. Its signed direct download link is obtained from the view page and may expire separately. Use a normal browser User-Agent when checking a view page.
- Filebin API: https://filebin.net/api. It accepts a raw POST to `/{bin}/{filename}` and returns file/bin metadata. Its homepage currently advertises temporary retention, but check the actual bin expiry and access. Some views may require a browser confirmation; disclose that instead of describing a gated page as a verified picture. Capacity/access limits can prevent downloads or uploads.
- These are public temporary review URLs, not a durable/private archive. Verify that a preview/download is accessible before calling a link ready. If a host only accepted the upload but viewing is blocked, say so and try the explicitly allowed fallback or report the blocker. Do not claim an upload response proves a usable download.
- The helper emits `DONE`, `FAILED`, `SHARE`, `SHARE PENDING` and `BATCH FINISHED` lines and writes `share-links.json`. While the agent session stays active, read new events and send the student counts, the IDs covered, preview/ZIP links, failures and backup status after each group. Repeated cached links need not be sent again. Do not promise notifications after the session is closed.
- Two bounded upload attempts are made per host, then the configured fallback is tried. Images are not regenerated when an upload fails. `SHARE PENDING` means a package is saved locally awaiting upload, not that it has a public link.

## Save, resume and revise

- After each completed group, download PNGs, their `.json` sidecars, `batch-jobs.json`, `results.json`, `progress.json` and `share-links.json` to `images/batches/BATCH_NAME/` on the student's computer/server. Keep the approved full `prompts.json` too (the pilot's `batch-jobs.json` contains only the pilot). Confirm transfers succeeded before counting them as backed up.
- Resume with the same jobs, stack and output directory. The helper checks prompt/seed/size/stack hashes in the per-image JSON before skipping a valid image. It retries missing/failed results and refuses settings collisions. Legacy images without these settings must be kept in a separate folder.
- An expired Colab runtime loses unbacked-up files. Restore the saved PNG/JSON pairs into the new output directory, restore the approved jobs and LoRAs, then resume. This is why local copies are collected during the run.
- To refresh sharing without GPU inference, use the same command with `--publish-only`. Add `--republish` when replacing expired links. It does not load WanGP and can run on the student's server if the saved files and Pillow are available; omit the Colab-specific paths and PYTHONPATH in that case. Keep the same shared LoRA arguments or per-job overrides so the settings hashes match.
- For feedback such as "redo p12 with softer light", create p12-v2 and keep p12. The batch originals are already full size. If the student requests a different size, use a separate jobs file/output directory and recheck face and composition.
- At completion report successful and failed IDs, chosen favourites, working review links and verified local backup path. Only then stop the runtime through `scripts/colab_studio.sh stop` when the student's finish instruction authorizes it.

Validation note: batch orchestration, resume, packaging and fallback are tested with simulated engine output. A synthetic image upload to both hosts was tested on 2026-12-06; host availability/access can change. No claim is made that a new 50-image GPU run has been completed for this lesson release.
