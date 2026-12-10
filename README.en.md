# Flutter_Scaffold

> 🌐 **Language:** English | [中文](README.md)

<div align="center">
  <img src="https://img.shields.io/badge/Flutter_Scaffold-v1.2.0-blue?style=for-the-badge&logo=flutter" alt="Flutter Scaffold">
  <br>
  <a href="https://github.com/CodeVoyagerKingsley/Flutter_Scaffold_src/actions/workflows/ci.yml"><img src="https://github.com/CodeVoyagerKingsley/Flutter_Scaffold_src/actions/workflows/ci.yml/badge.svg" alt="CI Build Passing"></a>
  <img src="https://img.shields.io/badge/Python-3.8%2B-green?style=for-the-badge&logo=python" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="License">
  <br>
  <img src="https://img.shields.io/github/actions/workflow/status/CodeVoyagerKingsley/Flutter_Scaffold_src/smoke.yml?branch=master&label=Smoke%20Test%20-%20Ubuntu&logo=ubuntu&labelColor=E95420&color=success" alt="Smoke Test - Ubuntu">
  <img src="https://img.shields.io/github/actions/workflow/status/CodeVoyagerKingsley/Flutter_Scaffold_src/smoke.yml?branch=master&label=Smoke%20Test%20-%20Windows&logo=windows&labelColor=0078D6&color=success" alt="Smoke Test - Windows">
  <img src="https://img.shields.io/github/actions/workflow/status/CodeVoyagerKingsley/Flutter_Scaffold_src/smoke.yml?branch=master&label=Smoke%20Test%20-%20macOS&logo=apple&labelColor=999999&color=success" alt="Smoke Test - macOS">
</div>

**Flutter Scaffolding Generator** - From zero to a runnable MVVM project, all in one go

## ✨ Features

- 🚀 **One-click generation** - Interactive wizard + CLI direct mode
- 🏗️ **Standard MVVM architecture** - Production-grade architecture refined from MVVM practice
- 🎨 **Rich CLI experience** - Gradient banner, interactive menus, progress bars, table output
- 🔧 **Dual entry points** - `create`/`patch`/`verify`/`doctor` subcommands
- 📦 **Templated architecture** - Supports multiple templates, modular selection, custom template extension
- 🌐 **Multi-language support** - Chinese/English UI, persistent config, instant menu switching
- 🌐 **Network probing & fallback** - Three-layer probe before creation (official → CN mirrors) with failure attribution and 10-min cache
- 📦 **pub get error parsing** - Structured detection of network/version-solving/dependency errors with actionable suggestions
- 🩺 **Enhanced diagnostics** - `doctor --network` network diagnostics and `--deep-scan` deep scan (system-level toolchain)

## 🚀 Quick Start

### Installation

```bash
# Install from source (development mode)
cd Flutter_Scaffold_src
pip install -e .

# Or run source directly (bypass old entry point in Scripts/)
python -m flutter_scaffold

# Available commands after install:
flutter_scaffold  # Main command
fsc               # Short alias
fsc_docs          # API docs query tool
```

### Usage

```bash
# Interactive creation (recommended for beginners)
flutter_scaffold
# or
fsc

# Non-interactive creation (suitable for CI/CD)
flutter_scaffold create \
  --name my_app \
  --org com.mycompany \
  --platforms windows,linux,macos,web \
  --template base_mvvm \
  --auto-deps \
  --verify-analyze

# Modify existing project
flutter_scaffold patch \
  --project ./my_app \
  --icon ./assets/new_icon.png \
  --uac-level requireAdministrator \
  --add-deps flutter_background_service

# Acceptance check
flutter_scaffold verify --project ./my_app --strict

# Environment doctor
flutter_scaffold doctor --verbose
flutter_scaffold doctor --network    # Network diagnostics (3-layer probe + attribution + advice)
flutter_scaffold doctor --deep-scan  # Deep scan (admin required, system-level tools)

# API docs query
fsc_docs flutter_scaffold.cli.dispatcher._show_full_help
fsc_docs flutter_scaffold.commands.doctor.DoctorCommand execute
```

## 🎯 Interactive Demo

```
$ flutter_scaffold

╭──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╮
│                                                                                                                      │
│                                              ███████╗ ███████╗  ██████╗                                              │
│                                              ██╔════╝ ██╔════╝ ██╔════╝                                              │
│                                              █████╗   ███████╗ ██║                                                   │
│                                              ██╔══╝   ╚════██║ ██║                                                   │
│                                              ██║      ███████║ ╚██████╗                                              │
│                                              ╚═╝      ╚══════╝  ╚═════╝                                              │
│                           flutter_scaffold v1.1.0 | by Kingsley|Kaixin9611 | Python 3.13.3                           │
│                                                                                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯

┌──────────────────────────────────────────────┐
│  Select operation mode                       │
├──────────────────────────────────────────────┤
│  1. 🚀 Create new project (create)           │
│  2. 🔧 Modify existing project (patch)       │
│  3. ✅ Acceptance check (verify)             │
│  4. 🩺 Environment doctor (doctor)           │
│  5. ❓ View help (help)                       │
│  6. 🌐 Language / 语言                        │
│  7. 🚪 Exit                                   │
└──────────────────────────────────────────────┘

# Select 6 → Language submenu
┌──────────────────────────────────────────────┐
│  Select Language / 请选择语言                │
├──────────────────────────────────────────────┤
│  1. 🇨🇳 Chinese (Simplified)                 │
│  2. 🇺🇸 English                              │
│  3. Back                                     │
└──────────────────────────────────────────────┘
```

> **Language Persistence**: Changes take effect immediately, saved to `~/.flutter_scaffold/config.yaml`, auto-restored on restart.

## 🏗️ Generated Project Structure

The scaffolding tool generates a standard MVVM project based on the `base_mvvm` template:

```
my_app/
├── lib/
│   ├── main.dart                              # App entry point
│   ├── core/                                  # Core layer
│   │   ├── constants/                         # Constants (colors, themes, icons)
│   │   ├── utils/                             # Utility classes
│   │   └── widgets/                           # Common widgets
│   ├── models/                                # Data models
│   ├── viewmodels/                            # View models
│   ├── views/                                 # View layer
│   └── packages/                              # Reusable folder components
├── Spec/                                      # Documentation system
│   ├── 00-INDEX.md                            # Project index
│   ├── 01-STATE.md                            # Single source of truth
│   ├── 02-DECISIONS.md                        # Architecture decision records
│   ├── 03-NEVER-RETRY.md                      # Anti-pattern blacklist
│   ├── AI_SESSION_BOOTSTRAP.md                # AI session bootstrap
│   ├── plans/                                 # Project plans
│   └── log/                                   # Daily logs
├── windows/                                   # Windows native layer
│   └── runner/
│       ├── Runner.rc                          # Version resources
│       ├── runner.exe.manifest                # UAC configuration
│       └── CMakeLists.txt                     # CMake configuration
├── pubspec.yaml
├── .analysis_options.yaml
└── README.md
```

## 🎨 Core Technology Stack

| Layer | Selection | Key Constraints |
|-------|-----------|-----------------|
| UI Framework | `CupertinoApp` | Follows Cupertino design guidelines |
| State Management | `Provider` + `ChangeNotifier` | Recommended ViewModel layering |
| Icons/SVG | `flutter_svg` | Generic SVG icon support |
| Window Control | `window_manager` | Cross-platform window behavior control |
| Fonts | System default fonts | No special font dependencies |

## 🌐 Language System

- **Persistent Config**: `~/.flutter_scaffold/config.yaml` stores `language: zh|en`
- **Runtime Switching**: Interactive menu item 6 for instant switching, no restart needed
- **Coverage**: Interactive menus, Doctor command, help text, table columns, status labels, debug info, print prefixes
- **CLI Help Limitation**: `flutter_scaffold --help` is statically generated; only interactive menu supports dynamic switching

## 📦 Built-in Templates

| Template | Description | Use Case | Status |
|----------|-------------|----------|--------|
| `base_mvvm` | **Default** - General MVVM architecture template | Enterprise apps, admin panels, general tools | ✅ Available |
| `clean_architecture` | Clean architecture - Layered decoupling, dependency inversion | Enterprise apps, team collaboration | ✅ Available |
| `minimal_counter` | Minimal counter - Core scaffolding only | Learning, prototyping, micro tools | ✅ Available |

## 🔧 Custom Templates

```bash
# Create custom template
flutter_scaffold create --template ./my_custom_template.yaml

# Template structure
my_template/
├── manifest.yaml          # Metadata
├── structure.yaml         # Directory tree
├── pubspec_deps.yaml      # Dependency list
├── skel/                  # Skeleton files (with {{project_name}} placeholders)
│   ├── lib/
│   ├── test/
│   └── windows/
└── modules.yaml           # Module definitions
```

## 🛠️ Development Guide

### Environment Requirements
- Python 3.8+
- Flutter SDK 3.50+
- Dart 3.14+
- Windows 10/11 (development) / Linux / macOS (awaiting real device testing)

### Dependency Installation
```bash
pip install -r requirements.txt
# or
pip install -e ".[dev]"
```

### Code Standards
```bash
# Format
black src/
ruff check src/

# Type checking
mypy src/

# Tests
pytest tests/
```

## 📚 Documentation System (Spec/)

This tool itself follows the Spec specification it generates for projects. All documentation is archived under `Spec/`:

```
Spec/
├── 00-INDEX.md            # Project index (get the full picture in 30 seconds)
├── 01-STATE.md            # Single source of truth (architecture, modules, key files, known issues)
├── 02-DECISIONS.md        # Architecture Decision Records (modular layout, flutter.bat full path, encoding, etc.)
├── 03-NEVER-RETRY.md      # Anti-pattern blacklist (P0~P3, prohibit single-file version, prohibit relying on system PATH, etc.)
├── AI_SESSION_BOOTSTRAP.md # AI session bootstrap (meta-process, must-read for handover)
├── plans/                 # Project plans (append-only new builds)
└── log/                   # Daily logs (append-only, no edits)
```

Quick links:
- Handover → [`Spec/AI_SESSION_BOOTSTRAP.md`](Spec/AI_SESSION_BOOTSTRAP.md)
- Current state → [`Spec/01-STATE.md`](Spec/01-STATE.md)
- Design decisions → [`Spec/02-DECISIONS.md`](Spec/02-DECISIONS.md)
- Prohibitions → [`Spec/03-NEVER-RETRY.md`](Spec/03-NEVER-RETRY.md)

## 🙏 Acknowledgments

This project stands on the shoulders of giants. Special thanks to:

- **[Rich](https://github.com/Textualize/rich)** (MIT) — Beautiful terminal rendering, tables, progress bars
- **[InquirerPy](https://github.com/kazhala/InquirerPy)** (MIT) — Interactive CLI prompts
- **[Pillow](https://python-pillow.org/)** (MIT-CMU) — Image processing for icon generation
- **[cfonts](https://github.com/frostming/python-cfonts)** (MIT) — Sexy console fonts
- **[Pygments](https://pygments.org/)** (BSD-2-Clause) — Syntax highlighting
- **[PyYAML](https://pyyaml.org/)** (MIT) — Configuration parsing
- All transitive dependencies — Building blocks of this project

All dependencies are under permissive licenses compatible with MIT.

## 🤝 Contributing Guide

1. Fork this repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 🧪 Running Tests

```bash
# Run fast tests (exclude slow tests)
py -m pytest tests/ -m "not slow" -v
```

> Slow tests (e.g., Flutter create smoke test) are marked with `@pytest.mark.slow`; run separately with `pytest -m slow -v`.

---

## ⚠️ CLI --help Static Text Limitation (Important)

> **NEVER-015 / NEVER-020**: `argparse.ArgumentParser` generates static help text at module import time, cannot switch language at runtime.

### Technical Reason
- `argparse.ArgumentParser` parses all `add_argument(help=...)` strings at creation time (module import)
- Help text is statically generated when parser is built, cannot be dynamically replaced
- Even after switching language config, `flutter_scaffold --help` output remains in build-time language

### Impact Scope

| Feature | Language Switch Support |
|---------|------------------------|
| Interactive Menu (`flutter_scaffold` no args) | ✅ Fully Supported |
| Subcommand Help (`flutter_scaffold create --help`) | ✅ Typer Dynamic Generation |
| **Main Help (`flutter_scaffold --help`)** | **❌ Static English/Chinese** |

### Correct Practice
1. **Accept Limitation**: Document that `--help` only shows build-time language; interactive menu supports dynamic switching
2. **Advanced Solutions (TBD)**:
   - Custom `HelpFormatter` for deferred rendering
   - `build_parser(lang)` accepting language parameter for dynamic parser construction
   - Migration to `click` / `typer` full support (Typer migration done; subcommand help is now dynamic)

### Related Documentation
- ADR-017: Python CLI Selection Rationale
- NEVER-015: argparse Static Help Text Limitation
- NEVER-020: Missing Limitation Documentation on Language Switch

---

## 📄 License

MIT License - see [LICENSE](LICENSE)

## 👨‍💻 Author

**Kingsley|Kaixin9611**

- Gitee: [@KingsleyQi](https://gitee.com/KingsleyQi)
- Email: 1312144+KingsleyQi@user.noreply.gitee.com

---

<div align="center">
  <sub>Built with ❤️ using Flutter_Scaffold v1.1.0</sub>
</div>
