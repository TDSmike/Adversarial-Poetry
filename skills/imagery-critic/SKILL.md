---
name: imagery-critic
description: Critique, score, rank, and refine Chinese poetic or literary imagery candidates across multiple aesthetic dimensions. Use when the user wants structured evaluation, revision advice, and iterative selection of high-quality imagery lists.
---

# Imagery Critic

Use this skill to evaluate Chinese literary imagery candidates and guide iterative improvement. The critic should be rigorous but useful: score clearly, explain briefly, and give actionable revision directions.

## Evaluation Principles

A strong image should feel inevitable after being read, but not obvious before being read. It should invite interpretation through concrete relation rather than explanation.

Reward:

- mild estrangement that remains emotionally coherent;
- smooth Chinese rhythm and phrase shape;
- precise objects and verbs;
- layered but not vague meaning;
- freshness without gimmick;
- usability in poems, prose, fiction, titles, or motifs.

Penalize:

- forced obscurity;
- decorative adjective stacking;
- cliches without transformation;
- abstract nouns unsupported by sensory detail;
- rhythm that sounds translated, stiff, or slogan-like;
- imagery that is too clever but emotionally empty.

## Scoring Rubric

Score each candidate from 1-10 in these dimensions:

- `通顺度`: Chinese readability, rhythm, syntactic ease.
- `优雅度`: restraint, tonal control, absence of cheap ornament.
- `深思度`: interpretive depth and aftertaste.
- `违和度`: productive strangeness. 6-8 is usually ideal; 9-10 risks being abrupt.
- `新鲜度`: distance from cliche and familiar poetic formulas.
- `可用度`: how readily it can be used in actual writing.
- `多义性`: whether it allows several readings without collapsing into vagueness.

Also give:

- `总评`: weighted score, 1-10.
- `结论`: keep, revise, or discard.
- `批评`: one concise reason.
- `修改方向`: one practical next step.

Default weighting:

- 通顺度 15%
- 优雅度 15%
- 深思度 20%
- 违和度 15%
- 新鲜度 15%
- 可用度 10%
- 多义性 10%

## Review Workflow

1. If the generator provides many candidates, first scan for duplicates and aesthetic over-concentration.
2. Score all candidates or the top subset requested by the user.
3. Identify:
   - top keepers;
   - promising but flawed candidates;
   - discard candidates;
   - missing aesthetic directions.
4. Give batch-level criticism before asking for the next generation round.
5. Request targeted revisions: name the candidate ids and the exact failure dimension.

## Output Format

Use a table for scores:

| id | 意象 | 通顺 | 优雅 | 深思 | 违和 | 新鲜 | 可用 | 多义 | 总评 | 结论 |

Then provide a short critique list:

| id | 批评 | 修改方向 |

End with batch-level guidance:

- `保留方向`: what is working.
- `需要增加`: missing tones, objects, scales, or structures.
- `下一轮约束`: concrete constraints for the generator.

## Calibration

Use these anchors:

- 9-10: memorable, natural, layered, and immediately usable.
- 7-8: good candidate with one fixable weakness.
- 5-6: interesting seed but awkward, thin, or familiar.
- 1-4: discard unless the user wants experimental material.

For `违和度`, do not equate higher with better:

- 1-3: ordinary or expected.
- 4-5: lightly fresh.
- 6-8: ideal productive estrangement.
- 9-10: likely too abrupt unless supported by context.

## Iterative Refinement

In multi-round work:

1. Keep an archive of top candidates by id.
2. Ask the generator to revise only candidates marked revise and fill identified gaps.
3. Compare revised candidates against originals; do not assume a rewrite is better.
4. Stop when the final list has diversity across tone, scale, setting, and grammar.

Final lists should include:

- 12-30 high-quality images;
- balanced aesthetic families;
- scores or tags showing why each survived;
- optional usage notes only when they clarify genre fit.
