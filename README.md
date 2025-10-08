# 行人异常行为监控系统 / Pedestrian Abnormal Behavior Monitoring System

<div align="center">

![Python Version](https://img.shields.io/badge/python-3.7%2B-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-4.5%2B-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10%2B-orange)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![License](https://img.shields.io/badge/license-MIT-blue)

基于AI姿态估计的实时行人异常行为监控系统，可检测徘徊、奔跑和异常移动行为。

A real-time pedestrian monitoring system that detects abnormal behaviors including loitering, running, and erratic movement using MediaPipe Pose estimation.

[安装说明](#快速开始) • [使用文档](#使用说明) • [技术原理](./项目原理与逻辑说明.md) • [问题反馈](#常见问题)

</div>

---

## 📸 系统演示 / Demo

```
┌─────────────────────────────────────────────────────────────┐
│  🚶 行人异常行为监控系统                                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌───────────┐        ┌─────────────────────────────┐     │
│  │ 控制面板   │        │      视频画面                │     │
│  │           │        │                             │     │
│  │ 📁 上传视频│        │   ●──绿框──●  正常行为      │     │
│  │ 📷 启动摄像│        │                             │     │
│  │ ⏹ 停止    │        │   ●══红框══●  ⚠️ 检测到奔跑│     │
│  │           │        │                             │     │
│  ├───────────┤        └─────────────────────────────┘     │
│  │ 检测到的行为│                                            │
│  │ 🚶 徘徊: 3 │        ┌─────────────────────────────┐    │
│  │ 🏃 奔跑: 1 │        │ 检测日志                     │    │
│  │ ⚡ 异常: 0 │        │ [14:23:15] 人物1: 检测到奔跑 │    │
│  ├───────────┤        │ [14:23:10] 人物0: 检测到徘徊 │    │
│  │ 检测参数   │        └─────────────────────────────┘    │
│  │ 徘徊时长   │                                            │
│  │ 奔跑速度   │                                            │
│  │ 转向角度   │                                            │
│  └───────────┘                                            │
└─────────────────────────────────────────────────────────────┘
```

## ✨ 功能特性 / Features

### 🎯 行为检测 / Behavior Detection
- **🚶 徘徊检测 / Loitering**: 检测人物在小范围内停留超过设定时间（默认5秒）
- **🏃 奔跑检测 / Running**: 检测快速移动超过速度阈值（默认150像素/秒）
- **⚡ 异常移动检测 / Erratic Movement**: 检测突然的方向改变（时间窗口内3次以上急转弯）

### 📊 视觉反馈 / Visual Feedback
- **绿色边框 / Green boxes**: 正常行为
- **红色边框 / Red boxes**: 检测到异常行为
- 实时行为标签显示
- 跨帧人物ID追踪
- 调试信息（速度、位移等）

### 🔔 报警系统 / Alert System
- **音频报警 / Audio alarm**: 检测到异常行为时播放提示音
- **视觉警报 / Visual alerts**: 红色警报横幅显示行为类型和人物ID
- **行为计数器 / Behavior counters**: 分别统计各类行为次数
- **检测日志 / Detection log**: 带时间戳的完整检测记录

### ⚙️ 可调参数 / Adjustable Parameters
- 徘徊时长阈值（3-10秒）
- 奔跑速度阈值（150-400像素/秒）
- 异常转向角度（30-120度）
- 所有参数支持GUI实时调节

---

## 🚀 快速开始 / Quick Start

### Windows 安装

```cmd
# 1. 安装依赖（使用清华镜像，速度更快）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 2. 运行GUI程序
python pedestrian_monitoring_gui.py
```

### Linux/macOS 安装

```bash
# 1. 安装依赖
pip3 install -r requirements.txt

# 2. 运行GUI程序
python3 pedestrian_monitoring_gui.py
```

> 📘 **详细安装说明**: 请查看 [安装说明.md](./安装说明.md)

---

## 📁 系统架构 / System Architecture

### 文件结构 / Files
```
pedestrian-abnormal-behavior/
├── behavior_detection.py           # 核心检测引擎
├── pedestrian_monitoring_gui.py    # GUI应用程序（中文界面）
├── requirements.txt                # 依赖包列表
├── README.md                       # 项目说明（本文件）
├── 项目原理与逻辑说明.md            # 详细技术文档
├── 安装说明.md                     # 安装指南
└── *.mp4 / *.avi                   # 测试视频文件
```

### 核心组件 / Components

#### PedestrianTracker（行人追踪器）
负责单个行人追踪：
- 位置历史记录（30帧 ≈ 1.5秒 @ 20 FPS）
- 时间戳追踪
- 行为状态管理
- 速度和位移计算

#### BehaviorDetector（行为检测器）
主检测系统：
- MediaPipe Pose姿态估计集成
- 多人追踪和ID分配
- 行为分析算法
- 帧处理流水线

---

## 📖 使用说明 / Usage

### GUI控制面板

1. **📁 上传视频**: 处理预录制的视频文件
   - 支持格式: MP4, AVI, MOV, MKV
   - 点击按钮选择视频文件

2. **📷 启动摄像头**: 实时摄像头监控
   - 自动检测可用摄像头
   - 点击再次停止摄像头

3. **⏹ 停止**: 停止所有监控活动

4. **参数滑块**: 实时调整检测灵敏度
   - 向左调整 = 更敏感
   - 向右调整 = 更宽松

### 命令行模式（无GUI）

```bash
# 直接使用检测引擎（终端输出）
python3 behavior_detection.py
```

---

## 🔧 技术细节 / Technical Details

### 帧率 / Frame Rate
- **摄像头 / Webcam**: 20 FPS处理速率
- **视频文件 / Video files**: 最高20 FPS（自适应视频帧率）
- **历史窗口 / History window**: 30帧（~1.5秒）

### 检测算法 / Detection Algorithms

**徘徊检测 / Loitering Detection:**
```
1. 追踪5秒窗口内的位置变化
2. 计算总位移
3. 如果位移 < 30像素 → 判定为徘徊
4. 必须持续满足阈值时间
```

**奔跑检测 / Running Detection:**
```
1. 计算最近5帧的速度
2. 速度 = 距离 / 时间
3. 如果速度 > 150 px/s 且连续3帧 → 判定为奔跑
```

**异常移动检测 / Erratic Movement Detection:**
```
1. 分析帧间方向向量
2. 计算角度变化
3. 如果20帧窗口内有2+次转向>60° → 判定为异常移动
4. 忽略小幅移动（< 3像素）
```

### 追踪系统 / Tracking System
- 基于位置匹配（100像素半径）
- 自动分配人物ID
- 2秒后清理过期追踪器
- 支持同时追踪多人

---

## ❓ 常见问题 / FAQ

### Q1: 为什么正常走动被识别为奔跑？

**A**: 速度阈值设置过低。解决方案：
- 通过GUI将"奔跑速度阈值"滑块向右调至200-250
- 或编辑`behavior_detection.py`，修改`running_speed_threshold = 200`

### Q2: 为什么转圈检测不到异常移动？

**A**: 角度阈值设置过高。解决方案：
- 通过GUI将"异常转向角度"滑块向左调至45-50度
- 确保移动幅度足够大（>3像素/帧）

### Q3: Windows摄像头无法打开？

**A**: 常见原因：
- 摄像头被其他程序占用（关闭QQ、微信等）
- 权限问题（以管理员身份运行）
- 驱动问题（更新摄像头驱动）

### Q4: 中文显示乱码？

**A**: 字体问题。解决方案：
- Windows: 确保已安装"Microsoft YaHei"字体
- Linux: `sudo apt install fonts-noto-cjk -y`

### Q5: 性能卡顿，帧率低？

**A**: 降低分辨率或模型复杂度：
```python
# 在behavior_detection.py中修改
model_complexity = 0  # 从1改为0
```

> 📘 **更多问题**: 查看 [安装说明.md](./安装说明.md) 的常见问题部分

---

## 📚 文档索引 / Documentation

| 文档 / Document | 说明 / Description |
|---------------|-------------------|
| [README.md](./README.md) | 项目概述和快速开始 |
| [项目原理与逻辑说明.md](./项目原理与逻辑说明.md) | 详细技术原理、算法解析 |
| [安装说明.md](./安装说明.md) | 完整安装指南和问题排查 |
| `requirements.txt` | Python依赖包列表 |

---

## 🛠️ 技术栈 / Tech Stack

| 组件 / Component | 技术 / Technology | 用途 / Purpose |
|----------------|------------------|---------------|
| **姿态估计** | MediaPipe Pose | 人体关键点检测 |
| **视频处理** | OpenCV | 视频采集和图像处理 |
| **数值计算** | NumPy | 向量运算和数学计算 |
| **图形界面** | Tkinter | 跨平台GUI框架 |
| **音频警报** | Pygame | 声音播放 |
| **图像转换** | Pillow | 图像格式转换 |

---

## ⚠️ 已知限制 / Limitations

1. **单人姿态检测**: MediaPipe Pose一次只检测一人
   - 真正多人需要结合人物检测器（YOLO/SSD）
2. **像素依赖阈值**: 阈值与分辨率相关
   - 不同摄像头距离影响速度计算
3. **2D平面追踪**: 无深度感知
   - 向摄像头方向移动无法准确测量
4. **遮挡处理**: 人物重叠时性能下降
5. **光照敏感**: 弱光环境下性能降低

---

## 🔮 未来改进 / Future Enhancements

- [ ] 真正的多人姿态检测
- [ ] 深度感知追踪（立体摄像头）
- [ ] 机器学习行为分类
- [ ] 云端日志和分析
- [ ] 移动端App
- [ ] 邮件/短信警报
- [ ] 事件视频录制
- [ ] 热力图可视化

---

## 📄 许可证 / License

MIT License - 自由使用、修改和分发

---

## 🙏 致谢 / Credits

本项目基于开源技术构建：

- **MediaPipe** by Google - 提供强大的姿态估计能力
- **OpenCV** - 提供计算机视觉基础功能
- **Pygame** - 提供音频播放功能
- **Python Community** - 提供优秀的开发生态

---

## 📞 支持与反馈 / Support

如果您在使用过程中遇到问题或有改进建议：

1. **查看文档**:
   - [安装说明.md](./安装说明.md) - 安装问题
   - [项目原理与逻辑说明.md](./项目原理与逻辑说明.md) - 技术细节

2. **自行调试**:
   - 使用GUI参数滑块调整检测灵敏度
   - 查看终端输出的调试信息

3. **教学使用**:
   - 本项目适合用于计算机视觉、Python编程、AI应用等课程教学
   - 欢迎教师和学生基于本项目进行学习和二次开发

---

<div align="center">

**💡 项目用途 / Project Purpose**

本项目为**教育和研究**目的开发，适用于：
- 🎓 高校计算机视觉课程实验
- 📚 Python编程学习项目
- 🔬 行为识别算法研究
- 🛡️ 智能安防技术学习

**使用本项目请遵守相关法律法规，尊重隐私权**

---

Made with ❤️ for educational purposes | 开源项目，欢迎学习交流

</div>
