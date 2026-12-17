# 铃兰村 · 花开日

![村庄广场](docs/village.png)

用 Godot 4.7.2 和 Blender 4.3.2 制作的原创横屏探索 Demo。沿彩旗穿过村庄，认识三位村民。开局站在花匠小满身边，向左绕过喷泉能找到面包师麦叔，向右过桥是采星人露露。沿河向上还有一座桥。

## 操作

- 拖动左下摇杆，轻推慢走，推远奔跑，松手停止。也可以点地面自动绕路，拖动更新目的地。方向相对屏幕。
- 在村民附近按右下「对话」，或直接点角色靠近交谈。点击画面继续和结束。每人有两段话，首次读完计入右上角「相识」。本次进度只保存在内存中。
- 电脑支持鼠标、WASD 或方向键。E、空格、回车可以交谈，Esc 离开对话。

## 启动和构建

用 Godot 4.7.2 导入根目录的 project.godot 并按 F5。运行时直接读取工程内的 GLB 和字体，无须安装 Blender 或 Python。命令行在仓库根目录执行。

```sh
godot --headless --import
godot --headless --script tests/smoke.gd --quit-after 10
godot
```

测试应显示三个 NPC 编号与 PASS。安装与引擎匹配的导出模板，Android 还需要在 Godot 编辑器设置中配置 JDK 与 Android SDK。测试 APK 使用调试签名，面向 Android 7.0+ ARM64，非商店发行包。

```sh
mkdir -p build
touch build/.gdignore
godot --headless --export-debug Android
godot --headless --export-release Web
python3 -m http.server 8080 --directory build
```

Web 版需要 WebGL 2 和 HTTP 服务。移动浏览器请手动转到横屏。单线程导出，不要求跨源隔离。安卓原生版锁定横屏。尚未在实体手机上评测帧率、发热和异形屏适配。

## 维护

- [技术基线、参数与后续路线](docs/architecture.md) 保存上一轮分析。本阶段仅覆盖走跑与交谈，不含战斗、背包、存档、室内切换和音频。
- village.gd 使用 45° 舞台旋转，35° 下俯正交相机，常规画幅全高 13.8，距离 20，跟随时间常数 40 ms。走跑使用分段关节旋转。地面网格间隔 0.25 米，AStarGrid2D 绕障，地面移动和转向按 60 Hz 更新，角色半径 0.32 米。房屋、树冠和摊位挡住主角时在屏幕中央开可视窗口。
- hud.gd 以 1280×720 为基准扩展画幅，跟踪触点 ID。交谈距离 3.15 米。调试触控时可以用鼠标拖摇杆。
- source/Village.blend 是可编辑的建模场景，使用顶点颜色。source/model.py 是几何、配色、障碍数据与 GLB 导出的源脚本。修改脚本后从根目录执行 `blender -b -t 4 -P source/model.py` 将重新生成 GLB、obstacles.json 和 blend。请先另存手工改模成果。美术用顶点光照、地表烘焙阴影与动态脚底投影，未开启实时阴影贴图。
- 中文使用 Noto Sans CJK SC Bold 子集。增改文案后，安装 fontTools 与 Debian fonts-noto-cjk，再执行 `sh source/font.sh` 并重新导入。授权见 docs/Noto-LICENSE.txt、docs/Godot-LICENSE.txt 和 https://godotengine.org/license/ 。
