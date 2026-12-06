"""Compare saved copies on NEW prompts (molab). One labelled sheet per copy: 6 prompts x 2 seeds.
Usage: /root/lora/ai-toolkit/.venv/bin/python eval_checkpoints.py --run /root/lora/output/alina_zimage_v1 \
         --trigger zz_alina --steps 1400,1600,1800,2000 [--prompts my_eval.txt]
Method tested in Dec 2026: diffusers ZImagePipeline, LoRA merged by hand, 8 steps, guidance 0.
"""
import argparse, os, torch
from pathlib import Path
from diffusers import ZImagePipeline
from safetensors.torch import load_file
from PIL import Image, ImageDraw

DEFAULT = [
    'close-up portrait, navy turtleneck sweater, autumn park, overcast daylight',
    'medium shot sitting in a car driver seat, denim jacket, smiling, sunlight through the window',
    'full body photo on a beach at golden hour, white linen summer dress, wind in her hair',
    'medium shot in a gym, grey t-shirt and leggings, holding a water bottle, bright lighting',
    'half body photo at a rooftop party at night, emerald green dress, string lights, flash photo',
    'candid photo laughing in a kitchen, oversized grey hoodie, cooking, warm morning light',
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True); ap.add_argument('--trigger', required=True)
    ap.add_argument('--steps', required=True); ap.add_argument('--prompts')
    ap.add_argument('--seeds', default='7,1234')
    a = ap.parse_args()
    run = Path(a.run); out = run / 'eval'; out.mkdir(exist_ok=True)
    scenes = Path(a.prompts).read_text().splitlines() if a.prompts else DEFAULT
    prompts = [f'{a.trigger} woman, {s.strip()}' for s in scenes if s.strip()][:6]
    seeds = [int(s) for s in a.seeds.split(',')]
    pipe = ZImagePipeline.from_pretrained('Tongyi-MAI/Z-Image-Turbo', torch_dtype=torch.bfloat16).to('cuda')
    tr, orig = pipe.transformer, {}
    mods = dict(tr.named_modules())
    for st in [int(s) for s in a.steps.split(',')]:
        path = run / f'{run.name}_{st:09d}.safetensors'
        sd = load_file(str(path))
        for k in [k for k in sd if k.endswith('lora_A.weight')]:
            name = k[len('diffusion_model.'):-len('.lora_A.weight')]
            m = mods[name]
            if name not in orig: orig[name] = m.weight.data.clone()
            A = sd[k].float().cuda(); B = sd[k.replace('lora_A', 'lora_B')].float().cuda()
            m.weight.data = (orig[name].float() + B @ A).to(m.weight.dtype)
        tiles = [pipe(prompt=p, height=1024, width=1024, num_inference_steps=8, guidance_scale=0.0,
                      generator=torch.Generator('cuda').manual_seed(s)).images[0] for p in prompts for s in seeds]
        T, cols = 384, 4
        sheet = Image.new('RGB', (T * cols, T * ((len(tiles) + cols - 1) // cols)))
        for i, im in enumerate(tiles): sheet.paste(im.resize((T, T)), ((i % cols) * T, (i // cols) * T))
        ImageDraw.Draw(sheet).text((6, 6), f'step {st}', fill='yellow')
        sheet.save(out / f'eval_{st:05d}.jpg', quality=88); print('SHEET', out / f'eval_{st:05d}.jpg', flush=True)

if __name__ == '__main__':
    main()
