import sys, tempfile, unittest, xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from apply_overlay import patch, replace_once

class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.main=self.root/'app/src/main'
        self.java=self.main/'java/com/sillytavern/app'
        self.java.mkdir(parents=True)
        (self.main/'res/values').mkdir(parents=True)
        (self.root/'app/build.gradle').write_text("android { namespace 'com.sillytavern.app'\n applicationId 'com.sillytavern.app'\n versionCode 5\n versionName '2.0.0'\n}",encoding='utf-8')
        (self.main/'AndroidManifest.xml').write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n    <application android:allowBackup="true">\n        <activity android:name=".ManagerActivity"/>\n        <activity-alias android:name=".Inst1Alias" android:targetActivity=".Inst1Activity"/>\n    </application>\n</manifest>',encoding='utf-8')
        (self.java/'ManagerActivity.java').write_text('        topActions.addView(updateTop, weightParams());\n        Button open = makeButton("Open", Ui.ACCENT);\n        title.setText("ST-Manager");',encoding='utf-8')
        (self.java/'InstanceActivity.java').write_text('        executor.execute(() -> {\n            try {\n                if (!PayloadExtractor.isExtracted(this)) {\n                setTitle(inst.name);\n                setStatus("Setup failed: " + e.getMessage());',encoding='utf-8')
        (self.java/'InstanceManager.java').write_text('public static final int BASE_PORT = 8000;',encoding='utf-8')
        (self.java/'StUpdater.java').write_text('''        stopAllInstances(context, log);
            ensureGitRepo(context, payload, log);
            runGit(context, payload, log, "checkout", "--force", "FETCH_HEAD");
        StringBuilder throttled = new StringBuilder();''', encoding='utf-8')
        (self.java/'UpdateActivity.java').write_text(
            'Failed — you can use Repair payload to restore the bundled version', encoding='utf-8')
        (self.main/'res/values/strings.xml').write_text('<resources><string name="app_name">ST-Manager</string><string name="inst1_name">SillyTavern</string><string name="channel_name">SillyTavern Servers</string></resources>',encoding='utf-8')
    def tearDown(self): self.tmp.cleanup()
    def test_expected_overlay(self):
        patch(self.root)
        gradle=(self.root/'app/build.gradle').read_text()
        self.assertIn("applicationId 'dev.aibo.hyperostavern'",gradle)
        self.assertIn("namespace 'com.sillytavern.app'",gradle)
        manifest=ET.parse(self.main/'AndroidManifest.xml')
        a='{http://schemas.android.com/apk/res/android}'
        app=manifest.find('application')
        self.assertEqual(app.attrib[a+'allowBackup'],'false')
        self.assertTrue(any(x.attrib[a+'name']=='com.sillytavern.app.HyperOsActivity' for x in app.findall('activity')))
        self.assertEqual(app.find('activity-alias').attrib[a+'targetActivity'],'com.sillytavern.app.Inst1Activity')
        self.assertIn('HyperOsActivity.class',(self.java/'ManagerActivity.java').read_text())
        self.assertIn('一键启动 / 打开',(self.java/'ManagerActivity.java').read_text())
        self.assertIn('migrateIfNeeded',(self.java/'InstanceActivity.java').read_text())
        self.assertIn("versionCode 8", gradle)
        self.assertIn("versionName '2.0.0-android.4'", gradle)
        updater=(self.java/'StUpdater.java').read_text()
        self.assertTrue((self.java/'UpdateGuard.java').is_file())
        order = ['UpdateGuard.exclusive', 'stopAllInstances', 'clearStaleLocks', 'ensureGitRepo',
                 '"ls-files"', '"ls-tree"', '"checkout"', 'UpdateGuard.awaitExit']
        positions = [updater.index(anchor) for anchor in order]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn('use Repair payload', (self.java/'UpdateActivity.java').read_text())
        instance=(self.java/'InstanceActivity.java').read_text()
        self.assertIn('handler.post(() -> { if (!isFinishing() && !isDestroyed()) setTitle(inst.name); });', instance)
        self.assertNotIn('\\n                setTitle(inst.name);', instance)
        self.assertIn('android.util.Log.e("InstanceActivity"', instance)
        self.assertIn('18000',(self.java/'InstanceManager.java').read_text())
        self.assertIn('Android 后台与兼容设置',(self.java/'ManagerActivity.java').read_text())
        activity=(self.java/'HyperOsActivity.java').read_text()
        for token in ('Build.SUPPORTED_ABIS','_SC_PAGESIZE','xiaomi','samsung','oppo','vivo','huawei','通用 Android'):
            self.assertIn(token,activity)
    def test_anchor_failure_no_partial_changes(self):
        original=(self.root/'app/build.gradle').read_bytes()
        (self.java/'InstanceActivity.java').write_text('changed upstream')
        with self.assertRaises(ValueError): patch(self.root)
        self.assertEqual(original,(self.root/'app/build.gradle').read_bytes())
    def test_replace_once_rejects_duplicates(self):
        with self.assertRaises(ValueError): replace_once('abcabc','abc','x')
        with self.assertRaises(ValueError): replace_once('a','b','x')

if __name__=='__main__': unittest.main()
