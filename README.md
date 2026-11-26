# Screen Sharing for Alfred

English | [简体中文](./README.zh-CN.md)

An Alfred workflow for macOS that lists your saved **Screen Sharing** remote machines (from macOS Sonoma / Sequoia / Tahoe `connectionsStore` and `.vncloc` files) and connects to them in a single keystroke — without the repetitive *"Choose Screen Sharing Type"* prompt.

## Features

- **Reads Native Saved Connections**: Automatically parses `~/Library/Containers/com.apple.ScreenSharing/Data/Library/Preferences/com.apple.ScreenSharing.plist` (`connectionsStore` and `recentConnectionIDs`) as well as legacy/manual `.vncloc` files.
- **Sorted by Recent Usage**: Surfaces your most recently connected Macs first, displaying the VNC address, display mode, and relative last-connected time.
- **Instant Filtering & Direct Connect**: Filter saved hosts by display name, IP, hostname, or username — or type any unsaved `IP` / `user@host` to connect directly.
- **Skip the Standard / High Performance Prompt**: Defaults to Standard mode (`?quality=adaptive&numVirtualDisplays=0`) so Apple Silicon-to-Apple Silicon connections open immediately without stopping at the connection-type dialog. Configurable in Alfred's **Configure Workflow...** panel.
- **Zero Dependencies**: Uses only macOS built-in `/usr/bin/python3` standard library.

## Installation

1. Download the latest `Screen-Sharing.alfredworkflow` from the [Releases](../../releases) page.
2. Double-click the downloaded `.alfredworkflow` file to import it into Alfred (requires Alfred Powerpack).
3. *(Optional)* Open **Configure Workflow...** in Alfred to customize the trigger keyword (default: `ss`) or switch the connection mode between **Standard (skip prompt)** and **Ask every time**.
4. *(Optional)* Double-click the **Hotkey** trigger on the left of the workflow canvas to bind a global shortcut.

## Usage

| Action | Shortcut | Description |
| --- | --- | --- |
| List saved hosts | `ss` | Lists all saved Screen Sharing machines sorted by recent usage |
| Filter or direct-connect | `ss <query>` | Filters by name, IP, or user; typing an IP or `user@host` offers direct VNC launch |
| Connect | `↩` | Opens the selected remote desktop in macOS Screen Sharing |
| Copy VNC URL | `⌘↩` | Copies the clean `vnc://...` address to the clipboard |
| Open Screen Sharing app | `⌥↩` | Opens the Screen Sharing main window |

## Building from Source

```bash
python3 build.py
```

`build.py` runs the built-in self-tests against a mock `com.apple.ScreenSharing.plist`, generates `src/icon.png`, and packages `Screen-Sharing.alfredworkflow` in the repository root.

## License

[MIT](./LICENSE)
