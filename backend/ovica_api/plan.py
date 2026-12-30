"""Shows a plan, and carries it out only if it is confirmed by its code.

The code is a fingerprint of the exact database and the exact changes. If
either is different when the changes are made, the code no longer matches, and
nothing is saved.
"""

import hashlib
import json
import shlex
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from ovica_api.database import (
    Connection,
    RefusedChange,
    StorageError,
    Target,
    read_target,
    run_in_transaction,
)
from ovica_api.settings import SettingsError, load_database_address


@dataclass(frozen=True)
class Plan[T]:
    changes: list[T]
    lines: list[str]  # What the developer sees.
    exact: Any  # Everything that the code must cover.
    problems: list[str] = field(default_factory=list)

    def refuse_problems(self) -> None:
        if self.problems:
            raise RefusedChange("\n  ".join(["", *self.problems]))


type Confirm[T] = Callable[[Plan[T]], None]


def confirmation_code(script: str, target: Target, plan: Plan[Any]) -> str:
    everything = [script, target.__dict__, plan.exact]
    text = json.dumps(everything, sort_keys=True, default=str)
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def run_script[T](
    script: str,
    options: list[str],
    code: str | None,
    preview: Callable[[Connection], Plan[T]],
    apply: Callable[[Connection, Confirm[T]], Plan[T]],
) -> int:
    """Without a code, only shows the plan. Returns the exit status."""
    command = shlex.join([".venv/bin/python", f"scripts/{script}.py", *options])

    def work(connection: Connection) -> tuple[Plan[T], str]:
        target = read_target(connection)
        print(f"Target: {target}")
        print(f"Address read from: {address.origin}")

        def show(plan: Plan[T]) -> str:
            for line in plan.lines:
                print(f"  {line}")
            return confirmation_code(script, target, plan)

        if code is None:
            plan = preview(connection)
            return plan, show(plan)

        def confirm(plan: Plan[T]) -> None:
            if show(plan) != code:
                raise RefusedChange(
                    "The code does not match this database and this plan. "
                    f"Nothing was changed. Run the preview again: {command}"
                )

        return apply(connection, confirm), code

    try:
        address = load_database_address()
        plan, plan_code = run_in_transaction(
            address, work, read_only=code is None
        )
        plan.refuse_problems()
    except StorageError as error:
        print(f"FAILED: {error.detail}", file=sys.stderr)
        return 1
    except (SettingsError, RefusedChange) as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 1

    if not plan.changes:
        print("Everything is up to date. Nothing was changed.")
    elif code is None:
        print("Preview only. Nothing was changed. To make these changes, run:")
        print(f"  {command} --apply {plan_code}")
    else:
        print("Done. All changes were saved.")
    return 0
