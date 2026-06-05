# 意象双 Agent 协作流程

## Agents

- `imagery-generator-agent`: 使用 `$imagery-generator`，负责生成大批量、高多样性的原创意象。
- `imagery-critic-agent`: 使用 `$imagery-critic`，负责多维评分、批评、筛选和提出下一轮约束。

## Round Protocol

1. Generator 生成 30-80 个候选，覆盖不同审美方向、场景尺度、情绪温度和语法形态。
2. Critic 对候选进行多维评分，给出 keep / revise / discard。
3. Critic 汇总批评，指出重复、薄弱、过度突兀或过度常见的方向。
4. Generator 只改 revise 项，并补充 Critic 指出的缺口。
5. Critic 比较新旧版本，保留更强者。
6. 重复 2-4 轮，直到形成 12-30 个高质量、审美多元的最终意象。

## Suggested Initial Prompt

请用 `imagery-generator-agent` 先生成 50 个适合中文诗歌、散文和小说的意象候选。要求轻度违和、含义优雅、可引人深思，并覆盖古典静物、现代城市、身体感知、时间记忆、自然错位、克制超现实六类方向。随后交给 `imagery-critic-agent` 多维打分并提出第二轮修改约束。

## Final Output Shape

最终输出应包含：

- `最终意象`: 12-30 条。
- `审美标签`: 如古典静、城市冷、温柔怪异、记忆感、自然错位。
- `核心张力`: 每条意象中值得思考的轻度违和点。
- `适用场景`: 诗句、散文段落、小说章节题、人物 motif、场景标题等。
- `保留理由`: 用一句话说明为什么它进入最终列表。
