# MoHIF 论文数据集

本目录存放论文配套的 **MoHIF 论文数据集（2026-12-19 修订版）**。

## 内容

- 24 组十帧图像：R01–R12（12 组真实场景，用于增益选择与方法对比）、E01–E06（6 组真实场景，用于跨视频外部验证）、S01–S06（6 组合成场景，含清晰参考图 `gt.png`）。
- 共 325 个文件：324 张 PNG 图像 + `00_数据集说明.txt`（含各组含义、参考帧约定、合成参数与原始数据对应关系）。
- 原始压缩包大小：296,296,940 字节（约 282.57 MiB）；解压后约 285.52 MiB。

## 为什么是分卷

GitHub 网页普通文件上传上限为 25 MB/文件，而数据集压缩包约 283 MB。因此将**同一个标准 zip 压缩包**按字节顺序切成了 13 个连续分卷：

```text
MoHIF_dataset_20261219_rev.zip.001
MoHIF_dataset_20261219_rev.zip.002
...
MoHIF_dataset_20261219_rev.zip.013
```

各分卷不能单独解压；请使用下面的任一方式合并/解压。完整压缩包的 SHA-256 为：

```text
f230259843bffbc43310057d0982fb96e77dd2ab1956aa44f862d2440cd8bfb2
```

## 方式一：合并为标准 zip（Windows，推荐）

把 13 个分卷下载到同一个文件夹，双击运行 `join_dataset.ps1`（或在 PowerShell 中执行）：

```powershell
powershell -ExecutionPolicy Bypass -File .\join_dataset.ps1
```

脚本会在同目录生成 `MoHIF_dataset_20261219_rev.zip` 并自动校验 SHA-256；生成的 zip 用 Windows 资源管理器或任意解压软件解压即可。手工合并时务必按 `001` 至 `013` 的顺序连接；直接运行 PowerShell 脚本最省事。

手工合并（cmd）：

```bat
copy /b MoHIF_dataset_20261219_rev.zip.001+MoHIF_dataset_20261219_rev.zip.002+MoHIF_dataset_20261219_rev.zip.003+MoHIF_dataset_20261219_rev.zip.004+MoHIF_dataset_20261219_rev.zip.005+MoHIF_dataset_20261219_rev.zip.006+MoHIF_dataset_20261219_rev.zip.007+MoHIF_dataset_20261219_rev.zip.008+MoHIF_dataset_20261219_rev.zip.009+MoHIF_dataset_20261219_rev.zip.010+MoHIF_dataset_20261219_rev.zip.011+MoHIF_dataset_20261219_rev.zip.012+MoHIF_dataset_20261219_rev.zip.013 MoHIF_dataset_20261219_rev_full.zip
```

（Windows 单条命令长度有限，若上面一行不方便，直接运行脚本即可。）

## 方式二：7-Zip（跨平台）

安装 7-Zip 后，让 13 个分卷保持在同一目录且文件名不变，对 `MoHIF_dataset_20261219_rev.zip.001` 执行“提取到当前文件夹”；7-Zip 会自动读取全部 13 个分卷，先得到原始 zip，再解压该 zip 即得到 `MoHIF_论文数据集_20261219/`。

## 数据使用说明

请先阅读压缩包内的 `MoHIF_论文数据集_20261219/00_数据集说明.txt`。特别提醒：R/E 组的对齐栈首帧为 `stack_f000.png`，S 组为 `f000.png`；S 组的 `input.png` 仅作历史文件保留，**不是清晰参考**，清晰参考只有 `gt.png`。
