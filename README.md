# 灰烬渡口

[在线试玩](https://2361297687.github.io/ah2/?v=12) · [技术基线与镜头校准](docs/architecture.md)

[八方向面部近景](docs/profile.png) · [角色实机近景](docs/fighter.png) · [网页版压缩包](releases/Web.zip)

原创暗黑奇幻城镇与近战 Demo，使用 Godot 4.7.2 和 Blender 4.3.2。沿用原有房屋和地面的画质参数。房屋、屋顶和城墙保持不透明，角色会被前景自然遮挡。

## 第十二版 · 角色面部与侧影

按原图的正面和斜背面校对角色。保留眉眼位置、眼下印记和短裤样式，重塑眼眶、面颊、鼻尖、唇线、下颌和耳廓。两侧的发束绕开耳朵，后脑的发尾分层收向颈部。

![同一角色在 Godot 中的八个朝向](docs/profile.png)

这组近景使用游戏中的角色网格和材质，隐藏了城镇与界面，便于对照转身时的轮廓。原图未提供正侧视图，侧脸深度按转面效果补建。

### 在游戏里查看

在网页游戏画面内向上滚动鼠标滚轮，镜头会逐步拉近。向下滚动可回到开场视距。横屏最大约放大 9.64 倍，站立角色约占画面高度的 92%。近景下界面移到两侧。用 WASD 或方向键转身，可以查看侧面和背面。

![滚轮拉到最近时的游戏画面](docs/fighter.png)

### 角色与动作

紫发角色站立高约 1.586 米。头部宽约 0.787 米、前后厚约 0.663 米，沿用上一版的整体尺寸和动作。

从广场向左或向右跑，可以看清侧面的蹬地、腾空和屈膝落地。奔跑采用独立的 32 帧循环，肩膀和骨盆反向转动，左右手随步伐交替摆动。连续攻击会交替打出上步直拳和后手重拳。受击会后仰、闭眼并打断当前动作。

![广场默认视距](docs/ashfall.png)

## 去村外试拳

点击顶部「前往南门」，或者从广场向屏幕下方走出南门。枯骨荒原有四只灰烬猎犬。猎犬在 7.6 米内发现玩家后持续追击。把玩家与猎犬出生点的距离拉到 16 米以外，它就会放弃追击、自行返回。退回村内可以脱战、恢复生命。角色倒下后会在广场复活。

![南门](docs/gate.png)

| 操作 | 效果 |
| --- | --- |
| 鼠标滚轮向上或向下 | 拉近或拉远镜头，最远为开场视距 |
| 轻点敌人或鼠标左键点敌人 | 自动靠近，转身打一拳。按住会对该目标连击 |
| 手机右下攻击键或空格键 | 优先锁定十米内最近敌人，无目标时朝当前方向出拳。按住可连续攻击并在击杀后选下一个目标 |
| Shift 加左键或鼠标右键 | 朝指针方向原地出拳，不会追上去 |
| 点地面或长按地面 | 短按自动绕障，超过 170 毫秒后持续朝指针移动，松开即停 |
| 左侧摇杆、WASD 或方向键 | 手动移动。摇杆轻推慢走，推远奔跑。右侧走跑键、底栏或 R 可切换走跑模式 |

![灰烬猎犬受击](docs/combat.png)

悬停或攻击时，屏幕中上方显示一只猎犬的名称和生命值，橙圈标出对应目标。攻击中优先显示正在交手的猎犬。

![灰烬猎犬的骨面、弯角和鬃毛](docs/hound.png)

玩家左右手交替出拳，命中率为 88%，每次命中造成 12 点伤害。猎犬扑咬命中率为 75%，伤害为 7 点。显示「未命中」时不扣血。受伤会打断动作并后仰，双方均有 160 毫秒僵直，连续受击会重新计时。

本版只开放拳击和扑咬。施法计时和受击取消已接入，暂时没有可用技能。法力为占位值，未接入装备、掉落、对话与建筑室内。

## 广场与城防

第五版细化了广场的守卫雕像、树木、橡木桶和城墙。旗面固定在横杆上，旗身和下摆随风摆动。纹章直接绘制在布面上。下图使用引擎近景机位检查细节。

| 广场雕像 | 树皮、枝叶和盘根 |
| --- | --- |
| ![持剑守卫和短旗](docs/shrine.png) | ![道路旁的树](docs/oak.png) |
| **木桶和路旗** | **南门与城墙** |
| ![橡木桶](docs/barrels.png) | ![南门外侧](docs/wall.png) |

## 建筑

广场两侧的旅店和礼拜堂分别使用挑窗和圆形花窗，沿路还可以看到红瓦行会馆。游戏使用固定角度的正交镜头，鼠标滚轮可调节视野大小。

| 旅店 | 礼拜堂 |
| --- | --- |
| ![旅店](docs/inn.png) | ![礼拜堂](docs/chapel.png) |

## 运行

在 Godot 导入 project.godot 后按 F5。源码已附角色动作数据、场景和猎犬 GLB、贴图和中文字体子集。命令行可在根目录执行以下检查，确认输出三组帧率测试结果与 PASS。

```sh
godot --headless --import
godot --headless --script tests/smoke.gd --quit-after 10
godot --headless --script tests/combat.gd --quit-after 10
godot --headless --script tests/fighter.gd --quit-after 10
godot --headless --script tests/zoom.gd --quit-after 10
godot --headless --script tests/duel.gd --quit-after 10
godot --headless --script tests/banners.gd --quit-after 10
sha256sum -c docs/quality-v3.sha256
godot
```

Web 压缩包解压后要通过 HTTP 服务运行。在解压目录内执行 `python3 -m http.server 8000 --bind 127.0.0.1`，用支持 WebGL 2 的浏览器访问 http://127.0.0.1:8000/ 。

安装对应导出模板后可重建。Android 需要另配 JDK 和 Android SDK。Android 导出预设使用 ARM64。GitHub Pages 从独立的 gh-pages 分支根目录发布。

```sh
mkdir -p build
touch build/.gdignore
godot --headless --export-release Web
godot --headless --export-debug Android
```

## 可编辑资源

- `source/hero/` 保存角色的 Blender 建模和动作源码。使用 Python 3.13、bpy 5.1.0 和 NumPy 2.3.3 运行 `python source/hero/bake.py` 可重建 `art/fighter.bin`。Godot 运行时直接读取该文件。
- `source/Ashfall.blend` 包含城镇、猎犬和当前角色的可编辑静态网格。修改角色后先运行上一步，再重建此场景。
- 在项目根目录执行 `blender -b -t 4 -P source/model.py` 重建网格、碰撞、火源与 blend 文件。会覆盖相应资源，手工修改请先另存。之后用安装了 NumPy、SciPy 和 Pillow 的 Python 运行 `python source/surface.py` 更新贴图。
- 增加中文界面文字后用 fontTools 和 Debian fonts-noto-cjk 执行 `sh source/font.sh`。字体采用 Noto Serif CJK SC Bold 子集。授权见 docs/Noto-LICENSE.txt、docs/Godot-LICENSE.txt 和 https://godotengine.org/license/ 。
