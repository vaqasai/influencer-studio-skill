"""Reference-image preparation for WanGP Z-Image Turbo Fun ControlNet 2.1.
Pure image/settings helpers; the caller supplies WanGP's guide preprocessor.
"""
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageOps

CONTROL_MODEL = 'studio_z_image_control8'
MODES = {'pose': 'pose', 'depth': 'depth', 'edges': 'canny', 'map': None}



def install_reference_model(root):
    root = Path(root)
    if not (root / 'defaults/z_image_control2_1.json').exists():
        raise RuntimeError('Update WanGP to a version with Z-Image Fun ControlNet 2.1 before starting this studio.')
    prefix = 'https://huggingface.co/DeepBeepMeep/Z-Image/resolve/main/'
    definition = {
        'model': {
            'name': 'Studio Z-Image Turbo Fun ControlNet 2.1 · 8 steps',
            'architecture': 'z_image_control2_1',
            'URLs': 'z_image',
            'modules': [[prefix + 'Z-Image-Turbo-Fun-Controlnet-Union2.1-8steps_bf16.safetensors',
                         prefix + 'Z-Image-Turbo-Fun-Controlnet-Union2.1-8steps_quanto_bf16_int8.safetensors']],
            'description': 'Eight-step distilled Union model for pose, depth and edge guidance.',
        },
        'resolution': '512x512', 'batch_size': 1, 'num_inference_steps': 8,
        'guidance_scale': 0, 'control_net_weight': 0.75,
    }
    path = root / 'defaults' / f'{CONTROL_MODEL}.json'
    if path.exists() and json.loads(path.read_text()) != definition:
        raise RuntimeError(f'Existing {path.name} has different settings. Ask your agent to review it before replacing it.')
    if not path.exists():
        path.write_text(json.dumps(definition, indent=2))
    return path


def reference_size(source_size, selected_size, match_shape=True):
    width, height = map(int, selected_size.split('x'))
    if not match_shape:
        return width, height
    ratio = source_size[0] / source_size[1]
    if not 0.25 <= ratio <= 4:
        raise ValueError('Crop the reference to a less extreme shape before uploading (between 1:4 and 4:1).')
    budget = width * height
    return (max(256, min(2048, round(math.sqrt(budget * ratio) / 16) * 16)),
            max(256, min(2048, round(math.sqrt(budget / ratio) / 16) * 16)))


def prepare_reference(source, mode, selected_size, match_shape, folder, preprocess):
    if not source:
        raise ValueError('Upload a reference image, or switch off Use reference image.')
    if mode not in MODES:
        raise ValueError('Choose Pose, Depth, Edges, or an already prepared control map.')
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as image:
        image = ImageOps.exif_transpose(image).convert('RGB')
        if image.width * image.height > 30_000_000:
            raise ValueError('Use a reference smaller than 30 megapixels.')
        dimensions = reference_size(image.size, selected_size, match_shape)
        settings = dict(mode=mode, dimensions=dimensions, match_shape=bool(match_shape))
        key = hashlib.sha256(image.tobytes() + json.dumps(settings, sort_keys=True).encode()).hexdigest()[:24]
        original_path, guide_path = folder / f'{key}-reference.png', folder / f'{key}-guide.png'
        if not original_path.exists():
            image.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
            image.save(original_path)
        if not guide_path.exists():
            framed = ImageOps.pad(image, dimensions, method=Image.Resampling.LANCZOS,
                                  color=(0, 0, 0) if mode == 'map' else (127, 127, 127))
            if mode == 'map':
                guide = framed
            else:
                guide = preprocess(framed, MODES[mode], dimensions)
                if not isinstance(guide, Image.Image):
                    raise ValueError('The guide preprocessor did not produce an image.')
                guide = guide.convert('RGB')
                if mode == 'pose' and guide.getbbox() is None:
                    raise ValueError('No pose was detected. Try a clear photo of one person with visible limbs.')
            if guide.size != dimensions:
                guide = guide.resize(dimensions, Image.Resampling.LANCZOS)
            guide.save(guide_path)
    return dict(source=str(original_path), guide=str(guide_path), mode=mode,
                resolution=f'{dimensions[0]}x{dimensions[1]}', match_shape=bool(match_shape))


def apply_control_settings(settings, reference, strength):
    strength = float(strength)
    if not math.isfinite(strength) or not 0 <= strength <= 1.5:
        raise ValueError('Reference strength must be between 0 and 1.5.')
    settings.update(model_type=CONTROL_MODEL, image_mode=1, image_prompt_type='',
                    num_inference_steps=8, guidance_scale=0,
                    image_guide=reference['guide'], video_prompt_type='V',
                    control_net_weight=strength, resolution=reference['resolution'])
    return settings
