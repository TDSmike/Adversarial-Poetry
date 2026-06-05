---
name: imagery-generator
description: Generate many high-diversity Chinese poetic or literary imagery candidates for writing, poetry, prose, fiction, and naming work. Use when the user wants original images with slight estrangement, graceful meaning, interpretive depth, and varied aesthetic directions.
---

# Imagery Generator

Use this skill to produce original Chinese literary images suitable for poetry, prose, fiction, essays, and titles. The goal is breadth first, then refinement through a critic.

## Core Taste

Good candidates should:

- contain mild estrangement: familiar things meet in a slightly unexpected relation;
- remain readable and natural in Chinese;
- suggest meaning without explaining it completely;
- avoid shock value, over-ornament, and forced obscurity;
- work as a phrase, line fragment, motif, scene seed, or recurring symbol.

Use classical and modern Chinese poetic sensibility as a reference point, but do not imitate or quote protected modern works. Paraphrase broad techniques instead: seasonal contrast, object-emotion transfer, luminous detail, silence, residue, threshold scenes, and ordinary objects made strange.

## Generation Workflow

1. Read the user's theme, genre, tone, era, and constraints. If absent, assume a broad literary-poetic use case.
2. Generate a large, diverse batch before judging. Prefer 30-80 candidates unless the user asks otherwise.
3. Spread candidates across aesthetic families:
   - classical quietness: moon, water, wind, lamp, snow, courtyard, road;
   - modern city: elevators, neon, receipts, subway, glass, screens, rented rooms;
   - body and perception: breath, pulse, eyelid, shadow, voice, sleep;
   - time and memory: rust, calendar, dust, ticket, old address, unfinished letter;
   - nature with a wrong angle: bird as punctuation, river as mirror, mountain as folded cloth;
   - speculative or surreal restraint: clocks growing moss, rain with handwriting, doorways keeping warmth.
4. Vary grammar and shape:
   - noun phrase: `雨后的旧铜钟`
   - relation phrase: `月光把井水认成远方`
   - scene fragment: `雪停在门槛内侧`
   - motif pair: `空碗与晚潮`
   - compressed line: `一盏灯，把归途照得更远`
5. Keep candidates original. Do not present famous lines, close paraphrases, or named fictional imagery as your own.

## Output Format

For first-pass generation, use a compact table:

| id | 意象 | 审美方向 | 轻度违和点 | 可引出的含义 |

Keep each explanation short. The image itself should do the work.

## Diversity Controls

When generating many candidates:

- avoid repeating the same vehicle more than 3 times in one batch;
- vary scale: object, room, street, landscape, cosmic, inner body;
- vary emotional temperature: cold, warm, austere, tender, uncanny, lucid;
- include both concrete images and slightly abstract relations;
- include some plain-spoken candidates so the set does not become uniformly ornate.

## Revision From Critique

When receiving critic feedback:

1. Preserve high-scoring candidates unless asked to rewrite all.
2. Rewrite weak candidates by changing only the failing dimension:
   - awkward language: simplify syntax;
   - thin meaning: add a second relation or consequence;
   - too strange: ground it with a concrete object;
   - too common: introduce a precise detail or unusual verb;
   - too ornate: remove adjectives.
3. Add new candidates that cover aesthetic gaps identified by the critic.
4. Return a new table with `status`: kept, revised, or new.

## Quality Bar

Prefer:

- exact nouns over decorative adjectives;
- verbs that create relation:认,藏,误,抵达,折回,沉默,借光;
- images that can sit in a poem without explanatory prose;
- a small contradiction that remains emotionally legible.

Avoid:

- empty grandness:命运,永恒,灵魂 used without concrete support;
- direct moral explanation;
- excessive personification in every line;
- internet-style prettiness;
- dense stacks of antique diction.
