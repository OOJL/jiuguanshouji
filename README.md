# Android Tavern · 一键酒馆构建工程

版本 2.0.0-android.4（versionCode 8）

目标：各品牌支持 Android APK 的 ARM64 手机（Android 7.0 / API 24 起为安装门槛），在 APK 内运行真实 SillyTavern 服务，而非连接远程酒馆的网页壳。基于第三方 ST-Manager v2.0.0 的现成 Node.js、Git、npm 和 SillyTavern 1.18.0 打包方案。

## 更新酒馆与残留锁

在管理器点「更新酒馆」并选正式版或开发版。更新、依赖安装和手动修复共用一把互斥锁。更新器会等待实例停止，再检查主仓库 `files/payload/.git/` 下的 `shallow.lock`、`index.lock`、`config.lock`、`HEAD.lock`、`FETCH_HEAD.lock` 和 `packed-refs.lock`。只清理已满两分钟、时间戳有效的普通文件。新锁会显示剩余等待秒数，按提示稍后重试。清理过程不递归，不进入实例、插件目录或插件自己的 Git 仓库。

切换版本前会检查当前 Git 索引与目标版本。若 `data/`、`plugins/`、`public/scripts/extensions/third-party/` 下出现内置占位文件和 `plugins/package.json` 之外的受版本控制文件，更新会停止并显示路径。更新失败不会自动重装。「修复」会重建整个程序目录，可能清除共享插件，请勿用它处理锁冲突。

### 旧调试版无法覆盖安装时

Android 覆盖安装要求签名一致。若手机提示签名冲突，请保留原应用与数据。旧调试版遇到 `shallow.lock: File exists` 时，先保存聊天，停止所有实例，确认更新已经结束。用已授权 USB 调试的电脑连接手机，在 Android 平台工具目录运行以下命令。Windows PowerShell 可将 `adb` 写成 `.\adb.exe`。

```sh
adb shell am force-stop dev.aibo.hyperostavern
adb shell run-as dev.aibo.hyperostavern rm -f files/payload/.git/shallow.lock
```

第一条成功后再执行第二条，期间保持应用关闭。仅移除报错中的单个锁。执行成功后打开原管理器重试更新。若提示 `package not debuggable`，请停止操作，不要卸载或清除应用数据。

## 已编写的修改

- 独立应用 ID `dev.aibo.hyperostavern`，不覆盖原版 ST-Manager。
- 中文管理器主要按钮、状态和初始化提示；其余部分沿用上游 UI。酒馆网页内部语言在酒馆设置中切换。
- 桌面上的“酒馆一键启动”入口直接打开默认实例；补充首次直达入口的初始化调用。
- 新增通用 Android 后台设置界面：显示机型、Android 版本、ABI、内存页大小和电池优化状态；提供标准应用信息、电池优化、通知设置入口，并按厂商给出操作提示。系统仍由用户决定权限。
- 使用独立端口 18000–18005，避免与原版 ST-Manager 默认端口 8000–8005 冲突。
- 禁用 Android 自动应用备份，避免聊天和 API 配置进入系统自动备份；继续使用酒馆自身的手动备份。
- 上游能力：本地服务、WebView、前台服务与通知、多个独立实例、导入酒馆备份、Git 插件管理、npm 修复、在线更新。上游能力尚未在修改后的 APK 上验证。
- 构建脚本固定上游 v2.0.0（发布页所示提交前缀 `66f63d1`），校验 Git LFS 下载文件、APK 内容及签名，生成 SHA-256 校验文件。

## 方法一：GitHub Actions 自动编译（不用本地 Android SDK）

1. 将本 ZIP 解压，在 GitHub 创建一个**私有空仓库**（例如 `Android-Tavern`）。
2. 将解压后的全部内容提交到仓库根目录，包括隐藏目录 `.github/workflows/`。也可通过 GitHub 网页创建 `.github/workflows/build-apk.yml` 并复制本文件内容。不要上传个人 API key、角色卡、聊天、签名密钥。
3. 打开 Actions，选择 `Build Android Tavern APK` → Run workflow → Run workflow。
4. 构建成功后打开该运行的 Artifacts，下载 `Android-Tavern-APK`，解压后得到 APK、SHA256 和 BUILD-INFO。
5. 手机打开 APK 并授权当前安装来源。安装后的桌面有“酒馆一键启动”和“酒馆管理器”两个入口。

默认生成 debug 签名 APK，可供个人测试。GitHub 临时 runner 每次可能使用不同调试签名；不要拿每次随机签名的 APK 覆盖旧版（Android 会拒绝）。先导出数据，或在第一次正式安装前准备固定签名密钥。构建失败可打开 Actions 日志查看原因。上游 Git LFS 限额耗尽也可能阻止构建。

### 可选：固定签名，支持以后覆盖升级

在可信电脑上使用 JDK 的 keytool 生成签名密钥，保管好文件与密码：

```shell
keytool -genkeypair -v -keystore tavern.jks -alias tavern -keyalg RSA -keysize 3072 -validity 10000
```

在仓库 Settings → Secrets and variables → Actions 添加以下 secrets（不要把密钥提交到仓库）：

- `TAVERN_KEYSTORE_B64`：tavern.jks 文件的 Base64 编码（Linux/macOS: `base64 < tavern.jks | tr -d '\n'`；PowerShell: `[Convert]::ToBase64String([IO.File]::ReadAllBytes((Resolve-Path tavern.jks)))`）。
- `TAVERN_STORE_PASSWORD`：密钥库密码。
- `TAVERN_KEY_ALIAS`：例如 `tavern`。
- `TAVERN_KEY_PASSWORD`：密钥密码。

设置四项后，workflow 生成 release 签名 APK。以后构建使用同一签名，并递增 versionCode。不要分享签名密钥。

## 方法二：电脑本地构建

需要 Python 3.11+、JDK 17、Git、Git LFS、Android SDK Platform 34 和 Build Tools 34.0.0。设置 ANDROID_HOME（或 ANDROID_SDK_ROOT）。Windows 可用 PowerShell：

```powershell
python scripts/build.py
```

Linux/macOS：

```shell
bash build.sh
```

输出位于 `dist/`。脚本会下载上游完整源码和二进制资源，在 `work/upstream/` 生成修改后的项目。若要重新构建，将旧 `work/upstream/` 移走或删除；不会删除其他项目或手机数据。

可选 release 签名：设置 `TAVERN_KEYSTORE`（本地密钥库路径）、`TAVERN_STORE_PASSWORD`、`TAVERN_KEY_ALIAS`、`TAVERN_KEY_PASSWORD` 环境变量。其余签名规则同上。

## Android 安装后设置

1. 允许从当前浏览器/文件管理器安装未知应用；仅授权可信来源。
2. 打开酒馆管理器 → Android 后台与兼容设置 → 打开应用信息。在系统提供的省电设置中选择“无限制”或同等选项。
3. 如需要长期后台运行，可在系统的后台自启动设置中允许该应用。菜单因机型、地区和系统版本而异。允许通知并保留后台运行通知。
4. 从桌面“酒馆一键启动”启动默认实例，首次需要解压内置文件。建议至少留 1 GB 可用空间，备份较多时预留更多。
5. 在酒馆内选择中文，填写你自己的模型 API 地址和密钥；角色卡、世界书、预设与聊天数据可按酒馆的方式导入。不要把 Catbox hash、API key 或私人数据放进源码。
6. 不使用时从管理器或通知停止服务。卸载之前先备份；卸载会删除应用私有数据。

## 验证与已知边界

测试使用 JDK 17 及 Git，覆盖补丁接入、并发互斥、锁文件保护、插件路径冲突和本地浅拉取失败后的恢复。运行 `python -m unittest discover -s tests -v`。

前版 hyperos.2 已通过 GitHub Actions 编译、补丁回归测试和 APK 签名校验。android.3 保留包名、端口和存储结构，新增通用 Android 设备诊断。当前仅包含 ARM64 原生运行时，32 位 ARM、x86 设备以及不支持 Android APK 的纯 HarmonyOS NEXT 不在支持范围内。Android 7.0 是 Manifest 安装下限，实际运行仍取决于原生运行时和系统 WebView。16 KB 内存页兼容性尚未验证，可能需要重新编译原生组件。各厂商后台保活和真机运行仍需实测。覆盖升级必须使用相同签名。

## 来源及许可

- Android 包装项目：<https://github.com/doomedskull1011/SillyTavernAndroid>（v2.0.0，<https://github.com/doomedskull1011/SillyTavernAndroid/releases/tag/v2.0.0>）。
- SillyTavern：<https://github.com/SillyTavern/SillyTavern>，AGPL-3.0。
- 本 ZIP 仅包含原创覆盖层、构建脚本和测试，并不复制上游 APK、Node.js 二进制或完整上游源码。构建时从原仓库获取，保留其许可和版权文件。原创覆盖层按 AGPL-3.0-or-later 提供。上游 Android 包装代码的独立授权条款需在公开分发改版 APK 前确认；分发时也需满足 SillyTavern 及捆绑依赖的许可与对应源码提供义务。
