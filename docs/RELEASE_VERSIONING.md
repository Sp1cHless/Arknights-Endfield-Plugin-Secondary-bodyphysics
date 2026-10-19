# 发布版本号

`publish_release.bat` 在构建前调用 `tools/prepare_release.py`，同步 Manager 的 Version/AssemblyVersion/FileVersion，以及 Runtime 资源里的版本三段和描述文本。包名与程序内版本使用同一个版本号。

默认行为：

- 已有成功打包记录时，以 `dist/last_version.txt` 为基准递增补丁号。例如 v3.2.0 → v3.2.1。
- 源码已经提前升级到更高版本时，使用该版本。因此失败重试会复用准备好的版本，不会每重试一次就继续递增。
- 没有成功打包记录时，使用源码当前版本。
- 只有 EN/ZH 两个归档都成功，才更新 `last_version.txt`。
- 可传入显式版本，例如 `publish_release.bat v3.3.0`，也支持显式重打同一版本。

版本格式或元数据无效时，准备步骤失败并停止打包。序列化验证检查 Manager 与 Runtime 版本一致，不再写死某个发行版本。

2026-10-19 已将 zipline 修复版源码准备为 v3.2.1。验证通过：9 项版本测试、10 项 ZIP 测试、序列化检查、Runtime 构建和 Manager 自包含发布构建；包括默认递增、失败重试、成功后再次递增、预置大版本、首次发布、显式指定和批处理错误退出。构建产物文件版本核对为 3.2.1.0。未执行正式打包，也未替换游戏中已安装的 DLL。
