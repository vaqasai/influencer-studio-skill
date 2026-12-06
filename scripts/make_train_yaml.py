"""Write an ai-toolkit train.yaml for a Z-Image Turbo character LoRA.
Usage: python make_train_yaml.py --name alina_zimage_v1 --trigger zz_alina --out lora/train.yaml \
         --sample "close-up portrait in an autumn park, navy turtleneck, overcast daylight" --sample "..."
Sample prompts must be NEW scenes that are not in your captions. The trigger word is added for you.
"""
import argparse
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / 'templates' / 'train.yaml'
DEFAULT_SAMPLES = [
    'close-up portrait, navy turtleneck sweater, autumn park, overcast daylight',
    'medium shot sitting in a car driver seat, denim jacket, smiling, sunlight through the window',
    'candid photo laughing in a kitchen, oversized grey hoodie, cooking, warm morning light',
    'half body photo at a rooftop party at night, emerald green dress, string lights, flash photo',
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True); ap.add_argument('--trigger', required=True)
    ap.add_argument('--out', default='train.yaml')
    ap.add_argument('--dataset', default='/root/lora/dataset'); ap.add_argument('--output', default='/root/lora/output')
    ap.add_argument('--steps', type=int, default=2700); ap.add_argument('--save-every', type=int, default=100)
    ap.add_argument('--batch', type=int, default=2); ap.add_argument('--rank', type=int, default=16)
    ap.add_argument('--lr', default='1e-4')
    ap.add_argument('--gradient-checkpointing', action='store_true', help='use after an out-of-memory error')
    ap.add_argument('--quantize', action='store_true', help='only for GPUs under about 40 GB')
    ap.add_argument('--sample', action='append', help='a new scene, without the trigger word (repeat 4 times)')
    a = ap.parse_args()
    samples = a.sample or DEFAULT_SAMPLES
    prompts = '\n'.join(f'          - "{a.trigger} woman, {s.replace(chr(34), "")}"' for s in samples)
    text = TEMPLATE.read_text().format(name=a.name, trigger=a.trigger, output=a.output, dataset=a.dataset,
                                       steps=a.steps, save_every=a.save_every, batch=a.batch, rank=a.rank, lr=a.lr,
                                       gc=str(a.gradient_checkpointing).lower(), quantize=str(a.quantize).lower(),
                                       prompts=prompts)
    Path(a.out).write_text(text)
    print('Wrote', a.out)

if __name__ == '__main__':
    main()
