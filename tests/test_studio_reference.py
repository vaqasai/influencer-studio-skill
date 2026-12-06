import ast
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/colab'))
from studio_reference import CONTROL_MODEL, prepare_reference, reference_size, apply_control_settings, install_reference_model


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'portrait.png'
        Image.new('RGB', (400, 800), 'white').save(self.source)

    def test_installed_definition_uses_distilled_union_weights(self):
        (self.root / 'defaults').mkdir()
        (self.root / 'defaults/z_image_control2_1.json').write_text('{}')
        path = install_reference_model(self.root)
        definition = json.loads(path.read_text())
        self.assertEqual(definition['num_inference_steps'], 8)
        self.assertTrue(all('Union2.1-8steps_' in url for url in definition['model']['modules'][0]))
        self.assertTrue(all('Tile' not in url for url in definition['model']['modules'][0]))
        self.assertEqual(install_reference_model(self.root), path)

    def test_shape_cache_and_preprocessor_input(self):
        calls = []
        def preprocess(image, kind, dimensions):
            calls.append((image.size, kind, dimensions))
            return image
        ref = prepare_reference(self.source, 'pose', '512x512', True, self.root / 'refs', preprocess)
        width, height = map(int, ref['resolution'].split('x'))
        self.assertEqual((width, height), (368, 720))
        self.assertTrue(all(n % 16 == 0 for n in (width, height)))
        self.assertLess(abs(width * height - 512**2), 512**2 * .05)
        self.assertEqual(calls, [((368, 720), 'pose', (368, 720))])
        self.assertEqual(prepare_reference(self.source, 'pose', '512x512', True, self.root / 'refs', preprocess), ref)
        self.assertEqual(len(calls), 1)
        with Image.open(ref['guide']) as guide:
            self.assertEqual(guide.size, (368, 720))

    def test_raw_map_is_not_detected_again_and_padding_keeps_image(self):
        ref = prepare_reference(self.source, 'map', '512x512', False, self.root / 'refs',
                                lambda *args: self.fail('Already prepared map was preprocessed again'))
        with Image.open(ref['guide']) as guide:
            self.assertEqual(guide.size, (512, 512))
            self.assertEqual(guide.getpixel((0, 256)), (0, 0, 0))
            self.assertEqual(guide.getpixel((256, 256)), (255, 255, 255))

    def test_bad_reference_and_empty_pose_are_actionable(self):
        for source, mode in [(None, 'pose'), (self.source, 'invalid')]:
            with self.assertRaises(ValueError):
                prepare_reference(source, mode, '512x512', True, self.root / 'refs', lambda *args: None)
        with self.assertRaisesRegex(ValueError, 'No pose'):
            prepare_reference(self.source, 'pose', '512x512', True, self.root / 'refs',
                              lambda image, kind, dimensions: Image.new('RGB', dimensions, 'black'))
        with self.assertRaises(ValueError):
            reference_size((100, 4000), '512x512')
        with self.assertRaises(ValueError):
            apply_control_settings({}, {'guide': 'pose.png', 'resolution': '512x512'}, float('nan'))

    def test_render_sends_control_model_guide_strength_and_loras(self):
        # The app cannot be imported normally without starting Gradio and a GPU warmup.
        source = Path(__file__).resolve().parents[1] / 'scripts/colab/studio_app.py'
        parsed = ast.parse(source.read_text())
        functions = ast.Module(body=[node for node in parsed.body if isinstance(node, ast.FunctionDef)
                                    and node.name in {'build_stack', 'render'}], type_ignores=[])
        folder = self.root / 'loras/z_image'; folder.mkdir(parents=True)
        (folder / 'style.safetensors').touch()
        captured = []
        def submit(settings):
            captured.append(settings)
            return SimpleNamespace(result=lambda: SimpleNamespace(success=True, generated_files=['result.png']))
        session = SimpleNamespace(get_default_settings=lambda model: {'num_inference_steps': 9 if model == CONTROL_MODEL else 8,
                                                                      'image_guide': 'stale', 'video_prompt_type': 'V'},
                                  submit_task=submit)
        namespace = dict(ROOT=self.root, LORA='maya.safetensors', EXTRA_LORAS=['style.safetensors'],
                         CONTROL_MODEL=CONTROL_MODEL, apply_control_settings=apply_control_settings, state={'session': session})
        exec(compile(functions, str(source), 'exec'), namespace)
        ref = {'guide': 'pose.png', 'resolution': '368x720'}
        namespace['render']('scene', 42, '512x512', 1, True, 'style.safetensors', .3,
                            reference=ref, control_strength=.85)
        settings = captured[-1]
        self.assertEqual(settings['model_type'], CONTROL_MODEL)
        self.assertEqual(settings['image_guide'], 'pose.png')
        self.assertEqual(settings['video_prompt_type'], 'V')
        self.assertEqual(settings['control_net_weight'], .85)
        self.assertEqual(settings['resolution'], '368x720')
        self.assertEqual(settings['num_inference_steps'], 8)
        self.assertEqual(settings['activated_loras'], ['maya.safetensors', 'style.safetensors'])
        self.assertEqual(settings['loras_multipliers'], '1 0.3')
        namespace['render']('scene', 42, '512x512', 1, True)
        self.assertEqual(captured[-1]['model_type'], 'z_image')
        self.assertIsNone(captured[-1]['image_guide'])
        self.assertEqual(captured[-1]['video_prompt_type'], '')
        self.assertEqual(captured[-1]['num_inference_steps'], 8)


if __name__ == '__main__':
    unittest.main()
