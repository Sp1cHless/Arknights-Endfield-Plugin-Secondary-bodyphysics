# Zipline 频率被错误拟合为低频

2026-10-19，用户报告多个角色的 zipline 配置为 3 Hz，实际看起来不到 1 Hz。游戏日志直接确认了这一问题：

```text
[CLIP] A_actor_lady_interact_zipline_sp_02 dur=6.000s
[FREQ] gait=4 cfg=3.00 meas=0.34 use=0.35
[CLIP] A_actor_girl_interact_zipline_sp_01 dur=6.000s
[FREQ] gait=4 cfg=3.00 meas=0.33 use=0.34
```

原因是将步态的“一圈动画对应两次摆动”映射用于 zipline。其交互动画周期约 6 秒，拟合因此把配置的 3 Hz 拉到约 `2/6 = 0.333 Hz`，并按角色和步态缓存。相位跟随也使用了同一个不适用的慢时钟。此前四步态矩阵只使用了合成周期，未覆盖 zipline 的实际长周期含义。

修复：

- 仅 Walk/Run/Sprint 可使用步态 normalizedTime 进行频率拟合和 PLL 跟随。
- Zipline 保留分类、写入和振幅行为，频率使用当前预设值；已有 `auto_frequency` / `phase_align` 字段不启用这套步态映射，不修改用户参数。
- 频率目标选择不接受 zipline 的旧拟合值，频率状态准备时清理其旧缓存；直接调用拟合入口同样拒绝生成 zipline 拟合或相位参考。
- 将快速频率切换与相位参考资格分开，zipline 仍有原先的平滑快速切换。

验证：

- 新增回归在旧代码上出现 15 项失败，覆盖真实命名的 lady/girl zipline 片段和 6 秒循环。
- 修复后 450 项 C++ 测试、32 项 Manager 迁移测试、10 项打包测试、序列化检查、硬编码扫描、JSON 检查和完整 Runtime 构建通过。
- 覆盖错误缓存、手动频率 1.3/3/4.5 Hz、20/60/144 fps 下的频率响应和实际相位速度，以及四种步态之间切换的矩阵。Ground 步态仍进行原有拟合。
- 本轮尚未完成安装后的实机确认；不能将纯逻辑回放当作新 DLL 的游戏实测。

证据：`artifacts/zipline-frequency-20261019/before_probe.log`、`verify_zipline_before_fix.log`、`verify_zipline_fix.log`。
