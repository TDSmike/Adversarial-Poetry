#!/usr/bin/env python3
"""Run the two-agent imagery workflow against the DeepSeek Chat API."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Optional


ROOT = Path(__file__).resolve().parent
DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-pro"
DEFAULT_API_ENV_FILE = ROOT / "config" / "deepseek.env"
RANDOM_DIRECTIONS = [
    "雨夜城市中的旧物和迟到的记忆",
    "雪地里的旧钟和无人领取的回声",
    "清晨医院走廊里的植物与未说完的话",
    "海边废站台上的车票、盐风和慢下来的时间",
    "夏夜出租屋里的玻璃杯、虫鸣和远处的灯",
    "旧书店、停电后的楼梯和一封没有寄出的信",
    "河岸边的旧伞、低飞的鸟和被误认的归途",
    "地铁末班车里的白衬衫、广告屏和无声的雨",
]
RANDOM_THEMES = [
    "离别之后仍留在日常里的回声",
    "一个人重新学会与过去相处",
    "迟到的理解和无法追回的温柔",
    "城市生活中被忽略的微小孤独",
    "时间把普通物件改造成证词",
    "人在沉默里保存最后一点光",
    "旧关系褪色后留下的秩序感",
    "自然与人造物之间的轻微错认",
]


@dataclass
class Controls:
    direction: str = ""
    theme: str = ""
    genre: str = "诗歌、散文、小说"
    tone: str = "轻度违和、含义优雅、引人深思"
    aesthetics: str = "古典静物、现代城市、身体感知、时间记忆、自然错位、克制超现实"
    avoid: str = "过度突兀、陈词滥调、空泛宏大、廉价华丽、直接说理"
    count: int = 28
    rounds: int = 1
    final_count: int = 12
    diversity: str = "high"
    estrangement_target: str = "6-8"
    notes: str = ""


@dataclass
class WorkflowOptions:
    api_key: str
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    temperature: float = 0.9
    max_tokens: int = 8192
    thinking: str = "auto"
    reasoning_effort: str = "high"
    timeout: int = 180
    output: str = ""
    print_all: bool = False


def load_env_file(path: Path = DEFAULT_API_ENV_FILE) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def get_api_key(env_name: str = "DEEPSEEK_API_KEY", env_file: Path = DEFAULT_API_ENV_FILE) -> str:
    return os.environ.get(env_name) or load_env_file(env_file).get(env_name, "")


def save_api_key(api_key: str, env_file: Path = DEFAULT_API_ENV_FILE) -> None:
    env_file.parent.mkdir(parents=True, exist_ok=True)
    env_file.write_text(f'DEEPSEEK_API_KEY="{api_key.strip()}"\n', encoding="utf-8")
    try:
        env_file.chmod(0o600)
    except OSError:
        pass


def normalize_controls(controls: Controls) -> Controls:
    data = asdict(controls)
    direction = data.get("direction", "").strip()
    theme = data.get("theme", "").strip()
    seed = sum(ord(char) for char in f"{direction}|{theme}") + int(time.time() // 60)

    if not direction and not theme:
        data["direction"] = RANDOM_DIRECTIONS[seed % len(RANDOM_DIRECTIONS)]
        data["theme"] = RANDOM_THEMES[(seed // 3) % len(RANDOM_THEMES)]
        data["notes"] = append_note(data.get("notes", ""), "用户未输入场景和主题，已随机生成起点。")
    elif direction and not theme:
        data["theme"] = f"围绕“{direction}”展开的隐约情绪、记忆残留与关系转折"
        data["notes"] = append_note(data.get("notes", ""), "用户只输入场景，主题由系统补全。")
    elif theme and not direction:
        data["direction"] = f"能够承载“{theme}”的具体场景、器物与自然错位"
        data["notes"] = append_note(data.get("notes", ""), "用户只输入主题，场景方向由系统补全。")

    data["count"] = clamp_int(data.get("count", 50), 5, 120)
    data["rounds"] = clamp_int(data.get("rounds", 2), 1, 5)
    data["final_count"] = clamp_int(data.get("final_count", 20), 3, 60)
    return Controls(**data)


def append_note(existing: str, note: str) -> str:
    return f"{existing.strip()}；{note}" if existing.strip() else note


def clamp_int(value: Any, minimum: int, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = minimum
    return max(minimum, min(maximum, number))


def load_skill(name: str) -> str:
    path = ROOT / "skills" / name / "SKILL.md"
    if not path.exists():
        raise FileNotFoundError(f"Missing skill file: {path}")
    return path.read_text(encoding="utf-8")


def deepseek_chat(
    *,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict[str, str]],
    temperature: float,
    max_tokens: int,
    thinking: str,
    reasoning_effort: str,
    timeout: int,
) -> str:
    url = f"{base_url.rstrip('/')}/chat/completions"
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if thinking != "auto":
        payload["thinking"] = {"type": thinking}
    if thinking == "enabled":
        payload["reasoning_effort"] = reasoning_effort

    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"DeepSeek HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"DeepSeek request failed: {exc}") from exc

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected DeepSeek response: {json.dumps(data, ensure_ascii=False)}") from exc


def control_text(controls: Controls) -> str:
    return json.dumps(asdict(controls), ensure_ascii=False, indent=2)


def generator_system_prompt() -> str:
    return (
        "你是 imagery-generator-agent。你必须使用下列 skill 作为工作法。\n\n"
        f"{load_skill('imagery-generator')}\n\n"
        "只生成原创中文意象，不引用或贴近改写现代受版权保护文本。"
    )


def critic_system_prompt() -> str:
    return (
        "你是 imagery-critic-agent。你必须使用下列 skill 作为工作法。\n\n"
        f"{load_skill('imagery-critic')}\n\n"
        "评分要严格，但批评必须可执行。"
    )


def first_generation_prompt(controls: Controls) -> str:
    return f"""请根据用户控制生成第一轮意象候选。

用户控制：
{control_text(controls)}

要求：
- 生成 {controls.count} 个候选。
- high diversity：覆盖不同审美方向、对象尺度、语法形态和情绪温度。
- 每条意象要有轻度违和感，但不要突兀。
- 输出 Markdown 表格，列为：id | 意象 | 审美方向 | 轻度违和点 | 可引出的含义。
"""


def revision_generation_prompt(controls: Controls, previous_generation: str, critique: str, round_index: int) -> str:
    target_new = max(12, controls.count // 2)
    return f"""请根据评审意见进行第 {round_index} 轮生成与修订。

用户控制：
{control_text(controls)}

上一轮生成：
{previous_generation}

上一轮评审：
{critique}

要求：
- 保留评审认为强的方向，但不要简单重复。
- 只修订有潜力的问题项，并补充评审指出的审美缺口。
- 本轮输出约 {target_new} 个候选，包含 kept / revised / new。
- 输出 Markdown 表格，列为：id | status | 意象 | 审美方向 | 轻度违和点 | 可引出的含义。
"""


def critique_prompt(controls: Controls, generation: str, round_index: int) -> str:
    return f"""请对第 {round_index} 轮意象候选进行多维评分和批评。

用户控制：
{control_text(controls)}

候选：
{generation}

要求：
- 按 skill 的维度评分：通顺、优雅、深思、违和、新鲜、可用、多义、总评。
- 结论必须是 keep / revise / discard。
- 指出批量层面的重复、缺口和下一轮生成约束。
- 输出评分表、批评表、批量指导。
"""


def final_selection_prompt(controls: Controls, generation: str, critique: str) -> str:
    return f"""请基于最后一轮生成和评审，形成最终意象列表。

用户控制：
{control_text(controls)}

最后一轮生成：
{generation}

最后一轮评审：
{critique}

要求：
- 选择 {controls.final_count} 条最终意象。
- 满足多元审美，不要只偏向单一风格。
- 每条包含：最终意象 | 审美标签 | 核心张力 | 适用场景 | 保留理由。
- 最后用 5 句话概括这个列表的总体审美分布。
"""


def quick_critique_and_final_prompt(controls: Controls, generation: str) -> str:
    return f"""请对这一轮意象候选进行快速评审，并直接形成最终列表。

用户控制：
{control_text(controls)}

候选：
{generation}

要求：
- 先用简表评出最值得保留的候选，不必给每一条都打完整长表。
- 必须体现评审维度：通顺、优雅、深思、违和、新鲜、可用、多义。
- 选择 {controls.final_count} 条最终意象。
- 最终列表每条包含：最终意象 | 审美标签 | 核心张力 | 适用场景 | 保留理由。
- 最后用 3 句话概括这个列表的总体审美分布。
- 不要输出完整生成过程，只输出必要评审摘要和最终列表。
"""


def load_controls(args: argparse.Namespace) -> Controls:
    data: dict[str, Any] = {}
    if args.controls:
        path = Path(args.controls)
        data.update(json.loads(path.read_text(encoding="utf-8")))

    cli_values = {
        "direction": args.direction,
        "theme": args.theme,
        "genre": args.genre,
        "tone": args.tone,
        "aesthetics": args.aesthetics,
        "avoid": args.avoid,
        "count": args.count,
        "rounds": args.rounds,
        "final_count": args.final_count,
        "diversity": args.diversity,
        "estrangement_target": args.estrangement_target,
        "notes": args.notes,
    }
    for key, value in cli_values.items():
        if value is not None:
            data[key] = value

    return normalize_controls(Controls(**data))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="DeepSeek-powered two-agent Chinese imagery generator.")
    parser.add_argument("--controls", help="JSON file containing generation controls.")
    parser.add_argument("--direction", help="Imagery direction, e.g. 雨夜城市中的旧物和迟到的记忆.")
    parser.add_argument("--theme", help="Theme or subject.")
    parser.add_argument("--genre", help="Target genre.")
    parser.add_argument("--tone", help="Tone control.")
    parser.add_argument("--aesthetics", help="Aesthetic families to cover.")
    parser.add_argument("--avoid", help="Things to avoid.")
    parser.add_argument("--count", type=int, help="First-round candidate count.")
    parser.add_argument("--rounds", type=int, help="Generation-critique rounds.")
    parser.add_argument("--final-count", type=int, dest="final_count", help="Final list size.")
    parser.add_argument("--diversity", help="Diversity level.")
    parser.add_argument("--estrangement-target", dest="estrangement_target", help="Target productive estrangement range.")
    parser.add_argument("--notes", help="Additional user notes.")
    parser.add_argument("--api-key-env", default="DEEPSEEK_API_KEY", help="Environment variable holding the API key.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="DeepSeek base URL.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="DeepSeek model.")
    parser.add_argument("--temperature", type=float, default=0.9, help="Sampling temperature.")
    parser.add_argument("--max-tokens", type=int, default=8192, help="Max tokens per API call.")
    parser.add_argument("--thinking", choices=["auto", "enabled", "disabled"], default="auto", help="Thinking mode override.")
    parser.add_argument("--reasoning-effort", choices=["high", "max"], default="high", help="DeepSeek reasoning effort.")
    parser.add_argument("--timeout", type=int, default=180, help="HTTP timeout seconds.")
    parser.add_argument("--output", help="Write full transcript to a Markdown file.")
    parser.add_argument("--print-all", action="store_true", help="Print every round, not only the final list.")
    parser.add_argument("--dry-run", action="store_true", help="Print constructed prompts without calling DeepSeek.")
    return parser


def append_section(sections: list[str], title: str, body: str) -> None:
    sections.append(f"## {title}\n\n{body.strip()}\n")


def execute_workflow(
    controls: Controls,
    options: WorkflowOptions,
    progress: Optional[Callable[[str], None]] = None,
    should_cancel: Optional[Callable[[], bool]] = None,
) -> dict[str, str]:
    controls = normalize_controls(controls)
    sections: list[str] = ["# DeepSeek Imagery Run\n", f"```json\n{control_text(controls)}\n```\n"]

    if not options.api_key:
        raise ValueError(f"Missing API key. Set DEEPSEEK_API_KEY or edit {DEFAULT_API_ENV_FILE}.")

    generation = ""
    critique = ""
    for round_index in range(1, controls.rounds + 1):
        if should_cancel and should_cancel():
            raise RuntimeError("Generation cancelled.")
        if progress:
            progress(f"第 {round_index} 轮：生成 Agent 正在扩散候选。")
        if round_index == 1:
            user_prompt = first_generation_prompt(controls)
        else:
            user_prompt = revision_generation_prompt(controls, generation, critique, round_index)

        generation = deepseek_chat(
            api_key=options.api_key,
            base_url=options.base_url,
            model=options.model,
            messages=[
                {"role": "system", "content": generator_system_prompt()},
                {"role": "user", "content": user_prompt},
            ],
            temperature=options.temperature,
            max_tokens=options.max_tokens,
            thinking="disabled" if options.thinking == "auto" else options.thinking,
            reasoning_effort=options.reasoning_effort,
            timeout=options.timeout,
        )
        if should_cancel and should_cancel():
            raise RuntimeError("Generation cancelled.")
        append_section(sections, f"Round {round_index} Generation", generation)

        if controls.rounds == 1:
            if progress:
                progress("快速评审：评审 Agent 正在打分并直接收束最终列表。")
            final = deepseek_chat(
                api_key=options.api_key,
                base_url=options.base_url,
                model=options.model,
                messages=[
                    {"role": "system", "content": critic_system_prompt()},
                    {"role": "user", "content": quick_critique_and_final_prompt(controls, generation)},
                ],
                temperature=0.42,
                max_tokens=options.max_tokens,
                thinking="enabled" if options.thinking == "auto" else options.thinking,
                reasoning_effort=options.reasoning_effort,
                timeout=options.timeout,
            )
            if should_cancel and should_cancel():
                raise RuntimeError("Generation cancelled.")
            append_section(sections, "Fast Critique And Final Imagery List", final)
            transcript = "\n".join(sections)
            output_path_text = ""
            if options.output:
                output_path = Path(options.output)
                if not output_path.is_absolute():
                    output_path = ROOT / output_path
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_text(transcript, encoding="utf-8")
                output_path_text = str(output_path)
            return {
                "final": final,
                "transcript": transcript,
                "controls": control_text(controls),
                "output_path": output_path_text,
            }

        if progress:
            progress(f"第 {round_index} 轮：评审 Agent 正在多维打分。")
        critique = deepseek_chat(
            api_key=options.api_key,
            base_url=options.base_url,
            model=options.model,
            messages=[
                {"role": "system", "content": critic_system_prompt()},
                {"role": "user", "content": critique_prompt(controls, generation, round_index)},
            ],
            temperature=0.35,
            max_tokens=options.max_tokens,
            thinking="enabled" if options.thinking == "auto" else options.thinking,
            reasoning_effort=options.reasoning_effort,
            timeout=options.timeout,
        )
        if should_cancel and should_cancel():
            raise RuntimeError("Generation cancelled.")
        append_section(sections, f"Round {round_index} Critique", critique)
        time.sleep(0.3)

    if should_cancel and should_cancel():
        raise RuntimeError("Generation cancelled.")
    if progress:
        progress("最终收束：评审 Agent 正在挑选多元意象列表。")
    final = deepseek_chat(
        api_key=options.api_key,
        base_url=options.base_url,
        model=options.model,
        messages=[
            {"role": "system", "content": critic_system_prompt()},
            {"role": "user", "content": final_selection_prompt(controls, generation, critique)},
        ],
        temperature=0.45,
        max_tokens=options.max_tokens,
        thinking="enabled" if options.thinking == "auto" else options.thinking,
        reasoning_effort=options.reasoning_effort,
        timeout=options.timeout,
    )
    if should_cancel and should_cancel():
        raise RuntimeError("Generation cancelled.")
    append_section(sections, "Final Imagery List", final)

    transcript = "\n".join(sections)
    output_path_text = ""
    if options.output:
        output_path = Path(options.output)
        if not output_path.is_absolute():
            output_path = ROOT / output_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(transcript, encoding="utf-8")
        output_path_text = str(output_path)

    return {
        "final": final,
        "transcript": transcript,
        "controls": control_text(controls),
        "output_path": output_path_text,
    }


def dry_run_text(controls: Controls) -> str:
    controls = normalize_controls(controls)
    sections: list[str] = ["# DeepSeek Imagery Run\n", f"```json\n{control_text(controls)}\n```\n"]
    append_section(sections, "Generator System", generator_system_prompt())
    append_section(sections, "Critic System", critic_system_prompt())
    append_section(sections, "First Generation Prompt", first_generation_prompt(controls))
    return "\n".join(sections)


def run(args: argparse.Namespace) -> int:
    controls = load_controls(args)

    if args.dry_run:
        print(dry_run_text(controls))
        return 0

    api_key = get_api_key(args.api_key_env)
    if not api_key:
        raise ValueError(f"Missing API key. Set {args.api_key_env}=<your DeepSeek API key> or edit {DEFAULT_API_ENV_FILE}.")

    result = execute_workflow(
        controls,
        WorkflowOptions(
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            thinking=args.thinking,
            reasoning_effort=args.reasoning_effort,
            timeout=args.timeout,
            output=args.output or "",
            print_all=args.print_all,
        ),
    )
    if result["output_path"]:
        print(f"Wrote transcript: {result['output_path']}")
    print(result["transcript"] if args.print_all else result["final"])
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return run(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
