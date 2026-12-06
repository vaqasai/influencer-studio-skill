# influencer-studio-skill (VaqasAI Studio)

Agent skill `zimage-influencer-lora` for VaqasAI Studio, Lectures 5 and 6. It helps your agent (Antigravity, Claude Code or any agent that reads SKILL.md) set up the Google Colab CLI, prepare your dataset, train a Z-Image Turbo LoRA of your invented influencer on molab, and render pictures on a free Colab T4. The custom Gradio studio also supports a character LoRA plus two optional extra LoRAs, with Civitai setup and private API-key guidance in `references/civitai-stacking.md`.

## Install in Antigravity

In your project folder (for example `~/my-influencer`):

```bash
mkdir -p .agents/skills
git clone https://github.com/vaqasai/influencer-studio-skill .agents/skills/zimage-influencer-lora
```

Then ask: "Use the zimage-influencer-lora skill and check my setup."

Update: `git -C .agents/skills/zimage-influencer-lora pull`

Needs Linux or macOS for the Colab CLI (Windows: use a cloud server). Local scripts need Python 3 and Pillow.

## Rules

Invented faces only. Safe-for-work only. Keep tokens out of chat and git. The agent login helper accepts the one-time Google code during sign-in.

Bulk workflow: `references/batch-processing.md` covers 50-prompt plans, your own scenes, a five-picture pilot, resumable generation, progressive temporary review links and local backups. Sharing is opt-in.

Reference workflow: `references/reference-images.md` adds pose, depth and edge guidance through compatible Z-Image Turbo Fun ControlNet in the custom Gradio app.
