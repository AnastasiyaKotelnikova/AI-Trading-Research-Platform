"""Persistent synthetic paper trading journal.

SQLite transactions and deterministic command replay.
No broker connections, external orders or production execution.
"""

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

import json
import os
import sqlite3
import tempfile

from app.position_sizing import (
    CapitalProtectionLimits,
)

from app.research_execution_costs import (
    ExecutionCostConfig,
)

from app.research_paper_capital import (
    SyntheticCapitalController,
)

from app.research_paper_reconciliation import (
    reconcile_paper_snapshot,
)

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
    _identifier,
)


SCHEMA_VERSION = "1.0"

COMMANDS = frozenset({
    "submit_order",
    "execute",
    "cancel_order",
})


def require(condition, message):

    if not condition:
        raise ValueError(message)


def json_value(value):

    if isinstance(value, Decimal):
        return format(value, "f")

    if isinstance(value, dict):
        return {
            key: json_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]

    if value is None or type(value) in (
        str, int, bool
    ):
        return value

    raise TypeError(
        "Unsupported persistent value"
    )


def encode(value):

    return json.dumps(
        json_value(value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )


def decode(value):

    return json.loads(value)


def checked_path(path):

    path = Path(path).expanduser().resolve()

    require(
        path.name.endswith(".synthetic.sqlite3"),
        "Synthetic database suffix required",
    )

    temp_root = Path(
        tempfile.gettempdir()
    ).resolve()

    require(
        path.is_relative_to(temp_root),
        "Synthetic journal must be outside project "
        "in the temporary directory",
    )

    project = Path(__file__).resolve().parents[1]

    require(
        not path.is_relative_to(project),
        "Project database access prohibited",
    )

    require(
        path.parent.is_dir(),
        "Database parent directory missing",
    )

    return path


@contextmanager
def connection(path):

    uri = path.as_uri() + "?mode=rw"

    database = sqlite3.connect(
        uri,
        uri=True,
        timeout=5,
        isolation_level=None,
    )

    try:

        database.execute(
            "PRAGMA trusted_schema=OFF"
        )

        database.execute(
            "PRAGMA synchronous=FULL"
        )

        yield database

    finally:

        database.close()


@contextmanager
def transaction(database):

    database.execute("BEGIN IMMEDIATE")

    try:

        yield

        database.execute("COMMIT")

    except BaseException:

        if database.in_transaction:
            database.execute("ROLLBACK")

        raise


def new_controller(config):

    require(
        config["schema_version"]
        == SCHEMA_VERSION,
        "Unsupported journal schema",
    )

    require(
        config["fixture_mode"] is True,
        "Invalid fixture configuration",
    )

    return SyntheticCapitalController(
        initial_cash=config["initial_cash"],
        limits=CapitalProtectionLimits(
            **config["limits"]
        ),
        cost_config=ExecutionCostConfig(
            **config["cost_config"]
        ),
        as_of=config["as_of"],
        max_exposure_amount=config.get("o9_cap"),
        fixture_mode=True,
    )


def reconciled_state(controller):

    snapshot = controller.snapshot()

    reconciliation = reconcile_paper_snapshot(
        snapshot=snapshot,
        fixture_mode=True,
    )

    return snapshot, reconciliation


class SyntheticPaperJournal:

    def __init__(self, path, *, fixture_mode=False):

        if fixture_mode is not True:
            raise PermissionError(
                "Synthetic fixture mode required"
            )

        self._path = checked_path(path)

        require(
            self._path.is_file(),
            "Synthetic journal does not exist",
        )

        # Validate the entire committed history.
        self.recover()

    @classmethod
    def create(
        cls,
        path,
        *,
        initial_cash,
        limits,
        cost_config,
        as_of,
        o9_cap=None,
        fixture_mode=False,
    ):

        if fixture_mode is not True:
            raise PermissionError(
                "Synthetic fixture mode required"
            )

        if type(limits) is not CapitalProtectionLimits:
            raise TypeError("Explicit limits required")

        if type(cost_config) is not ExecutionCostConfig:
            raise TypeError("Explicit costs required")

        path = checked_path(path)

        config = json_value({
            "schema_version": SCHEMA_VERSION,
            "fixture_mode": True,
            "initial_cash": initial_cash,
            "limits": asdict(limits),
            "cost_config": asdict(cost_config),
            "as_of": as_of,
        })

        if o9_cap is not None:
            require(type(o9_cap) is int and o9_cap > 0, "Invalid synthetic dollar cap")
            config["o9_cap"] = o9_cap
        controller = new_controller(config)

        snapshot, reconciliation = (
            reconciled_state(controller)
        )

        genesis = {
            "config": config,
            "snapshot": snapshot,
            "reconciliation": reconciliation,
        }

        genesis_hash = _fingerprint(genesis)

        # Never overwrite an existing database.
        descriptor = os.open(
            path,
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            0o600,
        )

        os.close(descriptor)

        try:

            with connection(path) as database:

                with transaction(database):

                    database.execute(
                        """
                        CREATE TABLE genesis (
                            id INTEGER PRIMARY KEY
                                CHECK (id = 1),
                            payload TEXT NOT NULL,
                            fingerprint TEXT NOT NULL
                        )
                        """
                    )

                    database.execute(
                        """
                        CREATE TABLE journal (
                            sequence INTEGER PRIMARY KEY,
                            command_id TEXT NOT NULL UNIQUE,
                            payload TEXT NOT NULL,
                            previous_fingerprint TEXT NOT NULL,
                            fingerprint TEXT NOT NULL
                        )
                        """
                    )

                    database.execute(
                        """
                        INSERT INTO genesis
                        VALUES (1, ?, ?)
                        """,
                        (
                            encode(genesis),
                            genesis_hash,
                        ),
                    )

        except BaseException:

            # Only remove the newly created fixture.
            path.unlink(missing_ok=True)
            raise

        return cls(path, fixture_mode=True)

    def _replay(self, database):

        row = database.execute(
            """
            SELECT payload, fingerprint
            FROM genesis
            WHERE id = 1
            """
        ).fetchone()

        require(
            row is not None,
            "Missing journal genesis",
        )

        genesis = decode(row[0])
        previous = row[1]

        require(
            _fingerprint(genesis) == previous,
            "Genesis fingerprint mismatch",
        )

        controller = new_controller(
            genesis["config"]
        )

        snapshot, reconciliation = (
            reconciled_state(controller)
        )

        require(
            snapshot == genesis["snapshot"]
            and reconciliation
            == genesis["reconciliation"],
            "Genesis replay mismatch",
        )

        sequence = 0
        command_ids = set()

        rows = database.execute(
            """
            SELECT sequence,
                   command_id,
                   payload,
                   previous_fingerprint,
                   fingerprint
            FROM journal
            ORDER BY sequence
            """
        )

        for row in rows:

            stored_sequence = row[0]
            command_id = row[1]
            payload = decode(row[2])
            parent = row[3]
            fingerprint = row[4]

            sequence += 1

            require(
                stored_sequence == sequence,
                "Journal sequence gap",
            )

            require(
                parent == previous,
                "Journal chain mismatch",
            )

            require(
                command_id not in command_ids,
                "Duplicate journal command",
            )

            command_ids.add(command_id)

            require(
                payload["sequence"] == sequence
                and payload["command_id"]
                == command_id
                and payload["previous_fingerprint"]
                == previous,
                "Journal identity mismatch",
            )

            require(
                _fingerprint(payload)
                == fingerprint,
                "Journal fingerprint mismatch",
            )

            command = payload["command"]

            require(
                command in COMMANDS or command == "halt_new_exposure",
                "Unsupported journal command",
            )

            result = getattr(
                controller, command
            )(**payload["arguments"])

            snapshot, reconciliation = (
                reconciled_state(controller)
            )

            require(
                json_value(result)
                == payload["result"],
                "Command result replay mismatch",
            )

            require(
                snapshot == payload["snapshot"],
                "Controller replay mismatch",
            )

            require(
                reconciliation
                == payload["reconciliation"],
                "Reconciliation replay mismatch",
            )

            previous = fingerprint

        return (
            controller,
            sequence,
            previous,
            snapshot,
            reconciliation,
        )

    def recover(self):

        with connection(self._path) as database:

            with transaction(database):

                (
                    controller,
                    sequence,
                    fingerprint,
                    snapshot,
                    reconciliation,
                ) = self._replay(database)

                return self._report(
                    sequence,
                    fingerprint,
                    snapshot,
                    reconciliation,
                )

    def apply(
        self,
        *,
        command_id,
        command,
        arguments,
        expected_head=None,
    ):

        command_id = _identifier(
            command_id, "command_id"
        )

        require(
            command in COMMANDS or command == "halt_new_exposure",
            "Unsupported journal command",
        )

        require(
            isinstance(arguments, dict),
            "Command arguments must be a dictionary",
        )

        arguments = json_value(arguments)

        with connection(self._path) as database:

            with transaction(database):

                (
                    controller,
                    sequence,
                    previous,
                    snapshot,
                    reconciliation,
                ) = self._replay(database)

                # Check inside the same write transaction as the append.
                capped = snapshot["safety"]["max_exposure_amount"] is not None
                if capped or expected_head is not None:
                    require(type(expected_head) is str and expected_head == previous,
                            "Missing or stale journal head")
                if command == "halt_new_exposure":
                    require(capped, "Use the bounded fixture for journaled halt")
                existing = database.execute(
                    """
                    SELECT payload
                    FROM journal
                    WHERE command_id = ?
                    """,
                    (command_id,),
                ).fetchone()

                if existing is not None:

                    stored = decode(existing[0])

                    require(
                        stored["command"] == command
                        and stored["arguments"]
                        == arguments,
                        "Conflicting command identity",
                    )

                    return {
                        "status":
                            "ALREADY_COMMITTED",
                        "command_id": command_id,
                        "sequence": stored["sequence"],
                        "result": deepcopy(
                            stored["result"]
                        ),
                    }

                result = getattr(
                    controller, command
                )(**arguments)

                snapshot, reconciliation = (
                    reconciled_state(controller)
                )

                sequence += 1

                payload = {
                    "sequence": sequence,
                    "command_id": command_id,
                    "command": command,
                    "arguments": arguments,
                    "result": json_value(result),
                    "snapshot": snapshot,
                    "reconciliation":
                        reconciliation,
                    "previous_fingerprint":
                        previous,
                }

                fingerprint = _fingerprint(payload)

                database.execute(
                    """
                    INSERT INTO journal
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        sequence,
                        command_id,
                        encode(payload),
                        previous,
                        fingerprint,
                    ),
                )

                return {
                    "status": "COMMITTED",
                    "command_id": command_id,
                    "sequence": sequence,
                    "result": deepcopy(
                        payload["result"]
                    ),
                }

    @staticmethod
    def _report(
        sequence,
        fingerprint,
        snapshot,
        reconciliation,
    ):

        result = {
            "status":
                "SYNTHETIC_PAPER_RECOVERY_COMPLETE",
            "schema_version": SCHEMA_VERSION,
            "research_only": True,
            "fixture_mode": True,
            "command_count": sequence,
            "journal_head": fingerprint,
            "snapshot": snapshot,
            "reconciliation": reconciliation,
            "broker_connected": False,
            "external_orders_submitted": False,
            "production_data_accessed": False,
            "limitations": [
                "TEMPORARY_SYNTHETIC_STORAGE_ONLY",
                "FULL_HISTORY_REPLAY_ON_EACH_COMMAND",
                "SQLITE_SINGLE_WRITER_TRANSACTION",
                "NO_INDEPENDENT_IMMUTABLE_ANCHOR",
                "NO_TAIL_TRUNCATION_AUTHENTICATION",
                "NO_SCHEMA_MIGRATION",
                "NO_CROSS_VERSION_REPLAY_GUARANTEE",
                "NO_PHYSICAL_POWER_LOSS_CERTIFICATION",
                "NO_EXTERNAL_TRADING_AUTHORIZATION",
                "NO_ECONOMIC_CERTIFICATION",
            ],
        }

        result.update({
            field: False
            for field in AUTHORIZATION_FIELDS
        })

        result["report_fingerprint"] = (
            _fingerprint(result)
        )

        return result
