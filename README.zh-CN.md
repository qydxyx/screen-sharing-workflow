# Screen Sharing for Alfred

[English](./README.md) | 简体中文

一个专为 macOS 打造的 Alfred Workflow：直接读取系统自带 **屏幕共享（Screen Sharing）** 中已保存的远程桌面机器，按最近使用排序，回车一键直连，并默认跳过「选择屏幕共享类型（标准 / 高性能）」弹窗。

## 功能特性

- **原生读取已保存机器**：自动解析新版 macOS（Sonoma / Sequoia / Tahoe）`~/Library/Containers/com.apple.ScreenSharing/Data/Library/Preferences/com.apple.ScreenSharing.plist` 中的 `connectionsStore` 与 `recentConnectionIDs`，同时兼容 `.vncloc` 文件。
- **按最近连接智能排序**：优先展示最近连过的机器，副标题显示 VNC 地址、显示模式以及上次连接时间。
- **实时筛选与临时直连**：支持按机器名、IP、用户名快速过滤；直接输入未保存的 `IP` 或 `用户名@IP` 也可快速发起直连。
- **默认跳过模式选择弹窗**：通过附带 `?quality=adaptive&numVirtualDisplays=0` 默认以「标准模式」直连，免去每次手动点「继续」；也可在 Alfred 的 **Configure Workflow...** 中随时切回「每次询问」。
- **零外部依赖**：仅使用 macOS 自带的 `/usr/bin/python3` 标准库，开箱即用。

## 安装方法

1. 前往 [Releases](../../releases) 页面下载最新的 `Screen-Sharing.alfredworkflow`。
2. 双击下载的 `.alfredworkflow` 文件导入 Alfred（需 Alfred Powerpack）。
3. *（可选）* 点击 Workflow 右上角 **Configure Workflow...**，可自定义触发关键词（默认 `ss`）和连接模式（默认「标准模式直连」）。
4. *（可选）* 双击画布左侧的 **Hotkey** 节点，可绑定全局快捷键一键唤出列表。

## 使用说明

| 操作 | 触发方式 | 说明 |
| --- | --- | --- |
| 唤出已保存列表 | `ss` | 列出所有已保存的远程桌面，按最近连接排序 |
| 筛选 / 临时直连 | `ss <关键词>` | 按机器名、IP、用户名筛选；输入 IP 或 `用户名@IP` 可直连 |
| 打开远程桌面 | `↩` | 调用系统 Screen Sharing 连接选中机器 |
| 复制 VNC 地址 | `⌘↩` | 复制干净的 `vnc://...` 地址到剪贴板 |
| 打开主窗口 | `⌥↩` | 打开 Screen Sharing 主窗口（便于新增或管理连接） |

## 从源码构建

```bash
python3 build.py
```

`build.py` 会自动运行针对模拟 `com.apple.ScreenSharing.plist` 的自测、生成 `src/icon.png`，并在项目根目录打包出 `Screen-Sharing.alfredworkflow`。

## 开源协议

[MIT](./LICENSE)
