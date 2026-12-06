"""Turn prompts.json into a strength test: every prompt x every strength pair, same seed.
Usage: python make_strength_jobs.py prompts.json --char alina_zimage_v1.safetensors --style snapshot.safetensors \
         --weights "1.0 0" "1.0 0.3" "1.0 0.4" "1.0 0.5" "0.8 0.65" --take 4 --out strength.json
"""
import argparse, json

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('prompts'); ap.add_argument('--char', required=True); ap.add_argument('--style', required=True)
    ap.add_argument('--weights', nargs='+', default=['1.0 0', '1.0 0.3', '1.0 0.4', '1.0 0.5', '0.8 0.65'])
    ap.add_argument('--take', type=int, default=4); ap.add_argument('--out', default='strength.json')
    a = ap.parse_args()
    jobs = []
    for w in a.weights:
        tag = 'w' + w.replace(' ', '_').replace('.', '')
        for p in json.load(open(a.prompts))[:a.take]:
            jobs.append(dict(p, id=f"{tag}_{p['id']}", loras=[a.char, a.style], lora_w=w))
    json.dump(jobs, open(a.out, 'w'), indent=1)
    print('Wrote', a.out, len(jobs), 'jobs. Then: python grid.py out/ --cols', a.take, '--match w')

if __name__ == '__main__':
    main()
