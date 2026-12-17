<p align="center">
    <img src="./docs/icon.png" alt="LOLauncher logo" width="320px">
</p>

<div align="center">

![Windows Version](https://img.shields.io/badge/WinOS_Version-10%2B-green?logo=windows)
[![GitHub License](https://img.shields.io/github/license/leclerc04/LoLQuickChat)](./LICENSE)

</div>

# LoLQuickChat · 英雄联盟一键喊话

在 Windows 上按住 **Esc 下方的 `~` 键**查看预设，按主键盘 **`1` 到 `9`** 发送对应消息，松开 `~` 收起面板。无需按 Shift。

例如，把以下内容写进 `quick_chat.txt`，按住 `~` 后按 `2` 就会发送“等我到再开”。继续按 `4` 可以再发一句“先撤退”。

```text
中路消失
等我到再开
准备小龙
先撤退
```

> [!IMPORTANT]
>
> 1. 请将游戏窗口模式设置为**无边框全屏**。
> 2. 使用`一键喊话`前请确保聊天框处于**关闭**状态。
> 3. 开启`一键喊话`后建议先开一局自定义或训练模式测试一下。
>
> 详细信息请参考 [一键喊话功能的注意事项](./docs/notes_on_quick_chat.md)。

## 安装并运行

1. 打开本仓库的 [Windows 构建记录](https://github.com/leclerc04/LoLQuickChat/actions/workflows/build-windows.yml)，选择一次成功的构建。
2. 登录 GitHub，在页面下方的 Artifacts 下载 `LOLauncher-windows-x64`。解压下载的文件和里面的 `LOLauncher.zip`。
3. 运行 `LOLauncher.exe`。程序会申请管理员权限，以便向同样以管理员身份运行的游戏发送按键。

## 使用说明

1. 运行 `LOLauncher.exe`，主窗口只显示“一键喊话设置”。
2. 打开“一键喊话”开关，并选择快捷键。
3. 点击“设置喊话内容”，编辑 `quick_chat.txt`，一行一条消息，以 `#` 开头的行会被忽略。
4. 启动英雄联盟并进入对局，确保聊天框处于关闭状态。
5. 在对局窗口中按住快捷键，按 `1`、`2`、`3`、`4` 分别发送前四条有效消息。可用到 `9`，也可以用鼠标点击列表。长按同一个数字只发送一次，再次按下才会重新发送。
6. 松开快捷键或按 `Esc` 收起列表。下次按住时会重新读取预设。游戏不在前台时只预览，不会发送消息。

关闭主窗口会最小化到系统托盘；可以通过托盘菜单显示窗口、开关一键喊话或完全退出。

## 配置文件

首次运行后会在 `C:\Users\<你的用户名>\.lolauncher` 下生成：

- `config.json`：仅保存一键喊话相关的配置。
- `quick_chat.txt`：喊话内容，一行一条。
- `gui_config.json`：窗口位置、尺寸和主题。

## 开发与构建

本项目使用 [uv](https://docs.astral.sh/uv/) 管理 Python 依赖，并限制使用 Python 3.11。

```powershell
uv python install 3.11
uv sync
uv run python src/main.py
```

构建发布包（需要在 Windows 上执行）：

```powershell
.\build.ps1
```

构建调试版本：

```powershell
.\build.ps1 -Dev
```

也可以在 GitHub 仓库的 **Actions → Build Windows package** 中手动运行工作流，下载构建好的 `LOLauncher.zip`。

## 声明

本程序只用于通过游戏聊天框发送预先配置的文本，不修改游戏文件，也不影响游戏机制。请遵守游戏服务条款，文明游戏。

## 许可

本项目基于原 LOLauncher 项目修改，遵循 [GPL-3.0](./LICENSE) 许可证。

原作者：Chenglong Ma（[GitHub](https://github.com/ChenglongMa/LOLauncher)）
