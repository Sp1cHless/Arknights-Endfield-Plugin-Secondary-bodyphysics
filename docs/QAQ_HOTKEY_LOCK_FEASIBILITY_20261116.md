# QAQ 管理器快捷键实时锁定研究

日期：2026-11-16。范围：功能可行性、现有代码入口、实现边界；本轮没有修改安装中的 QAQ、EFMI 配置、DLL 或 mod，也没有向正在运行的游戏发送按键。

## 结论

**全部 mod 快捷键一起锁定，当前环境已有原生运行时功能；单个 mod 独立锁定，建议采用一次接入、之后运行时控制的方式。**

| 需求 | 结论 | 切换时是否刷新 |
| --- | --- | --- |
| 全部 mod 的 `[Key…]` 快捷键统一锁定 | 本机配置及匹配版本源码已有支持 | 否 |
| 单个 mod 独立锁定，允许首次接入时改 INI | 有可研究的原生条件变量方案，尚未进行游戏实测 | 首次接入需正常加载；后续切换不设计刷新 |
| 单个 mod 独立锁定，同时要求从首次使用起也完全不改 mod、不加载辅助配置、不接入游戏进程 | 已检查的接口没有提供这种能力，不能靠 QAQ 本地状态直接实现 | 无现成方案 |

这里的“锁定”应限定为阻止服装快捷键产生新的操作。mod 在 `[Present]`、自定义菜单、其他命令列表中主动修改服装变量的行为，不会自动受快捷键锁影响。

## 本机证据

- QAQ 安装位置：`D:\install\QAQ\QAQManagerV4`。应用包内 `package.json` 显示版本 **4.7.8**。
- EFMI：`E:\GAMU\XXMI\EFMI`；本机 `d3d11.dll` 文件版本为 **1.2.3.0**。
- `d3dx.ini:1073` 已有如下配置：

```ini
[Input]
input = 1
toggle_input = ctrl alt shift VK_END
input_disable_mode = mods
```

- 安装中的 DLL 包含 `GetAsyncKeyState`、`toggle_input`、`input_disable_mode` 字符串。对照的是公开仓库 **v1.2.3** 标签，提交 `065dc746c21c71ef48bbc93cb6b90b3dcdf766e6`；没有据此宣称本机二进制与公开发行文件逐字节一致。
- 只读扫描当前 Mods 中路径不以 `DISABLED` 开头的目录：47 个 INI、259 个 Key 段，其中 220 个 cycle、26 个 hold、13 个默认 activate；3 个段有多个 `key=`，18 个段有 `run=`。这只是磁盘扫描结果，不代表游戏本次实际加载清单。

调查副本及扫描结果保存在 `D:\Project\EndfieldBreastMotion\artifacts\qaq-hotkey-research`。研究脚本只读取已安装文件，写入工作区。

## 全部 mod 一起锁定：直接复用原生开关

v1.2.3 的 `IniHandler.cpp:4372` 中，`ToggleInput` 翻转内存中的 `G->disable_input`。`input.cpp:600` 根据该状态跳过对应范围的输入分发，`toggle_input` 自身被排除在禁用范围之外。路径不涉及重读 mod 或重新加载资源。[原生输入分发源码](https://github.com/SpectrumQT/XXMI-Libs-Package/blob/v1.2.3/DirectX11/input.cpp#L572)、[开关实现源码](https://github.com/SpectrumQT/XXMI-Libs-Package/blob/v1.2.3/DirectX11/IniHandler.cpp#L4372)。

在本机 `input_disable_mode = mods` 设置下，分类依据是 INI 是否来自递归加载的 Mods 路径，不能理解成按单个 mod 名称筛选。它也不会在 Windows 层吞掉游戏按键；跳过的是 XXMI 自己的输入动作分发。

QAQ 已有可复用的模拟按键路径：应用包 `out/main/index.js:4590` 的 `runManagedOverlayHelper`，通过 `QaqmKeyHelper.exe hotkey` 或 `press_hotkey.ps1` 发键。主进程可以复用该路径发送当前配置中的开关组合。这里的 Electron IPC 是 QAQ 自身主进程与页面之间的通信，不是与 XXMI 的通信接口。

需要区分“切换”与“设为锁定”：原生接口只有 toggle。用户手动按控制键、游戏重启或一次按键没有被采样，都可能使管理器缓存状态失准。不能在发送 helper 成功后就宣称游戏已确认锁定。集成前需要安排状态确认，或者明确只提供切换语义。

## 单个 mod 独立锁定：一次加入条件，之后只改内存变量

推荐作为首轮功能原型的路线：

1. QAQ 给目标 mod 分配稳定 ID，并备份需要接入的 INI。
2. 在辅助 INI 声明该 mod 的锁定变量，并定义独立的“锁定”和“解锁”控制键。辅助文件通过明确的 include 加载；避免未经设计就把管理器控制段也当作用户服装键处理。
3. 为目标 mod 的用户 Key 段合并锁定条件，保留原有条件及绑定。
4. 首次安装这些定义时，按现有 XXMI 机制正常加载一次。可以安排在下次游戏启动，或者已有的 mod 刷新中。
5. 后续 QAQ 只模拟专用控制键，将内存变量明确设为 1 或 0，不改 INI、不调用 `triggerOverlayReload`、不发 F10。

单个 mod 的概念示例，**尚未在游戏中验证，不能直接作为通用迁移模板**：

```ini
namespace = QAQM\HotkeyLock
[Constants]
global $mod_0001_locked = 0

[KeyLock0001]
key = ctrl alt shift VK_F23
$mod_0001_locked = 1

[KeyUnlock0001]
key = ctrl alt shift VK_F24
$mod_0001_locked = 0
```

目标 mod 原本为：

```ini
condition = $active == 1
```

接入后概念上为：

```ini
condition = ($active == 1) && ($\QAQM\HotkeyLock\mod_0001_locked == 0)
```

这种设计利用已经加载的变量和条件运行，不改变“修改 mod 文件需要刷新”的机制。没有在初次加载前加入这些定义的旧 mod，不能只靠管理器勾选一次就立即获得这项能力。

F23/F24 只是单 mod 原型的占位控制键，不能给所有 mod 重复分配。正式版本需要控制键冲突检查和可扩展的寻址协议；按键可能被其他 mod 的宽松组合匹配，因此不能只比较快捷键字符串是否相同。

## 必须处理的兼容性边界

以下结论来自 v1.2.3 的 `Override.cpp` 路径；条件是在动作执行时读取，cycle 的内部序号推进早于实际激活条件检查，hold 的释放另走 Deactivate 路径。[动作与条件处理源码](https://github.com/SpectrumQT/XXMI-Libs-Package/blob/v1.2.3/DirectX11/Override.cpp#L390)。由此推导出接入器需要处理的事项：

- **cycle**：不能把“服装变量没变”当作完整验证。尤其 `smart=false`、`wrap=false`、只运行命令列表的 cycle，需要检查锁定期间按键是否改变内部循环位置。默认 smart 的自动同步也不能替代实测。
- **cycle 条件列表**：条件可以按逗号列出多项。不能把整行简单包一层括号；每个原有条件项及其空项语义都要正确合并锁定条件。
- **hold**：锁定时若按键已按住，需要定义是否先结束 hold；解锁时若物理键仍按着，也要明确行为。建议首版先等相关键释放后再确认切换，避免残留按住状态。
- **多种入口**：同段多个 `key=`、`back=`、鼠标键、XInput，以及 `run=` 都要覆盖；不能只遍历 QAQ 当前界面展示的去重快捷键。
- **作用域**：同名 Key 段可能位于不同文件/命名空间，稳定身份应包含游戏、mod、相对 INI 路径及段名。现有 `save-hotkey` 只按段名寻找，不宜原样复制为批量接入器。
- **运行时通信可靠性**：模拟按键由游戏帧循环采样，暂停、低帧率、前台限制和权限差异都可能影响送达。控制命令需排队；显式 set 便于重试，但仍需确认机制，不能把进程退出码当作游戏回执。现有 helper 每个键之间及最终释放都有延迟，未经测量不能声称“一帧完成”。
- **管理器状态**：持久保存用户期望的锁状态，并在游戏启动/正常刷新后同步；分别记录“期望状态”和“已确认状态”。在获得可靠确认前显示 pending/unknown，不应自动触发 F10 来补救。

另外可以研究给 Key 表达式添加 `no_VK_F24` 一类哨兵键条件、由 helper 维持该键状态的快速原型。它在输入匹配层工作，但有控制键数量、全局键状态、helper 退出清理和解锁时补触发等问题，不作为通用版本的首选。

## QAQ 集成位置与下一阶段验收

现有主进程 `save-hotkey` 在 `out/main/index.js:11481`，直接写 INI；`parseIniForHotkeys` 在 `15645`，为界面收集并去重快捷键；`applyOverlayHotkey` 在 `4643`，负责模拟按键。这三个职责说明：锁定应增加独立的运行时操作，不能伪装成保存快捷键，也不能复用编辑后的自动刷新流程。

建议先做无 UI 的 `setModHotkeyLock(modId, locked)` 原型，先选一个普通 cycle mod 接入，随后覆盖 hold、back、多 key 和复杂 cycle。最低验收：

1. 锁定 A 后，A 原键不产生服装操作；同一物理键对应的游戏操作、其他 mod B 仍正常。
2. 解锁后 A 恢复，循环位置和 hold 状态符合约定。
3. 连续锁/解锁不写 mod INI、不发送 F10、不进入配置重载；测量响应时间。
4. 手动控制、窗口切换、刷新、重启后不会把未确认状态报告为已锁定。

**本轮完成的是静态功能研究和只读目录审计。没有进行全局开关或单 mod 方案的游戏实测，没有完成无 UI 功能原型，也未测量延迟或卡顿。**
