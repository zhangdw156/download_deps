# 📦 Smart Dependency Downloader

> 基于 `uv` 的智能离线包下载工具，专为解决跨平台下载时的“二进制/源码”混合依赖死锁问题而生。

## 📖 简介 (Introduction)

在为离线服务器（如内网 Linux 环境）准备 Python 依赖包时，我们经常使用 `pip download` 配合 `--platform` 参数。然而，官方 `pip` 存在一个严重的痛点：

- **痛点**：当你指定 `--platform`（如 `manylinux_2_28_x86_64`）并开启 `--only-binary=:all:` 时，如果依赖树中**只要有一个包**没有提供预编译的 Wheel（只有源码包），`pip` 会立即报错并停止所有下载。
- **本工具的方案**：它充当一个智能代理，自动检测下载队列。当遇到“只有源码”的包时，自动将其隔离，单独使用源码方式下载，同时确保其余 99% 的包依然下载为适配目标平台的 Wheel。

## ✨ 核心特性 (Features)

- **🚀 智能容错**：自动捕获 `pip` 的 "No matching distribution" 错误，识别出导致失败的特定包。
- **🔄 自动分流**：
  - **Binary Queue**: 有 Wheel 的包，强制下载目标平台的二进制文件。
  - **Source Queue**: 无 Wheel 的包，自动切换策略下载 `.tar.gz` 源码包。
- **⚡ 极速引擎**：底层基于 Astral 的 `uv` 工具，利用其临时环境隔离特性，不污染本地开发环境。
- **🌐 跨平台支持**：支持在 Windows/macOS 上为 Linux 服务器下载依赖。

## 🛠️ 前置要求 (Prerequisites)

在使用此脚本之前，请确保你的环境中安装了 Python 3 和 `uv`。

```shell
# 安装 uv (如果尚未安装)
pip install uv
# 或者
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## 🚀 快速开始 (Usage)

将 `download_deps.py` 放在你的项目根目录，然后运行：

### 基础用法

默认下载适配 `manylinux_2_28_x86_64` (Linux) 和 `Python 3.12` 的包：

```shell
python download_deps.py -r requirements.txt -d ./local_wheels
```

### 自定义参数

如果你需要为不同的环境下载：

```shell
python download_deps.py \
    -r requirements.txt \
    -d ./offline_packages \
    -p manylinux_2_17_x86_64 \
    -v 3.10
```

## ⚙️ 参数说明 (Arguments)

| **参数**         | **缩写** | **描述**                                               | **默认值**              |
| ---------------- | -------- | ------------------------------------------------------ | ----------------------- |
| `--requirements` | `-r`     | 依赖文件路径 (requirements.txt)                        | **必填**                |
| `--dest`         | `-d`     | 下载产物的输出目录                                     | **必填**                |
| `--platform`     | `-p`     | 目标平台标签 (如 `win_amd64`, `manylinux_2_28_x86_64`) | `manylinux_2_28_x86_64` |
| `--python`       | `-v`     | 目标 Python 版本                                       | `3.12`                  |

## 🧠 工作原理 (How it Works)

脚本执行逻辑如下：

1. **尝试全量下载**：将所有依赖视为二进制包，尝试批量下载。
2. **捕获异常**：如果 `pip` 报错（例如 `antlr4` 没有 wheel），脚本捕获错误日志。
3. **提取隔离**：从日志中解析出“刺头”包的名称，将其从批量队列中移除，加入“源码等待队列”。
4. **递归重试**：重复步骤 1，直到剩余的二进制队列全部下载成功。
5. **源码补全**：最后，对“源码等待队列”中的包解除平台限制，下载通用的 Source Distribution (`.tar.gz`)。

------

## 📂 产物用途 (Installation)

下载完成后，将生成的目录（例如 `./local_wheels`）打包发送到离线服务器。

在**离线服务器**上安装：

```shell
pip install --no-index --find-links=./local_wheels -r requirements.txt
```

------

Made with ❤️ for DevOps & Offline Environments.
