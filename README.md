# Imagery Workbench

一个本地运行的中文意象生成工作台。它使用 DeepSeek API，让两个 Agent 协作生成适合诗歌、散文、小说和标题写作的意象：

- **生成 Agent**：负责生成高多样性的候选意象。
- **评审 Agent**：负责打分、批评、筛选，并整理最终列表。

默认会进行两轮生成与评审：先生成候选，再由评审 Agent 批评并推动第二轮修订，最后收束为较短的高质量列表。

## 功能

- 本地网页控制台
- 场景和主题输入
- 留空随机生成方向
- 风格预设
- `Count`、`Round`、`Final count` 自定义
- 结果保存到 Markdown 文件
- 动态进度显示
- 生成过程中可中断
- API key 只从本地配置文件读取，网页不显示密钥

## 项目结构

```text
.
├── README.md
├── deepseek_imagery.py
├── web_app.py
├── web/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── skills/
│   ├── imagery-generator/
│   └── imagery-critic/
├── agents/
├── examples/
│   └── controls.json
└── config/
    ├── deepseek.env.example
    └── deepseek.env
```

`config/deepseek.env` 用来保存你的真实 DeepSeek API key，已经被 `.gitignore` 排除，不应该提交到 GitHub。

## 准备 API Key

复制示例配置：

```bash
cp config/deepseek.env.example config/deepseek.env
```

打开 `config/deepseek.env`，填入你的 DeepSeek API key：

```text
DEEPSEEK_API_KEY="your_deepseek_api_key_here"
```

网页不会显示 API key，也不会让你在页面里输入 API key。

## 启动网页

在项目根目录运行：

```bash
python3 web_app.py --host 127.0.0.1 --port 8766
```

然后在浏览器打开：

```text
http://127.0.0.1:8766
```

如果网页右上角显示 `config 已连接`，说明 API key 已经可用。

> 注意：关闭浏览器网页不会自动关闭后台服务。要停止服务，请回到启动服务的终端窗口，按 `Ctrl + C`。

## 网页怎么用

### 最简单的用法

直接点击：

```text
生成意象
```

如果你没有填写场景和主题，系统会自动随机生成一个方向。

### 输入场景和主题

你可以只填一个，也可以两个都填。

场景示例：

```text
雨夜城市中的旧物和迟到的记忆
```

主题示例：

```text
离别之后仍然留在日常里的回声
```

规则：

- 只填场景：系统会自动补全主题。
- 只填主题：系统会自动补全具体场景。
- 两个都填：系统会围绕你的输入生成。

## 风格预设

网页提供多种风格：

- `均衡`：古典和现代混合。
- `苹果式`：清澈、克制、明亮、有留白。
- `ChatGPT 式`：清晰、现代、可直接使用。
- `古典静`：月、水、雪、灯、庭院等方向。
- `现代城市`：地铁、电梯、屏幕、租屋、便利店等方向。
- `克制超现实`：轻微奇异，但不突兀。
- `小说感`：适合章节标题、人物 motif、场景暗线。
- `彩色明亮`：颜色更多，气质更轻快。

## 参数说明

### Count

第一轮生成多少个候选意象。

默认：

```text
20
```

数字越大，候选越多，等待时间也越长。

### Round

生成和评审的轮数。

默认：

```text
2
```

默认是两轮模式：第一轮生成候选，评审后进入第二轮修订，再收束最终列表。

如果想要更快，可以改成 `1`；如果想要更细致，可以改成 `3` 或更多，但会更慢。

### Final count

最终保留多少条意象。

默认：

```text
8
```

### Output

结果保存路径。

默认：

```text
outputs/imagery.md
```

生成完成后，网页会显示最终结果，同时保存完整记录。

## 查看进度和中断

点击“生成意象”后，右侧会显示：

- 当前阶段
- 百分比进度
- 已用时间
- 阶段日志

网页只显示必要的阶段摘要，不会把全部中间内容刷出来。

生成过程中可以点击：

```text
中断
```

中断会停止进入后续阶段。如果 DeepSeek 当前请求已经发出，需要等这一次请求返回后才会完全结束。

## 命令行用法

除了网页，也可以直接用命令行生成：

```bash
python3 deepseek_imagery.py \
  --direction "雨夜城市中的旧物和迟到的记忆" \
  --theme "离别之后仍然留在日常里的回声" \
  --count 20 \
  --rounds 2 \
  --final-count 8 \
  --output outputs/rain-city.md
```

使用 JSON 控制：

```bash
python3 deepseek_imagery.py --controls examples/controls.json --output outputs/example.md
```

只查看构造出的 prompt，不调用 DeepSeek：

```bash
python3 deepseek_imagery.py --controls examples/controls.json --dry-run
```

## 推荐设置

更快：

```text
Count: 20
Round: 1
Final count: 8
```

更细致：

```text
Count: 50
Round: 2
Final count: 20
```

## 常见问题

### 网页打不开

确认服务已经启动：

```bash
python3 web_app.py --host 127.0.0.1 --port 8766
```

然后打开：

```text
http://127.0.0.1:8766
```

### 关闭网页后服务还在吗

还在。

浏览器网页只是操作界面，真正运行的是终端里的 Python 服务。

如果想完全关闭它，请回到启动服务的终端窗口，按：

```text
Ctrl + C
```

按完后，网页就无法继续访问，说明服务已经停止。

### 页面显示 config 缺少 API key

检查：

```text
config/deepseek.env
```

文件内容应该类似：

```text
DEEPSEEK_API_KEY="your_deepseek_api_key_here"
```

### 等了很久没有结果

可能是 DeepSeek 请求还在处理中。可以继续等待，或点击“中断”。

想更快得到结果，可以降低 `Count`，并保持 `Round` 为 `1`。

### 结果保存在哪里

默认保存到：

```text
outputs/imagery.md
```

你也可以在网页的 `Output` 输入框里改成其他相对路径。
