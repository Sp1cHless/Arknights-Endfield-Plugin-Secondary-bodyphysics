# 服装切换状态的保存与禁用后恢复研究

日期：2026-11-16。基于本机 QAQ 4.7.8、EFMI DLL 文件版本 1.2.3.0、mod INI 和匹配版本的公开源码。仅做读取与研究，没有切换 mod、发送按键、改配置或启用状态托管。

## 结论

服装选项由 **mod 声明哪些变量要保存，XXMI 负责保存和恢复，管理器可以额外托管与隔离**。

你当前已有大量 mod 正确使用原生持久化，但 **EFMI 开着“清除未知 Mod 设置”**，而 **QAQ 的 Persist Bridge 处于关闭状态**。要让普通 mod 在禁用、再次启用后继续保持服装选项，优先研究关闭现有清理设置即可，不必先升级 QAQ。共用保存标识的 mod 和未声明持久化的变量需要分别处理。

这里讨论的是按键切出来的尾巴、配件、衣服等选项值，不是 `key = …` 的按键绑定文本。后者本来就保存在 mod INI 中。

## 保存链路

例如：

```ini
[Constants]
global persist $tail = 0

[KeyTail]
key = 7
type = cycle
$tail = 0,1,2
```

按 7 改变内存中的 `$tail`；`persist` 使其参与 XXMI 的保存。原生记录位于 `E:\GAMU\XXMI\EFMI\d3dx_user.ini`。重新加载时恢复对应变量；普通 `global` 只有内存状态，不自动进入持久化列表。本机自动保存间隔为 60 秒，正常刷新也有保存流程，因此不能把“磁盘文件暂时没变”理解为“没有保存能力”。[持久变量与保存实现](https://github.com/SpectrumQT/XXMI-Libs-Package/blob/v1.2.3/DirectX11/IniHandler.cpp#L2359)、[按键变量修改的 dirty 标记](https://github.com/SpectrumQT/XXMI-Libs-Package/blob/v1.2.3/DirectX11/Override.cpp#L679)。

同一 mod 一直加载时，即使一个变量没有 `persist`，内存值也能一直保持。因此“当前服装一直不变”不足以证明它支持跨禁用或跨启动保存。

保存身份由命名空间和变量名构成。没有显式 `namespace` 时通常使用相对 INI 路径；显式命名空间则使用作者指定的名称。本机可直接看到两类记录：

```ini
$\mods\伊冯\yvonne casual afternoon by lunarbun\yv\mod.ini\tail = 0
$\ember\swapkey0 = 1
```

因此移动、改名或换目录可能使没有显式命名空间的 mod 对不上旧记录；不同 mod 若声明同一命名空间和同名变量，则可能共用一个存档位置。

## 本机最关键的设置

`E:\GAMU\XXMI\EFMI\d3dx.ini:525`：

```ini
[System]
settings_auto_save_interval = 60
clear_unknown_settings = 1
```

XXMI Launcher 当前 EFMI 配置也为：

```text
Importers.EFMI.Migoto.manage_xxmi_dll_config = true
Importers.EFMI.Migoto.clear_unknown_settings = true
```

本机 Launcher 中文语言文件把对应选项叫作 **“清除未知 Mod 设置”**，说明为：启用时，在移除 mod 后第二次重载时清除未知设置；禁用时保留在 `d3dx_user.ini` 中。[XXMI 官方发行说明](https://github.com/SpectrumQT/XXMI-Libs-Package/releases)。

禁用目录被排除加载后，该 mod 的变量声明消失，旧记录就可能成为 unknown。对应 v1.2.3 实现有一次重载的宽限，并按未知变量集合的哈希决定是否清理；所以不能把它简单理解成“禁用按钮一按就立即删除”。[清理实现](https://github.com/SpectrumQT/XXMI-Libs-Package/blob/v1.2.3/DirectX11/IniHandler.cpp#L5075)。

由此推导，一次很快的 A→B→A 可能保留，禁用 A 后又多次刷新、切换其他服装，则可能丢失。这是源码层面的解释，本轮没有逐次操作游戏复现某套服装的历史现象。

**优先方案是关闭 Launcher 对应的“清除未知 Mod 设置”，让其同步为 `clear_unknown_settings = 0`。** 本机 Launcher 正在管理 DLL 配置，单独手改 d3dx.ini 可能在下次启动时被重新写回，宜以 Launcher 设置为准。[Launcher 写回配置的实现](https://github.com/SpectrumQT/XXMI-Launcher/blob/main/src/xxmi_launcher/core/packages/model_importers/model_importer.py)。

这属于现有设置，不改变“修改 mod 后需刷新”的机制。设置生效需要正常重读配置或下次游戏启动；它不会追溯恢复已经被清理掉的选项。保留未加载 mod 的记录会增加一些存档条目，不能因此推断会增加这些 mod 的渲染资源占用。

## 本机 mod 的具体证据

| mod | 观察到的写法 | 含义 |
| --- | --- | --- |
| 伊冯 / Yvonne Casual Afternoon by LunarBun | `YV\mod.ini:46` 起的 tail、choker、hairdec、horn、shoes、Shirt、color 均为 `global persist` | 这些服装选项本来就支持原生保存；该文件未设置显式 namespace，身份包含相对路径 |
| 余烬 / ember KnitNoise 1.5 | `ember.ini:1` 为 `namespace = ember`；141 行起的 swapkey、color 使用 persist | 有原生保存，且身份使用显式命名空间 |
| 伊冯 / 沦陷之心 v1.7 与泳装与婚纱 v1.6 | 两套都声明 `namespace = yvonne`，且都有多个同名 persistent swapkey 变量 | 两套可能交叉读取、覆盖相同记录；关闭 unknown 清理不能解决这种身份冲突 |
| 佩丽卡 / 绯红秘闻 v1.4 与雷文布 v2.1 | 都声明 `namespace = perlica`，有共同的 persistent stocking、swapkey 变量 | 同样需要区分“保存丢失”和“被另一套服装覆盖” |

静态扫描找到 212 处当前未禁用文件中的“Key 段直接给同文件 persist 变量赋值”，以及 35 处给普通 global 赋值。后者主要涉及菜单、鼠标拖动、按住标记等临时状态，**不能把它们一律改成 persist**。这不是所有自定义菜单、跨文件变量或运行时执行路径的完整分析，也不等于 212 个独立服装选项。

审计脚本和逐文件结果：

- `D:\Project\EndfieldBreastMotion\artifacts\qaq-hotkey-research\audit_persistence.py`
- `D:\Project\EndfieldBreastMotion\artifacts\qaq-hotkey-research\persistence-inventory.json`

安装中 app.asar 的 SHA256 与上一轮提取时一致，本轮复用了同一应用代码副本。

## QAQ 能做什么，当前已做了什么

应用主进程代码已有 **Persist Bridge**，设置页描述为接管 mod 的 `global persist` 变量。你当前用户配置为：

```json
{
  "persistBridgeEnabled": false,
  "persistBridgeCacheSize": 12,
  "persistBridgeTracking": {}
}
```

它的机制是：

1. 解析原有 `global persist` 声明，备份原 INI 为 `.qaqm-persistbak`。
2. 为相对路径生成哈希 ID，把变量迁到 `QAQM\Persist\Bridge_<hash>` 命名空间。
3. 将 mod 对原变量的引用改写到托管变量，生成 `qaqm\cache\qaqm_state_<hash>.ini`。
4. 用 `qaqm\qaqm_persist_active.ini` 加载当前启用 mod 的状态，以及最近禁用的状态文件。当前配置缓存数量为 12，代码按状态文件计数，不能保证等于 12 套多 INI 服装。
5. 缓存状态文件在 mod 禁用时仍可被加载，使其声明继续存在；禁用前还尝试从 d3dx_user.ini 同步值到状态文件默认值。

相关代码位于研究副本 `out/main/index.js`：3326 行写活动 include，3445 行同步，3498 行解析 persist，3517 行生成身份，3540 行改写引用，3592 行执行全局迁移，11914 行处理主窗口启用/禁用。

**它不是任意服装状态的通用读取器**：只迁移已经标记 persist 的普通变量；不自动识别哪些普通 global 是服装选项，也不直接读取尚未保存到磁盘的最新游戏内存。

此次代码审查还看到几个启用前需要验证的边界：

- 初次迁移优先读取已有 Bridge 命名空间/状态文件，没有看到把原命名空间里已保存的值完整转入新 Bridge 的逻辑；首次接入可能回到 mod 默认值。
- `syncPersistBridgeStateForModDir` 读取的是磁盘 d3dx_user.ini，可能比刚刚按键后的内存状态旧。最近缓存避免一部分丢失场景，但不能当作实时内存快照。
- 多个源 mod 共用同一 namespace 时，外部引用批量改写存在歧义，需要以 mod 身份隔离后验证。
- 主窗口、悬浮窗、预设切换并非相同代码路径；旧的 `mod-persist-state.json` 恢复函数存在，但本机没有该文件，已检查代码也没看到对应的完整状态采集链，不能视为现成保障。
- UI 明示 Persist Bridge 开关后需完全重启管理器和游戏。关闭时会恢复备份并清理托管状态文件，不能把它当作无副作用的临时开关。

所以本轮不建议直接把 Persist Bridge 全量开启来替代原生设置调整。

## 推荐处理顺序

1. **大多数本来有 persist 的服装**：先通过 Launcher 关闭“清除未知 Mod 设置”，验证禁用→多次刷新→启用后的恢复。这是最小改动。
2. **少数服装仍然重置**：对具体 mod 检查是否有 persist、身份是否变化、是否与其他服装共用存档键，以及是否有初始化逻辑主动覆盖保存值。
3. **确实没有保存的服装选项**：只给确认属于长期服装选择的变量补 persist；不保存 active、鼠标按住、菜单请求、动画计时等临时状态。
4. **需要每套 mod 完全独立的统一管理**：再完善 QAQ 的 Bridge 或按稳定 mod ID 做状态归档，补齐首次迁移、同名空间隔离、刷新时序、缓存淘汰和恢复校验。

本轮已确认配置、源码路径和磁盘中的实际例子；未进行游戏 A/B 测试，未修改任何安装中的设置或 mod。
