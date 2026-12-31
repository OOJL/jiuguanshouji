"""Exercise the Android-independent guard with real Git repositories and a JVM."""
from pathlib import Path
import os
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROBE = r'''
package com.sillytavern.app;
import java.io.*;
class Probe {
    public static void main(String[] args) throws Exception {
        File files = new File(args[0]);
        UpdateGuard.exclusive(files, () -> {
            if ("busy".equals(args[1])) {
                try {
                    UpdateGuard.exclusive(files, () -> { throw new AssertionError(); });
                    throw new AssertionError("second operation admitted");
                } catch (IOException expected) { return; }
            }
            if ("paths".equals(args[1])) {
                UpdateGuard.checkPaths("data/.gitkeep\0plugins/package.json\0plugins/.gitkeep\0"
                    + "public/scripts/extensions/third-party/.gitkeep\0" + args[2]);
                return;
            }
            UpdateGuard.clearStaleLocks(files, System.out::println);
        });
    }
}
'''


class UpdateGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.classes = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.classes.cleanup)
        probe = Path(cls.classes.name) / 'Probe.java'
        probe.write_text(PROBE, encoding='utf-8')
        subprocess.run(['java', '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-encoding', 'UTF-8',
                        '-d', cls.classes.name, ROOT / 'overlay/UpdateGuard.java', probe], check=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.files = Path(tmp.name)
        self.payload = self.files / 'payload'
        self.git = self.payload / '.git'
        self.payload.mkdir()
        self.command('init', '-q')

    def command(self, *args, cwd=None, ok=True):
        return subprocess.run(['git', *args], cwd=cwd or self.payload, capture_output=True, check=ok)

    def probe(self, *args, ok=True):
        result = subprocess.run(['java', '-cp', self.classes.name, 'com.sillytavern.app.Probe',
                                 self.files, *(args or ['clear'])], capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertIn('java.io.IOException', result.stderr)
        return result

    @staticmethod
    def stale(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'keep')
        old = time.time() - 600
        os.utime(path, (old, old))

    def test_fetch_after_interruption_preserves_users_and_plugins(self):
        origin = self.files / 'origin'
        self.command('init', '-q', origin)
        (origin / 'server.js').write_text('new')
        self.command('add', '.', cwd=origin)
        self.command('-c', 'user.name=test', '-c', 'user.email=test@example.org',
                     'commit', '-qm', 'test', cwd=origin)
        self.command('remote', 'add', 'origin', origin.as_uri())
        keep = [self.files / 'instances/inst1/data/default-user/chats/test.jsonl',
                self.files / 'instances/inst2/data/default-user/characters/test.png',
                self.files / 'instances/inst1/data/default-user/extensions/a/.git/index.lock',
                self.payload / 'public/scripts/extensions/third-party/a/.git/shallow.lock',
                self.payload / 'plugins/b/index.js', self.git / 'other.lock', self.payload / 'package-lock.json']
        for path in keep:
            self.stale(path)
        lock = self.git / 'shallow.lock'
        self.stale(lock)
        fetch = ('fetch', '--depth', '1', '--force', 'origin', 'HEAD')
        error = self.command(*fetch, ok=False)
        self.assertNotEqual(error.returncode, 0)
        self.assertIn(b'shallow.lock', error.stderr)
        self.probe()
        self.assertFalse(lock.exists())
        self.command(*fetch)
        self.command('checkout', '--force', 'FETCH_HEAD')
        self.assertEqual((self.payload / 'server.js').read_text(), 'new')
        for path in keep:
            self.assertEqual(path.read_bytes(), b'keep')

    def test_fresh_lock_and_directory_remain(self):
        lock = self.git / 'index.lock'
        lock.touch()
        self.probe(ok=False)
        self.assertTrue(lock.is_file())
        lock.unlink()
        lock.mkdir()
        self.probe(ok=False)
        self.assertTrue(lock.is_dir())

    @unittest.skipIf(os.name == 'nt', 'Unix symlinks')
    def test_symlinks_are_never_followed(self):
        target = self.files / 'instances/inst1/data/shallow.lock'
        self.stale(target)
        lock = self.git / 'shallow.lock'
        lock.symlink_to(target)
        self.probe(ok=False)
        self.assertTrue(lock.is_symlink())
        self.git.rename(self.files / 'real-git')
        self.git.symlink_to(target.parent)
        self.probe(ok=False)
        self.assertEqual(target.read_bytes(), b'keep')

    def test_duplicate_task_is_rejected(self):
        self.probe('busy')

    @unittest.skipIf(os.name == 'nt', 'POSIX record locks')
    def test_active_writer_protects_even_an_old_lock(self):
        import fcntl
        lock = self.git / 'shallow.lock'
        self.stale(lock)
        with (self.files / 'payload-update.guard').open('w') as handle:
            fcntl.lockf(handle, fcntl.LOCK_EX)
            self.probe(ok=False)
            self.assertTrue(lock.exists())
        self.probe()
        self.assertFalse(lock.exists())

    def test_path_collisions_abort(self):
        self.probe('paths', '')
        for path in ['data/chat.jsonl', 'plugins/a/index.js', 'public/scripts/extensions/third-party/a/index.js']:
            self.probe('paths', path, ok=False)
