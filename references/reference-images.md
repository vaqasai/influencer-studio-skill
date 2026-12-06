# Reference images in the custom Gradio studio

Lecture 6, tab 5. A reference supplies **structure**, the prompt supplies the desired scene, and the character LoRA supplies identity. Use Z-Image Turbo's compatible Fun ControlNet variant. Do not describe arbitrary image upload to plain text-only Z-Image Turbo as native reference support.

## Supported studio workflow

The reference panel has an enable checkbox, a photo upload, four modes, a reference-strength slider, Match reference shape and Preview reference guide. Default: disabled, pose mode, strength 0.5, shape matching on. Fast preview remains the selected pixel budget.

- **Pose from photo** runs WanGP's DWPose preprocessor. Use one clearly visible person with relevant limbs inside the frame. The guide may include body/face/hand landmarks where detected. Multiple people, occlusion, unusual anatomy or tiny figures may confuse detection. A blank pose produces an actionable error.
- **Depth from photo** runs WanGP's depth estimator for scene layout and broad shape. Mirrors, glass and ambiguous overlap can be difficult. This is estimated relative depth, not guaranteed real distances.
- **Edges from photo** runs WanGP's edge preprocessor. Clean outlines are easier than cluttered scenes. Edges can constrain clothing/face outlines as well as posture, so pose is the first recommendation for changing the outfit while preserving a broad pose.
- **Prepared control map** skips detection and sends the supplied compatible map. Do not select it for an ordinary photo or process a prepared skeleton through pose detection again.
- Pose guidance is not a face-copying tool or a guarantee of exact posture, hands, clothing or identity. Keep Maya's LoRA active. Start with extra styles disabled and add them after the reference workflow works.

## Files and model settings

- `scripts/colab/studio_app.py` imports **`studio_reference.py` from the same directory**. `scripts/colab_studio.sh start` uploads both, plus its setup script. An already running app is reused by `start`; updating it requires uploading these files and restarting the app explicitly.
- The helper registers model ID **`studio_z_image_control8`** with architecture `z_image_control2_1`. It explicitly chooses the **Union2.1-8steps** BF16/INT8 modules and sets 8 steps, guidance 0. Use reference strength 0.5 for the first pose test: at 512x512, our 0.75 pose comparison produced severe texture artefacts while 0.5 gave a clear result. A higher value is not automatically better. Do not substitute those weights or a Tile checkpoint.
- `install_reference_model(ROOT)` creates the studio-owned definition under WanGP's `defaults/` before runtime initialization. It refuses to replace a conflicting existing definition. WanGP revision `5c3d1d9` was used for development; inspect installed APIs if later versions differ.
- The custom app uses MMGP profile 3.5 (dynamic VRAM preload without Reserved RAM) for the T4 reference workflow. If a particular GPU cannot fit that workload, diagnose the log and choose an appropriate fallback profile, then retest. Do not run a second GPU engine concurrently.
- The correct ControlNet module is loaded by WanGP's model definition, with the Z-Image Turbo base model. Let WanGP download its declared weights. Do not put a ControlNet module in the character/style LoRA dropdown, or install an unrelated SDXL/Flux ControlNet.
- Guide preparation calls the installed runtime's `preprocess_video_with_mask` with a fitted PIL image, one frame, the selected pose/depth/canny process and `uint8_output=True`. Current result layout is C,T,H,W; the helper converts frame zero into an RGB guide PNG. Missing/incompatible preprocessing raises an error instead of falling back to text-only generation.
- The **prepared** guide is passed as `image_guide`, with `image_mode=1`, `video_prompt_type='V'` (raw, already processed), `image_prompt_type=''`, the chosen `control_net_weight`, and the prepared resolution. Do not use `PV`/`DV`/`EV` here; that would detect/process the already prepared map again. Those flags are for WanGP extracting a guide from an ordinary photo internally.
- Keep the same ordered `activated_loras` and `loras_multipliers` as the student's selected character/style stack. All these variants share WanGP's `loras/z_image/` directory.
- With reference guidance disabled, use `z_image`, explicitly clear image_guide and control flags, and use text mode's own defaults. A failed enabled reference must show an error, never silently render without it.

Official sources:
- Model family and conditions: https://huggingface.co/alibaba-pai/Z-Image-Turbo-Fun-Controlnet-Union-2.1
- WanGP model definition: https://github.com/deepbeepmeep/Wan2GP/blob/main/defaults/z_image_control2_1.json
- Model handler and available processes: https://github.com/deepbeepmeep/Wan2GP/blob/main/models/z_image/z_image_handler.py

## Setup and verification

1. Reuse the selected Colab account and existing runtime from Phase 0b; preserve its output folders, LoRAs and cloudflared tunnel. Restore that setup if the runtime expired.
2. Verify the installed WanGP contains `defaults/z_image_control2_1.json` and the corresponding handler/preprocessors. Update only if necessary, preserving the existing working installation and files. The integration was developed against upstream revision `5c3d1d9`; inspect actual installed APIs rather than guessing names if a later version differs.
3. Upload the skill's current `studio_app.py` and `studio_reference.py` beside each other in `/content/studio/`. Restart **only** the app with its existing `STUDIO_LORA`, `STUDIO_TRIGGER`, WanGP venv and PYTHONPATH. Clear Colab's MPLBACKEND. Preserve `/content/studio/out/` and the running cloudflared tunnel.
4. Wait for MODEL READY in `/content/studio/app.log`, then confirm the public page has the reference controls. That warmup checks text generation; it does not prove ControlNet/guide downloads are finished.
5. Upload a suitable reference or use an existing student-approved generated full-body image. Run Preview reference guide first and inspect its skeleton/depth/edges. First use can download detector weights. The preprocessor can use GPU memory, so do not run a separate batch engine at the same time.
6. Run one actual reference-guided generation with Maya at 1.0 and no extras. Confirm the JSON names `studio_z_image_control8`, includes the actual guide/mode/strength, and still lists the Maya LoRA. Inspect the output visually for structure and identity. Check logs for errors. Do not call the setup complete merely because a new upload widget exists.
7. Give the student the working tunnel link. Explain first-use downloads and preserve the default fast preview budget. Keep the GPU alive while they test.

## Framing and comparisons

- With Match reference shape enabled, use the selected dimensions as a **pixel budget**, then fit the reference aspect ratio to 16-pixel-grid dimensions. A portrait can therefore render as a portrait while the 512x512 fast preview option is selected. The app displays/saves the actual dimensions. Extremely thin/wide references (beyond 1:4 to 4:1) need cropping first.
- With matching off, fit the whole reference into the selected dimensions using padding. Do not silently crop off limbs. The visible guide shows the exact layout used.
- Guides are cached by normalized source pixels, mode, resolution and framing. Reusing the same guide avoids repeating detection for a strength comparison.
- Compare 0.35, 0.5 and 0.65 as starting experiments, not universal recommended final values. Keep the prompt, reference, detector mode, seed, size and LoRA stack fixed. Fix a bad guide before increasing its influence.
- Prompt and guide should agree on posture and framing. The prompt can request different clothes, backgrounds and lighting; do not promise that every requested change will be obeyed.

## Saved files

The app saves the generated PNG and JSON in `/content/studio/out/`. Normalized reference/guide PNGs live in its `references/` subfolder. The JSON records the actual model, prompt, seed, actual resolution, full LoRA stack and reference mode, strength and paths. The Gradio result panel displays the guide actually used.

Download the chosen output, its JSON and the referenced source/guide PNGs to the student's project `images/references/` before stopping Colab. Copy the references subfolder too; an expiring runtime or public link is not a backup. Record the chosen strength and mode in `look-block.md` if this becomes a recurring workflow.

For memory/load failures, inspect the logs, return to fast preview, disable extra LoRAs, check that no batch/second model process is active, and use the existing offload profile. Report a persistent limitation clearly rather than changing to an unrelated model or ignoring the reference.

## Verification on 6 December 2026

On a Colab T4 with Maya at 1.0 and a 512x512 reference, pose at control strength 0.5 produced a clear raised-arm picture with a changed outfit. Depth and edges at 0.75 also produced clear pictures following the broad structure. Warm reference runs took about 45–50 seconds; first model loading took longer. Pose at 0.75 showed severe artefacts for this example, so the studio starts at 0.5. These are single-scene checks, not a guarantee for every reference.
