// SPDX-License-Identifier: AGPL-3.0-or-later
package com.sillytavern.app;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

/** User-controlled background configuration; no root or hidden system APIs. */
public final class HyperOsActivity extends Activity {
    private TextView status;

    @Override protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        ScrollView scroll = new ScrollView(this);
        LinearLayout body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        int p = dp(20);
        body.setPadding(p, p, p, p);
        scroll.addView(body);
        setContentView(scroll);
        TextView title = new TextView(this);
        title.setText("Android 后台运行与兼容性");
        title.setTextSize(24);
        body.addView(title);
        status = new TextView(this);
        status.setTextSize(15);
        status.setPadding(0, dp(12), 0, dp(12));
        body.addView(status);
        paragraph(body, backgroundAdvice());
        addButton(body, "打开应用信息", () -> open(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()))));
        addButton(body, "打开电池优化列表", () -> open(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)));
        addButton(body, "查看通知设置", () -> {
            if (Build.VERSION.SDK_INT >= 26) {
                open(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()));
            } else {
                open(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
            }
        });
        paragraph(body, "保持酒馆运行通知开启。若最近任务界面提供锁定应用选项，可以锁定酒馆，减少清理后台时被关闭的机会。长时间运行会增加耗电。停止酒馆可从管理页或运行通知操作。");
        paragraph(body, "聊天、角色卡、世界书和 API 配置保存在本应用的独立目录。卸载前请导出备份。API 调用仍需要联网。");
        addButton(body, "返回酒馆管理器", this::finish);
    }

    @Override protected void onResume() {
        super.onResume();
        if (status == null) return;
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        boolean exempt = pm != null && pm.isIgnoringBatteryOptimizations(getPackageName());
        status.setText("设备：" + Build.MANUFACTURER + " " + Build.MODEL
                + "\nAndroid：" + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")"
                + "\n系统电池优化：" + (exempt ? "已豁免" : "未豁免")
                + "\n支持的 ABI：" + java.util.Arrays.toString(Build.SUPPORTED_ABIS)
                + "\n内存页大小：" + pageSizeLabel());
    }
    private static String pageSizeLabel() {
        try {
            long bytes = android.system.Os.sysconf(android.system.OsConstants._SC_PAGESIZE);
            return bytes > 0 ? (bytes / 1024) + " KB" : "未知";
        } catch (Exception e) { return "未知"; }
    }
    private static String backgroundAdvice() {
        String brand = (Build.MANUFACTURER + " " + Build.BRAND).toLowerCase(java.util.Locale.ROOT);
        if (brand.contains("xiaomi") || brand.contains("redmi") || brand.contains("poco"))
            return "小米 / Redmi / POCO：在应用信息中将省电策略设为无限制；需要后台持续运行时，可允许后台自启动。";
        if (brand.contains("samsung"))
            return "三星：在系统电池设置中将酒馆设为不受限制，并按需从休眠应用名单中移除。";
        if (brand.contains("oppo") || brand.contains("oneplus") || brand.contains("realme"))
            return "OPPO / 一加 / realme：在应用电池管理中允许后台活动；如系统提供自启动开关，可按需开启。";
        if (brand.contains("vivo") || brand.contains("iqoo"))
            return "vivo / iQOO：检查应用的后台耗电管理，并按需开启自启动。";
        if (brand.contains("huawei") || brand.contains("honor"))
            return "华为 / 荣耀（支持 Android APK 的系统）：在应用启动管理中按需允许自启动和后台活动。";
        return "通用 Android：打开应用信息，检查电池用量和后台活动设置。需要持续运行时，选择不受限制或系统提供的同等选项。";
    }
    private void paragraph(LinearLayout body, String value) {
        TextView v = new TextView(this);
        v.setText(value);
        v.setTextSize(15);
        v.setPadding(0, dp(8), 0, dp(8));
        body.addView(v);
    }
    private void addButton(LinearLayout body, String label, Runnable action) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setOnClickListener(v -> action.run());
        body.addView(b, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
    }
    private void open(Intent intent) {
        try { startActivity(intent); }
        catch (Exception e) { Toast.makeText(this, "此系统未提供该设置入口，请手动打开系统设置。", Toast.LENGTH_LONG).show(); }
    }
    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }
}
