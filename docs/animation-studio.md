# WildlifeAnimationStudio 技术设计与使用说明（`animation-gen`）

面向科普纪录片与科学机制重建的 **原生 C++17 多线程过程化动物动画工作站**（当前演进至 `v3.1.1`）。输入声明式 JSON 分镜或命令行参数，完全离线输出无声 `H.264 BT.709 MP4` 或审片单帧 `PNG`——零 GPU/显存依赖、零第三方 Python 包、零神经网络幻觉。

---

## 1. 技术架构与多版本兼容路由

```text
命令行参数或分镜 JSON ──┐
animals/catalog.json ───┴─► animation-gen (Python 3 标准库编排器)
                              ├─ 按 version 字段 / 开关自动分发：
                              │   v1 / v2 / v2.3 / v2.7 (--studio) / v3.0 (--v3) / v3.1.1 (--v31)
                              ├─ validate -> 校验字段、物种环境动作组合、总帧数
                              ├─ inspect  -> 输出事件帧表（咬合/眨眼/接触点）供配音与 SFX 对齐
                              ├─ still    -> 单帧直出 PNG 核对构图与切点
                              └─ render / demo
                                   ↓ 编译后分镜计划经 stdin 传入
                            C++17 多线程软光栅器 (指纹缓存自动编译 bin/renderer-*)
                                   ↓ 各线程并行绘帧，按严格帧序输出
                            RGB24 stdout ──管道──► FFmpeg (libx264 / BT.709 / +faststart)
                                                   ↓ 临时目录写完 -> FFprobe 校验 -> 原子发布
                                             最终无声 MP4（防误覆盖，需 --force 才替换）
```

### 核心工程亮点
1. **完全确定性与可复现性**：相同 JSON 与 `seed` 在单线程与多线程（`--jobs 1..12`）下产出逐像素一致结果；内置自动化回归测试覆盖串并行一致性、几何接触误差与横竖屏安全。
2. **源码指纹自动编译缓存**：根据 CPU 架构、编译参数与源码目录 `.cpp/.hpp` 计算哈希指纹，首次运行或改代码后自动调用 `clang++ -O3 -std=c++17 -pthread` 编译缓存二进制，无手动构建负担。
3. **版本冻结保护历史成片**：`v1` 到 `v3.1.1` 并行共存，旧工程 JSON 无需修改即可自动路由回对应引擎复现，新特性全部增量演进在独立目录。

---

## 2. 引擎演进与 v3.0 / v3.1.1 视觉突破

| 版本 | 入口开关 | 核心能力 |
| :--- | :--- | :--- |
| **v1.0 / v2.0** | `--legacy` / `--v2` | 基础海洋/海面/草原/森林光栅化、光学水深衰减、粒子与声呐特效 |
| **v2.3 / v2.7** | `--motion` / `--studio` | 生态光照、扩展角色库、12 种机位轨迹、横竖构图自适应与跨集检查 |
| **v3.0** | `--v3` | 陆生巨兽专精引擎：程序化 512×512 Voronoi 鳞片、泛化零滑动前向双段足部 IK（锁地面世界坐标）、咬合骨裂事件时间轴 |
| **v3.1 / v3.1.1** | `--v31`（最新） | 多物种物理材质与接触统一引擎：鲸类湿膜表皮与齿痕、鲨鱼盾鳞微法线、海豹干湿毛发分界、翼龙透光翼膜纤维、通用双角膜高光动物眼；支持 `autoSeparate` 多海洋动物 Z 轴自动避让、海豹冰面鳍锁 (`ice_hold`) 与翼龙双骨肘部可达约束 |

---

## 3. 标准制作流程与命令速查

```bash
# 1. 环境体检与可用模型/动作查询
animation-gen --v31 doctor
animation-gen list

# 2. 创建分镜模板 -> 校验 -> 导出事件帧表（供配音与音效落点对齐）
animation-gen --v31 init shots.json
animation-gen validate shots.json
animation-gen inspect shots.json -o framing_events.json

# 3. 切点与构图抽帧核查（先看首/中/尾帧，杜绝白渲）
animation-gen still shots.json --at 0.0 -o review/first.png
animation-gen still shots.json --at 4.0 -o review/cut.png

# 4. 720p 极速审片 -> 1080p 正式母片（接入 4K 管线时再统一 Lanczos 升采样）
animation-gen render shots.json --size 1280x720 --crf 21 -o review/preview.mp4
animation-gen render shots.json --size 1920x1080 --fps 30 --jobs 6 -o renders/shot_01.mp4

# 5. 9:16 竖屏 Short 原生竖构图渲染
animation-gen render short_shots.json --size 1080x1920 --fps 30 -o renders/short_01.mp4
```

### 科学伦理与合成约定
- **显式标注科学重建**：所有程序化动物动画镜头在与实拍混剪时，必须在画面角标清晰标注 `ANIMATED RECONSTRUCTION` 或 `HISTORICAL RECONSTRUCTION`，严格区分科学机制推演与野外实拍观测。
- **纯画面解耦交付**：本工作站只输出无声干净画面（可选 `--clean-plate` 供二次合成），旁白、词级字幕与 `-14 LUFS` 混音统一交由 `Voice Studio` + FFmpeg/Remotion/CapCut 完成。
