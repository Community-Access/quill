"""Skill packs: a looping condition stops with a reason; CRLF keeps blocks (#4711 B15)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.skill_pack import SQP_SCHEMA, parse_skill, run_skill, validate_skill
from quill.core.skill_run_limit import MAX_RUNS_PER_STEP, SkillRunLimitError
from quill.core.skill_store import SkillStore

# Step 2's condition always sends the run back to step 1: an endless loop.
_LOOPING = f"""\
---
schema: {SQP_SCHEMA}
name: Forever
description: A condition that never lets go.
author: Test
version: 1.0.0
---

# Step 1: Draft

Draft a sentence.

# Step 2: Check

Is the draft good?

```condition
if: "step2.output" contains "no"
then: step1
else: step3
```

# Step 3: Finish

Polish it.
"""

# Every special block the parser knows, so CRLF can be compared block by block.
_ALL_BLOCKS = f"""\
---
schema: {SQP_SCHEMA}
name: Blocks
description: Uses every special block.
author: Test
version: 1.0.0
parameters:
  - name: tone
    label: Tone
    type: choice
    choices: [formal, casual]
    default: formal
---

# Step 1: Detect

Is this a question?

```input
{{selection}}
```

```condition
if: "step1.output" contains "yes"
then: step2
else: step3
```

# Step 2: Reuse

```use-prompt
name: Summarise
input: {{step1.output}}
```

# Step 3: Nest

```use-skill
name: Other
input: {{selection}}
parameters:
  tone: {{parameters.tone}}
```

```output
format: text
label: Final
accept_into: selection
```
"""


def _blocks(source: str) -> list[tuple[object, ...]]:
    pack = parse_skill(source)
    return [
        (
            s.heading,
            s.prompt_template,
            s.input_block,
            s.condition,
            s.output,
            s.use_prompt,
            s.use_skill,
        )
        for s in pack.steps
    ]


class TestConditionLoopIsBounded:
    def test_looping_condition_stops_with_a_reason(self) -> None:
        pack = parse_skill(_LOOPING)
        calls: list[str] = []

        def send(prompt: str) -> str:
            calls.append(prompt)
            return "no"

        with pytest.raises(SkillRunLimitError) as info:
            run_skill(pack, {"selection": ""}, send)

        err = info.value
        # Each of the two looping steps ran exactly the budget, then stopped.
        assert len(calls) == 2 * MAX_RUNS_PER_STEP
        assert len(err.results) == 2 * MAX_RUNS_PER_STEP
        assert err.step_index == 1
        assert err.code == "QUILL-SKILL-RUN-LIMIT"
        message = str(err)
        assert "Forever" in message
        assert "step 1 (Step 1: Draft)" in message
        assert f"already run {MAX_RUNS_PER_STEP} times" in message
        assert "condition" in message
        assert "Nothing more was sent to the AI" in message

    def test_loop_that_ends_within_the_budget_still_finishes(self) -> None:
        pack = parse_skill(_LOOPING)
        answers = iter(["draft", "no", "draft", "no", "draft", "yes", "polished"])

        results = run_skill(pack, {"selection": ""}, lambda _p: next(answers))

        assert [r.step_index for r in results] == [1, 2, 1, 2, 1, 2, 3]
        assert results[-1].output_text == "polished"


class TestCrlfSkillKeepsSpecialBlocks:
    def test_crlf_source_parses_to_the_same_blocks_as_lf(self) -> None:
        crlf = _ALL_BLOCKS.replace("\n", "\r\n")
        lf_blocks = _blocks(_ALL_BLOCKS)

        assert _blocks(crlf) == lf_blocks
        # Guard the fixture: the LF form really has every block, so the
        # comparison above is not two empty lists agreeing.
        detect, reuse, nest = parse_skill(_ALL_BLOCKS).steps
        assert detect.input_block == "{selection}"
        assert detect.condition is not None and detect.condition.then_step == 2
        assert reuse.use_prompt is not None and reuse.use_prompt.name == "Summarise"
        assert nest.use_skill is not None and nest.use_skill.parameters == {
            "tone": "{parameters.tone}"
        }
        assert nest.output is not None and nest.output.accept_into == "selection"

    def test_crlf_front_matter_and_validation_match_lf(self) -> None:
        crlf = parse_skill(_ALL_BLOCKS.replace("\n", "\r\n"))
        lf = parse_skill(_ALL_BLOCKS)

        assert (crlf.name, crlf.description, crlf.parameters) == (
            lf.name,
            lf.description,
            lf.parameters,
        )
        assert validate_skill(crlf) == validate_skill(lf)

    def test_bare_cr_source_keeps_blocks_too(self) -> None:
        assert _blocks(_ALL_BLOCKS.replace("\n", "\r")) == _blocks(_ALL_BLOCKS)

    def test_installing_crlf_source_keeps_its_blocks(self, tmp_path: Path) -> None:
        store = SkillStore(tmp_path / "skills")
        crlf = _ALL_BLOCKS.replace("\n", "\r\n")

        skill = store.add_source(crlf)

        assert _blocks(skill.source) == _blocks(_ALL_BLOCKS)

    def test_importing_a_crlf_file_keeps_its_blocks(self, tmp_path: Path) -> None:
        sqp = tmp_path / "blocks.sqp"
        sqp.write_bytes(_ALL_BLOCKS.replace("\n", "\r\n").encode("utf-8"))
        store = SkillStore(tmp_path / "skills")

        skill = store.import_sqp(sqp)

        assert _blocks(skill.source) == _blocks(_ALL_BLOCKS)
