"""Prompt tester: type a prompt, get a Z-Image Turbo picture with the character LoRA.
Runs ON Colab inside WanGP's venv (started by studio_run.sh). Settings come from the environment:
STUDIO_LORA (file in /content/WanGP/loras/z_image/) and STUDIO_TRIGGER (e.g. "vqx_maya woman").
"""
import json
import os, random, sys, threading, time
from pathlib import Path

sys.argv = sys.argv[:1]  # WanGP reads command-line flags: give it none
import gradio as gr
from shared.api import init
from PIL import Image
from studio_reference import CONTROL_MODEL, prepare_reference, apply_control_settings, install_reference_model

LORA, TRIGGER = os.environ['STUDIO_LORA'], os.environ['STUDIO_TRIGGER']
ROOT, OUT = Path('/content/WanGP'), Path('/content/studio/out')
OUT.mkdir(parents=True, exist_ok=True)
install_reference_model(ROOT)
state = {'session': None, 'msg': 'Loading the model. On a new runtime the first start downloads it: about 8 minutes.'}
lock, ready = threading.Lock(), threading.Event()
READY_MESSAGE = 'Ready. Fast preview selected. First use of a reference mode may download its guide and ControlNet models.'
EXTRA_LORAS = sorted(p.name for p in (ROOT / 'loras/z_image').glob('*.safetensors') if p.name != LORA)


def build_stack(use_lora, weight, extra1=None, strength1=0.3, extra2=None, strength2=0.2):
    names, weights = ([LORA], [float(weight)]) if use_lora else ([], [])
    for name, strength in [(extra1, strength1), (extra2, strength2)]:
        if not name or strength == 0:
            continue
        if name not in EXTRA_LORAS or not (ROOT / 'loras/z_image' / name).is_file():
            raise ValueError('That extra LoRA is unavailable. Ask your agent to install it and restart the app.')
        if name in names:
            raise ValueError('Choose each LoRA only once.')
        names.append(name)
        weights.append(float(strength))
    return names, weights


def render(prompt, seed, size, weight, use_lora, extra1=None, strength1=0.3, extra2=None, strength2=0.2,
           reference=None, control_strength=0.5):
    model = CONTROL_MODEL if reference else 'z_image'
    s = state['session'].get_default_settings(model)
    s.update(model_type=model, prompt=prompt, seed=int(seed), resolution=size, batch_size=1, multi_prompts_gen_type='FG')
    names, weights = build_stack(use_lora, weight, extra1, strength1, extra2, strength2)
    if reference:
        apply_control_settings(s, reference, control_strength)
    else:
        s.update(image_guide=None, video_prompt_type='', image_prompt_type='')
    s['activated_loras'] = names
    s['loras_multipliers'] = ' '.join(f'{w:g}' for w in weights)
    x = state['session'].submit_task(s).result()
    if not x.success or not x.generated_files:
        raise RuntimeError(str(x.errors))
    return x.generated_files[0]


def load():
    try:
        with lock:  # one warm-up picture downloads the model, so the student's first click is fast
            render(f'{TRIGGER}, standing by a window, soft daylight, phone photo', 1, '512x512', 1.0, True)
        state['msg'] = READY_MESSAGE
        print('MODEL READY', flush=True)
    except Exception as e:
        state['session'] = None
        state['msg'] = f'The model failed to load: {e}'
        print('MODEL FAILED:', e, flush=True)
    ready.set()



def preprocess_guide(image, kind, dimensions):
    runtime = state['session']._ensure_runtime().module
    process = getattr(runtime, 'preprocess_video_with_mask', None)
    if process is None:
        raise RuntimeError('This WanGP version lacks guide preprocessing. Ask your agent to update the reference setup.')
    width, height = dimensions
    tensor, _ = process(None, image, None, height=height, width=width, max_frames=1,
                        process_type=kind, fit_canvas=None, fit_crop=False, uint8_output=True)
    if tensor is None:
        raise RuntimeError('No guide was extracted. Try a clearer reference.')
    pixels = tensor[:, 0].permute(1, 2, 0).cpu().numpy()
    return Image.fromarray(pixels).convert('RGB')


def check_ready():
    if not ready.is_set():
        raise gr.Error('Still loading the model. Wait a minute and try again.')
    if state['session'] is None:
        raise gr.Error(state['msg'])


def preview_reference(source, mode, size, match_shape):
    check_ready()
    try:
        with lock:
            state['msg'] = f'Preparing {mode} guide. First use may download its detector.'
            reference = prepare_reference(source, mode, size, match_shape, OUT / 'references', preprocess_guide)
        return reference['guide'], f"Guide ready · {reference['resolution']}. Check it before generating."
    except Exception as error:
        raise gr.Error(f'Reference guide failed: {error}')
    finally:
        state['msg'] = READY_MESSAGE


def generate(prompt, size, weight, seed, use_lora, extra1=None, strength1=0.3, trigger1='',
             extra2=None, strength2=0.2, trigger2='', use_reference=False, reference_image=None,
             reference_mode='pose', control_strength=0.5, match_reference_shape=True):
    if not ready.is_set():
        raise gr.Error('Still loading the model. Wait a minute and press Generate again.')
    if state['session'] is None:
        raise gr.Error(state['msg'])
    prompt = ' '.join(prompt.split())
    if not prompt:
        raise gr.Error('Write a prompt first.')
    if use_lora and TRIGGER.lower() not in prompt.lower():
        prompt = f'{TRIGGER}, {prompt}'
    for name, strength, trigger in [(extra1, strength1, trigger1), (extra2, strength2, trigger2)]:
        trigger = ' '.join((trigger or '').split())
        if name and strength and trigger and trigger.lower() not in prompt.lower():
            prompt += f', {trigger}'
    seed = random.randint(0, 2**31 - 1) if seed is None or seed < 0 else int(seed)
    t = time.monotonic()
    reference = None
    try:
        with lock:
            if use_reference:
                state['msg'] = f'Preparing {reference_mode} guide and ControlNet. First use may download models.'
                reference = prepare_reference(reference_image, reference_mode, size, match_reference_shape,
                                              OUT / 'references', preprocess_guide)
            state['msg'] = 'Generating with reference guidance.' if reference else 'Generating picture.'
            f = render(prompt, seed, size, weight, use_lora, extra1, strength1, extra2, strength2, reference, control_strength)
            names, weights = build_stack(use_lora, weight, extra1, strength1, extra2, strength2)
    except Exception as e:
        raise gr.Error(f'Generation failed: {e}')
    finally:
        state['msg'] = READY_MESSAGE
    dst = OUT / f'{time.time_ns()}_seed{seed}.png'
    with Image.open(f) as result:
        result.save(dst, format='PNG')
    dst.with_suffix('.json').write_text(json.dumps({
        'prompt': prompt, 'seed': seed, 'strength': weight,
        'use_lora': use_lora, 'lora': LORA, 'model': CONTROL_MODEL if reference else 'z_image',
        'size': reference['resolution'] if reference else size,
        'requested_size': size,
        'reference': dict(reference, strength=control_strength) if reference else None,
        'loras': [{'file': name, 'strength': w} for name, w in zip(names, weights)],
    }, indent=2))
    used = ' + '.join(f'`{name}` at {w:g}' for name, w in zip(names, weights)) or 'No LoRAs (base model)'
    reference_note = f" · {reference['mode']} reference at {control_strength:g} · {reference['resolution']}" if reference else ''
    return str(dst), f'**Seed** {seed} · **{time.monotonic() - t:.0f} s** · {used}{reference_note}\n\n**Prompt used:** {prompt}', reference['guide'] if reference else None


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
               cli_args=['--attention', 'sdpa', '--profile', '3.5'])
session._ensure_runtime().module.compile = 'disabled'
state['session'] = session

with gr.Blocks(title='Influencer Studio') as demo:
    gr.Markdown(f'# Influencer Studio · prompt tester\n**Model:** Z-Image Turbo (WanGP, 8 steps) · '
                f'**Character LoRA:** `{LORA}` · **Trigger:** `{TRIGGER}` · **GPU:** Colab T4\n\n'
                'Reference mode uses the eight-step Z-Image Turbo Fun ControlNet 2.1 Union model.')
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
            with gr.Accordion('Stack extra LoRAs · optional', open=False):
                gr.Markdown('Ask your agent to install **Z-Image Turbo** LoRAs, then restart this app. '
                            'Keep Maya at 1.0. Start with one extra at 0.3. Leave a slot empty to disable it. '
                            'Trigger words come from the selected version’s model page.')
                extra1 = gr.Dropdown(EXTRA_LORAS, value=None, label='Extra LoRA 1')
                strength1 = gr.Slider(0, 1.2, value=0.3, step=0.05, label='Extra 1 strength (0 = off)')
                trigger1 = gr.Textbox(label='Extra 1 trigger words (only if required)')
                extra2 = gr.Dropdown(EXTRA_LORAS, value=None, label='Extra LoRA 2')
                strength2 = gr.Slider(0, 1.2, value=0.2, step=0.05, label='Extra 2 strength (0 = off)')
                trigger2 = gr.Textbox(label='Extra 2 trigger words (only if required)')
            with gr.Accordion('Reference image · pose, depth or edges', open=False):
                use_reference = gr.Checkbox(value=False, label='Use reference image')
                reference_image = gr.Image(label='Upload reference image', type='filepath', sources=['upload'])
                reference_mode = gr.Radio([('Pose from a person photo', 'pose'),
                                           ('Depth / scene layout from a photo', 'depth'),
                                           ('Edges / outlines from a photo', 'edges'),
                                           ('Already prepared control map · advanced', 'map')],
                                          value='pose', label='What should the reference guide?')
                control_strength = gr.Slider(0, 1.5, value=0.5, step=0.05, label='Reference strength')
                match_reference_shape = gr.Checkbox(value=True, label='Match reference shape (recommended)')
                gr.Markdown('The reference guides structure. Your character LoRA supplies identity. '
                            'Matching shape keeps roughly the selected pixel count; actual dimensions follow the reference. '
                            'Otherwise the whole image is fitted with padding. First use may download extra models.')
                prepare = gr.Button('Preview reference guide')
                reference_status = gr.Markdown()
            go = gr.Button('Generate', variant='primary')
            gr.Examples(EXAMPLES, inputs=prompt, label='Example prompts')
        with gr.Column():
            image = gr.Image(label='Result', type='filepath', format='png')
            info = gr.Markdown()
            guide_preview = gr.Image(label='Reference guide used', type='filepath', interactive=False)
    with gr.Accordion('How to write a good prompt', open=True):
        gr.Markdown(TIPS)
    go.click(generate, [prompt, size, weight, seed, use_lora, extra1, strength1, trigger1,
                       extra2, strength2, trigger2, use_reference, reference_image, reference_mode,
                       control_strength, match_reference_shape], [image, info, guide_preview])
    prepare.click(preview_reference, [reference_image, reference_mode, size, match_reference_shape],
                  [guide_preview, reference_status])

threading.Thread(target=load, daemon=True).start()
demo.queue(default_concurrency_limit=1).launch(server_name='127.0.0.1', server_port=7860, show_api=False,
                                               allowed_paths=[str(OUT)])
