# influencer-studio-skill (VaqasAI Studio)

Agent skill `zimage-influencer-lora` for VaqasAI Studio, Lectures 5 and 6. It helps your agent (Antigravity, Claude Code or any agent that reads SKILL.md) set up the Google Colab CLI, prepare your dataset, train a Z-Image Turbo LoRA of your invented influencer on molab, and render batches on a free Colab T4.

## Install in Antigravity

In your project folder (for example `~/my-influencer`):

```bash
mkdir -p .agents/skills
git clone https://github.com/vaqasai/influencer-studio-skill .agents/skills/zimage-influencer-lora
```

Quit `agy` and start it again in the same folder. Then ask: "Use the zimage-influencer-lora skill and check my setup."

Update: `git -C .agents/skills/zimage-influencer-lora pull`

Needs Linux or macOS for the Colab CLI (Windows: use a cloud server). Local scripts need Python 3 and Pillow.

## Rules

Invented faces only. Safe-for-work only. Tokens never go into chat or git. One Google account for Colab.
