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
import android.widget.*;
public final class HyperOsActivity extends Activity {
    private TextView status;
    @Override protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        ScrollView scroll = new ScrollView(this);
        LinearLayout body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        int p = dp(20);
        body.setPadding(p,p,p,p);
        scroll.addView(body);
        setContentView(scroll);
        TextView title = new TextView(this);
        title.setText("HyperOS 后台运行");
        title.setTextSize(24);
        body.addView(title);
        status = new TextView(this);
        status.setTextSize(15);
        body.addView(status);
        paragraph(body,"在小米应用信息中，将省电策略设为无限制；如需要持续运行，可允许后台自启动。");
        addButton(body,"打开应用信息", () -> open(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:"+getPackageName()))));
        addButton(body,"打开电池优化列表", () -> open(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)));
        addButton(body,"查看通知设置", () -> {
            if(Build.VERSION.SDK_INT >= 26) open(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE,getPackageName()));
            else open(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,Uri.parse("package:"+getPackageName())));
        });
        paragraph(body,"保持运行通知开启。卸载前请备份聊天、角色卡、世界书和 API 配置。");
        addButton(body,"返回酒馆管理器",this::finish);
    }
    @Override protected void onResume(){
        super.onResume();
        if(status==null)return;
        PowerManager pm=(PowerManager)getSystemService(POWER_SERVICE);
        status.setText("设备："+Build.MANUFACTURER+" "+Build.MODEL+"\nAndroid："+Build.VERSION.RELEASE+"\n系统电池优化："+(pm!=null&&pm.isIgnoringBatteryOptimizations(getPackageName())?"已豁免":"未豁免"));
    }
    private void paragraph(LinearLayout body,String value){TextView v=new TextView(this);v.setText(value);v.setTextSize(15);v.setPadding(0,dp(8),0,dp(8));body.addView(v);}
    private void addButton(LinearLayout body,String label,Runnable action){Button b=new Button(this);b.setText(label);b.setAllCaps(false);b.setOnClickListener(v->action.run());body.addView(b,new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,ViewGroup.LayoutParams.WRAP_CONTENT));}
    private void open(Intent intent){try{startActivity(intent);}catch(Exception e){Toast.makeText(this,"请手动打开系统设置。",Toast.LENGTH_LONG).show();}}
    private int dp(int value){return Math.round(value*getResources().getDisplayMetrics().density);}
}
