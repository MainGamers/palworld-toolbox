# 帕鲁工具箱（Palworld Toolbox）

读取本机幻兽帕鲁安装数据，提供配种计算、帕鲁图鉴、物品图鉴、科技浏览和官方地图点位查看。首次使用可手动提取，也可从设置导入本工具导出的缓存。检测到游戏更新后会提示重新提取，仍可浏览上次成功的数据。

## 开发运行

```powershell
cd projects\palworld-toolbox
.\start_dev.bat
```

命令行检测与提取：

```powershell
python palworld_toolbox.py --scan
python palworld_toolbox.py --extract
```

## 测试

```powershell
python -m unittest discover -s tests -v
```

## Windows x64 使用说明

- 桌面界面需要 WebView2。使用已有缓存无需启动提取器。默认数据位于 `%LOCALAPPDATA%\GameMods\PalworldToolbox\data`。
- 本机提取需要 Steam 版游戏文件和 [微软 .NET 10 桌面运行时 x64](https://dotnet.microsoft.com/download/dotnet/10.0)。程序只读取安装数据，不读取玩家存档，不修改游戏文件。
- 首次提取从 [OodleUE](https://github.com/WorkingRobot/OodleUE/releases/tag/2026-06-04-1357) 和 [Zlib-ng.NET](https://github.com/NotOfficer/Zlib-ng.NET/releases/tag/1.0.0) 下载两个压缩组件，校验 SHA-256 后保存在数据目录的 vendor 下。后续命中校验即可离线复用。
- 在可提取的机器上打开「设置 → 导出数据」，把 ZIP 复制到目标机器，选择「设置 → 导入数据」。请只使用自己信任的同版本缓存。导入会替换当前缓存。程序不附带游戏贴图、数据包或玩家存档。
- 命令行支持 `--export-cache 文件.zip`、`--import-cache 文件.zip`。运行 `--check-runtime` 会在独立进程加载组件并挂载空目录，首次也会请求下载。退出码 0 表示通过，2 表示 .NET 不可用，3 表示压缩组件异常，4 表示解析库异常，1 表示其他错误。此检查不覆盖真机 pak 提取。

## 构建与验收

使用 Windows x64 和 Python 3.14。将已核对的 [CUE4Parse](https://github.com/FabianFG/CUE4Parse) 及转换库依赖放在 `palworld_toolbox/vendor/cue4parse/`，或以 `CUE4PARSE_LIB_DIR` 指定目录。默认还会查找构建机的 `%LOCALAPPDATA%\cue4parse\libs`。依赖版本以 `palworld_toolbox/vendor/cue4parse.sha256.json` 为准，共 66 个文件，缺失或不匹配会阻止构建。仓库未存储这些本机二进制文件。

运行 `python build_desktop.py`。成品从内嵌目录加载解析库。发布前需在安装了受支持游戏版本的机器上，指定全新 `PALWORLD_TOOLBOX_DATA_DIR` 执行一次完整提取并检查地图、图标和配种。另需核对第三方组件、映射与素材的再分发许可。

## 设置 → 本地数据

打开运行数据或备份目录，查看各类文件占用的空间。清理缓存保留配置和备份。清除全部本地数据默认保留备份，勾选删除备份后还需单独确认。退出程序时执行，退出前可以取消。仅清理本工具管理的文件，旧版程序旁的原文件会保留。清理缓存保留图鉴。清除全部数据会删除已提取或导入的图鉴，请先导出 ZIP。备份目录之外的 ZIP 不会被清理。
