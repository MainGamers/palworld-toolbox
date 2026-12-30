# 帕鲁工具箱（Palworld Toolbox）

读取本机幻兽帕鲁安装数据，提供配种计算、帕鲁图鉴、物品图鉴、科技浏览和官方地图点位查看。首次使用需要手动提取一次；提取结果会保存在本地，直到下次手动重新提取前都会直接使用这份存档。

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

## 说明

- 需要本机已安装 Steam 版幻兽帕鲁。
- 首次提取依赖 CUE4Parse 与 `Mappings.usmap`。
- 不读取存档，不修改游戏文件。
