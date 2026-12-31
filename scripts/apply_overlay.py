#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Apply the HyperOS overlay to the pinned ST-Manager 2.0.0 checkout.
Strict anchor checks stop the build if upstream code changes unexpectedly.
"""
from pathlib import Path
import argparse, re, shutil, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
APP_ID = 'dev.aibo.hyperostavern'
NAMESPACE = 'com.sillytavern.app'

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f'Expected exactly one anchor: {old!r}, found {s.count(old)}')
    return s.replace(old, new, 1)

def write(path, content):
    path.write_text(content, encoding='utf-8', newline='\n')

def read(path):
    return path.read_text(encoding='utf-8')

def patch(root):
    main = root / 'app/src/main'
    java = main / 'java/com/sillytavern/app'
    gradle = root / 'app/build.gradle'
    manifest = main / 'AndroidManifest.xml'
    manager = java / 'ManagerActivity.java'
    instance = java / 'InstanceActivity.java'
    instance_manager = java / 'InstanceManager.java'
    strings = main / 'res/values/strings.xml'
    # Stage all text transformations before writing. A failed anchor leaves upstream intact.
    out = {}
    s = read(gradle)
    s = replace_once(s, "applicationId 'com.sillytavern.app'", f"applicationId '{APP_ID}'")
    s = replace_once(s, "versionCode 5", "versionCode 8")
    s = replace_once(s, "versionName '2.0.0'", "versionName '2.0.0-android.4'")
    out[gradle] = s
    s = read(manifest)
    s = replace_once(s, 'android:allowBackup="true"', 'android:allowBackup="false"')
    # Preserve fully-qualified Android component names even with a new applicationId.
    s = re.sub(r'(android:(?:name|targetActivity)=")\.(\w+)(")', lambda m: m[1]+NAMESPACE+'.'+m[2]+m[3], s)
    s = replace_once(s, '    </application>', '        <activity android:name="com.sillytavern.app.HyperOsActivity" android:exported="false" />\n    </application>')
    ET.fromstring(s)
    out[manifest] = s
    s = read(manager)
    # The upstream manager remains functional; add a second row rather than crowding its buttons.
    anchor = '        topActions.addView(updateTop, weightParams());'
    s = replace_once(s, anchor, anchor + '''
        Button hyperos = makeButton("Android 后台与兼容设置", Ui.ACCENT_DIM);
        hyperos.setTextSize(14);
        hyperos.setMinimumHeight(Ui.dp(this, 44));
        hyperos.setOnClickListener(v -> startActivity(new Intent(this, HyperOsActivity.class)));
        LinearLayout.LayoutParams hyperosParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hyperosParams.topMargin = Ui.dp(this, 6);
        content.addView(hyperos, hyperosParams);
''')
    labels = {
        'ST-Manager':'酒馆 · Android', 'Repair':'修复', 'Packages':'依赖管理', 'Update ST':'更新酒馆',
        '+ New instance':'+ 新建实例', 'Open':'一键启动 / 打开', 'Start':'启动', 'Stop':'停止',
        'Import backup':'导入备份', 'Delete':'删除', 'Cancel':'取消', 'Pick file':'选择文件',
        'Stopped':'已停止', 'Running':'运行中', 'Running · ':'运行中 · ',
        'Latest (stable release)':'正式版', 'Staging (development branch)':'开发版',
        'Update SillyTavern':'更新酒馆', 'Instance limit reached':'已达到实例数量上限',
        'Finishing setup...':'正在完成初始化…', 'Unpacking SillyTavern (first launch only)...':'首次启动，正在解压酒馆…',
        'Unpacking SillyTavern... ':'正在解压酒馆… ', 'Setup failed: ':'初始化失败：',
        'Reading backup...':'正在读取备份…', 'Installing data...':'正在导入数据…',
        'Extracting backup... ':'正在解压备份… ', 'Import failed: ':'导入失败：',
        'All characters, chats and settings of this instance will be permanently deleted.':'此实例的所有角色、聊天和设置将被永久删除。',
        'Pick a SillyTavern backup .zip. Its contents replace this instance\'s current data.':'请选择酒馆备份 ZIP。备份中的同名数据会覆盖当前实例的数据。',
        'All instances share one SillyTavern installation; updates apply to every instance. ':'所有实例共享酒馆程序；更新影响全部实例。',
        'Each running instance uses roughly 300-800 MB of RAM.':'每个运行实例约占用 300–800 MB 内存。',
    }
    # Exact Java string literal matches, never change identifiers or commands.
    for before, after in labels.items():
        s = s.replace('"'+before+'"', '"'+after+'"')
    out[manager] = s
    s = read(instance)
    anchor = '        executor.execute(() -> {\n            try {\n                if (!PayloadExtractor.isExtracted(this)) {'
    s = replace_once(s, anchor, '        executor.execute(() -> {\n            try {\n                InstanceManager.migrateIfNeeded(this);\n                if (!PayloadExtractor.isExtracted(this)) {')
    for before in ('Unpacking SillyTavern (first launch only)...', 'Unpacking SillyTavern... ', 'Finishing setup...', 'Setup failed: '):
        s = s.replace('"'+before+'"', '"'+labels[before]+'"')
    # The initializer runs on an executor; window title changes must run on the UI thread.
    s = replace_once(s, '                setTitle(inst.name);',
                     '                handler.post(() -> { if (!isFinishing() && !isDestroyed()) setTitle(inst.name); });')
    s = replace_once(s, '                setStatus("初始化失败：" + e.getMessage());',
                     '                android.util.Log.e("InstanceActivity", "SillyTavern setup failed", e);\n'
                     '                setStatus("初始化失败：\\n" + e.getClass().getSimpleName() + "\\n" + e.getMessage());')
    out[instance] = s
    s = read(instance_manager)
    s = replace_once(s, 'public static final int BASE_PORT = 8000;', 'public static final int BASE_PORT = 18000;')
    out[instance_manager] = s
    out[java / 'UpdateGuard.java'] = read(ROOT / 'overlay/UpdateGuard.java')
    updater = java / 'StUpdater.java'
    s = read(updater)
    s = replace_once(s, '        stopAllInstances(context, log);', '''        UpdateGuard.exclusive(context.getFilesDir(), () -> runExclusive(context, mode, log));
    }

    private static void runExclusive(Context context, Mode mode, Logger log) throws Exception {
        stopAllInstances(context, log);''')
    s = replace_once(s, '            ensureGitRepo(context, payload, log);',
                     '''            UpdateGuard.clearStaleLocks(context.getFilesDir(), log::log);
            ensureGitRepo(context, payload, log);''')
    checkout = '            runGit(context, payload, log, "checkout", "--force", "FETCH_HEAD");'
    s = replace_once(s, checkout, '''            String extensions = "public/scripts/extensions/third-party";
            UpdateGuard.checkPaths(runGitCapture(context, payload, "ls-files", "-z",
                    "--", "data", "plugins", extensions));
            UpdateGuard.checkPaths(runGitCapture(context, payload, "ls-tree", "-r", "-z",
                    "--name-only", "FETCH_HEAD", "--", "data", "plugins", extensions));
''' + checkout)
    s = replace_once(s, '        StringBuilder throttled = new StringBuilder();',
                     '''        try {
            return readOutput(proc, logger);
        } finally {
            UpdateGuard.awaitExit(proc);
        }
    }

    private static int readOutput(Process proc, Logger logger) throws Exception {
        StringBuilder throttled = new StringBuilder();''')
    out[updater] = s
    progress = java / 'UpdateActivity.java'
    s = replace_once(read(progress),
                     'Failed — you can use Repair payload to restore the bundled version',
                     '操作未完成，请查看下方日志。修复会重装内置程序，可能移除共享插件。')
    out[progress] = s
    s = read(strings)
    s = replace_once(s, '<string name="app_name">ST-Manager</string>', '<string name="app_name">酒馆管理器</string>')
    s = replace_once(s, '<string name="inst1_name">SillyTavern</string>', '<string name="inst1_name">酒馆一键启动</string>')
    s = replace_once(s, '<string name="channel_name">SillyTavern Servers</string>', '<string name="channel_name">酒馆后台服务</string>')
    ET.fromstring(s)
    out[strings] = s
    for path, content in out.items(): write(path, content)
    shutil.copy2(ROOT / 'overlay/HyperOsActivity.java', java / 'HyperOsActivity.java')
    print('Overlay applied:', APP_ID, '| ports 18000-18005')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('upstream', type=Path)
    patch(p.parse_args().upstream.resolve())
