# 灰烬渡口

[在线试玩](https://2361297687.github.io/ah2/?v=14) · [技术基线与镜头校准](docs/architecture.md)

[八方向面部近景](docs/profile.png) · [全身转面与步态](docs/stride.png) · [角色实机近景](docs/fighter.png) · [网页版压缩包](releases/Web.zip)

## 第十四版 · 湖畔蘑菇村

从广场向北，沿石路穿过睡莲池上的木桥，走到岸边能看到湖水、青山和远处的村落。往南穿过双色蘑菇塔，就能在草地上与猎犬交手。

![蘑菇村广场与石路](docs/ashfall.png)

![村北湖岸与远山](docs/north.png)

场景用 Blender 4.3.2 建模，在 Godot 4.7.2 中实时渲染。保留固定 30° 斜俯视镜头、滚轮缩放和原有触控操作。11 栋房屋共用三种模型，房屋和屋顶仍会自然遮挡角色。木材、石材、树皮和金属沿用原来的材质参数，贴图、日光、雾色和静态阴影已更新。

## 第十三版 · 侧脸、站姿与步态

依据视频与侧身截图调整紫发角色。侧面能看清近侧的棕色眼睛，鼻尖的起伏更小，脸颊圆润地过渡到下巴。耳前的发束沿脸侧落下，后脑的发层向后颈收拢。保留原来的刘海、眼下印记和紫色抽绳短裤。

![同一角色在 Godot 中的八个朝向](docs/profile.png)

这组近景使用游戏中的角色网格和材质，隐藏了城镇与界面，便于对照转身时的轮廓。

### 在游戏里查看

在网页游戏画面内向上滚动鼠标滚轮，镜头会逐步拉近。向下滚动可回到开场视距。横屏最大约放大 9.64 倍，站立角色约占画面高度的 92%。近景下界面移到两侧。用 WASD 或方向键转身，可以查看侧面和背面。

| 拉近镜头后的正面 | 向右移动后停下 |
| --- | --- |
| ![正面站姿](docs/fighter.png) | ![侧面站姿](docs/side.png) |

### 角色与动作

紫发角色站立高约 1.587 米。含头发的头部宽约 0.785 米，前后厚约 0.792 米。站立时双脚靠近，手臂自然垂在胯侧。按 R 切换走跑，用 A 或 D 侧向移动，松开后可以检查左右侧脸。

![从上到下依次为站立转面、行走和奔跑关键帧](docs/stride.png)

上排是六个朝向的站姿。中排是行走时的一个完整周期。下排是奔跑时从一脚落地、屈膝承重、蹬地到下一脚即将落地的半个周期。连续攻击会交替打出上步直拳和后手重拳。受击会后仰、闭眼并打断当前动作。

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

## 村内细节

| 蘑菇喷泉 | 白桦与睡莲池 |
| --- | --- |
| ![水池、喷泉与短旗](docs/shrine.png) | ![白桦、木桥与池塘](docs/oak.png) |
| **南瓜车和路旗** | **南门和草顶石岸** |
| ![木桶、南瓜车与路旗](docs/barrels.png) | ![南门蘑菇塔](docs/wall.png) |
| **橙顶小屋** | **金顶阁楼** |
| ![斑点菌盖、烟囱与花窗](docs/inn.png) | ![金黄色屋顶与双层阁楼](docs/chapel.png) |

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
sha256sum -c docs/quality-v14.sha256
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
- `source/village.py` 定义村庄、湖岸和野外的模型及布局。在项目根目录执行 `blender -b -t 4 --python-exit-code 2 -P source/model.py -- --map-only` 重建村庄、碰撞、光源与 Blender 场景。去掉 `-- --map-only` 会同时重建猎犬。脚本会覆盖对应资源。
- 使用安装了 NumPy、SciPy 和 Pillow 的 Python 运行 `python source/surface.py` 生成地面、远景和静态遮蔽贴图。仅修改建筑布局时，执行 `python source/surface.py --shade` 可单独更新遮蔽贴图。
- 增加中文界面文字后用 fontTools 和 Debian fonts-noto-cjk 执行 `sh source/font.sh`。字体采用 Noto Serif CJK SC Bold 子集。授权见 docs/Noto-LICENSE.txt、docs/Godot-LICENSE.txt 和 https://godotengine.org/license/ 。
