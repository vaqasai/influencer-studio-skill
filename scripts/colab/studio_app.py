"""Prompt tester: type a prompt, get a Z-Image Turbo picture with the character LoRA.
Runs ON Colab inside WanGP's venv (started by studio_run.sh). Settings come from the environment:
STUDIO_LORA (file in /content/WanGP/loras/z_image/) and STUDIO_TRIGGER (e.g. "vqx_maya woman").
"""
import json
import os, random, shutil, sys, threading, time
from pathlib import Path

sys.argv = sys.argv[:1]  # WanGP reads command-line flags: give it none
import gradio as gr
from shared.api import init

LORA, TRIGGER = os.environ['STUDIO_LORA'], os.environ['STUDIO_TRIGGER']
ROOT, OUT = Path('/content/WanGP'), Path('/content/studio/out')
OUT.mkdir(parents=True, exist_ok=True)
state = {'session': None, 'msg': 'Loading the model. On a new runtime the first start downloads it: about 8 minutes.'}
lock, ready = threading.Lock(), threading.Event()


def render(prompt, seed, size, weight, use_lora):
    s = state['session'].get_default_settings('z_image')
    s.update(model_type='z_image', prompt=prompt, seed=int(seed), resolution=size, batch_size=1, multi_prompts_gen_type='FG')
    s['activated_loras'] = [LORA] if use_lora else []
    s['loras_multipliers'] = f'{weight:g}' if use_lora else ''
    x = state['session'].submit_task(s).result()
    if not x.success or not x.generated_files:
        raise RuntimeError(str(x.errors))
    return x.generated_files[0]


def load():
    try:
        with lock:  # one warm-up picture downloads the model, so the student's first click is fast
            render(f'{TRIGGER}, standing by a window, soft daylight, phone photo', 1, '512x512', 1.0, True)
        state['msg'] = 'Ready. Preview size is selected for faster testing.'
        print('MODEL READY', flush=True)
    except Exception as e:
        state['session'] = None
        state['msg'] = f'The model failed to load: {e}'
        print('MODEL FAILED:', e, flush=True)
    ready.set()


def generate(prompt, size, weight, seed, use_lora):
    if not ready.is_set():
        raise gr.Error('Still loading the model. Wait a minute and press Generate again.')
    if state['session'] is None:
        raise gr.Error(state['msg'])
    prompt = ' '.join(prompt.split())
    if not prompt:
        raise gr.Error('Write a prompt first.')
    if use_lora and TRIGGER.lower() not in prompt.lower():
        prompt = f'{TRIGGER}, {prompt}'
    seed = random.randint(0, 2**31 - 1) if seed is None or seed < 0 else int(seed)
    t = time.monotonic()
    try:
        with lock:
            f = render(prompt, seed, size, weight, use_lora)
    except Exception as e:
        raise gr.Error(f'Generation failed: {e}')
    dst = OUT / f'{time.time_ns()}_seed{seed}.png'
    shutil.copy(f, dst)
    dst.with_suffix('.json').write_text(json.dumps({
        'prompt': prompt, 'seed': seed, 'strength': weight,
        'use_lora': use_lora, 'lora': LORA, 'model': 'z_image',
        'size': size,
    }, indent=2))
    used = f'character LoRA at {weight:g}' if use_lora else 'NO character LoRA (baseline)'
    return str(dst), f'**Seed** {seed} · **{time.monotonic() - t:.0f} s** · {used}\n\n**Prompt used:** {prompt}'


TIPS = f"""
**Formula:** `{TRIGGER},` + action + outfit + place and time of day + light + framing.

1. Start with the trigger once: `{TRIGGER},`. The app adds it if you forget.
2. Do **not** describe her face, eyes, hair, skin or body. The LoRA knows them. Describing them changes her face.
3. Describe what changes: what she is doing, what she wears, where, the light, how the photo was taken.
4. Realism words that work: *candid phone photo*, *mid-movement*, *natural skin texture*, *slight motion blur*.
5. One scene per prompt, about 30-60 words.
6. Fair tests: keep the same seed and change one thing at a time.
7. Strength 1.0 is the default. Face looks stiff or burned: try 0.9. Below 0.8 she starts to become someone else.
8. Untick **Use the character** to see the model without her (the baseline).
9. Start with 512x512 Preview for quick prompt tests. Choose 768x1344 for Reels and Stories or 1024x1024 for the feed when you want a larger picture. Check fine facial detail again at the final size.

**Bad:** `beautiful girl with green eyes and long brown hair, perfect face` (describes the face, no scene)
**Good:** `{TRIGGER}, laughing while carrying a paper coffee cup across a sunny crosswalk, beige trench coat, morning light, candid phone photo`
"""
EXAMPLES = [
    f'{TRIGGER}, laughing while carrying a paper coffee cup across a sunny city crosswalk, beige trench coat over a white t-shirt, morning light, candid phone photo, slight motion blur',
    f'{TRIGGER}, sitting cross-legged on a sofa reading a paperback, oversized grey hoodie, warm lamp light in a small apartment at night, phone photo taken by a friend, natural skin texture',
    f'{TRIGGER}, choosing tomatoes at an outdoor farmers market, denim jacket, soft overcast daylight, half-body shot, candid phone photo',
]

# WanGP patches Gradio when its runtime imports. Finish that import before
# constructing the interface so every route gets the same configuration.
session = init(root=ROOT, config_path=ROOT / 'wgp_config.json', output_dir=OUT / 'raw',
               console_output=True, console_isatty=False,
               cli_args=['--attention', 'sdpa', '--profile', '4'])
session._ensure_runtime().module.compile = 'disabled'
state['session'] = session

with gr.Blocks(title='Influencer Studio') as demo:
    gr.Markdown(f'# Influencer Studio · prompt tester\n**Model:** Z-Image Turbo (WanGP, 8 steps) · '
                f'**Character LoRA:** `{LORA}` · **Trigger:** `{TRIGGER}` · **GPU:** free Colab T4')
    status = gr.Markdown(lambda: f'**Status:** {state["msg"]}', every=10)
    with gr.Row():
        with gr.Column():
            prompt = gr.Textbox(label='Prompt', lines=5, value=EXAMPLES[0])
            size = gr.Radio([('512x512 · Fast preview', '512x512'),
                             ('768x1344 · Reels, Stories', '768x1344'),
                             ('1024x1024 · Feed', '1024x1024')],
                            value='512x512', label='Size')
            weight = gr.Slider(0.5, 1.2, value=1.0, step=0.05, label='Character strength')
            seed = gr.Number(value=-1, precision=0, label='Seed (-1 = random; reuse a seed to compare)')
            use_lora = gr.Checkbox(value=True, label='Use the character')
            go = gr.Button('Generate', variant='primary')
            gr.Examples(EXAMPLES, inputs=prompt, label='Example prompts')
        with gr.Column():
            image = gr.Image(label='Result', type='filepath', format='png')
            info = gr.Markdown()
    with gr.Accordion('How to write a good prompt', open=True):
        gr.Markdown(TIPS)
    go.click(generate, [prompt, size, weight, seed, use_lora], [image, info])

threading.Thread(target=load, daemon=True).start()
demo.queue(default_concurrency_limit=1).launch(server_name='127.0.0.1', server_port=7860, show_api=False,
                                               allowed_paths=[str(OUT)])
