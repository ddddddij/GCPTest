# GCPTest - AI-Powered Agentic Test Case Generator

一个基于 **Agentic 架构**的 AI 驱动 Python 测试用例自动生成平台，支持智能迭代测试生成、实时覆盖率分析和可视化进度展示。

## 项目简介

GCPTest 是一个利用大语言模型（GLM-4）和多 Agent 协作架构自动生成高质量 Python 测试用例的 Web 应用。系统采用**迭代式生成策略**，通过多轮分析-生成-执行-优化循环，自动提升测试覆盖率直至达到目标。

### 核心亮点

- 🤖 **Agentic 多 Agent 架构**：4 个专业 Agent 协同工作
- 🔄 **迭代式测试生成**：自动多轮优化，智能补充测试用例
- 📊 **三维覆盖率分析**：行覆盖率、分支覆盖率、函数覆盖率
- 🎬 **实时进度可视化**：SSE 流式传输，实时展示迭代过程
- ✅ **Pytest 执行结果**：完整显示测试执行详情
- 💬 **AI 聊天助手**：支持上下文的智能对话

## 主要功能

### 1. Agentic 迭代式测试生成

系统采用 **4 个专业 Agent** 协同工作：

#### Agent 角色分工
- **Code Analyzer Agent**：代码分析专家
  - 分析函数、类、分支结构
  - 识别边界条件和异常类型
  - 计算代码复杂度

- **Test Generator Agent**：测试生成专家
  - 初始测试用例生成
  - 基于覆盖率缺口的补充测试生成
  - 智能推理边界条件

- **Test Executor Agent**：测试执行专家
  - 运行 pytest 测试
  - 收集覆盖率数据
  - 捕获测试执行输出

- **Coverage Analyzer Agent**：覆盖率分析专家
  - 分析未覆盖的代码行
  - 识别未覆盖的分支
  - 生成优化建议

#### 迭代流程

```
初始化
   ↓
[阶段 1] 代码分析 (执行一次)
   ↓
┌─────────────────────────────┐
│  迭代循环 (最多 3 轮)        │
│  ├─ [阶段 2] 生成测试用例   │
│  ├─ [阶段 3] 执行测试       │
│  ├─ [阶段 4] 分析覆盖率     │
│  └─ 检查是否达到目标        │
└─────────────────────────────┘
   ↓
完成 (达到目标或最大迭代次数)
```

### 2. 实时可视化进度展示

- **迭代进度卡片**：每轮迭代的实时状态
- **阶段状态动画**：运行中/已完成/错误状态可视化
- **覆盖率进度条**：实时显示覆盖率提升过程
- **详细统计信息**：测试数量、覆盖行、缺口分析

### 3. 全面的代码覆盖率分析

- **行覆盖率（Line Coverage）**：统计代码行执行情况
- **分支覆盖率（Branch Coverage）**：分析条件分支覆盖（if/else 等）
- **函数覆盖率（Function Coverage）**：检测函数调用覆盖
- **覆盖率缺口识别**：精确定位未覆盖的代码和分支

### 4. Pytest 执行结果展示

- 完整的测试执行输出
- 每个测试用例的通过/失败状态
- 详细的错误信息和堆栈跟踪
- 测试执行统计（总数、通过数、失败数）

### 5. AI 聊天助手

- 实时对话功能
- 支持上下文记忆（保留最近 20 轮对话）
- 代码块高亮显示和一键复制
- 清空对话历史功能

### 6. 测试结果管理

- 在线查看生成的测试代码
- 下载测试用例文件
- 一键复制测试代码
- 查看多维度覆盖率报告

## 技术栈

### 后端

- **Flask 3.0+**：Web 框架
- **Python 3.8**：核心语言
- **Pytest 8.3+**：测试框架
- **Coverage.py 7.6+**：覆盖率分析工具
- **AST**：Python 抽象语法树解析

### AI 服务

- **GLM-4 Flash**：智谱 AI 大语言模型
- **CodeGeex API**：API 接口

### 前端

- **HTML5/CSS3**：页面结构和样式
- **JavaScript (ES6+)**：交互逻辑
- **Server-Sent Events (SSE)**：实时数据流传输
- **Font Awesome**：图标库

### 部署

- **Docker**：容器化
- **Docker Compose**：服务编排

## 项目结构

```
GCPTest/
├── app.py                      # Flask 主应用程序
├── GLMService.py               # AI 服务封装类
├── config.py                   # 配置文件
├── Dockerfile                  # Docker 镜像配置
├── docker-compose.yml          # Docker Compose 配置
├── README.md                   # 项目文档
│
├── agents/                         # Agent 模块
│   ├── base_agent.py               # Agent 基类
│   ├── code_analyzer_agent.py      # 代码分析 Agent
│   ├── test_generator_agent.py     # 测试生成 Agent
│   ├── test_executor_agent.py      # 测试执行 Agent
│   └── coverage_analyzer_agent.py  # 覆盖率分析 Agent
│
├── workflow/                   # 工作流编排
│   ├── orchestrator.py         # 工作流编排器（状态回调、迭代控制）
│   └── state.py                # 测试生成状态管理
│
├── utils/                      # 工具模块
│   └── __init__.py
│
├── templates/                  # 前端模板
│   └── index.html              # 主页面（迭代可视化UI）
│
├── static/                     # 静态资源
│   └── style.css               # 样式文件
│
├── uploads/                    # 上传文件存储目录
│   ├── *.py                    # 用户上传的源代码
│   └── test_*.py               # 生成的测试文件
│
└── doc/                        # 项目文档
    ├── AGENTIC_IMPLEMENTATION_PLAN.md
    └── AGENTIC_INTEGRATION_COMPLETE.md
```

## 安装和运行

### 前置要求

- Docker
- Docker Compose
- 智谱 AI API 密钥

### 使用 Docker 运行（推荐）

1. **克隆项目**
```bash
git clone <repository-url>
cd GCPTest
```

2. **配置环境变量**

编辑 `docker-compose.yml` 文件，设置以下环境变量：
```yaml
environment:
  - CODEGEEX_API_URL=https://open.bigmodel.cn/api/paas/v4/chat/completions/
  - CODEGEEX_API_KEY=your_api_key_here
  - MODEL_ID=your_model_id
```

3. **启动服务**
```bash
docker-compose up --build
```

4. **访问应用**

打开浏览器访问：`http://localhost:6007`

### 本地运行

1. **安装依赖**
```bash
pip install Flask requests pytest pytest-cov coverage
```

2. **设置环境变量**
```bash
export CODEGEEX_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions/"
export CODEGEEX_API_KEY = your_api_key
export MODEL_ID = your_model_id
```

3. **运行应用**
```bash
python app.py
```

## 使用方法

### 1. 生成测试用例

1. 在主页选择 "Generate Test Cases" 选项卡
2. 在文本框中输入测试需求（如："生成全面的测试用例，包括边界情况和异常处理"）
3. 设置目标覆盖率（默认 90%）
4. 点击 "Select File" 上传 Python 源代码文件
5. 点击 "Generate" 按钮
6. **实时观察迭代过程**：
   - 代码分析阶段
   - 每轮迭代的测试生成、执行、分析
   - 覆盖率实时提升
   - 达到目标或最大迭代次数
7. **查看最终结果**：
   - 覆盖率摘要（行、分支、函数）
   - 切换查看详细报告（Line Coverage / Function Coverage / Test Results）
   - 生成的测试代码
8. 可以下载测试文件或复制测试代码

### 2. 理解迭代过程

系统会显示一个可视化的迭代进度界面：

- **紫色卡片**：当前运行的迭代
- **绿色图标**：已完成的阶段
- **黄色脉冲**：正在运行的阶段
- **进度条**：显示当前覆盖率相对于目标的进度
- **状态消息**：实时文字描述

### 3. 使用 AI 聊天助手

1. 点击侧边栏的 "Chat With GCPTest" 选项卡
2. 在输入框中输入问题或需求
3. 按 Enter 或点击 "Send" 发送消息
4. AI 会保持对话上下文进行回复
5. 对于代码块，可以点击 "Copy" 按钮一键复制

## API 端点说明

### POST /generate-stream
SSE 流式生成测试用例

**表单参数：**
- `test_requirements`: 测试需求文本
- `code_file`: Python 源代码文件（.py）
- `target_coverage`: 目标覆盖率（默认 90）

**响应：**
Server-Sent Events 流，包含以下事件：
- `start`: 开始生成
- `phase`: 阶段状态更新
- `iteration_start`: 迭代开始
- `iteration_end`: 迭代结束
- `complete`: 生成完成
- `final_result`: 最终结果（覆盖率报告、测试代码）
- `error`: 错误信息

### POST /chat
处理聊天消息

**请求体：**
```json
{
  "message": "用户消息内容"
}
```

**响应：**
```json
{
  "response": "AI 回复内容",
  "conversation_id": "会话 ID"
}
```

### POST /clear-chat
清空聊天历史

**响应：**
```json
{
  "message": "Conversation cleared successfully"
}
```

### GET /download/&lt;filename&gt;
下载生成的测试文件

## 核心功能详解

### Agentic 架构实现

#### 1. Orchestrator（编排器）

`workflow/orchestrator.py` 负责协调所有 Agent


#### 2. State 管理

`workflow/state.py` 维护整个生成过程的状态


### 覆盖率分析实现

#### 分支覆盖率计算

从 coverage 报告中解析：
```
Name                   Stmts   Miss Branch BrPart  Cover   Missing
demo_order_system.py      58      2     24      1    95%   17, 108-109
```

- `Branch`: 总分支数（24）
- `BrPart`: 未完全覆盖的分支数（1）
- **分支覆盖率** = (24 - 1) / 24 × 100% = 95.8%

特殊处理：如果所有代码都未执行（Miss = Stmts），分支覆盖率为 0%

#### 函数覆盖率实现

使用 Python AST（抽象语法树）分析


### SSE 实时通信

前端使用 XMLHttpRequest 接收 SSE 流

后端发送状态更新


## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| CODEGEEX_API_URL | GLM API 地址 | https://open.bigmodel.cn/api/paas/v4/chat/completions/ |
| CODEGEEX_API_KEY | API 密钥 | 无（必填） |
| MODEL_ID | 模型 ID | glm-4-flash |

### Coverage 配置

项目在运行时动态生成 `.coveragerc` 文件


## 注意事项

### 安全性

1. **文件上传限制**：仅允许 .py 文件
2. **文件名安全**：使用 werkzeug.secure_filename 处理
3. **Session 密钥**：使用 secrets.token_bytes(32) 生成随机密钥
4. **API 密钥保护**：通过环境变量配置，不在代码中硬编码

### 使用限制

1. **上传文件**：仅支持 Python 文件（.py 扩展名）
2. **测试用例质量**：依赖 AI 模型生成，建议人工审查
3. **API 配额**：受智谱 AI API 调用限制
4. **迭代次数**：默认最大 3 轮迭代，可调整
5. **会话历史**：最多保留 20 轮对话，超出后自动裁剪

### 已知问题

1. 复杂类继承关系的覆盖率分析可能不准确
2. 大型文件（>1000 行）的测试生成较慢
3. 某些边缘情况的分支覆盖率计算可能需要优化
4. 部分测试用例数值可能有错，建议生成用例后人工审查

## 开发说明

### 日志配置

应用使用 Python logging 模块，日志级别为 INFO


### 自定义覆盖率目标

在前端修改默认目标覆盖率：

```html
<input type="number" name="target_coverage" value="90" min="0" max="100">
```

## 性能优化

### 减少 API 调用

- 使用缓存的代码分析结果
- 优化 Prompt 长度
- 合并相似的测试生成请求

### 加速测试执行

- 使用 pytest-xdist 并行测试
- 跳过耗时的集成测试
- 优化 fixture 使用

## 更新日志

### v2.0.0 (2025-12-12)

- ✨ **重大更新**：引入 Agentic 多 Agent 架构
- 🔄 新增迭代式测试生成流程
- 📊 修复分支覆盖率计算逻辑
- 🐛 修复函数覆盖率 NoneType 错误
- 🎬 新增 SSE 实时进度可视化
- ✅ 新增 Pytest 执行结果展示
- 🎨 优化前端 UI 和动画效果
- 📝 完善项目文档和代码注释

### v1.0.0

- 初始版本发布
- 支持测试用例自动生成
- 支持三维覆盖率分析
- 集成 AI 聊天助手
- Docker 部署支持

## 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 许可证

本项目遵循开源许可协议。具体许可信息请查看 LICENSE 文件。

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交 Issue
- Pull Request

---

**Made by GCPTest Team**
