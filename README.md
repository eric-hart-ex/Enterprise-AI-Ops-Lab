# Enterprise AI Ops Lab

**企业 AI 运营实验室 · Eric Hart · V1.0.1**

[在线演示（GitHub Pages）](https://eric-hart-ex.github.io/Enterprise-AI-Ops-Lab/) · [项目路线图](docs/ROADMAP.md) · [架构说明](docs/ARCHITECTURE.md) · [版本记录](CHANGELOG.md)

一个面向企业 AI 自动化和数字化运营的实战项目，适用于 B2B 制造业、外贸、技术产品和企业市场运营场景。将五个阶段串成同一套可迭代的工作台，而非五个互不相关的演示。

## 运行

无 npm 依赖，不需要安装数据库。支持桌面和移动浏览器。

**方式 A · 离线使用：** 解压后用浏览器打开 `index.html`。推荐使用方式 B，以便获得稳定的本地存储来源。

**方式 B · 本地服务（推荐）：**
1. 安装 Python 3.10+。
2. Windows 双击 `start-windows.bat`，或终端运行：
   ```bash
   python server.py
   ```
3. 浏览器访问 `http://127.0.0.1:8765`。
4. 点击「载入演示数据」快速体验。所有演示内容为虚构数据，不代表实际业绩。

**方式 C · GitHub Pages：** 访问上述在线演示链接（部署完成后可用）。纯静态功能可运行，但 AI 代理不会在 GitHub Pages 上运行。不要上传 API 密钥、业务备份或企业机密。

## 模块与当前功能

| 模块 | V1 能力 | 当前边界 |
|---|---|---|
| 文章生产 | 选题、关键词、模板、SEO Title/Description/Keyword、审核状态、Markdown | 离线模板为中文规则模板；支持本机 Ollama 或在线 AI；未直接发布 CMS |
| SEO 监控 | GSC 中英文 CSV 分析，计算点击、展示、CTR、展示加权平均排名及机会 | 未接入 GSC OAuth、自动采集或实时索引检查 |
| 企业知识库 | TXT/MD 导入、关键词/中文双字词检索、原文证据、可选 AI 回答 | 不包含向量数据库、PDF/OCR、多人权限 |
| 视频生产 | 项目、中文分镜模板、手工编辑、SRT、通用 JSON | 脚本需审核及校准；尚未生成剪映原生草稿或成片 |
| 数字化管理 | 任务、客户询盘、内容资产统计、Markdown 报告 | 本地台账，不含多用户、社媒或 CRM 平台实时连接 |

## 本地 AI（Ollama，无需 OpenAI API 密钥）

1. 安装 Python 3.10+ 和 Ollama，打开 Ollama 并保持后台运行。
2. 在 PowerShell 执行 `ollama pull qwen3.5:4b`（已下载则跳过），用 `ollama list` 确认模型存在。
3. Windows 双击项目根目录的 `start-ollama.bat`，保持命令窗口打开。
4. 打开 http://127.0.0.1:8765，进入「数据与设置」并检查 AI，确认显示 Ollama 与模型名称。
5. 在「文章生产中心」填写标题、关键词和已核实的资料，点击「AI 生成草稿」，审核并保存；知识库也支持本地 AI 综合回答。

无需训练模型或充值 API。项目通过本机 Ollama 原生 API 调用 Qwen3.5，默认关闭深度思考，使用 4096 token 上下文、1536 token 最大生成长度及 600 秒超时。首次加载和 CPU 推理仍可能很慢；使用精简资料与较短文章，不要输入过长文档。请检查模型输出并核实技术事实。模型和 Python 服务均在自己的电脑运行，GitHub Pages 不执行 Python。

也可在 PowerShell 进入项目根目录手动启动：

```powershell
$env:AI_PROVIDER="ollama"
$env:AI_MODEL="qwen3.5:4b"
$env:AI_TIMEOUT="600"
python server.py
```

## 可选在线 AI 模型服务

在本机通过环境变量配置一个支持 OpenAI 风格 chat-completions 接口的服务商：

PowerShell:
```powershell
$env:AI_PROVIDER="openai"
$env:AI_API_KEY="你的API密钥"
$env:AI_MODEL="你的模型名"
$env:AI_BASE_URL="https://api.openai.com/v1"
python server.py
```

服务器仅绑定 `127.0.0.1`，密钥不会发送到浏览器。点击 AI 生成时会另行确认将相关输入发送到已配置服务商；费用、模型可用性和服务商隐私规则由你自行确认。环境变量未配置时仍可使用全部离线功能。本项目未绑定任何模型账户。

## 跨模块业务流

SEO 排名机会可转为文章选题，已登记文章可转为视频选题并带入原先记录的资料，工作报告汇总内容与运营台账。所有转化均由人工触发。

## 数据安全与保存

本版本的数据存在浏览器 localStorage 中，使用“数据与设置”导出 JSON 全量备份。普通静态部署不会进行云同步。清除浏览器数据、切换浏览器或换电脑都可能丢失本地记录，请定期备份。不要在公开演示站点存入客户敏感信息、机密文件、商业合同或凭证。实际企业部署应增设认证、访问控制、数据库备份、日志与合规审查。

## 项目文件

```
Enterprise-AI-Ops-Lab/
├── index.html
├── assets/
│   ├── style.css
│   └── app.js
├── server.py
├── start-windows.bat
├── start-ollama.bat
├── docs/                 # 版本路线、架构与验收
├── examples/             # 脱敏/虚构演示数据
├── tests/                # 前后端逻辑测试
├── .github/workflows/    # CI 自动检查
├── CHANGELOG.md
├── CONTRIBUTING.md
└── README.md
```

## 测试

```bash
python -m unittest discover -s tests
node --check assets/app.js
node tests/test_frontend.cjs
```

## 职业发展

详细路线与每阶段验收目标见 [docs/ROADMAP.md](docs/ROADMAP.md)。把项目作为长期作品集：每次真实业务试验后，沉淀需求、实现、测试与改进证据；公开展示时先脱敏。

## 项目维护

本项目采用小版本逐步迭代，具体协作规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。公开仓库仅包含源代码与虚构演示数据，不代表任何实际企业业务业绩。当前未指定开源许可证；如需授权第三方复用，请先明确许可证和适用范围。
