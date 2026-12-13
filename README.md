# 小米酒馆 · HyperOS Tavern

基于第三方 ST-Manager v2.0.0 的 ARM64 Android 本地酒馆构建工程。内置 SillyTavern、Node.js、Git、npm，新增中文管理入口和 HyperOS 后台设置。

## 构建与安装

1. 打开本仓库 Actions → Build HyperOS Tavern APK → Run workflow。
2. 构建完成后下载 Artifacts 中的 HyperOS-Tavern-APK，解压获得 APK 和 SHA-256 校验文件。
3. 在小米手机安装 APK，打开酒馆管理器，允许通知，在 HyperOS 应用信息中将省电策略设为无限制，并按需允许后台自启动。
4. 从桌面“酒馆一键启动”进入本地酒馆，首次启动会解压内置程序。

本项目目前是待编译、待真机测试的首版构建工程。默认调试签名仅用于测试；正式升级需要固定签名，卸载前请备份数据。

上游：https://github.com/doomedskull1011/SillyTavernAndroid （v2.0.0）。酒馆：https://github.com/SillyTavern/SillyTavern （AGPL-3.0）。发布改版 APK 前须核实上游包装器授权并遵守捆绑依赖许可证。不要提交个人 API 密钥或角色卡、聊天等数据。
