# 本地原件归档

[English](local-archive.md) · [首页](../README.zh-CN.md)

在仓库根目录使用 Python 3.11 及以上版本，行情测试需要 IANA 时区数据。实现放在 `src/quant_alternative_data`，测试放在 `tests`。审计入口见[命令对照表](layout.zh-CN.md)。

在当前进程设置 CONFIG_ROOT，或为归档命令附加 `--workspace`，指定 `CONFIG_ROOT/shared/workspace.toml` 的绝对路径。环境变量优先于 [roots] 中的 DATA_ROOT 和 CONFIG_ROOT。把[示例](../config/archive.example.toml)复制到 `CONFIG_ROOT/projects/quant-fundamental-research/archive.toml`，按本机情况修改。project 填仓库相对 CODE_ROOT 的路径：新标识可用 `quant-fundamental-research` 或 `quant/quant-fundamental-research`，旧标识 `quant-alternative-data` 或 `quant/quant-alternative-data` 仍可用。归档程序在 DATA_ROOT 下使用相同的相对路径。原件、复核表和任务输出保存在仓库外。其他项目可以直接读取公开摘要。

程序默认读取 `CONFIG_ROOT/projects/quant-fundamental-research/archive.toml`，仅当这个新文件不存在时，才读取已有的 `CONFIG_ROOT/projects/quant-alternative-data/archive.toml`。程序不会隐式创建目录或迁移文件。显式传入 `--config` 时始终优先于以上两个默认位置。切换时请主动新建新配置；如果独立数据盘也要换位置，需单独安排。两个文件同时存在时只读新文件，因此应保留单一配置来源，并另行更新显式路径和服务参数。旧 project 标识保持兼容。

接入独立数据盘时，在本机归档配置中把 `project_root` 设为已存在的绝对目录，末级目录名为 `quant-fundamental-research`，或沿用旧的 `quant-alternative-data`，使用仓库外的真实路径。`quant/` 前缀只用于 project，不用于该末级目录名。仍需保留 project。该设置只覆盖本项目的数据位置。目录不可用时命令会报错，不回退到系统盘。用 `python -m src.quant_alternative_data archive path` 取得实际目录，供采集命令和任务输出使用。

本地读取中断后，先确认设备稳定，再用原先核准的清单[手动核对指定范围](java-audit.zh-CN.md#中断后怎样只查一段)。分段结果只覆盖列明的记录。

development 指向[登记表](../artifacts/studies/filings.csv)中 100 份开发年报，文件名取网址末段并转为小写。batch 指向独立采集批次。使用可信的 UTF-8 JSON 清单，files 数组不能为空，每条包含批次内唯一的相对路径 path 和小写 sha256。只核验清单列出的文件。来源记录与原件放在一起，另记实际取得时间。指纹相符无法证明历史时点可得。

```sh
python3 -B -m unittest
python3 -B -m src.quant_alternative_data archive path
python3 -B -m src.quant_alternative_data archive plan --set development
python3 -B -m src.quant_alternative_data archive verify --set batch
python3 -B -m src.quant_alternative_data archive verify --set all
python3 -B -m src.quant_alternative_data archive fetch --set development
```

只有最后一条命令会联网。手动执行，同一目录同时只允许一个下载进程。程序跳过已核实的年报，遇到已有原件不符时停止。服务器支持时可断点续传，文件系统需支持硬链接。下载后校验失败的内容单独保留。plan 列出缺口，verify 遇到缺失或不符返回失败，两者都不会下载采集批次。

发布研究进展时，同步更新双语待办和 [Pages](index.html) 的两种语言，检查样本范围、来源链接和结论限制。独立复核完成前，分开列示开发样本和留出样本。
