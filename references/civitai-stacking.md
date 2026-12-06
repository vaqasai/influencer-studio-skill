# Civitai downloads and stacking in the custom studio

Read for Lecture 6, tab 3. Keep the existing Z-Image Turbo model and Maya LoRA. The student chooses a look or sends a model page link; inspect the selected version before installing it. Do not purchase access or substitute a different version automatically.

## Selection and authentication

- Public metadata: `https://civitai.com/api/v1/models/MODEL_ID` and `https://civitai.com/api/v1/model-versions/VERSION_ID`. Check type `LORA` on the model record and exact base model `ZImageTurbo` on the version. A page may contain many incompatible versions. Do not choose its first/newest version without checking.
- Examples checked via the public API on 2026-12-06: Lenovo UltraReal model 1662740, version 2452071, filename `lenovo_z.safetensors`, trigger `l3n0v0`; Realistic Snapshot model 2268008, ZIT v5 version 2617751, filename `RealisticSnapshot-Zimage-Turbov5.safetensors`, no `trainedWords` listed. Recheck metadata, description, access and terms. These are candidates, not a guarantee of identity retention when stacked.
- Read the model description and selected version description. Save the URL, model/version IDs, creator, base model, filename, SHA-256, trigger words, recommended settings and current licence/credit requirements in the project's `look-block.md`. Do not copy unrelated gallery prompts into the student's scene.
- Key creation is done by the student at https://civitai.com/user/account under API Keys (possibly in the security section). They create a key named `influencer-studio`. Prefer limited download access if their account offers permission choices. A key does not unlock restricted/paid files.
- For this CLI workflow the key lives on the computer/server running the agent at `~/.config/influencer-studio/civitai.key`, as one raw line. Prepare the directory mode 0700 and a missing file mode 0600. Preserve an existing file. Tell the student to open it in their own terminal with `nano ~/.config/influencer-studio/civitai.key`, paste the key there, save and close. Never request a key in chat. Notebook Secrets may be used for notebook workflows, but do not assume they are available to CLI background processes.
- Read the file **inside the download program** with `Path(...).expanduser().read_text().strip()`. Do not `cat` it, print it, put it on the command line or pass it in a query string. Use `Authorization: Bearer ...` only for requests to `https://civitai.com`. The key stays on the student's server; upload only the model file to Colab.

Official authentication guidance: https://github.com/civitai/civitai-developer-docs/blob/main/site/guide/authentication.md

## Download and verify

1. Choose the selected version's primary **Model** file in **SafeTensor** format, with a `.safetensors` filename. Some versions have multiple files; ask which one if metadata does not identify a single suitable file. Do not download an entire bundle.
2. Save to the project `lora/extras/` using a safe local basename, with the version ID in the filename to prevent collisions. Keep a metadata JSON alongside it. Avoid overwriting an existing file; verify its hash and reuse it when identical.
3. Use the file's `downloadUrl` from Civitai metadata. Prefer a Python request with the Authorization header. Do not log URLs with tokens or signed query strings. On redirect to a storage host, **remove Authorization** before fetching the HTTPS Location. Use a browser-style User-Agent. Do not forward the Civitai key to the storage host. Signed links expire; request a fresh link after expiry.
4. Stream to a temporary `.part` file and compare its SHA-256 with `hashes.SHA256` from the selected file's metadata. Only rename it into place after a match. If no trusted hash is provided, report that verification could not be completed instead of claiming success. Do not install HTML/JSON error responses as model files.
5. For 401, check whether the key is present without displaying it. For 403/payment/unavailable files, explain the access restriction. For 404, recheck the exact version. For 429, obey Retry-After and use a bounded retry. Do not retry indefinitely or purchase access.

## Install and refresh the existing studio

Use the same Colab account as `scripts/colab_studio.sh` (selected account is recorded in `~/.cache/influencer-studio/home`). Do not create another runtime. Start the studio through Phase 0b first if there is no live runtime.

1. Upload the verified `.safetensors` file into `/content/WanGP/loras/z_image/`. Do not send the Civitai key to the runtime. Confirm remote size and SHA-256 match the local verified file.
2. Upload this skill's `scripts/colab/studio_app.py` and `scripts/colab/studio_reference.py` together into `/content/studio/`. The app discovers installed extra `.safetensors` files at startup. Only put verified compatible files in this directory. The menu itself cannot determine a file's base model.
3. Preserve `/content/studio/out/`, the runtime, WanGP installation and existing cloudflared tunnel. Restart **only** the Python app after uploads finish, keeping its original `STUDIO_LORA` and `STUDIO_TRIGGER` environment values. For the Maya demo those are `vqx_maya_zimage_v2.safetensors` and `vqx_maya woman`. Use `PYTHONPATH=/content/WanGP`, clear Colab's `MPLBACKEND`, and launch with the WanGP venv. Do not use `studio_run.sh` to refresh an already working app; it restarts the tunnel.
4. Check `/content/studio/app.log` for `MODEL READY` or `MODEL FAILED`. Warmup renders Maya alone. Verify public HTTP 200 and `/config` includes the new filename in Extra LoRA 1 and Extra LoRA 2. Give the student the existing tunnel link, its trigger words and the default 512x512 preview instruction. Ask them to refresh the page.
5. Keep GPU running while they test. Save selected PNGs and JSON metadata locally before stopping the runtime.

## Stack comparisons

- The app has two optional extra slots. Both start empty. It sends `activated_loras = [CHARACTER, EXTRA1, EXTRA2]` and a matching space-separated `loras_multipliers` list, omitting disabled/empty slots. Duplicate selections produce a clear error. Strength 0 disables that slot.
- Keep Maya at 1.0 and first render her alone. Use a fixed scene, seed and size. Add one extra at 0.3; compare 0.4/0.5 only while the identity holds. Respect a creator's lower recommended range when relevant. These are testing starting points, not universal optimal strengths.
- Enter a slot's required trigger words in its trigger field. The app adds them only while that slot is active. Do not also bake them into the scene prompt for a baseline comparison. `trainedWords: null` means no words listed in metadata, not proof that the description contains no instructions.
- Compare face, hair, apparent age, skin texture, hands and scene adherence. Reduce/disconnect the style before changing the character strength. Multiple style LoRAs can fight or increase memory use.
- Only introduce a second extra after testing each independently. Start the second low (e.g. 0.2). Keep the first fixed and change one control at a time. Record **every** active filename and strength.
- Recheck at the final size. A fixed seed does not guarantee identical composition across sizes.
- The app saves actual PNG files and JSON sidecars in `/content/studio/out/`, including the full stack and prompt used. Download chosen results before stopping Colab.
