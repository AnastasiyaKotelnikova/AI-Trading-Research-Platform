"""O9-J. Restart only the exact O9-G/H synthetic journal."""
from app import research_o9_g as g, research_o9_h as h
from app.research_paper_persistence import checked_path, connection, decode

# Genesis and every committed prefix of the accepted fixed fixture.
HEADS = (
    "54395a5d42aa86679c237de77fd03931dc2ebee7cf0035bc0b3f90b8f1a06f7e",  # 0 genesis
    "cd86f21595bbca14787f8481e41d7c65f93eb9a5b10bba7b4870a62d2df95b5e",  # 1 REQGSIMA
    "adb20bec1f9acbdc89a3cef27237f239edbd34da9dc30ab10aca01fd6b2d016f",  # 2 REQGSIMB
    "0ee41decdf1e6a8c78ea351b3984d2e04676c272960329f027e44a27d663c099",  # 3 REQGSIMC
    "ed50cdd44adc1b4952c3949aef03e51d06ddd5444497bd8ffab008312e803c36",  # 4 FGSIMA
    "93d8dac5f53958db9663532aff484b6e6466e305c825cc6adec855725586d0df",  # 5 FGSIMB
    "3ccaca38e35ace331d1f40a6094f9148e8cc8ebc51d2bafede9b8aff39b89739",  # 6 FGSIMC
    "473c3cf49ad85df9bce1dad34c0fb61771ae866ffe0bf1e333dddded1b356343",  # 7 CANCELGSIMC
    "40cd1cd8b8fc2f91b78761f4f2efe6f8b7ba376eb072897e5c5fb8c9ee2bd6ee",  # 8 REQHSIMA
    "9b24ebb05e7ae6705f3e632da27964ac4a3efe20e856e518038424de065c8734",  # 9 FHSIMA
    "10e0919afa2d0f3b9f5f354c45fe8c9f0d221f4b40762667165378e188c2bda6",  # 10 REQHSIMB
    "32ff32fea25be63f3b9a998de9973bfb27886fd7e56bd361edb152e54268849a",  # 11 FHSIMB
    "9383b012d18d29b4af1abdf93fc9d0f641c57bae4bb98f8e7a6fa00f7744beac",  # 12 REQHSIMC
    "da009edc77c43a62854d1d27d459144fb04add137c921acd9261d30ac9087ba1",  # 13 FHSIMC
)


class Interrupted(RuntimeError):
    """Synthetic interruption after a durable commit and before acknowledgement."""

    def __init__(self, count):
        self.count = count
        self.head = HEADS[count]
        super().__init__(f"Interrupted after synthetic command {count}")


def cycle(config, evidence, path, *, fixture_mode=False, expected_head=None, interrupt_after=None):
    """Create exclusively, or resume with a separately retained checkpoint."""
    profile = g.offline_profile(fixture_mode=fixture_mode)
    setup, reservations, book = g.prepare(config, evidence)
    path = checked_path(path)
    if expected_head is None:
        journal = g.SyntheticPaperJournal.create(path, **setup)
        expected_head = HEADS[0]
    else:
        g.require(type(expected_head) is str and expected_head in HEADS, "Unknown checkpoint")
        journal = g.SyntheticPaperJournal(path, fixture_mode=True)
    gw = g.gateway(journal, profile)
    state = journal.recover()
    prefix = state["command_count"]
    g.require(prefix < len(HEADS) and state["journal_head"] == expected_head == HEADS[prefix],
              "Checkpoint mismatch")
    g.require(interrupt_after is None or
              (type(interrupt_after) is int and prefix < interrupt_after < len(HEADS)),
              "Invalid interruption boundary")
    # Read only snapshots already authenticated by full replay and the external head.
    with connection(path) as db:
        prior = [(decode(payload), head) for payload, head in db.execute(
            "SELECT payload, fingerprint FROM journal ORDER BY sequence")]
    g.require(len(prior) == prefix, "Concurrent journal change")
    count = 0

    def send(key, operation, **args):
        nonlocal count
        count += 1
        if count <= prefix:
            row, head = prior[count-1]
            g.require(head == HEADS[count] and row["sequence"] == count
                      and row["command_id"] == key and row["command"] == operation
                      and g.digest(row["arguments"]) == g.digest(args)
                      and g.digest(row) == head, "Unexpected replay command")
            return row["snapshot"]
        request = dict(request_id=key, mode=g.MODE, operation=operation, arguments=args)
        result = gw.dispatch(request, expected_head=HEADS[count-1])["result"]
        g.require(result["status"] == "COMMITTED" and result["sequence"] == count,
                  "Commit mismatch")
        if count == interrupt_after:
            raise Interrupted(count)
        current = journal.recover()
        g.require(current["command_count"] == count and current["journal_head"] == HEADS[count],
                  "Journal divergence")
        return current["snapshot"]

    for request in reservations:
        snapshot = send(request["request_id"], request["operation"], **request["arguments"])
    g.require(count == 3 and g.D(snapshot["available_cash"]) == book["remaining_cash"],
              "Reservation mismatch")
    anchor = dict(policy=snapshot["safety"]["policy_fingerprint"])
    initial = dict(result=dict(snapshot=snapshot))
    report = h._finish(config, evidence, path, profile, initial, anchor, send,
                       lambda: (HEADS[count], count))
    g.require(count == 13 and report["journal_head"] == HEADS[-1], "Incomplete cycle")
    return report


def desk_cycle(config, evidence, path, *, fixture_mode=False):
    """One controlled restart after the partial SIMC buy. Real errors propagate."""
    try:
        cycle(config, evidence, path, fixture_mode=fixture_mode, interrupt_after=6)
    except Interrupted as exc:
        g.require(exc.count == 6, "Unexpected interruption")
        head = exc.head
    else:
        raise ValueError("Missing interruption")
    return cycle(config, evidence, path, fixture_mode=fixture_mode, expected_head=head)
