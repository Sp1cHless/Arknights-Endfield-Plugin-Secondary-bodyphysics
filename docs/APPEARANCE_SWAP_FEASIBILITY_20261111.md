# A 保持游戏身份、外观替换成 B：初步研究

日期：2026-11-11。范围：当前工程、早期本地归档、已安装 EFMI 与一个现用伊冯 Mod 的静态检查。没有运行换模实验，没有修改游戏安装或现有运行时代码。

## 结论

早期“角色 A 播放角色 B 动画”的技术和成功记录都还在，但在归档中，当前主线没有可直接开启的动画替换功能。

本次目标有值得优先尝试的入口：旧游戏 dump 中，`Entity.modelCom` 与属性、移动、角色动画组件分开；`ModelComponent` 提供 `ChangeMainModelSync(string newModelId)`，基类还提供 `SetModelIdOverride(string)`。这说明可以优先研究游戏自己的模型加载链，而不必一开始在 XXMI 层移植 B 的网格和权重。

建议的原型目标是：**保留 A 的 Entity、控制、属性与技能逻辑，让它的模型组件加载 B 的原生 PostModel；先接受动作、比例和挂点问题，验证 B 外观与 B 的现成 EFMI Mod 是否出现。**

这些入口仅由旧 dump 证明存在。当前版本是否仍可解析、调用是否适用于玩家角色、换模后的动画绑定与碰撞是否符合目标，均未验证。不能据方法名认定“只换外观，其他一切保证不变”。

## 1. 早期技术保留在哪里

原始归档：`D:\Project\ShakerMOD_E_archive_20260819.tar.gz`。

为本次查阅抽取的材料位于 `artifacts/appearance-research-20261111/`，保留原目录结构；该目录已被现有 `.gitignore` 忽略。下列归档路径均可在该目录下找到。

### 跨角色播放确实做成功过

`ShakerMOD/breast-probe/观看报告后研究路径_20260815.md`：

- 第 3 节记录 native PlayableGraph 创建、ClipPlayable 创建、AnimationOutput 绑定玩家 Animator 和播放成功。
- 第 4 节记录加载伊冯 `a_actor_yvonne_relax_sp_02`，历史 pathHash 为 `0x0F766748CDB7979D`。
- 第 4.3 节记录用户当时确认“成功播放伊冯的动画”；目标是当时的 ikut。
- 同文记录另一轮现象为角色失去原动画、开始平移。它验证了图能接管输出，不能代表兼容原来的移动、战斗和技能动画。

实际源码仍在 `ShakerMOD/breast-probe/src/breast_probe.h`：

- 约 2051 行：PlayableGraph 与 ResourceManager 函数指针和状态。
- 约 5413 行：旧版本 RVA 解析。
- 约 5920 行：创建图、创建 ClipPlayable、绑定 Animator、启动播放。
- 后续还有同骨架采样和销毁图的诊断逻辑。归档最终快照已包含后续研究改动，不等同于第 38 轮的原样快照。

可复用的是 IL2CPP 调用经验、资源加载、图播放和清理思路；不能把旧硬编码 RVA 直接搬到现在的游戏。

### 另有完整角色模型实例化参考

归档中还包含 `ShakerMOD/better-endfield/tools/IL2CPP-Dumper-src/Dump/src/model_replacer.cxx`。

`TryEnsureActorReplacement`（约 1663 行）会实例化目标 Prefab、准备替换对象、对齐锚点；失败时清理替换并恢复原对象。文件还保留 `MapBone` 等骨架映射接口。

这是**登录场景演员替换**代码。它可以提供加载、实例化、可见性和生命周期处理的参考，但没有证明可玩角色的完整战斗换模已经解决。

部分 8 月早期文档含有后来被推翻的判断（例如外部骨骼写入不可行、特定 controller 必属玩家动画链），本研究不沿用这些旧结论。

## 2. 游戏原生模型入口

来源：`ShakerMOD/il2cpp-dumper/IL2CPP_Dump_Normal/Gameplay.Beyond.dll.cs`。这是历史类型声明 dump，方法体为空，不能据此判断完整内部行为。

| 位置 | 发现 | 意义与限制 |
| --- | --- | --- |
| 约 263314、263411 行 | `Entity` 的 `modelCom` 字段与 getter | 有望从现有 `g_mainCharEntity` 找到模型组件，须在当前版本重新解析 |
| 约 263414 行起 | 移动组件、角色动画组件等为独立成员 | 支持把外观替换限制在模型层的研究方向，不证明组件之间没有副作用 |
| 318780 行起 | `BaseModelComponent` | 保存 modelId、modelPath、override、mainPart，以及模型加载和可见性状态 |
| 318822 行 | `SetModelIdOverride(string)` | 候选加载前覆盖入口；未证实会立即重载已加载模型 |
| 319702–319706 行 | `ModelComponent.ChangeMainModelSync(string)` | 最直接的现成换主模型候选入口，优先核对其真实实现及调用者 |
| 319634 行附近 | `ModelData` 包含 path、scaleFactor、ecsModelPath | newModelId 应来自游戏模型表，不能直接假定角色 ID 或 Prefab 路径就是可用参数 |
| 319787 行起 | `BaseModelViewPart` 保存 HGMeshRenderer、SkinnedMeshRenderer、骨布料与 LODGroup | 换整个模型涉及游戏渲染和生命周期；只操作标准 Unity Renderer 可能遗漏部分对象 |

`BaseModelComponent` 同时存在 `_InitIK`、Collider 设置、模型半径、武器和附件等方法。因此原生换模虽然最值得先试，也必须观察是否改变碰撞配置、丢失 A 的武器/挂点，或导致角色动画组件继续持有旧 Animator。

当前项目可复用 `src/character/character_identity.h` 的主控实体捕获链，以及 `src/il2cpp/il2cpp_api.h` 的元数据查找能力。现有二次运动模块按可见对象名称识别角色，换模后可能把 A 识别为 B；原型阶段应关闭自定义骨骼写入，后续再明确区分逻辑身份 A 与外观身份 B。

## 3. 为什么完整 B 模型更符合 XXMI 兼容目标

检查了本机现用文件：

`E:\GAMU\XXMI\EFMI\Mods\伊冯\Yvonne Casual Afternoon by LunarBun\YV\mod.ini`

该 Mod 有组件 IB hash、`match_index_count`、LOD、`gpu_posed`、空间实例识别及合并骨架流程。例如：

- 321 行起：组件 0 匹配 `hash = d160fb72`、`match_index_count = 123678`。
- 299–311 行附近：组件数量、骨骼数量和空间识别，要求至少识别 3 个组件。
- 635 行起：MergedSkeleton 组件连接与骨骼数据。

因此，兼容性取决于实际提交给渲染器的 B 资源和骨架数据；把 GameObject 改名成 B，或只改一个 `$object_guid`，不足以保证 Mod 生效。

**推断：**如果走游戏正常加载流程，保留 B 的原生网格、材质、组件布局、LOD 和骨架输出，已有 B Mod 最有机会继续匹配。但仍需实测，特别是实例识别、GPU 骨骼注册、不同 LOD、阴影及同屏多个 B 外观的情况。

也不能把 EFMI 的 MergedSkeleton 理解成自动解决 A/B 动画重定向：它处理 Mod 绘制的骨架数据连接，不等于将 A 的所有动作正确转换到 B 的不同骨架。

官方实现参考：

- [EFMI main.ini](https://github.com/SpectrumQT/EFMI-Package/blob/main/EFMI/Core/EFMI/main.ini)：IB override 入口。
- [EFMI API.ini](https://github.com/SpectrumQT/EFMI-Package/blob/main/EFMI/Core/EFMI/API.ini)：实例绘制与合并骨架连接。
- [EFMI SpatialIdentification.ini](https://github.com/SpectrumQT/EFMI-Package/blob/main/EFMI/Core/EFMI/SpatialIdentification.ini)：空间实例识别；本次还检查了本机安装版本。
- [Unity Mesh.bindposes](https://docs.unity3d.com/2021.3/Documentation/ScriptReference/Mesh-bindposes.html)：绑定姿态与骨骼数组的对应关系，说明跨骨架不能只按同序号连接。

## 4. 最小试验顺序

1. **当前版本只读确认。** 从 A 的主控 Entity 解析 modelCom，记录真实组件类型、modelId、模型根、Animator；从 B 记录相同信息，确认 B 的模型表 ID。解析候选方法并检查实现/调用链，不复用旧 RVA。
2. **一次性强制换模。** 优先研究 `ChangeMainModelSync(B_modelId)`。调用应安排在经确认的主线程安全阶段，不能因为现有 PreLateTick 能写骨骼，就认定其中也适合销毁和重建模型。不每帧重复换模。
3. **先看 B 是否出现。** 接受暂时 T pose、比例不合、武器挂点异常等结果，分别记录静止、走跑、一个普通攻击的表现；不在首次原型里承诺跨体型兼容。
4. **验证 B 的现成 Mod。** 比较 Mod 开关前后；检查身体、头发、附件、远近 LOD 与阴影。仅主视角某块身体成功，不能算整个 Mod 已兼容。
5. **核对 A 的游戏身份。** 对照换模前后 Entity、角色 ID、属性、技能与移动/碰撞行为。视觉变化成功和“属性都不变”分别验收。
6. **恢复与清理。** 记录原模型 ID，验证恢复、切角色、传送和场景卸载，重新获取所有模型/骨骼引用。恢复接口本身是否完整有效也需实测。

若原生换模入口无法用于玩家，可退到“隐藏 A 的渲染，加载完整 B 外观并跟随 A”作为可见性和 Mod 兼容实验。保留 A 原有逻辑/碰撞，额外 B 对象只承担显示；其动画同步、GPU 骨架注册与清理仍需单独解决。

跨体型按同骨架组 → 不同比例组 → 男女骨架逐步试验。不同骨架的核心问题包含层级/路径、绑定姿态、额外骨骼、武器与技能挂点，不能靠统一缩放或胸骨骼改名解决。

本轮到此为静态可行性研究：**旧技术找回、候选原生接口找到、XXMI 兼容所依赖的条件明确；实际换模结果尚未验证。**
