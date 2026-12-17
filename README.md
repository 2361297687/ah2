# 灰烬渡口

[在线试玩](https://2361297687.github.io/ah2/?v=3) · [技术基线与镜头校准](docs/architecture.md) · [Web 压缩包](releases/Web.zip)

![灰烬渡口移动场景](docs/ashfall.png)

原创暗黑奇幻城镇移动 Demo，使用 Godot 4.7.2 和 Blender 4.3.2。只测试探索、步态、镜头与碰撞。生命、法力数值用于观察 HUD 构图。没有对话、战斗和建筑室内。

- 手机横屏体验。左下摇杆轻推行走，推远奔跑。右下按钮切换走跑模式。
- 点地面自动绕障碍，按住超过 170 毫秒后朝指针持续移动，松开即停。
- 电脑支持鼠标、WASD、方向键和 R 切换走跑。也可以点底栏的「奔跑」或「行走」。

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
