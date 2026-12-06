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
- After the first install, the student quits `agy` and starts it again in the same folder so it loads the skill.
- Update later: `git -C .agents/skills/zimage-influencer-lora pull`. Never edit files inside the skill folder. Student work goes in the project folder.

## 3. Colab CLI

Google's official command-line tool for Colab: github.com/googlecolab/google-colab-cli (Apache 2.0, Linux and macOS). It lets the agent start a free T4 GPU, send code to it, and download the pictures. The student does not need to keep a notebook tab open.

Install or update (the agent may run this):

```bash
bash .agents/skills/zimage-influencer-lora/scripts/setup_colab_cli.sh
```

On a server without a desktop, the script sets a file-based keyring. The login is then saved in `~/.local/share/python_keyring/`, readable only by the student's user. Without it, the CLI asks to log in again on every command.

### Login (the student does this, never the agent)

Login needs a code from a browser. The agent cannot type it, and the code must not go into the chat. Tell the student to run this in their own terminal (a second tmux window is fine: `Ctrl+B` then `C`):

```bash
colab sessions
```

1. It prints `To authorize colab-cli, visit this URL in any browser:` and a long `accounts.google.com` link.
2. The student opens the link on any device (laptop or phone), signs in with their Google account, and allows access.
3. Google shows a code. The student copies it, pastes it after `Enter the authorization code:` and presses Enter.
4. `colab sessions` then prints the sessions list (empty is fine). Logged in.

Then check everything:

```bash
bash .agents/skills/zimage-influencer-lora/scripts/check_setup.sh
```

Every line must say `OK`. The script never prints tokens.

### Useful commands

| Command | What it does |
|---|---|
| `colab new -s studio --gpu T4` | Start a T4 GPU runtime named `studio` |
| `colab exec -s studio -f file.py` | Run a local Python file on the runtime (the kernel keeps its state between calls) |
| `colab upload -s studio LOCAL REMOTE` / `colab download -s studio REMOTE LOCAL` | Copy files |
| `colab status` / `colab sessions` | What is running |
| `colab usage` | Compute units used and left |
| `colab stop -s studio` | Stop the runtime and give the GPU back. Always do this when finished |
| `colab logout` | Sign out (to change account) |

### Colab rules (from Colab's FAQ). Never break them

- One Google account. Colab bans "using multiple accounts to work around access or resource usage restrictions". Do not switch accounts when the free GPU runs out.
- When the free GPU limit is reached: wait (it usually comes back within a day), or buy Colab compute units (Pay As You Go), or use molab for that job (Lecture 3, tab 6).
- Free tier: no SSH (`colab ssh`), no web UI served from Colab, no remote desktop. Use `colab exec`, `colab upload` and `colab download` only.
- Stop the runtime (`colab stop`) when the work is done. An idle GPU still counts against the limit.
- Tokens and passwords never go into chat, prompts, notes or git.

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
