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

- Already installed and logged in? Skip this section. Check with `colab sessions`: if it does not ask for a code, it works.
- Not installed: `bash .agents/skills/zimage-influencer-lora/scripts/setup_colab_cli.sh` (does nothing if `colab` exists).

### Login (the student does this, never the agent)

In their own terminal: `colab sessions`. It prints a Google link. The student opens it on any device, signs in, copies the code and pastes it after `Enter the authorization code:`. The code never goes into the chat.

### Extra Google accounts (optional)

Each extra account is a folder used as HOME: `~/.colab-acct2`, `~/.colab-acct3`, ...

1. The agent makes the folder: `mkdir -p ~/.colab-acct2 && chmod 700 ~/.colab-acct2`. On a server without a desktop, also copy `~/.config/python_keyring/keyringrc.cfg` into `~/.colab-acct2/.config/python_keyring/` if it exists.
2. The student logs in: `HOME=~/.colab-acct2 colab sessions` (on the Google page choose the other account).
3. Commands for that account start with `HOME=~/.colab-acct2`, e.g. `HOME=~/.colab-acct2 colab stop -s studio`.

### Start a GPU: `scripts/colab_gpu.sh`

`bash scripts/colab_gpu.sh studio T4` tries the normal login first, then each `~/.colab-acct*` folder, until one gets a T4. It prints `USE: <prefix>`. Use exactly that prefix for every later command of the session (`exec`, `upload`, `download`, `stop`). If a runtime dies mid-job, run it again, redo setup on the new runtime and restart the batch (finished pictures are skipped). Exit code 4 = no account got a GPU: tell the student.

| Command | What it does |
|---|---|
| `colab exec -s studio -f file.py` | Run a local Python file on the runtime (the kernel keeps its state) |
| `colab upload -s studio LOCAL REMOTE` / `colab download -s studio REMOTE LOCAL` | Copy files |
| `colab sessions` / `colab status` | What is running |
| `colab stop -s studio` | Stop the runtime. Always do this when finished |

### Rules

- Free tier: no `colab ssh`, no web UI served from Colab. Use `exec`, `upload`, `download` only.
- Always stop the runtime when done.
- Never read or show `~/.config/colab-cli/`, `~/.local/share/python_keyring/` or the `~/.colab-acct*` folders' files. Codes and tokens never go into chat or git.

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
