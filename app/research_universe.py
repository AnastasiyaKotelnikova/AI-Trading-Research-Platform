"""Offline point-in-time research universe eligibility.

Consumes caller-supplied evidence only.
No network, persistence, production execution or trading.
"""

from dataclasses import dataclass
from datetime import date, datetime
from math import isfinite, fsum


MIN_PRICE = 5.0
MIN_DOLLAR_VOLUME = 1_000_000.0
LIQUIDITY_LOOKBACK = 20
MIN_WARMUP = 50


@dataclass(frozen=True)
class SecurityEvidence:
    security_id: str
    ticker: str
    security_type: str
    exchange: str
    sector: str
    listing_date: date
    delisting_date: date | None
    membership_date: date
    available_at: datetime
    source_fingerprint: str
    membership_verified: bool = False
    identity_verified: bool = False
    sector_verified: bool = False
    corporate_actions_verified: bool = False
    test_issue: bool = False


@dataclass(frozen=True)
class SessionEvidence:
    security_id: str
    session: date
    available_at: datetime
    raw_close: float
    adjusted_close: float
    volume: float
    source_fingerprint: str


@dataclass(frozen=True)
class EligibilityDecision:
    security_id: str
    ticker: str
    evaluation_date: date
    eligible: bool
    reasons: tuple[str, ...]
    price: float | None = None
    average_dollar_volume: float | None = None


def _fingerprint_valid(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdefABCDEF" for c in value)
    )


def _aware(value):
    return (
        isinstance(value, datetime)
        and value.tzinfo is not None
        and value.utcoffset() is not None
    )


def _number(value, positive=False):
    if isinstance(value, bool):
        return False

    if not isinstance(value, (int, float)):
        return False

    return (
        isfinite(value)
        and (value > 0 if positive else value >= 0)
    )


def evaluate_security(
    security,
    observations,
    completed_sessions,
    evaluation_date,
    decision_at,
    *,
    allowed_exchanges,
):
    """Evaluate eligibility without obtaining or storing data.

    completed_sessions must come from the existing exchange
    calendar infrastructure and contain only completed sessions.

    allowed_exchanges must be explicitly supplied by the caller.
    """

    if not _aware(decision_at):
        raise ValueError("Timezone-aware decision time required")

    sessions = tuple(completed_sessions)

    if (
        not sessions
        or sessions != tuple(sorted(set(sessions)))
        or sessions[-1] != evaluation_date
        or any(s > evaluation_date for s in sessions)
    ):
        raise ValueError("Invalid completed-session calendar")

    if not allowed_exchanges:
        raise ValueError("Explicit exchange policy required")

    reasons = []
    price = None
    average_dollar_volume = None

    def reject(reason):
        if reason not in reasons:
            reasons.append(reason)

    if not security.security_id or not security.ticker:
        reject("MISSING_SECURITY_IDENTITY")

    if security.security_type != "COMMON_STOCK":
        reject("UNSUPPORTED_SECURITY_TYPE")

    if security.exchange not in allowed_exchanges:
        reject("EXCHANGE_NOT_ALLOWED")

    if security.test_issue:
        reject("TEST_ISSUE")

    if security.listing_date > evaluation_date:
        reject("NOT_YET_LISTED")

    if security.delisting_date is not None:
        if security.delisting_date <= security.listing_date:
            reject("INVALID_LISTING_INTERVAL")

        if security.delisting_date <= evaluation_date:
            reject("DELISTED")

    if security.membership_date != evaluation_date:
        reject("NONCONTEMPORANEOUS_MEMBERSHIP")

    if not security.membership_verified:
        reject("UNVERIFIED_MEMBERSHIP")

    if not security.identity_verified:
        reject("UNVERIFIED_IDENTITY")

    if not security.sector or not security.sector_verified:
        reject("UNVERIFIED_SECTOR")

    if not security.corporate_actions_verified:
        reject("UNVERIFIED_CORPORATE_ACTIONS")

    if (
        not _aware(security.available_at)
        or security.available_at > decision_at
    ):
        reject("SECURITY_EVIDENCE_NOT_AVAILABLE")

    if not _fingerprint_valid(security.source_fingerprint):
        reject("INVALID_SECURITY_PROVENANCE")

    if len(sessions) < MIN_WARMUP:
        reject("INSUFFICIENT_WARMUP")

    required_sessions = sessions[-MIN_WARMUP:]
    session_set = set(sessions)
    by_session = {}

    for row in observations:

        if row.security_id != security.security_id:
            reject("SECURITY_IDENTITY_MISMATCH")
            continue

        if row.session > evaluation_date:
            reject("FUTURE_OBSERVATION")
            continue

        if row.session not in session_set:
            reject("OFF_SESSION_OBSERVATION")
            continue

        if row.session < security.listing_date:
            reject("PRE_LISTING_OBSERVATION")
            continue

        if row.session in by_session:
            reject("DUPLICATE_SESSION")
            continue

        if (
            not _aware(row.available_at)
            or row.available_at > decision_at
        ):
            reject("OBSERVATION_NOT_AVAILABLE")
            continue

        if not _fingerprint_valid(row.source_fingerprint):
            reject("INVALID_OBSERVATION_PROVENANCE")
            continue

        if not (
            _number(row.raw_close, positive=True)
            and _number(row.adjusted_close, positive=True)
            and _number(row.volume)
        ):
            reject("INVALID_OBSERVATION")
            continue

        by_session[row.session] = row

    if any(s not in by_session for s in required_sessions):
        reject("MISSING_REQUIRED_SESSIONS")

    if evaluation_date in by_session:
        price = float(by_session[evaluation_date].raw_close)

        if price < MIN_PRICE:
            reject("PRICE_BELOW_MINIMUM")

    liquidity_sessions = sessions[-LIQUIDITY_LOOKBACK:]

    if (
        len(liquidity_sessions) == LIQUIDITY_LOOKBACK
        and all(s in by_session for s in liquidity_sessions)
    ):
        dollar_values = [
            by_session[s].raw_close * by_session[s].volume
            for s in liquidity_sessions
        ]

        if not all(isfinite(v) for v in dollar_values):
            reject("INVALID_DOLLAR_VOLUME")
        else:
            try:
                average_dollar_volume = (
                    fsum(dollar_values) / LIQUIDITY_LOOKBACK
                )
            except OverflowError:
                reject("INVALID_DOLLAR_VOLUME")

            if (
                average_dollar_volume is not None
                and average_dollar_volume < MIN_DOLLAR_VOLUME
            ):
                reject("LIQUIDITY_BELOW_MINIMUM")
    else:
        reject("INSUFFICIENT_LIQUIDITY_HISTORY")

    return EligibilityDecision(
        security_id=security.security_id,
        ticker=security.ticker,
        evaluation_date=evaluation_date,
        eligible=not reasons,
        reasons=tuple(sorted(reasons)),
        price=price,
        average_dollar_volume=average_dollar_volume,
    )


def build_research_universe(
    securities,
    observations_by_security,
    completed_sessions,
    evaluation_date,
    decision_at,
    *,
    allowed_exchanges,
):
    """Return deterministic decisions, including exclusions."""

    securities = tuple(securities)
    completed_sessions = tuple(completed_sessions)
    allowed_exchanges = frozenset(allowed_exchanges)

    identities = [s.security_id for s in securities]
    tickers = [s.ticker for s in securities]

    if len(identities) != len(set(identities)):
        raise ValueError("Duplicate canonical security identity")

    if len(tickers) != len(set(tickers)):
        raise ValueError("Ambiguous contemporaneous ticker mapping")

    return tuple(
        evaluate_security(
            security,
            observations_by_security.get(
                security.security_id, ()
            ),
            completed_sessions,
            evaluation_date,
            decision_at,
            allowed_exchanges=allowed_exchanges,
        )
        for security in sorted(
            securities,
            key=lambda s: (s.ticker, s.security_id),
        )
    )

# O7 prospective research only. Generated from the official downloadable
# Fama-French 12-industry definition; scanner classifications remain unchanged.
FF12_DEFINITION_URL = (
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.French/ftp/Siccodes12.zip"
)
FF12_DEFINITION_SHA256 = '55b51d1dc6939a570cd866824e9d49a9b16c0ad6247286b676aca25af8c78409'
FF12_MAPPING_SHA256 = 'fca48cafb7eed7035b411141b3ae7977492868ea5c107daf6137735620a53c11'
FF12_TAXONOMY = "SEC_SIC_FF12_V1:" + FF12_MAPPING_SHA256
_FF12_RANGES = (('NoDur', ((100, 999), (2000, 2399), (2700, 2749), (2770, 2799), (3100, 3199), (3940, 3989))), ('Durbl', ((2500, 2519), (2590, 2599), (3630, 3659), (3710, 3711), (3714, 3714), (3716, 3716), (3750, 3751), (3792, 3792), (3900, 3939), (3990, 3999))), ('Manuf', ((2520, 2589), (2600, 2699), (2750, 2769), (3000, 3099), (3200, 3569), (3580, 3629), (3700, 3709), (3712, 3713), (3715, 3715), (3717, 3749), (3752, 3791), (3793, 3799), (3830, 3839), (3860, 3899))), ('Enrgy', ((1200, 1399), (2900, 2999))), ('Chems', ((2800, 2829), (2840, 2899))), ('BusEq', ((3570, 3579), (3660, 3692), (3694, 3699), (3810, 3829), (7370, 7379))), ('Telcm', ((4800, 4899),)), ('Utils', ((4900, 4949),)), ('Shops', ((5000, 5999), (7200, 7299), (7600, 7699))), ('Hlth', ((2830, 2839), (3693, 3693), (3840, 3859), (8000, 8099))), ('Money', ((6000, 6999),)), ('Other', ()))


def _sec_sic_number(value):
    """Normalize a nonmissing SIC supplied by a verified issuer source."""
    if type(value) is str:
        if not 1 <= len(value) <= 4 or not value.isascii() or not value.isdecimal():
            raise ValueError("Invalid SEC SIC")
        value = int(value)
    if type(value) is not int or not 100 <= value <= 9999:
        raise ValueError("Missing or invalid SEC SIC")
    return value


def classify_sec_sic_ff12(sic):
    """Map a source-supplied SIC to the owner-approved FF12 risk grouping.

    Other is the residual group for nonmissing SIC values outside all explicit
    published intervals. Missing or malformed SIC is never assigned to Other.
    This does not independently verify that the SIC belongs to an issuer.
    """
    value = _sec_sic_number(sic)
    for group, ranges in _FF12_RANGES:
        if any(low <= value <= high for low, high in ranges):
            return group
    return "Other"


def normalize_sec_ff12_submission(
    *,
    source_bytes,
    expected_source_fingerprint,
    expected_cik,
    security_id,
    expected_ticker,
    expected_exchange,
):
    """Derive classification evidence from one retained SEC submissions document.

    CIK is issuer identity, not security identity. The canonical security ID,
    CIK and contemporaneous ticker/exchange association must come from external
    evidence. This pure adapter does not authenticate the provider, prove receipt
    time, look up live data, certify membership or establish historical SIC.
    """
    from hashlib import sha256
    import json

    if type(source_bytes) is not bytes or not source_bytes:
        raise ValueError("Original SEC response bytes required")
    digest = sha256(source_bytes).hexdigest()
    if (type(expected_source_fingerprint) is not str
            or digest != expected_source_fingerprint):
        raise ValueError("SEC source fingerprint mismatch")

    def cik(value):
        if type(value) is int:
            value = str(value)
        if (type(value) is not str or not 1 <= len(value) <= 10
                or not value.isascii() or not value.isdecimal()
                or int(value) == 0):
            raise ValueError("Invalid issuer CIK")
        return value.zfill(10)

    def unique_object(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("Duplicate SEC JSON field")
            obj[key] = value
        return obj

    if any(type(value) is not str or not value.strip() or value != value.strip()
           for value in (security_id, expected_ticker, expected_exchange)):
        raise ValueError("Explicit security identity and listing required")
    obj = json.loads(source_bytes.decode("utf-8"), object_pairs_hook=unique_object)
    if type(obj) is not dict:
        raise ValueError("SEC submissions object required")
    canonical_cik = cik(expected_cik)
    if cik(obj.get("cik")) != canonical_cik:
        raise ValueError("SEC issuer identity mismatch")

    tickers, exchanges = obj.get("tickers"), obj.get("exchanges")
    if (type(tickers) is not list or type(exchanges) is not list
            or len(tickers) != len(exchanges)
            or any(type(item) is not str or not item.strip()
                   or item != item.strip() for item in tickers + exchanges)):
        raise ValueError("Invalid SEC ticker and exchange inventory")

    # Do not silently normalize share-class punctuation or exchange aliases.
    pairs = [(ticker, exchange.upper()) for ticker, exchange in zip(tickers, exchanges)]
    if len(pairs) != len(set(pairs)):
        raise ValueError("Ambiguous SEC listing association")
    if (expected_ticker, expected_exchange.upper()) not in pairs:
        raise ValueError("SEC ticker or exchange mismatch")

    sic = _sec_sic_number(obj.get("sic"))
    return {
        "security_id": security_id,
        "ticker": expected_ticker,
        "exchange": expected_exchange,
        "cik": canonical_cik,
        "sic": f"{sic:04d}",
        "sector": classify_sec_sic_ff12(sic),
        "taxonomy": FF12_TAXONOMY,
        "source_fingerprint": digest,
        "mapping_fingerprint": FF12_MAPPING_SHA256,
        "provider_authenticity_verified": False,
        "independent_receipt_time_verified": False,
        "operational_classification_verified": False,
    }

def reconcile_research_sources(
    *,
    nasdaq_bytes,
    other_bytes,
    alpaca_assets_bytes,
    sec_directory_bytes,
    source_receipts,
    sec_submissions,
    signal_session,
    session_close,
    decision_at,
):
    """Pure actual-format source reconciliation before operational certification.

    No acquisition, storage, signals or eligibility evaluation is performed.
    Return every directory row, including rejected and ambiguous candidates.
    Supplied receipt times and hashes do not establish independent authenticity.
    """
    from collections import Counter, defaultdict
    from datetime import timezone
    from hashlib import sha256
    import json
    import re
    from uuid import UUID
    from zoneinfo import ZoneInfo

    from app.metadata_builder import parse_research_directory

    exchanges = {"NASDAQ", "NYSE"}
    if (type(signal_session) is not date or not _aware(session_close)
            or not _aware(decision_at) or session_close > decision_at
            or session_close.astimezone(ZoneInfo("America/New_York")).date() != signal_session):
        raise ValueError("Valid signal session and decision chronology required")

    def receipt(value):
        if not _aware(value) or not session_close <= value <= decision_at:
            raise ValueError("Source receipt outside completed-session decision window")
        return value.astimezone(timezone.utc).isoformat()

    raw_sources = {
        "nasdaq": nasdaq_bytes, "other": other_bytes,
        "alpaca_assets": alpaca_assets_bytes, "sec_directory": sec_directory_bytes,
    }
    if type(source_receipts) is not dict or set(source_receipts) != set(raw_sources):
        raise ValueError("Complete source receipt inventory required")
    sources = {}
    for label, raw in raw_sources.items():
        if type(raw) is not bytes or not raw:
            raise ValueError("Original source bytes required")
        sources[label] = {
            "source_fingerprint": sha256(raw).hexdigest(),
            "received_at": receipt(source_receipts[label]),
        }

    directories = (
        parse_research_directory(nasdaq_bytes, directory="nasdaq"),
        parse_research_directory(other_bytes, directory="other"),
    )
    rows = []
    for result in directories:
        if result["declared_generation_date"] != signal_session.isoformat():
            raise ValueError("Stale or future directory generation date")
        sources[result["directory"]]["declared_generation"] = result["declared_generation"]
        sources[result["directory"]]["generation_timezone_verified"] = False
        rows.extend(result["rows"])

    def unique_object(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate source JSON field")
            result[key] = value
        return result

    def load(raw):
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)

    def pair(symbol, exchange):
        if (type(symbol) is not str or not symbol or symbol != symbol.strip()
                or type(exchange) is not str or exchange != exchange.strip()
                or exchange.upper() not in exchanges):
            return None
        return symbol, exchange.upper()

    def canonical_cik(value):
        if type(value) is int:
            value = str(value)
        if (type(value) is not str or not value.isascii() or not value.isdecimal()
                or not 1 <= len(value) <= 10 or int(value) == 0):
            return None
        return value.zfill(10)

    asset_data = load(alpaca_assets_bytes)
    if type(asset_data) is not list or not asset_data:
        raise ValueError("Invalid Alpaca assets inventory")
    assets = defaultdict(list)
    id_counts = Counter()
    for item in asset_data:
        if type(item) is not dict:
            raise ValueError("Invalid Alpaca asset object")
        if item.get("class") != "us_equity" or item.get("status") != "active":
            continue
        key = pair(item.get("symbol"), item.get("exchange"))
        if key is None:
            continue
        try:
            identifier = str(UUID(item["id"]))
        except (ValueError, KeyError, TypeError, AttributeError):
            identifier = None
        assets[key].append(identifier)
        if identifier is not None:
            id_counts[identifier] += 1

    sec_data = load(sec_directory_bytes)
    if (type(sec_data) is not dict or type(sec_data.get("fields")) is not list
            or type(sec_data.get("data")) is not list or not sec_data["data"]):
        raise ValueError("Invalid SEC directory inventory")
    fields = sec_data["fields"]
    if (any(type(field) is not str for field in fields)
            or len(fields) != len(set(fields))
            or not {"cik", "ticker", "exchange"} <= set(fields)):
        raise ValueError("Invalid SEC directory fields")
    indexes = {field: fields.index(field) for field in ("cik", "ticker", "exchange")}
    issuers = defaultdict(list)
    for item in sec_data["data"]:
        if type(item) is not list or len(item) != len(fields):
            raise ValueError("Malformed SEC directory row")
        key = pair(item[indexes["ticker"]], item[indexes["exchange"]])
        if key is not None:
            issuers[key].append(canonical_cik(item[indexes["cik"]]))

    # Count every in-scope listing before eligibility filters, so duplicate
    # source rows cannot disappear through an ETF/test-issue filter.
    directory_pairs = Counter()
    ticker_counts = Counter()
    for row in rows:
        key = pair(row["symbol"], row["exchange"])
        if key is not None:
            directory_pairs[key] += 1
            ticker_counts[key[0]] += 1

    matched = []
    reconciled = []
    for row in rows:
        key = pair(row["symbol"], row["exchange"])
        reasons = []
        excluded = False
        if row["exchange"] not in exchanges:
            excluded = True
            reasons.append("EXCHANGE_NOT_ALLOWED")
        if row["etf"] == "Y":
            excluded = True
            reasons.append("ETF")
        if row["test_issue"] == "Y":
            excluded = True
            reasons.append("TEST_ISSUE")
        if key is None and not excluded:
            reasons.append("INVALID_DIRECTORY_SYMBOL")

        identifier = issuer = None
        if not excluded and key is not None:
            if directory_pairs[key] != 1:
                reasons.append("AMBIGUOUS_DIRECTORY_PAIR")
            if ticker_counts[key[0]] != 1:
                reasons.append("AMBIGUOUS_DIRECTORY_TICKER")
            asset_candidates = assets.get(key, ())
            if not asset_candidates:
                reasons.append("MISSING_ALPACA_PAIR")
            elif len(asset_candidates) != 1 or asset_candidates[0] is None:
                reasons.append("UNRESOLVED_ALPACA_PAIR")
            elif id_counts[asset_candidates[0]] != 1:
                reasons.append("AMBIGUOUS_ALPACA_SECURITY_ID")
            else:
                identifier = asset_candidates[0]
            issuer_candidates = issuers.get(key, ())
            if not issuer_candidates:
                reasons.append("MISSING_SEC_PAIR")
            elif len(issuer_candidates) != 1 or issuer_candidates[0] is None:
                reasons.append("UNRESOLVED_SEC_PAIR")
            else:
                issuer = issuer_candidates[0]

        exact_match = not excluded and not reasons and identifier is not None and issuer is not None
        name = row["security_name"]
        name_hint = bool(re.search(r"\bcommon stock\b", name, re.I)) and not bool(
            re.search(r"\bwarrants?\b|\brights?\b|\bunits?\b", name, re.I)
        )
        item = {
            **row, "explicit_source_exclusion": excluded,
            "directory_common_stock_name_hint": name_hint,
            "exact_three_source_match": exact_match,
            "matched_asset_id": identifier, "matched_issuer_cik": issuer,
            "classification": None, "reasons": reasons,
            "security_type_verified": False, "listing_interval_verified": False,
            "membership_verified": False, "identity_verified": False,
            "sector_verified": False, "eligible_for_signal": False,
        }
        reconciled.append(item)
        if exact_match:
            matched.append(item)

    if type(sec_submissions) is not dict:
        raise ValueError("SEC submissions mapping required")
    matched_by_cik = defaultdict(list)
    for item in matched:
        matched_by_cik[item["matched_issuer_cik"]].append(item)
    submissions = {}
    classified = 0
    for cik, evidence in sec_submissions.items():
        if (cik not in matched_by_cik or type(evidence) is not dict
                or set(evidence) not in ({"content", "received_at"},
                                         {"content", "received_at", "content_encoding"})):
            raise ValueError("Unexpected SEC submission inventory")
        wire = evidence["content"]
        if type(wire) is not bytes or not wire:
            raise ValueError("Original SEC submission bytes required")
        received = receipt(evidence["received_at"])
        if "content_encoding" in evidence:
            raw, transport = decode_sec_submission_transport(
                wire_bytes=wire, content_encoding=evidence["content_encoding"])
        else:
            # Preserve the exact legacy original-JSON report and replay schema.
            raw, transport = wire, {"source_fingerprint": sha256(wire).hexdigest()}
        submissions[cik] = {**transport, "received_at": received}
        # Decode once per issuer; do not hold every decompressed issuer in RAM.
        for item in matched_by_cik[cik]:
            try:
                item["classification"] = normalize_sec_ff12_submission(
                    source_bytes=raw,
                    expected_source_fingerprint=transport["source_fingerprint"],
                    expected_cik=cik, security_id=item["matched_asset_id"],
                    expected_ticker=item["symbol"], expected_exchange=item["exchange"],
                )
                classified += 1
            except (ValueError, TypeError, KeyError):
                item["reasons"].append("SEC_SUBMISSION_IDENTITY_OR_SIC_UNRESOLVED")
        del raw

    for item in matched:
        if item["matched_issuer_cik"] not in submissions:
            item["reasons"].append("SEC_SUBMISSION_NOT_SUPPLIED")

    excluded = sum(item["explicit_source_exclusion"] for item in reconciled)
    candidate_count = len(reconciled) - excluded
    summary = {
        "directory_rows": len(reconciled), "explicit_source_exclusions": excluded,
        "candidate_rows": candidate_count,
        "exact_three_source_matches": len(matched),
        "unresolved_identity_candidates": candidate_count - len(matched),
        "derived_ff12_classifications": classified,
        "matched_without_classification": len(matched) - classified,
    }
    absent = {
        "alpaca_active_pairs_without_directory": sorted(assets.keys() - directory_pairs.keys()),
        "sec_pairs_without_directory": sorted(issuers.keys() - directory_pairs.keys()),
    }
    return {
        "schema": "O7_SOURCE_RECONCILIATION_V1",
        "signal_session": signal_session.isoformat(),
        "session_close": session_close.astimezone(timezone.utc).isoformat(),
        "decision_at": decision_at.astimezone(timezone.utc).isoformat(),
        "allowed_exchanges": sorted(exchanges),
        "taxonomy": FF12_TAXONOMY,
        "source_manifest": sources, "submission_manifest": submissions,
        "summary": summary, "directory_rows": reconciled,
        "source_only_pairs": absent,
        "operational_roster_completeness_verified": False,
        "provider_authenticity_verified": False,
        "independent_receipt_time_verified": False,
        "operational_classification_verified": False,
        "operational_authorization": False, "observation_clock_started": False,
    }

# Bounds apply to explicit SEC transport envelopes. The prior uncompressed
# original-JSON evidence format is unchanged for backward-compatible replay.
SEC_SUBMISSION_WIRE_LIMIT = 2 * 1024 * 1024
SEC_SUBMISSION_DECODED_LIMIT = 8 * 1024 * 1024


def decode_sec_submission_transport(*, wire_bytes, content_encoding):
    """Decode a bounded SEC HTTP entity without altering either byte identity.

    This is an offline byte validator, not a transport or a provider trust check.
    The caller must retain the original wire entity and independently bind the
    response's declared encoding, receipt time and cumulative request budget.
    """
    from hashlib import sha256
    import zlib

    if type(wire_bytes) is not bytes or not 0 < len(wire_bytes) <= SEC_SUBMISSION_WIRE_LIMIT:
        raise ValueError("SEC wire byte limit or type violation")
    if type(content_encoding) is not str or content_encoding not in ("identity", "gzip"):
        raise ValueError("Unsupported SEC content encoding")
    if content_encoding == "identity":
        raw = wire_bytes
    else:
        decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
        try:
            raw = decoder.decompress(wire_bytes, SEC_SUBMISSION_DECODED_LIMIT + 1)
        except zlib.error as exc:
            raise ValueError("Invalid SEC gzip stream") from exc
        if len(raw) > SEC_SUBMISSION_DECODED_LIMIT or decoder.unconsumed_tail:
            raise ValueError("SEC decoded byte limit exceeded")
        if not decoder.eof or decoder.unused_data:
            raise ValueError("Incomplete or trailing SEC gzip stream")
    if not 0 < len(raw) <= SEC_SUBMISSION_DECODED_LIMIT:
        raise ValueError("SEC decoded byte limit or empty content violation")
    return raw, {
        "content_encoding": content_encoding,
        "wire_fingerprint": sha256(wire_bytes).hexdigest(),
        "wire_byte_count": len(wire_bytes),
        "source_fingerprint": sha256(raw).hexdigest(),
        "source_byte_count": len(raw),
    }
