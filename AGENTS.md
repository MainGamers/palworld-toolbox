# palworld-toolbox

**帕鲁工具箱（Palworld Toolbox）**：读取本机幻兽帕鲁安装数据，提供配种、帕鲁图鉴、物品图鉴、科技与地图查看。首次提取由用户手动触发，之后复用本地存档。

## 入口

- `dist/PalworldToolbox-<版本号>.exe`：独立桌面窗口程序（当前初始版本 `0.0.1`）
- `start_dev.bat`：始终用 Python 源码启动
- `start_toolbox.bat`：优先启动已打包 exe
- `python palworld_toolbox.py --scan`：检测本机游戏
- `python palworld_toolbox.py --extract`：从本机 pak 提取目录数据

## 约束

- 只读游戏安装目录与 pak，不读存档，不改游戏文件。
- 提取缓存写到 `data/`，禁止把 pak、地图贴图、帕鲁头像或完整解包文本提交进仓库。打包 exe 运行时默认隔离写入 `%LOCALAPPDATA%\GameMods\PalworldToolbox\data\`（启动时无损迁移旧版 exe 同级缓存与配置，支持 `.portable` 便携模式与 `PALWORLD_TOOLBOX_DATA_DIR` 覆盖）。
- 界面参考 `D:\Code\MGs\web\app\pages\games\palworld\tools` 的配种工具与地图工具。
- 完整支持简体中文、日语、英语。
- 版本号初始为 `0.0.1`，定义在 `palworld_toolbox/__init__.py`。
- 打包优先使用项目内 `logo/app.ico`（兼容上级工作区 `logo/app.ico`）。
