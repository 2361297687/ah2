# 灰烬渡口

[在线试玩](https://2361297687.github.io/ah2/?v=5) · [技术基线与镜头校准](docs/architecture.md) · [Web 压缩包](releases/Web.zip)

![灰烬渡口移动场景](docs/ashfall.png)

原创暗黑奇幻城镇与近战 Demo，使用 Godot 4.7.2 和 Blender 4.3.2。沿用第三版房屋和角色的画质参数。房屋、屋顶和城墙保持不透明，角色会被前景自然遮挡。

## 去村外试剑

点击顶部「前往南门」，或者从广场向屏幕下方走出南门。枯骨荒原有四只灰烬猎犬。怪物会巡逻、追击和扑咬。退回村内可以脱战、恢复生命。角色倒下后会在广场复活。

![南门](docs/gate.png)

| 操作 | 效果 |
| --- | --- |
| 轻点敌人或鼠标左键点敌人 | 自动靠近，转身挥一剑。按住会对该目标连击 |
| 手机右下攻击键或空格键 | 优先锁定十米内最近敌人，无目标时朝当前方向挥剑。按住可连续攻击并在击杀后选下一个目标 |
| Shift 加左键或鼠标右键 | 朝指针方向原地出剑，不会追上去 |
| 点地面或长按地面 | 短按自动绕障，超过 170 毫秒后持续朝指针移动，松开即停 |
| 左侧摇杆、WASD 或方向键 | 手动移动。摇杆轻推慢走，推远奔跑。右侧走跑键、底栏或 R 可切换走跑模式 |

![灰烬猎犬受击](docs/combat.png)

本轮只开放基础近战。法力仍为占位值，未接入技能、装备、掉落、对话与建筑室内。

## 广场与城防

第五版细化了广场的守卫雕像、树木、橡木桶和城墙。旗面固定在横杆上，旗身和下摆随风摆动。纹章直接绘制在布面上。下图使用引擎近景机位检查细节。

| 广场雕像 | 树皮、枝叶和盘根 |
| --- | --- |
| ![持剑守卫和短旗](docs/shrine.png) | ![道路旁的树](docs/oak.png) |
| **木桶和路旗** | **南门与城墙** |
| ![橡木桶](docs/barrels.png) | ![南门外侧](docs/wall.png) |

## 建筑和卫士模型

广场两侧的旅店和礼拜堂分别使用挑窗和圆形花窗，沿路还可以看到红瓦行会馆。卫士换上分层板甲、面甲、鸢形盾和绣纹披风。广场图保留游戏原始构图，以下特写在引擎内另设近景机位拍摄。游戏中的镜头仍为固定正交视角。

| 旅店 | 礼拜堂 |
| --- | --- |
| ![旅店](docs/inn.png) | ![礼拜堂](docs/chapel.png) |
| **剑盾和板甲** | **绣纹披风** |
| ![卫士正面](docs/sentinel.png) | ![卫士背面](docs/mantle.png) |

## 运行

在 Godot 导入 project.godot 后按 F5。源码已附 GLB、贴图和中文字体子集。命令行可在根目录执行以下检查，确认输出三组帧率测试结果与 PASS。

```sh
godot --headless --import
godot --headless --script tests/smoke.gd --quit-after 10
godot --headless --script tests/combat.gd --quit-after 10
godot --headless --script tests/banners.gd --quit-after 10
sha256sum -c docs/quality-v3.sha256
godot
```

Web 压缩包解压后要通过 HTTP 服务运行。在解压目录内执行 `python3 -m http.server 8000 --bind 127.0.0.1`，用支持 WebGL 2 的浏览器访问 http://127.0.0.1:8000/ 。

安装对应导出模板后可重建。Android 需要另配 JDK 和 Android SDK。测试包为 ARM64 调试签名版。GitHub Pages 从独立的 gh-pages 分支根目录发布。

```sh
mkdir -p build
touch build/.gdignore
godot --headless --export-release Web
godot --headless --export-debug Android
```

## 可编辑资源

- source/Ashfall.blend 保存可编辑网格与顶点颜色。最终相机、材质、关节及灯光由 Godot 在运行时设置。
- 在项目根目录执行 `blender -b -t 4 -P source/model.py` 重建网格、碰撞、火源与 blend 文件。会覆盖相应资源，手工修改请先另存。之后用安装了 NumPy、SciPy 和 Pillow 的 Python 运行 `python source/surface.py` 更新贴图。
- 增加中文界面文字后用 fontTools 和 Debian fonts-noto-cjk 执行 `sh source/font.sh`。字体采用 Noto Serif CJK SC Bold 子集。授权见 docs/Noto-LICENSE.txt、docs/Godot-LICENSE.txt 和 https://godotengine.org/license/ 。
