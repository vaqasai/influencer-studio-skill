# Setup (Lecture 6, tab 1)

Goal: one project folder, Antigravity (`agy`) started inside it, this skill installed, the Colab CLI installed and logged in. Give the student one step at a time and wait for the result.

## Where to work

- Best: the cloud server from Lecture 1 (Linux). It stays on, so long jobs do not stop when the laptop sleeps.
- Also fine: the student's own Linux or macOS computer.
- Windows: the Colab CLI does not support Windows. Use the cloud server. (WSL may work; we have not tested it.)

## 1. Project folder and agent

The student runs this in their own terminal:

```bash
mkdir -p ~/my-influencer && cd ~/my-influencer
agy
```

Antigravity treats the folder it starts in as the workspace. Everything for the influencer lives here.

On a server, start inside `tmux` so a closed laptop or phone does not stop the agent:

```bash
tmux new -s studio        # first time
tmux attach -t studio     # come back later
```

Inside tmux, detach with `Ctrl+B` then `D`. The session keeps running.

## 2. Install the skill

```bash
mkdir -p .agents/skills
git clone https://github.com/vaqasai/influencer-studio-skill .agents/skills/zimage-influencer-lora
```

- `SKILL.md` must sit directly in `.agents/skills/zimage-influencer-lora/`.
- Update later: `git -C .agents/skills/zimage-influencer-lora pull`. Never edit files inside the skill folder. Student work goes in the project folder.

## 3. Colab CLI

Google's official command-line tool for Colab: github.com/googlecolab/google-colab-cli (Linux and macOS). The agent uses it to start a free T4, run code on it and download pictures.

The agent does everything. The student only opens a link and sends back a code.

1. `bash .agents/skills/zimage-influencer-lora/scripts/colab_login.sh status` shows which accounts are already logged in (account 1 = plain `colab`, account N = `HOME=~/.colab-acctN colab`). Logged in: skip to "Start a GPU".
2. `colab` missing: `bash .agents/skills/zimage-influencer-lora/scripts/setup_colab_cli.sh` (does nothing if `colab` exists).
3. `colab_login.sh start` prints a Google link. Give it to the student: open it on any device, sign in, allow, copy the code.
4. The student sends the code. Run `colab_login.sh finish CODE`. It prints `Logged in: account 1.` On failure run `start` again for a new link (a code works once and expires fast).
5. Extra account, only if asked: `colab_login.sh start 2`, then `finish CODE 2`. The student picks the other Google account on the page. Commands for it start with `HOME=~/.colab-acct2`.

### Start a GPU: `scripts/colab_gpu.sh`

`bash scripts/colab_gpu.sh studio T4` tries the normal login first, then each `~/.colab-acct*` folder, until one gets a T4. It prints `USE: <prefix>`. Use exactly that prefix for every later command of the session (`exec`, `upload`, `download`, `stop`). If a runtime dies mid-job, run it again, redo setup on the new runtime and restart the batch (finished pictures are skipped). Exit code 4 = no account got a GPU: tell the student.

| Command | What it does |
|---|---|
| `colab exec -s studio -f file.py` | Run a local Python file on the runtime (the kernel keeps its state) |
| `colab upload -s studio LOCAL REMOTE` / `colab download -s studio REMOTE LOCAL` | Copy files |
| `colab sessions` / `colab status` | What is running |
| `colab stop -s studio` | Stop the runtime. Always do this when finished |

### Rules

- Use `scripts/colab_studio.sh` for the Lecture 6 Gradio studio on Colab. It provides a temporary Cloudflare link. For batches, use `exec`, `upload` and `download`.
- Always stop the runtime when done.
- Never read or show `~/.config/colab-cli/`, `~/.local/share/python_keyring/` or the `~/.colab-acct*` folders' files. Tokens never go into chat, notes or git.

## 4. Optional: reach the server from a phone

Use an SSH app. We recommend **Termius** (Android and iOS, the free plan is enough). Other choices: JuiceSSH (Android), Blink Shell (iOS, paid).

What the student needs:

| Item | Where to find it |
|---|---|
| Address | The server's external IP: Google Cloud console, Compute Engine, VM instances, "External IP". It changes after a stop/start unless it is reserved as static. |
| Username | The Linux user name on the server (`whoami`) |
| Port | `22` |
| Key | Log in with an SSH key, not a password |

Key steps:

1. In Termius: Keychain, Generate key (type ED25519). Give it a name. Copy the **public** key (it starts with `ssh-ed25519`).
2. On the server, add that public line to `~/.ssh/authorized_keys` (permissions: `~/.ssh` 700, the file 600). On Google Cloud VMs, the console's Metadata, SSH keys page also works.
3. In Termius: New host, the address, username, port 22, pick the key. Connect.
4. Run `tmux attach -t studio` to see the running agent.

Rules: the private key never leaves the phone. Never paste it into chat or send it to anyone. Lock the Termius app with the phone's fingerprint or face unlock. Delete the key from `authorized_keys` if the phone is lost.
