// SPDX-License-Identifier: AGPL-3.0-or-later
package com.sillytavern.app;

import java.io.File;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.channels.FileLock;
import java.util.concurrent.atomic.AtomicBoolean;

/** One writer per shared installation. Never walk the work tree or nested repositories. */
final class UpdateGuard {
    private static final AtomicBoolean BUSY = new AtomicBoolean();
    private static final long GRACE_MS = 120_000L;
    private static final String[] LOCKS = {
        "shallow.lock", "index.lock", "config.lock", "HEAD.lock", "FETCH_HEAD.lock", "packed-refs.lock"
    };
    private static final String BUSY_MESSAGE = "已有更新、依赖安装或修复任务在运行，请等它完成。";

    interface Task { void run() throws Exception; }
    interface Log { void line(String message); }

    static void exclusive(File files, Task task) throws Exception {
        // Reject a duplicate before opening another descriptor to the same POSIX lock.
        if (!BUSY.compareAndSet(false, true)) throw new IOException(BUSY_MESSAGE);
        try (RandomAccessFile handle = new RandomAccessFile(new File(files, "payload-update.guard"), "rw");
             FileLock lock = handle.getChannel().tryLock()) {
            if (lock == null) throw new IOException(BUSY_MESSAGE);
            task.run();
        } finally {
            BUSY.set(false);
        }
    }

    private static File directChild(File parent, String name) throws IOException {
        File child = new File(parent, name);
        if (!child.equals(child.getCanonicalFile())) {
            throw new IOException("更新路径存在链接，已停止：" + name);
        }
        return child;
    }

    // Called under exclusive() after stopping instances, before the first git command.
    static void clearStaleLocks(File files, Log log) throws IOException {
        File payload = directChild(files.getCanonicalFile(), "payload");
        File git = directChild(payload, ".git");
        if (!git.exists()) return; // The bundled program has no Git metadata yet.
        if (!git.isDirectory()) throw new IOException("酒馆主仓库 .git 不是目录，已停止。");
        long now = System.currentTimeMillis();
        for (String name : LOCKS) {
            File lock = directChild(git, name);
            if (!lock.exists()) continue;
            long modified = lock.lastModified();
            if (!lock.isFile() || modified <= 0 || modified > now) {
                throw new IOException("无法确认锁文件状态，已保留 " + name);
            }
            long remaining = GRACE_MS - (now - modified);
            if (remaining > 0) {
                throw new IOException(name + " 刚被写入，请等 " + ((remaining + 999) / 1000) + " 秒后重试。");
            }
            if (!lock.isFile() || lock.lastModified() != modified || !lock.delete()) {
                throw new IOException("锁文件已变化或无法清理，请稍后重试：" + name);
            }
            log.line("已清理酒馆主仓库残留锁 " + name);
        }
    }

    // git checkout --force can replace even untracked files on a path collision.
    // Only the upstream placeholders and plugin module descriptor belong in Git.
    static void checkPaths(String entries) throws IOException {
        for (String path : entries.split("\\x00")) {
            if (path.isEmpty() || path.equals("plugins/package.json") || path.equals("plugins/.gitkeep")
                    || path.equals("data/.gitkeep") || path.equals("public/scripts/extensions/third-party/.gitkeep")) {
                continue;
            }
            throw new IOException("更新涉及插件或数据文件，已在切换版本前停止：" + path);
        }
    }

    // Activity shutdown can interrupt the worker. Do not release the guard
    // until its Git/npm child has actually exited, even on a log read error.
    static void awaitExit(Process child) {
        boolean interrupted = false;
        for (;;) {
            try {
                child.waitFor();
                break;
            } catch (InterruptedException e) {
                interrupted = true;
            }
        }
        if (interrupted) Thread.currentThread().interrupt();
    }
}
