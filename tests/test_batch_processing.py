"""Verify resume and publishing without a GPU or external uploads."""
import contextlib
import io
import json
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import colab_batch
import batch_review


class BatchTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.out = self.root / 'out'
        self.jobs = self.root / 'prompts.json'
        self.rows = [{'id': f'p{i:02}', 'prompt': f'fictional character in scene {i}', 'seed': i} for i in range(1, 7)]
        self.jobs.write_text(json.dumps(self.rows))
        self.source = self.root / 'engine.jpg'
        Image.new('RGB', (32, 32), 'green').save(self.source)
        self.calls, self.fail = [], set()
        owner = self
        class Session:
            def _ensure_runtime(self): return types.SimpleNamespace(module=types.SimpleNamespace())
            def get_default_settings(self, model): return {}
            def submit_task(self, settings):
                owner.calls.append(settings)
                seed = settings['seed']
                success = seed not in owner.fail
                if not success: owner.fail.remove(seed)
                result = types.SimpleNamespace(success=success, generated_files=[str(owner.source)] if success else [], errors=['test error'])
                return types.SimpleNamespace(result=lambda: result)
        self.api = types.ModuleType('shared.api')
        self.api.init = lambda **kwargs: Session()
        self.fake_modules = patch.dict(sys.modules, {'shared': types.ModuleType('shared'), 'shared.api': self.api})
        self.fake_modules.start()
        self.addCleanup(self.fake_modules.stop)
        self.argv = [str(self.jobs), '--root', str(self.root), '--out', str(self.out)]

    def run_batch(self, *extra):
        with contextlib.redirect_stdout(io.StringIO()):
            return colab_batch.main([*self.argv, *extra])

    def test_pilot_resume_failures_and_changed_prompts(self):
        self.assertEqual(self.run_batch('--limit', '2'), 0)
        self.assertEqual(len(self.calls), 2)
        self.fail.add(4)
        self.assertEqual(self.run_batch(), 1)
        self.assertEqual(len(self.calls), 6)
        self.assertFalse((self.out / 'p04.png').exists())
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(len(self.calls), 7)  # Only the failed image was retried.
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(len(self.calls), 7)
        saved = self.out / 'p01.png'
        self.assertTrue(saved.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))
        meta = json.loads(saved.with_suffix('.json').read_text())
        self.assertEqual(meta['seed'], 1)
        self.assertEqual(meta['w'], 512)
        self.assertEqual(meta['prompt'], self.rows[0]['prompt'])
        original = saved.read_bytes()
        self.rows[0]['prompt'] = 'changed scene'
        self.jobs.write_text(json.dumps(self.rows))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_batch()
        self.assertEqual(saved.read_bytes(), original)
        self.assertEqual(len(self.calls), 7)

    def test_publish_only_does_not_load_model_and_bundles_only_results(self):
        self.run_batch()
        uploaded = []
        def fake_upload(path, service, bin_id, expire):
            uploaded.append(path)
            return {'url': f'https://tmpfiles.org/example/{path.name}', 'expiry_note': 'Test'}
        self.api.init = lambda **kwargs: self.fail_test('Loaded GPU for upload-only retry')
        with patch.object(batch_review, 'upload', side_effect=fake_upload):
            self.assertEqual(self.run_batch('--share', 'tmpfiles', '--publish-only'), 0)
            self.assertEqual(len(uploaded), 6)  # Two chunks and a final set, JPG + ZIP.
            self.assertEqual(self.run_batch('--share', 'tmpfiles', '--publish-only'), 0)
            self.assertEqual(len(uploaded), 6)  # Existing links are reused.
            self.assertEqual(self.run_batch('--share', 'tmpfiles', '--publish-only', '--republish'), 0)
            self.assertEqual(len(uploaded), 12)
        all_zip = next(p for p in uploaded if p.name.startswith('all-ready-images') and p.suffix == '.zip')
        with zipfile.ZipFile(all_zip) as bundle:
            self.assertEqual(len([n for n in bundle.namelist() if n.endswith('.png')]), 6)
            self.assertNotIn('engine.jpg', bundle.namelist())
            self.assertIn('p06.json', bundle.namelist())
            self.assertIn('prompts.json', bundle.namelist())
        self.assertEqual(len(self.calls), 6)

    def fail_test(self, message):
        raise AssertionError(message)

    def test_invalid_ids_duplicates_and_strength_counts_are_rejected(self):
        for rows in [[{'id': '../escape', 'prompt': 'test'}], [self.rows[0], self.rows[0]],
                     [{'id': 'p01', 'prompt': 'test', 'loras': ['maya.safetensors'], 'lora_w': ''}]]:
            with self.assertRaises(ValueError):
                colab_batch.normalized_jobs(rows, [], '')
        self.assertFalse((self.root / 'escape.png').exists())

    def test_upload_failure_uses_configured_fallback_without_rendering(self):
        self.run_batch('--limit', '1')
        attempts = []
        def fake_upload(path, service, bin_id, expire):
            attempts.append(service)
            if service == 'tmpfiles':
                raise HTTPError('https://tmpfiles.org', 503, 'Unavailable', {}, None)
            return {'url': f'https://filebin.net/example/{path.name}', 'expiry_note': 'Test'}
        with patch.object(batch_review, 'upload', side_effect=fake_upload), patch.object(batch_review.time, 'sleep'):
            self.assertEqual(self.run_batch('--limit', '1', '--share', 'tmpfiles', '--fallback', 'filebin', '--publish-only'), 0)
        self.assertEqual(attempts, ['tmpfiles', 'tmpfiles', 'filebin'] * 2)
        self.assertEqual(len(self.calls), 1)


if __name__ == '__main__':
    unittest.main()
