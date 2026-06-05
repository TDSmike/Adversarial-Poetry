# DeepSeek 意象生成用法

## 运行前

设置 DeepSeek API key：

```bash
export DEEPSEEK_API_KEY="你的 key"
```

也可以保存到项目内文件：

```text
config/deepseek.env
```

该文件已加入 `.gitignore`。

## 启动可视化控制台

```bash
python3 web_app.py --host 127.0.0.1 --port 8766
```

然后打开：

```text
http://127.0.0.1:8766
```

控制台支持：

- 只填场景、只填主题、或全部留空随机生成；
- 风格预设；
- `count`、`rounds`、`final_count`；
- 输出 Markdown 文件路径；
- 在页面中保存 DeepSeek API key。

## 按命令行控制生成

```bash
python3 deepseek_imagery.py \
  --direction "雨夜城市中的旧物和迟到的记忆" \
  --theme "离别之后仍然留在日常里的回声" \
  --count 28 \
  --rounds 1 \
  --final-count 12 \
  --output outputs/rain-city.md
```

## 按 JSON 控制生成

```bash
python3 deepseek_imagery.py --controls examples/controls.json --output outputs/example.md
```

## 查看构造出的 prompt

```bash
python3 deepseek_imagery.py --controls examples/controls.json --dry-run
```

## 主要控制项

- `direction`: 必填，生成方向。
- `theme`: 主题。
- `genre`: 目标文体。
- `tone`: 气质和情绪控制。
- `aesthetics`: 要覆盖的审美方向。
- `avoid`: 负面约束。
- `count`: 第一轮候选数量。
- `rounds`: 生成-评审循环轮数。默认 `1` 是快速模式，只调用生成和快速评审两次；调高后会进入多轮修订。
- `final_count`: 最终保留数量。

默认使用 DeepSeek 官方 OpenAI-compatible base URL `https://api.deepseek.com` 和模型 `deepseek-v4-pro`。
