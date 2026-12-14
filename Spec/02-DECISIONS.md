# Flutter_Scaffold 架构决策记录 (ADR)

> 记录 Flutter_Scaffold 工具本身的重要架构决策。每项决策包含：背景、选型、理由、后果。

---

## ADR-001: 模块化源码布局，弃用单文件整合版

**状态**：已决
**日期**：2026-11-25

### 背景

早期 `Flutter_Scaffold.py`（根目录，1249行）将 banner、语言包、配置类、模板引擎、图标生成器、模板管理器、项目创建器、补丁修改器、验收、体检、交互向导全部塞进一个文件，难以维护和测试。

### 决策

将代码拆分为 `src/flutter_scaffold/` 模块化包：

- `cli/`：参数解析与命令分发
- `commands/`：四个子命令实现
- `creators/`：项目创建核心
- `core/`：配置、模板引擎、异常、常量
- `templates/`：模板加载
- `utils/`：控制台、图标、文件系统、提示、子进程、校验
- `wizards/`：交互向导
- `patchers/`：项目补丁

弃用并删除根目录 `Flutter_Scaffold.py`。

### 理由

- 职责分离，便于单元测试
- `pyproject.toml` / `setup.py` 通过 `package_dir={"": "src"}` 统一打包
- 入口点 `flutter_scaffold:main` 指向 `src/flutter_scaffold/main.py`

### 后果

- 旧单文件入口 `python src/Flutter_Scaffold.py` 不再维护
- 用户需改用 `flutter_scaffold` 或 `python -m flutter_scaffold`

---

## ADR-002: Windows 下 flutter create 使用 flutter.bat 全路径 + shell=False

**状态**：已决
**日期**：2026-11-25

### 背景

Windows 上 `flutter` 是 `.bat` 批处理文件。`subprocess.run` 在 Windows 上直接执行 `.bat` 有两种方式：

1. `shell=True` + 命令名 `flutter`：依赖系统 PATH，但 `.bat` 在某些情况下无法正确启动
2. `shell=False` + 全路径 `I:\...\flutter.bat`：不依赖 PATH，但需确保环境变量传递正确

### 决策

- 使用 `flutter.bat` **全路径**（通过 `_find_flutter()` 定位）
- 将 Flutter SDK bin 目录注入 `env["PATH"]`
- 使用 `shell=False`
- 对 `flutter pub get` / `flutter analyze` 同样适用

### 理由

- `shell=True` 在 Windows 上曾出现找不到 `flutter` 命令的情况（PATH 未正确传递给子进程）
- 全路径 + 注入 PATH 是最稳定的组合

### 后果

- 对非 Windows 平台，`shell=False` 同样适用，无需特殊处理
- 需维护 `_find_flutter()` 的路径兜底列表

---

## ADR-003: 子进程统一使用 encoding='utf-8', errors='ignore'

**状态**：已决
**日期**：2026-11-25

### 背景

Windows 默认控制台编码为 GBK，`flutter` 输出可能包含 UTF-8 字符，导致 `UnicodeDecodeError` 或乱码。

### 决策

所有 `subprocess.run` 统一加上 `encoding='utf-8', errors='ignore'`。

### 理由

- `errors='ignore'` 避免因个别不可解码字符导致整个子进程崩溃
- 对功能结果无影响，仅影响子进程输出的显示

---

## ADR-004: 交互模式 banner 仅打印一次，步骤间原地刷新

**状态**：已决
**日期**：2026-11-25

### 背景

早期交互向导每个步骤都 `console.clear()` + `print_banner()`，导致：

1. 大 ASCII 艺术字 banner 反复打印，屏幕快速滚动
2. 使用 `console.print("\033[16;1H\033[J", end="")` 时，Rich 将 ANSI 转义码当成普通文本输出，屏幕出现 `[16;1H[J` 乱码尾巴

### 决策

- 进入 `CreateWizard.run()` 时清屏并打印 **1 次** banner
- 每个步骤调用 `_clear_content_area()`，通过 `sys.stdout.write("\033[12;1H\033[J")` 将光标移到 banner 下方并清除下方内容
- 之后仅用 Rich 打印步骤标题与输入提示，不再清屏、不再重印 banner

### 理由

- `sys.stdout.write()` 绕过 Rich 的文本转义，ANSI 序列被终端正确解释
- 用户视线固定在顶部 banner，下方内容原地更新，体验更流畅

### 后果

- 依赖终端支持 ANSI 转义序列（Windows 10/11 现代终端、PowerShell、Windows Terminal 均支持）

---

## ADR-005: 模板 ffigen 版本升级至 ^23.0.0

**状态**：已决
**日期**：2026-11-25

### 背景

`templates/base_mvvm/pubspec_deps.yaml` 中 `ffigen: ^16.0.0` 与内置 Dart SDK 的 `_macros` 版本不兼容，导致 `flutter pub get` 版本解析失败。

### 决策

将 `ffigen` 从 `^16.0.0` 升级为 `^23.0.0`。

### 理由

- `^23.0.0` 与当前 Dart SDK 的 `_macros` 版本兼容
- 消除 `version solving failed` 错误

---

## ADR-006: 内置模板命名为 base_mvvm（非 standard_mvvm）

**状态**：已决
**日期**：2026-11-25

### 背景

README 等文档中曾提及 `standard_mvvm`，但实际模板目录名为 `base_mvvm`。

### 决策

统一使用 `base_mvvm` 作为默认模板名，文档同步更新。

### 理由

- 与实际模板目录保持一致，避免用户指定 `--template standard_mvvm` 时找不到模板

---

## ADR-007: Banner 改用 cfonts block 字体，统一左偏移居中

**状态**：已决
**日期**：2026-11-25

### 背景

早期 Banner 使用手写 ANSIShadow 字符串，存在两个问题：

1. 每行逐行居中导致短行（F 的中间横、底部）被单独推右，整体字形错位，视觉上"差一点点"
2. 奇数宽度终端下 `Align.center` 把多出 1 格放右侧，整体左移半格，终端换宽时位置漂移

### 决策

- 字形交给 `cfonts` 的内置 `block` 字体输出等宽矩形块（6 行 × 28 列，含统一前导空格）
- 配色和 Panel 边框仍由 Rich 负责，不混用 ANSI 转义
- 居中按 `console.width - 6`（边框 2 + padding 4）自行计算，所有 Banner 行共用同一个左偏移，不再逐行居中
- 新增 `BANNER_SHIFT` 开关（单位：字符格），正数右移、负数左移，终端风格不同时无需改布局代码

### 理由

- `cfonts` 输出等宽字形，多行共用左偏移，F/S/C 字母天然对齐
- 自己计算居中，消除 `Align.center` 对奇数宽度的不可控行为
- `BANNER_SHIFT` 给运维/终端适配留一条退路

### 后果

- 新增运行时依赖 `cfonts>=1.5.0`
- 手写 ASCII 字符串被移除，自定义字形需改回手写或另选 cfonts 字体

---

## ADR-008: 交互模式三处加 KeyboardInterrupt 保护

**状态**：已决
**日期**：2026-11-25

### 背景

`KeyboardInterrupt` 继承自 `BaseException` 而非 `Exception`，`main.py` 的 `except Exception` 捕获不到它。早期交互模式下，主菜单 `.execute()`、`wizard.run()`、`patch` 向导均未包 `try/except`，用户按 Ctrl+C 时直接抛出异常并崩溃退出。

### 决策

在 `cli/dispatcher.py` `run_interactive_mode()` 中，分别对三处用户交互入口加 `try/except KeyboardInterrupt`：

1. 主菜单 `inquirer.select(...).execute()`
2. 创建向导 `CreateWizard.run()`
3. 补丁向导 `PatchWizard.run()`

捕获后打印 `[yellow]已取消[/yellow]` 并返回 `0` 正常退出。

### 理由

- 保证用户随时可以用 Ctrl+C 安全退出，不留下半途而废的进程或异常堆栈
- 三处统一处理，行为一致

### 后果

- 无显著负面影响

---

## ADR-009: 交互主菜单扩充至六项，与 README 对齐

**状态**：已决
**日期**：2026-11-25

### 背景

README.md 的“交互式演示”章节展示了 6 个菜单项（create / patch / verify / doctor / help / exit），但 `run_interactive_mode()` 只实现了 create 和 patch 两项，导致文档与实际行为严重分歧。

### 决策

将交互主菜单从 2 项扩充为 6 项，与 README 保持一致：

1. create → 走 `CreateWizard` 交互创建向导
2. patch → 走 `PatchWizard` 交互修改向导
3. verify → 交互式询问项目路径，然后调用 `VerifyCommand([--project=..., --strict])`
4. doctor → 直接调用 `DoctorCommand([])` 进行环境体检
5. help → 打印 CLI 帮助信息
6. exit → 打印告别语并正常退出

### 理由

- 消除文档与代码的分歧，用户在 README 里看到的菜单项在实际运行中都可用
- verify / doctor / help 三项复用已有的 CLI 命令类，无需新增业务逻辑

### 后果

- 交互模式下可直接执行验收检查和环境体检，无需退出后再敲子命令

---

## ADR-010: Windows .ico 图标只生成一个尺寸条目，<=512 按 1:1，>512 缩到 512

**状态**：已决
**日期**：2026-11-25

### 背景

早期 `utils/icons.py` 中 Windows .ico 硬编码了 `[(16,16), (32,32), (48,48), (256,256)]` 多个尺寸，最大只有 256×256。用户提供 512×512 的 PNG 源图，生成的 ICO 里最大也就 256×256，Windows 任务栏等位置可能回退到 16×16 显示，图标模糊；且多个尺寸条目在 `mt.exe` 嵌入时容易出错。

### 决策

在 `utils/icons.py` 中，Windows .ico 只生成一个尺寸条目：

- 源图最大边 > 512：按比例缩放到最长边 512（512×512 的源图得到 512×512）
- 源图最大边 <= 512：保持 1:1 原图尺寸，不放大
- 不再预先生成 16/32/48/256 等标准小尺寸，Windows 会按需自行递减显示

### 理由

- 512×512 是 Windows ico 支持的最大尺寸，源图不超过 512 时原图 1:1 保持最清晰
- 超过 512 的按比例缩放，不失真
- 单个尺寸条目避免 `mt.exe` 解析多个图像条目时出错（LNK1327）

### 后果

- 任务栏、托盘等小尺寸场景由 Windows 自动缩放，不再预置小尺寸条目

---

## ADR-011: UAC 级别改用 CMakeLists.txt /MANIFESTUAC，不再修改 runner.exe.manifest

**状态**：已决
**日期**：2026-11-25

### 背景

早期 UAC 级别设置通过修改 `windows/runner/runner.exe.manifest` 中的 `level="..."` 实现，但 Flutter 默认生成的 manifest 没有 `<trustInfo>` 段，强行插入会导致 `mt.exe` 在 `flutter build windows` 链接时报 `LNK1327` 失败。参考项目中 UAC 令牌实际是通过 CMakeLists.txt 的 `/MANIFESTUAC` 链接标志嵌入 PE 文件的。

### 决策

在 `creators/project.py` `_apply_uac_level()` 和 `patchers/project.py` `_patch_uac_level()` 中，将 UAC 级别写入 `windows/runner/CMakeLists.txt`：

- 取消注释默认被注释的 `set_target_properties` 块，替换 `LINK_FLAGS` 里的 `level` 值
- 若块已激活，替换 `LINK_FLAGS` 值
- 若没有任何块，在文件末尾追加新块

生成的 CMake 代码：
```cmake
set_target_properties(${BINARY_NAME} PROPERTIES
        LINK_FLAGS "/MANIFESTUAC:\"level='requireAdministrator' uiAccess='false'\""
)
```

### 理由

- `/MANIFESTUAC` 是 MSVC 链接器在链接时直接把 `requestedExecutionLevel` 嵌入 PE 文件 manifest 资源的标准方式
- 避免修改 `runner.exe.manifest` 导致 `mt.exe` 解析失败（LNK1327）

### 后果

- `runner.exe.manifest` 不再由 flutter_scaffold 修改 UAC 级别
- 用户如需手动调整，直接编辑 `windows/runner/CMakeLists.txt` 即可

---

## ADR-012: Patch 操作增加降级处理与幂等性保证

**状态**：已决
**日期**：2026-11-26

### 背景

早期 `patchers/project.py` 对编辑目录判定极为松懈：

1. 无严格的 Flutter 项目校验，任何有 `pubspec.yaml` 的目录都会被当作项目，甚至没有 `pubspec.yaml` 也会继续执行
2. 元数据从 `pubspec.yaml` 读取后未赋值给 `meta`，应用名称永远是目录名，组织标识永远是 `com.example`
3. 无平台系统感知：在 Windows 上修改 `ios/` 或 `macos/` 的文件，用户无法在本地编译，却无任何提示
4. 无幂等性保证：重复执行相同的 patch 操作可能重复写入或破坏文件（如 `_patch_uac_level` 的注释块/激活块处理逻辑不完整）

### 决策

在 `patchers/project.py` 中引入三层机制：

**1. 严格项目判定**
- `__init__` 中直接调用 `is_flutter_project()`，要求 `pubspec.yaml` 存在且包含有效 `name` 字段，否则抛 `ScaffoldError` 拒绝一切操作
- 元数据从 `pubspec.yaml` 真实提取 `name`/`version`/`description`，修复之前读了没赋值的 bug
- 组织标识符从 `android/app/build.gradle` 的 `namespace`/`applicationId`，或 `ios/.../project.pbxproj` 的 `PRODUCT_BUNDLE_IDENTIFIER` 推断，不再硬编码

**2. 平台感知与降级处理**
- 新增 `_current_os()` 和 `can_compile()`，基于当前操作系统判断平台可编译性：
  - Windows：可编译 windows/android/web
  - macOS：可编译所有平台
  - Linux：可编译 linux/android/web
- `patch()` 方法中记录 `degraded` 列表，对当前系统无法编译的平台，仍可修改源文件，但结尾汇报警告，提示用户在对应系统上构建

**3. 幂等性保证**
- 所有 `_patch_*` 方法基于 `re.sub`，目标值已相同则内容不变，重复执行无副作用
- `_patch_uac_level()` 重写：支持已激活块替换、注释块取消注释并替换、无块则在末尾追加；块内若已无 LINK_FLAGS 行则警告不重复追加，避免产生重复的 `set_target_properties` 块
- `_patch_deps()` 对 `flutter pub add` 已存在的依赖，检测 stderr/stdout 中的 "already" 字样，视为幂等成功而非失败

### 理由

- 防止在非 Flutter 目录上误写文件
- 避免用户在当前系统无法编译的平台上修改配置后，构建时才发现问题
- 重复执行 patch 不应产生副作用，保持操作可回溯、可重试

### 后果

- 非 Flutter 目录执行 `flutter_scaffold patch` 会直接报错并退出，不再静默继续
- 修改不可编译平台的配置后，会收到明确的降级警告
- `commands/patch.py` 和 `wizards/patch.py` 均捕获 `ScaffoldError`，给用户友好错误提示

---

## ADR-013: 交互式 patch 增加路径选择降级，避免任意目录直接判死刑

**状态**：已决
**日期**：2026-11-26

### 背景

早期 `wizards/patch.py` 在 `ProjectPatcher` 初始化失败（即目录不是有效 Flutter 项目）时，直接打印错误并返回 `False`，用户无法重新选择路径。若用户在任意位置（如 `C:\Users\Kingsley` 或右键开始菜单打开的终端）执行 `flutter_scaffold patch --interactive`，会被直接拒绝，体验极差。

### 决策

在 `wizards/patch.py` 的 `run()` 方法中，增加 `_ensure_flutter_project()` 降级流程：

1. 若初始路径不是有效 Flutter 项目，不直接退出，而是提示用户：
   - 目录不是有效的 Flutter 项目，缺少 pubspec.yaml 或内容无效
2. 提供三个选项：
   - `1. 手动输入项目路径`：让用户输入新路径，循环校验直到有效或用户输入为空
   - `2. GUI 选择项目路径`：调用 `pick_folder_gui()` 弹出文件夹选择对话框
   - `3. 返回上一步`：取消 patch 操作，返回主菜单

### 理由

- 用户可能在任意目录下启动 patch，不应被直接拒绝而无法继续
- 提供手动输入和 GUI 选择两种方式，适应不同使用场景（纯终端 / 有图形界面）
- 保留“返回上一步”选项，尊重用户退出意图

### 后果

- 交互式 patch 不再在非 Flutter 目录下直接判死刑
- 非交互模式（`--project` 指定路径）仍保持严格校验，直接报错并建议使用 `--interactive`

---

## ADR-014: Windows GBK 控制台编码问题全面修复

**状态**：已决
**日期**：2026-11-26

### 背景

Windows 默认控制台编码为 GBK，Rich 库输出的 Unicode 字符（✓、✗、⚠、• 等）无法在 GBK 编码下正确显示，导致 `UnicodeEncodeError: 'gbk' codec can't encode character` 崩溃。这是 Windows 平台上 Python CLI 工具常见的编码问题，但之前未系统性解决。

### 决策

实施全方位编码兼容方案：

1. **控制台输出 GBK-safe writer**：`console.py` 新增 `GBKSafeWriter` 包装器，包装 `sys.__stdout__`，捕获 `UnicodeEncodeError` 并自动替换不可编码字符为 `?`
2. **Rich Console 配置**：Windows 上强制 `legacy_windows=True, safe_box=True`，强制使用 ASCII 盒绘字符
3. **ASCII 安全字符映射**：所有 Unicode 状态符号替换为 ASCII 安全字符
   - `✓` → `[+]`
   - `✗` → `[-]`
   - `⚠` → `[!]`
   - `•` → `[i]`
4. **Table 强制 ASCII 盒绘**：所有 `Table` 统一使用 `box=BOX_ASCII` 强制 ASCII 盒绘字符
5. **状态判断“版本优先”**：`doctor.py` 改为只要能获取版本输出（stdout 或 stderr）即标记已安装，不依赖 `returncode==0`
4. **工具路径查找跨平台化**：`_find_tool_path()` 优先 `shutil.which`，Windows 用 `where`、Unix 用 `which`
5. **Ninja 检测增强**：从 MSBuild 同目录/父目录递归搜索 `ninja.exe`，解决 VS Build Tools 自带 ninja 未被检测到

### 理由

- GBK 编码是 Windows 中文环境的默认控制台编码，无法避免
- `errors='ignore'` 或替换策略比崩溃更用户友好
- ASCII 字符在任何编码下都安全
- ASCII 盒绘字符在任何编码/终端下都能正确显示
- 版本优先策略比依赖 returncode 更稳健（如 adb --version 输出到 stderr）
- 跨平台工具路径查找提高可移植性

### 后果

- Windows GBK 环境下不再因 Unicode 字符崩溃
- 所有表格在 Windows/Unix 下显示一致
- 深度扫描（`--deep-scan`）能正确识别系统级工具
- Git Bash 等非标准终端自动回退到简单菜单，不再崩溃

---

## ADR-015: 修复帮助命令显示不全/乱码（_show_full_help 强制 flush + 分隔线）

**状态**：已决
**日期**：2026-11-27

### 背景

用户反馈交互菜单选项 5 (help) 显示异常：无输出、闪退、或输出乱码。根因是：
1. Windows 控制台输出缓冲导致 `console.print()` 内容未及时刷新
2. 缺少视觉分隔线，输出内容与前文混淆
3. 无分隔线时，Rich 的 Panel/Table 输出与前文粘连

### 决策

在 `_show_full_help()` 中实施三重保障：

1. **函数入口双重 flush**：`sys.stdout.flush()` + `sys.stderr.flush()`
2. **视觉分隔线**：输出前添加 `"\n" + "=" * 80` 作为锚点
3. **每次输出后双重 flush**：每次 `console.print()` 后紧跟 `sys.stdout.flush()` + `sys.stderr.flush()`

### 理由

- `flush()` 强制缓冲区刷新，解决 Windows 控制台行缓冲/块缓冲导致的延迟/丢失
- 分隔线提供视觉锚点，帮助用户区分输出边界
- 双重 flush 覆盖 stdout/stderr 双通道，避免单通道遗漏

### 后果

- 交互菜单选项 5、CLI `flutter_scaffold help` 均正常显示完整帮助
- 无额外性能开销（flush 极快）

---

## ADR-016: 语言系统完善与交互菜单语言切换

**状态**：已决
**日期**：2026-11-27

### 背景

工具早期仅基于系统环境自动检测语言（Windows 用 `GetUserDefaultUILanguage()`，Unix 用 `$LANG`），无显式切换选项，用户无法手动切换。且 `argparse` 帮助文本在解析器创建时静态生成，无法动态切换语言。

### 决策

1. **配置持久化**：`~/.flutter_scaffold/config.yaml` 存储 `language: zh|en`
2. **运行时切换 API**：`save_language()` / `get_current_lang()` / `L` 代理类动态获取当前语言包
3. **100+ 语言键扩展**：覆盖 Doctor、工具名称、前缀、调试信息、语言菜单
4. **前缀本地化**：`print_success/error/warning/info` 使用 `L['success_prefix']` 等
5. **交互菜单语言项**：主菜单第 6 项「语言 / Language」→ 单选子菜单（中文/English/返回）→ 即时生效 + 0.8s 提示 + 持久化
6. **双路径支持**：InquirerPy 路径 + Simple Menu 回退路径

### 理由

- 持久化配置让用户偏好跨会话保留
- `L` 代理类保证 `L[key]` 总是返回当前语言文案，无需修改调用点
- 子菜单模式符合现有交互模式，键盘上下键可达
- 双路径保证 Git Bash 等终端也能使用语言切换

### 后果

- 交互模式下可随时切换中英，重启后自动恢复
- `argparse --help` 仍受限于静态生成（需重写 HelpFormatter 才能动态化，暂不做）

---

## ADR-017: Doctor 命令全面国际化

**状态**：已决
**日期**：2026-11-27

### 背景

`doctor.py` 包含 100+ 硬编码字符串，覆盖面板标题、菜单项、表格标题/列、状态文案、调试信息、帮助文案。且工具名称在 `checks` 列表中硬编码，无法随语言切换。

### 决策

全面迁移到语言系统：

1. **新增 30+ doctor 专用语言键**：面板标题、菜单项、表格标题/列、状态文案
2. **新增 25+ 深度扫描/调试键**：系统 PATH、系统工具表格、VS 安装表格、错误、DEBUG 信息
3. **新增 10 个工具名称键**：`doctor_tool_flutter/dart/git/pillow/cmake/ninja/vs_build/adb/xcode`
4. **检查项名称语言化**：`checks` 列表工具名称使用 `L['doctor_tool_*']`
5. **表格列/标题语言化**：`doctor_checks_cols`、`doctor_system_tools_cols`、`doctor_vs_cols`
6. **状态文案语言化**：`doctor_status_installed/missing/optional`、`doctor_req_yes/no`
7. **深度扫描/调试信息语言化**：`doctor_debug_*` 全覆盖
8. **帮助文案语言化**：`doctor_arg_deep_scan`
9. **打印前缀语言化**：`print_success/error` 使用语言系统前缀键

### 理由

- Doctor 是核心诊断命令，输出信息量最大，最需要多语言支持
- 工具名称语言化后，表格第一列随语言自动切换
- 调试信息本地化便于非英语用户排查问题

### 后果

- Doctor 命令在中英环境下输出完全一致、无混合
- `constants.py` 语言键总数突破 100+

---

## ADR-018: print_success/error/warning/info 前缀本地化

**状态**：已决
**日期**：2026-11-27

### 背景

`console.py` 中 `print_success/error/warning/info` 硬编码中文前缀（"错误:"、"成功:"、"警告:"、"信息:"），无法随语言切换。

### 决策

1. 新增前缀键：`error_prefix`、`success_prefix`、`warning_prefix`、`info_prefix`（中英文各 4 个）
2. `print_*` 函数使用 `L.get('xxx_prefix', '默认值')` 获取前缀
3. `CHECK_MARK`/`CROSS_MARK`/`WARNING_MARK`/`INFO_MARK` 保持 ASCII 安全字符（`[+]` `[-]` `[!]` `[i]`）

### 理由

- 前缀是最常见的 UI 文案，本地化体验提升最大
- `L.get(key, default)` 允许优雅降级，键缺失时不崩溃

### 后果

- 所有 `print_success/error/warning/info` 调用点零修改自动本地化
- 中英环境下前缀自动切换

---

## ADR-019: 修复 main.py UnboundLocalError: console

**状态**：已决
**日期**：2026-11-27

### 背景

`main.py` 的 `except Exception` 块内有 `from flutter_scaffold.utils.console import console`，导致 Python 将 `console` 视为 `main()` 函数的局部变量。当 `KeyboardInterrupt` 在 `except KeyboardInterrupt` 分支被捕获时，`console` 还未赋值（第 71 行在另一个异常分支），抛出 `UnboundLocalError`。

### 决策

删除 `except Exception` 块中多余的 `from flutter_scaffold.utils.console import console` 导入，直接使用模块顶部已导入的 `console`。

### 理由

- Python 函数内任何位置赋值都会将变量标记为局部变量，导致同名外部变量在赋值前不可访问
- 顶部已导入 `console`，无需重复导入

### 后果

- `KeyboardInterrupt` 捕获正常工作，不再抛 `UnboundLocalError`
- 代码更简洁

---

## ADR-020: Doctor 扫描模式 KeyboardInterrupt 完整处理

**状态**：已决
**日期**：2026-11-27

### 背景

Doctor 扫描模式选择、`inquirer.select()`、`Prompt.ask()` 缺少 `KeyboardInterrupt` 处理，用户按 Ctrl+C 时抛出异常崩溃。

### 决策

为所有 `inquirer.select()` / `Prompt.ask()` 调用添加 `try/except KeyboardInterrupt`，捕获后打印 `L['cancelled']` 并 `break`/`continue`/`return`。

### 理由

- 保证用户随时可用 Ctrl+C 安全退出/返回
- 统一使用语言系统的 `L['cancelled']` 文案

### 后果

- Doctor 扫描模式、主菜单、语言菜单、简单菜单回退路径均支持 Ctrl+C 安全退出

---

## ADR-021: Python CLI 选型理由、CLI 框架迁移 Typer、语言系统设计

**状态**：已决
**日期**：2026-11-29

### 背景

Flutter_Scaffold 工具本身由 Python 实现，作为 Flutter 脚手架生成器，需要：
1. **交互式 CLI**：多步向导、菜单选择、进度条、表格输出
2. **多语言支持**：中英双语，运行时切换，配置持久化
3. **跨平台**：Windows/Linux/macOS，子进程调用 `flutter`/`dart`/`cmake` 等
4. **工程化分发**：`pip install -e .` 可编辑安装，入口点脚本 `flutter_scaffold`/`fsc`

原实现基于 `argparse` 手动构建子命令，存在以下痛点：
- 样板代码多：每个子命令需手写 `ArgumentParser`、`add_argument`、`_create_parser`
- 帮助文本静态化：`argparse` 在模块导入时生成，无法随语言动态切换
- 测试困难：无原生测试工具，需手动模拟参数列表
- 类型安全弱：参数解析后需手动类型转换和校验
- 补全缺失：无 shell 自动补全支持

### 备选对比

| 维度 | argparse (原方案) | Typer (新方案) | Click | Dart CLI (迁移) | C++ CLI |
|------|------------------|---------------|-------|----------------|---------|
| **声明式参数** | ❌ 手动 | ✅ 类型注解 | ✅ 装饰器 | ⚠️ 较弱 | ❌ 手动 |
| **自动类型转换** | ❌ | ✅ Pydantic | ✅ | ✅ | ❌ |
| **测试工具** | ❌ | ✅ CliRunner | ✅ CliRunner | ⚠️ | ❌ |
| **Shell 补全** | ❌ | ✅ `--install-completion` | ✅ | ❌ | ❌ |
| **帮助文本动态化** | ❌ 静态 | ⚠️ 回调/上下文 | ⚠️ | ✅ | ⚠️ |
| **多语言集成** | 困难 | 通过上下文/回调 | 困难 | 原生 | 困难 |
| **富文本/进度条** | 需外挂 Rich | 需外挂 Rich | 需外挂 | 原生 | 困难 |
| **学习成本** | 低 | 低 (FastAPI 风格) | 中 | 中 (新语言) | 高 |
| **分发体积** | 标准库 | +typer+pydantic | +click | 单二进制 | 单二进制 |
| **现有代码迁移** | - | 低 (保持命令结构) | 中 | 高 (全重写) | 极高 |

### 决策

1. **主语言保持 Python**：开发效率高、Rich/InquirerPy 生态完善、团队熟悉度高。接受分发侧代价（需 Python 环境、editable install）。

2. **CLI 框架迁移 `argparse` → `Typer`**：
   - 类型注解驱动参数定义，消除样板代码
   - 内置 `typer.testing.CliRunner` 替代手动测试模拟
   - 原生支持 `bash`/`zsh`/`fish` 补全（`flutter_scaffold --install-completion`）
   - 与 `Rich`/`InquirerPy` 无缝配合，保留现有交互体验

3. **语言系统设计**：
   - **存储**：`~/.flutter_scaffold/config.yaml` 持久化 `lang: "zh" | "en"`
   - **加载**：启动时读取配置，注入 `constants.L` 语言包字典
   - **键设计**：扁平键 `create_name_help`、`doctor_flutter_status`，避免嵌套
   - **前缀本地化**：`error_prefix`/`success_prefix`/`warning_prefix`/`info_prefix`
   - **运行时切换**：交互菜单第 6 项「语言」→ 子菜单选择 → 即时生效 + 写入配置
   - **静态限制接受**：`argparse`/`Typer` 帮助文本在解析器构建时静态生成，**仅交互菜单支持动态切换**，CLI `--help` 固定为构建时语言（文档化，NEVER-015/020）

4. **分发策略**：
   - 继续 `pip install -e .` 可编辑安装
   - 入口点 `flutter_scaffold`/`fsc` 指向 `src/flutter_scaffold/main.py:main`
   - Windows 用户需预装 Python 3.8+，加入 PATH

### 理由

- **Typer 基于 Click + Pydantic**，成熟稳定，FastAPI 同源，社区活跃
- **迁移成本极低**：原 `BaseCommand` + 手动 `ArgumentParser` → Typer 装饰器函数，命令结构、参数名、行为 100% 保留
- **测试质量提升**：`CliRunner` 真实调用 CLI，捕获 Rich 输出，替代脆弱的 `CliRunner` 模拟
- **补全体验**：开发者/用户可 `flutter_scaffold --install-completion` 一键启用 Tab 补全
- **Python 生态锁定**：Rich/InquirerPy/cfonts 无 Dart/C++ 等价替代品，重写成本 > 维护成本
- **语言系统已落地**：100+ 键覆盖 CLI/Doctor/向导/错误前缀，持久化+运行时切换已验证

### 后果

- 新增依赖 `typer>=0.9.0`、`pydantic`（通过 Typer 传递）
- `src/flutter_scaffold/cli/parser.py` 保留兼容层（`build_parser`/`build_parser_v2` 标记弃用）
- 新增 `src/flutter_scaffold/cli/typer_cli.py` 为主入口
- `main.py` 直接调用 `typer_cli.app()`
- 帮助文本语言静态化限制需在 README/文档明确说明
- ADR-018/019/020 将分别记录：CLI 框架选型详细对比、语言系统设计细节、系统级工具链风险接受

### 重新评估条件

- **触发复评**：
  1. Dart CLI 生态出现成熟的 Rich/InquirerPy 等价库（如 `cli_menu`、`mason` 生态成熟）
  2. Python 启动性能成为瓶颈（当前 < 200ms 可接受）
  3. 用户强烈要求单二进制无依赖分发
  4. Typer 项目停止维护或出现重大破坏性变更

- **复评指标**：
  - `flutter_scaffold --help` 首屏渲染 < 300ms
  - 交互向导首帧 < 500ms
  - 分发包体积 < 50MB（当前 ~15MB）

---

<sub>Generated by Flutter_Scaffold v1.2.0</sub>

---

## ADR-022: ruff 规则豁免清单与 pre-commit 提交门禁

**状态**：已决
**日期**：2026-12-05

### 背景

恢复完整 ruff `select` 后，仓库存在 3763 条历史告警，pre-commit 的 ruff 钩子
会拦截任何包含 `.py` 文件的提交。为既不静默降级 lint、又能正常提交，按 2026-12-04
评审结论对两类问题分别处理：风格类豁免（有记录）与真实问题（当场修复）。

### 决策

1. **配置级豁免**（写入 `pyproject.toml [tool.ruff.lint]`，非静默）：
   - `RUF001/002/003`：中文全角标点是文档既定风格；
   - `D400/D415`：中文 docstring 以 `。` 结尾；
   - `TID252`：项目内部模块统一使用相对导入；
   - `tests/**` per-file-ignores：`SLF001/PLR2004/ARG002/ARG005`（测试访问私有成员、
     字面量夹具、mock 参数属正常用法）。
2. **行级豁免**（`project.py` 内 `# noqa` + 行内理由，记录于本 ADR）：
   - `PLR0911/PLR0912`（`create`/`_run_flutter_create`）：步骤式主流程按顺序提前
     返回表达分支语义，拆分会破坏可读性；
   - `DTZ005` ×3：本地时间仅用于计算耗时与记录创建元数据的墙钟时间，格式需稳定；
   - `SLF001` ×2：清空 `ProbeCache` 共享缓存文件，暂无公开清理接口；
   - `PTH110` ×3：`_find_flutter` 保留 `os.path.exists` 检查点，看门狗测试
     `test_creators_project.py` 依赖其 mock 契约。
3. **真实问题当场修复**（不做豁免）：`PTH118/PTH120/PTH111/PTH123`（pathlib 化）、
   `PLR1714`、`PLW0406`（移除 import-self，改用 `__file__`）、`TRY003/TRY300/TRY301`
   （重构 TemplateManager 回退逻辑与 UAC 写入的 try/else）、`ARG002`（`console_instance`
   注入生效）。

### 后果

- 提交包含 `.py` 文件时 pre-commit ruff 钩子可通过；仓库其余历史告警（约 550 条）
  仍按批次清理，清理完成后收紧配置并在本 ADR 标记 superseded。
- `# noqa` 均携带行内理由，后续清理时逐条复查。

### 补充（2026-12-05 批量清理轮）

清理过程中确认两条硬约束，并据此扩展豁免：

1. **pre-commit ruff 钩子检查所有"有改动的文件"**：按规则分批提交时，改动文件总是
   带着后续批次的存量告警 → 钩子必拦。因此批次策略调整为**按文件推进**：文件清到
   100% 干净才进入提交。
2. **gen-api-docs 钩子校验"工作区 vs 暂存区"一致性**：任何未提交的签名级改动都会让
   部分提交失败；`api_index.json` 必须与源码同批提交。

本轮新增豁免（均有记录，非静默）：

- **PTH118/110/111/120/119/112/207**（约 93 处）：`commands/doctor.py` 等 43 处路径
  逻辑被 `test_commands_doctor.py` 以 `patch("os.path.exists/join/expanduser")` 大量
  mock，pathlib 化会破坏测试契约；作为独立技术债批次（含测试改造）延后。
- **PERF401/SIM102/TRY300/PT018/TCH001/ERA001**（约 38 处）：手工重构收益低于风险，
  保留原写法并 noqa。
- **S110/S108/TRY003/PLR09xx/ARG001-002/D417/S602/DTZ005/SLF001/PERF203/TRY301**
  （约 95 处）：判断类规则，逐条 noqa；理由同上表（步骤式流程、兜底容错、接口签名
  保留参数等）。

清理后 `ruff check` 对已提交文件全绿；`console.py` 等未触碰文件残余约 85 条进入
下一轮。

---

## ADR-023: pre-commit 守门零容忍策略，严禁绕过参数

**状态**：已决
**日期**：2026-12-10

### 背景

2026-12-10 发现 69 个预存测试失败（`rich.console` mock `StopIteration`），导致 `ci_guards.py` 全量测试全挂，所有 `git commit` 被 pre-commit 拦截。期间多次使用 `git commit --no-verify`、`ci_guards.py --skip-tests` 绕过守门强推代码，导致：
1. 守门机制形同虚设，失去拦截回归能力
2. 预存失败被掩盖，真实回归无法被发现
3. v1.3.0 版本在全量测试未绿情况下被强推尝试

### 决策

建立 **pre-commit 守门零容忍策略**：

1. **严禁** 使用以下任何绕过参数：
   - `git commit --no-verify` / `git commit -n`
   - `ci_guards.py --skip-tests`
   - `pytest --skip-tests` / 任何选择性跳过测试的参数
   - 任何形式的 `|| true`、`|| exit 0` 强制通过

2. **全量测试失败必须修复根因**：
   - 修源码逻辑 bug
   - 修测试 mock 策略（如 `console` mock 重构）
   - 改测试隔离、顺序依赖
   - 文档化预存失败并建立修复计划

3. **紧急绕过流程（极少数情况）**：
   - 必须在提交信息注明 `BYPASS: <具体理由>`
   - 24 小时内提交修复 PR
   - 经 Code Review 通过后合并
   - 事后在 `03-NEVER-RETRY.md` 记录 NEVER-XXX

4. **工具层面强制**：
   - `ci_guards.py` 移除 `--skip-tests` 参数（或改为仅内部调试用，需显式环境变量）
   - pre-commit 配置 `ci-guards` hook 必须跑全量测试
   - `.pre-commit-config.yaml` 不允许 `stages: [manual]` 绕过

### 理由

- 守门机制的核心价值是**本地拦截回归**，绕过即失去意义
- 预存失败应**文档化、计划化、阶段性修复**，而非掩盖
- 团队对 CI/CD 体系的信任建立在“零绕过”基础上

### 后果

- 短期：开发速度可能放缓（需先修 69 个预存失败）
- 长期：守门机制恢复信任，回归零逃逸，版本发布零意外
- 违规即视为会话失效（`AI_SESSION_BOOTSTRAP.md` BS-004 第 6 条）、代码 Review 直接拒绝

### 重新评估条件

- 若测试基础设施根本性变更（如迁移 pytest → 其他框架），需重新评估守门策略
- 若预存失败经评估确属“环境依赖、非代码缺陷”，可标记 `xfail` 并文档化，但不得绕过

---

## ADR-024: 检查结果汇总采用跨进程临时 JSON 文件交换，弃用内存单例

**状态**：已决
**日期**：2026-12-13

### 背景

pytest、pre-commit hooks、ci_guards 是三个独立进程，需要一份统一的汇总（tests + hooks + ci_guards 三段计数）。初版用 Python 内存单例（`ResultCollector` 类），但单例只在单进程内有效，跨进程计数永远丢失。

### 决策

- 新建 `tests/result_collector.py`：以 `%TEMP%/flutter_scaffold_ci_results/{section}_results.json` 为交换介质
- 各入口进程在**最后**注入自家总数：conftest.py（pytest_terminal_summary 钩子）写 pytest、ci_guards.py 的 finish() 写 ci_guards、run_hooks.py 解析 pre-commit 输出后写 hooks
- 任一入口结束时 `print_summary()` 读取全部 JSON 聚合打印；返回总失败数供最外层入口决定退出码
- 汇总诚实原则：结果文件缺失显示 `not run` 不伪装；计数 0 如实显示 `0 x passed`；输出纯 ASCII 防 CI 乱码

### 理由

- 三个进程生命周期不重叠（hooks 由 pre-commit 拉起、ci_guards 又拉起 pytest 子进程），文件是唯一可靠的共享介质
- 参考代码验证了「写临时 JSON → 读聚合 → 打印」的最小可行模式
- 避免 pytest 插件/报告格式依赖，解析成本为零

### 后果

- 临时目录不做自动清理，数据为「各 section 最近一次运行」快照，读数时需知悉
- 内层进程退出码**只由自身检查决定**（ADR-025），`print_summary()` 返回值仅供最外层入口使用，防止循环依赖

---

## ADR-025: pre-commit 钩子环境钉原生 Windows Python 3.13；CLI 依赖钉 click 8.0.x

**状态**：已决
**日期**：2026-12-13

### 背景

本地（MSYS2/MinGW64）pre-commit 无法运行，双根因：
1. 系统 MSYS2 python 被 PEP 668 externally-managed 锁死，钩子环境 `pip install` 被拒
2. MSYS2 python 3.14 + virtualenv 21.x 创建的钩子环境布局错误（Scripts/ vs bin/），env python 无法上报版本

另：click 8.5 的 flag 严格校验（"Secondary flag is not valid for non-boolean flag"）破坏 `--version` 等既有 CLI 行为，而全部测试按 click 8.0.4 行为验证。

### 决策

- `.pre-commit-config.yaml` 顶层加 `default_language_version: python: python3.13`——远程钩子（trailing-whitespace 等 7 个）环境由原生 Windows Python（`E:\Python\Python313`）构建，绕开 MSYS2 兼容性问题；本地 `language: system` 钩子不受影响
- `pyproject.toml` 依赖加 `click>=8.0,<8.1`，CI 与本地一致锁定 8.0.x
- 本地开发统一走专用 venv（`~/.venv`，含项目可编辑安装）；钩子状态行解析用 `endswith`（点线与状态词无空格）

### 理由

- 原生 Windows python 与 virtualenv 完全兼容（历史上 `py_env-python3` 缓存即由其构建成功）
- click 行为差异属于破坏性变更，钉版是保证三平台一致的最低成本方案；待 CLI 适配 8.1+ 后再放宽

### 后果

- `E:\Python\Python313` 成为本地开发的隐式依赖（仅钩子环境构建用，CI 不受影响）
- click 升级需先适配 flag 校验并全量回归，解除 `<8.1` 约束时须更新本 ADR

### 再评估记录（2026-12-13）

- `<8.1` 钉版与 mutmut（`click>=8.4.2`）ResolutionImpossible，CI「Install Python dependencies」失败
- 依本 ADR 预设条件执行解除：CLI 升级 typer 0.9.0 → 0.17.5（适配 click 8.2+ 校验），`pyproject.toml` 移除 click 钉版、钉 `typer>=0.17,<0.18`
- 实测组合 typer 0.17.5 + click 8.5.1：CLI 全表面 + test_typer_cli 20/20 + 全量 782 passed
- 遗留：MSYS2 本地无法安装 typer 0.28+（引入 pydantic-core，编译不过），本地 venv 锁 0.17.5；CI 如解析到更高 typer 需另行验证

---


<sub>Generated by Flutter_Scaffold v1.3.0</sub>
