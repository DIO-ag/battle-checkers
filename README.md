# 战斗跳棋

一款使用 Python、Tkinter、Pygame 和 Pillow 开发的桌面策略小游戏。玩家操控红方，与蓝方 AI 在六角棋盘上进行移动、射击和血量对抗。

项目已将源码和运行所需的图片、动图、音乐、音效整理到同一个仓库中，不再依赖原作者的 `D:` 盘或本机绝对路径。

## 功能

- 动态背景、加载动画、背景音乐和按钮音效
- 红方玩家对战蓝方 AI
- 移动范围、落点占用和每回合移动次数限制
- 鼠标右键瞄准射击、子弹飞行、碰撞伤害、血量显示和胜负判定
- 没有可用音频设备时自动静音运行，不影响游戏
- 中文字体按系统已安装字体选择，并提供默认字体回退

## 项目结构

```text
.
├── main.py                 # 程序入口：开始界面和游戏逻辑
├── assets/                 # 随程序分发的全部运行素材
│   ├── animations/
│   ├── bg_images/
│   ├── icons/
│   ├── mp3/
│   └── sfx/
├── tests/                  # 自动化冒烟测试
├── requirements.txt        # Python 依赖
├── .github/workflows/ci.yml
└── *.docx / *.pptx         # 原项目的设计与需求文档
```

`.venv`、`.idea` 和 Python 缓存是每台电脑自己的本地文件，已被 `.gitignore` 排除，不会上传到 GitHub。

## 环境要求

- 带桌面图形环境的 Windows、macOS 或 Linux
- Python 3.10 或更高版本（开发环境为 Python 3.12）
- Python 自带的 Tkinter
- [requirements.txt](requirements.txt) 中的依赖：Pygame 2.5.2+、Pillow 10+

Windows 和 macOS 的 Python 官方安装包通常已包含 Tkinter。Ubuntu/Debian 如果缺少 Tkinter，请先执行：

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-tk
```

如果系统没有中文字体，游戏仍可运行；安装任意简体中文字体（如 Noto Sans CJK）后中文显示会更完整。云服务器或 CI 容器通常没有显示器，请在本机桌面环境中运行游戏。

## 安装与运行

先获取代码（可以直接下载仓库 ZIP，或使用 `git clone`），再在项目根目录创建**这台电脑自己的**虚拟环境并安装依赖。

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

也可以使用 Python 启动器，把第一行换成 `py -3.12 -m venv .venv`。

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

不需要激活虚拟环境也可以直接运行 `.venv/bin/python main.py`（Windows 为 `.venv\Scripts\python.exe main.py`）。程序会以 `main.py` 所在目录为基准定位 `assets/`，因此从任何工作目录启动都可以。

## 操作说明

1. 启动后等待开始界面出现，点击中间的开始按钮。加载动画结束后进入游戏。
2. 红方先手。左键点击自己的红色棋子将其选中。
3. 左键点击附近的合法空位完成移动；每回合可移动一次，最远 80 像素，不能落到已占用的位置。
4. 选中棋子后，右键点击棋盘可让该棋子朝鼠标方向发射一次。子弹会按回合推进并造成伤害，双方棋子各有 3 点生命值。
5. 移动完成后按空格键结束红方回合，蓝方 AI 会自动移动并射击，随后回到红方回合。
6. 任意一方棋子生命值归零后，另一方获胜。

## 测试

测试使用 Python 内置的 `unittest`，通过 SDL 的无窗口、无声音驱动进行自动化验证，不会弹出游戏窗口，也不会播放声音。

```bash
python -m unittest discover -s tests -v
```

GitHub Actions 会在 Ubuntu、Windows、macOS 和 Python 3.10、3.12 上执行同一套测试。

## 发布到 GitHub

先在 GitHub 网站创建一个空仓库（不要勾选自动生成 README、`.gitignore` 或 License），然后在项目根目录执行：

```bash
git init -b main
git add .
git commit -m "Initial commit: portable battle checkers"
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main
```

之后其他人克隆仓库，按上面的“安装与运行”操作即可。每次推送后可以在仓库的 **Actions** 页面查看三个系统的测试结果。

## 素材说明

`assets/` 中的图片、GIF、音乐和音效来自原程序，已随源码一并整理和校验。如果要把仓库设为公开，请先确认你拥有公开和再分发这些素材的权利。
