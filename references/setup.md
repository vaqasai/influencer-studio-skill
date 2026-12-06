# Setup (Lecture 6, tab 1)

Goal: one project folder, Antigravity (`agy`) started inside it, this skill installed, the Colab CLI installed and at least one Google account logged in through `colabx`. Give the student one step at a time and wait for the result.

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

Google's official command-line tool for Colab: github.com/googlecolab/google-colab-cli (Apache 2.0, Linux and macOS). Install it with the script below; it also links `colabx`. It lets the agent start a free T4 GPU, send code to it, and download the pictures. The student does not need to keep a notebook tab open.

Install or update (the agent may run this):

```bash
bash .agents/skills/zimage-influencer-lora/scripts/setup_colab_cli.sh
```

Logins are stored in a file keyring inside each account folder, readable only by the student's user. (Without a keyring, a server would ask to log in again on every command.)

### Accounts and login with `colabx` (the student logs in, never the agent)

`colabx` is the skill's wrapper around the Colab CLI. It keeps several Google accounts, each in its own private folder `~/.colab-accounts/NAME/` (mode 700). Logins and sessions never mix. When the active account is refused a GPU (usage limit, no capacity), `colabx gpu` marks it "resting" for 12 hours and moves to the next account by itself.

Login needs a code from a browser. The agent cannot type it, and the code must not go into the chat. Tell the student to run this in their own terminal (on a server, a second tmux window: `Ctrl+B` then `C`):

```bash
colabx add main
```

1. It prints `To authorize colab-cli, visit this URL in any browser:` and a long `accounts.google.com` link.
2. The student opens the link on any device (laptop or phone), signs in with the Google account for `main`, and allows access.
3. Google shows a code. The student copies it, pastes it after `Enter the authorization code:` and presses Enter.
4. `colabx` prints `Account 'main' (...) is ready`.

More accounts, same way, each signed in with a different Google account: `colabx add backup-1`, `colabx add backup-2`. Tip: on the Google page, use "Use another account" so the browser does not reuse the first one.

Then check everything:

```bash
bash .agents/skills/zimage-influencer-lora/scripts/check_setup.sh
```

Every line must say `OK`. The script never prints tokens.

### Commands (always `colabx`, never plain `colab`, so the active account is used)

| Command | What it does |
|---|---|
| `colabx list` | Accounts, `*` = active, which ones are resting |
| `colabx gpu -s studio` | Start a T4 session named `studio`; switches account by itself if refused |
| `colabx exec -s studio -f file.py` | Run a local Python file on the runtime (the kernel keeps its state between calls) |
| `colabx upload -s studio LOCAL REMOTE` / `colabx download -s studio REMOTE LOCAL` | Copy files |
| `colabx status` / `colabx sessions` | What is running on the active account |
| `colabx stop -s studio` | Stop the runtime and give the GPU back. Always do this when finished |
| `colabx use NAME` / `colabx next` | Change account by hand |
| `colabx rest` | Mark the active account as resting (e.g. the runtime was cut off mid-job for usage limits) |
| `colabx remove NAME` | Sign out and delete that account's saved login |

### When the GPU runs out in the middle of a job

1. The runtime disconnects or `colabx exec` fails with a dead or missing session.
2. Run `colabx rest`, then `colabx gpu -s studio`. It starts a T4 on the next ready account.
3. Run the setup cells again on the new runtime (WanGP install, LoRA upload), then restart the batch. Finished pictures are skipped.
4. If every account is resting, `colabx gpu` stops with exit code 4. Tell the student and wait, or use molab for that job.

### Colab rules. Never break them

- Free tier: no SSH (`colab ssh`), no web UI served from Colab, no remote desktop. Use `exec`, `upload` and `download` only.
- Stop the runtime (`colabx stop`) when the work is done. An idle GPU still counts against the limit.
- Tokens, codes and passwords never go into chat, prompts, notes or git. Never read or show the files in `~/.colab-accounts/`.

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
