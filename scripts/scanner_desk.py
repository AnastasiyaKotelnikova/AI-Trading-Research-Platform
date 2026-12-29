"""Offline Scanner Desk. Run python -I -B scripts/scanner_desk.py from the repository root."""
import datetime as dt
import importlib.util
import hashlib
from html import escape
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HEAD='26c353c68e43db6fc4e720010a929d140a2e6046'
CAL='docs/O6_EVALUATION_CALENDAR_CONFIGURATION.json'
def check(condition,message):
    if not condition:
        raise ValueError(message)

def git(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args],timeout=30).decode('utf-8-sig')


HISTORY_PIN = "6772c561b43022bdc71d18c157d7ff9bee28126dd3bf7c0f369b4e86103c4ecf"
HISTORY_FILE = "docs/O7_A_DESK_HISTORY.json"


def history_panel(raw):
    check(hashlib.sha256(raw).hexdigest() == HISTORY_PIN, "History snapshot changed")
    cases = json.loads(raw)
    check(set(cases) == {"opening", "comparison", "revision"}, "Missing history case")
    reports = {}
    for name, case in cases.items():
        r = case["report"]
        check(r["operational_decision"] == "BLOCKED" and r["eligible_symbols"] == []
              and r["ranking"] is None and r["checked_rows"] == 100 and r["issues"] == []
              and all(r[k] is False for k in ("historical_identity_verified",
                      "provider_authenticity_verified", "economic_session_valid",
                      "signal_eligibility_certified", "observation_clock_started",
                      "operational_authorization", "independent_receipt_time_verified"))
              and all(v is False for k,v in r.items() if k.endswith("_authorized")),
              "Unexpected historical authority")
        reports[name] = r
    first, clean, change = (reports[k] for k in ("opening", "comparison", "revision"))
    pending = first["pending_dates"]
    check(first["fixture_status"] == change["fixture_status"] == "REVIEW_REQUIRED"
          and clean["fixture_status"] == "DATED_DECLARATIONS_MATCH_ONLY"
          and not clean["pending_dates"] and not change["pending_dates"]
          and not first["differences"] and not clean["differences"]
          and len(pending) == 33 and pending == sorted(set(pending))
          and pending[0] == "2026-11-03" and pending[-1] == "2026-12-18"
          and clean["source_anchor"] == change["source_anchor"] != first["source_anchor"]
          and clean["coverage_anchor"] == change["coverage_anchor"]
          and clean["manifest_anchor"] != change["manifest_anchor"]
          and change["differences"] == [dict(symbol="SIMA", session="2027-03-04",
                                              sic="2002", snapshot_sic="2001")],
          "Unexpected history comparison")
    diff = change["differences"][0]
    return f"""<details id="o7-dated-history">
    <summary>Historical identity &amp; sector &middot; Synthetic only &middot; BLOCKED</summary>
    <div style="padding:12px 18px 18px;line-height:1.55">
    <p>Fictional SEC submissions &middot; SIMA and SIMB &middot; 50 sessions each.
    Each case checks {clean['checked_rows']} dated records against the listing and FF12 sector.</p>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(210px,100%),1fr));gap:16px">
    <div><b>Jan 14, 2027 &middot; Review</b><br>{len(pending)} dates fall within the development cutoff.
    This count is separate from Yahoo archive gaps.</div>
    <div><b>Mar 4, 2027 &middot; Match</b><br>All synthetic declarations agree.
    This example cannot establish historical eligibility.</div>
    <div><b>Mar 4, 2027 &middot; Review</b><br>{escape(diff['symbol'])} has SIC {escape(diff['sic'])}
    versus {escape(diff['snapshot_sic'])} in the snapshot. Both map to the same FF12 group.</div>
    </div>
    <p>V1 QUARANTINED &middot; No ranking or economic credit. Native identity and receipt time remain unverified.</p>
    <small>Offline snapshot from 90cfabd &middot; March 4 is a test date only.</small></div></details>"""


def insert_history(html, raw):
    marker = '<div id="o7-history-gap"'
    check(html.count(marker) == 1 and 'id="o7-dated-history"' not in html, "History placement")
    return html.replace(marker, history_panel(raw) + marker, 1)


def launch_panel(b,official,freeze):

    def digest(obj):
        return hashlib.sha256(
            json.dumps(
                obj,
                sort_keys=True,
                separators=(",",":"),
                allow_nan=False
            ).encode()
        ).hexdigest()

    pin="c1a046e5078b8ee88be068af5d469deb440101d202ad7edeeb2192f2aab67eb0"

    check(
        official["record_fingerprint"]==pin
        and digest({
            k:v for k,v in official.items()
            if k!="record_fingerprint"
        })==pin,
        "Official record drift"
    )

    c=b["verified_synthetic_calendar"]

    check(
        official["published_schedule_verified"] is True
        and official["amendment_fingerprint"]
            ==b["record_fingerprint"]
        and official["calendar_fingerprint"]
            ==c["calendar_fingerprint"],
        "Schedule linkage"
    )

    check(
        digest(freeze)
        ==b["dependencies"][
            "docs/O6_RESEARCH_CONFIGURATION_FREEZE.json"
        ],
        "Freeze drift"
    )

    for k in (
        "operational_authorization",
        "collection_authorized",
        "observation_clock_started",
        "execution_authorized",
        "paper_trading_authorized",
        "live_trading_authorized",
        "training_authorized",
        "promotion_authorized",
    ):
        check(
            b[k] is False,
            "Review changed authority "+k
        )

    rows={
        "provider_licensing_resolved":(
            "Provider licensing",
            "Alpaca permission DONE (owner confirmed). Personal research and local retention. Original O6 snapshot preserved."
        ),

        "independent_external_evidence_verified":(
            "Independent evidence",
            "Synthetic replay passed. Independent receipt timing remains open."
        ),

        "empirical_execution_costs_verified":(
            "Execution costs",
            "Cost assumptions still need empirical validation."
        ),

        "regulatory_fee_schedule_resolved":(
            "Regulatory fees",
            "The applicable fee schedule remains unresolved."
        ),

        "actual_development_history_verified":(
            "Development history",
            "Cutoff attested. Complete inventory and launch reconfirmation remain open."
        ),

        "operational_data_contract_verified":(
            "Data contract",
            "Option B synthetic binding verified for 120 sessions. Operational data contract pending."
        ),
    }

    gates=freeze["remaining_operational_requirements"]

    check(
        set(gates)==set(rows)
        and all(v is False for v in gates.values()),
        "Review revised O6 requirements"
    )

    items="".join(
        f'<li data-gate="{k}"><b>{label}</b> &mdash; {note}</li>'
        for k,(label,note) in rows.items()
    )

    return f"""<details id="launch-readiness">
    <summary>Launch Readiness &middot; BLOCKED &middot; {len(rows)} historical O6 requirements</summary>

    <p class="mint">
    Published schedule verified &middot;
    {escape(c['start_session'])} to {escape(c['final_session'])}
    </p>

    <p class="amber">
    Observation off. Collection and trading disabled.
    Separate authorization required.
    </p>


    <div id="restricted-research"
         style="padding:16px;border-left:3px solid #dda743;line-height:1.6">

    <h3>Restricted Level 1 &middot; UNQUALIFIED</h3>

    <p>
    Personal non-commercial research and prospective economic
    evaluation only. Separate operational approval required.
    </p>

    <p class="mint">
    <b>85/85 recorded synthetic tests passed</b>
    </p>

    <ul>
    <li>Restricted Level 1 policy - 17/17</li>
    <li>Historical date reconciliation - 12/12</li>
    <li>Clock evidence - 25/25</li>
    <li>Historical inventory - 16/16</li>
    <li>Pre-start continuity - 15/15</li>
    </ul>

    <h3>Historical independence</h3>

    <p>
    Owner reconfirmation recorded December 26, 2026.
    Development observation cutoff December 19, 2026.
    The two 50-session windows share 49 sessions.
    Launch reconfirmation required.
    </p>

    <div id="o7-history-gap" style="background:#121f30;padding:16px;border-radius:10px">
    <b style="color:#ffcf80">Option B &middot; Local archive incomplete</b>
    <p>Yahoo date inventory through Dec 18, 2026 &middot; 0 of 4,211 files cover all 34 sessions.</p>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(195px,100%),1fr));gap:12px">
    <div><b>Nov 12</b><br>261 files with this date</div>
    <div><b>Nov 13 &ndash; Dec 18</b><br>25 sessions absent</div>
    <div><b>Jan 14 &ndash; Mar 3, 2027</b><br>33 signal windows overlap the gap</div>
    </div>
    <p>Both initial 50-session windows include all 25 missing dates.
    On Mar 4 this gap leaves the rolling signal window. Other data and eligibility checks still apply.</p>
    <small>Recorded inventory only. No prices evaluated. No launch date change.</small>
    </div>
    <p>Alpaca SQLite scanner integration verified on synthetic fixtures only.
    Native 2024 pilot paused before the first request. No native coverage credited.
    </p>

    <details>
    <summary>Restricted research requirements &middot; 9 checks</summary>

    <ol>
    <li><b>Alpaca permission DONE (owner confirmed)</b> &middot; Personal research and local retention.</li>
    <li>Verify historical independence.</li>
    <li>Verify holdout exclusions.</li>
    <li>Confirm calendar eligibility.</li>
    <li>Verify point-in-time data integrity.</li>
    <li>Verify frozen configuration.</li>
    <li>Preserve economic rules.</li>
    <li>Preserve statistical rules.</li>
    <li>Complete operational technical acceptance.</li>
    </ol>

    <p>
    Windows synchronization and restart recovery were observed locally.
    Absolute UTC accuracy, monotonic timing, independent receipt evidence,
    timestamp verification and revocation qualification remain open.
    </p>

    </details>

    <h3>Production and trading &middot; BLOCKED</h3>

    <p>
    O11 has 16 unverified operational requirements.
    Independent external audit remains mandatory before
    champion promotion, operational paper trading,
    production automation or live trading.
    Level 2 requirements remain unchanged.
    </p>

    <small>
    Historical snapshot at 7f289de. Archive and pilot status as of 2026-12-29.
    Historical test results only.
    No operational approval or trading authorization.
    </small>

    </div>

    <h3>Frozen O6 requirements</h3>
    <div id="eligibility-v2">
    <h3>Acquisition eligibility V2 &middot; OFFLINE ONLY</h3>
    <p>Only complete synthetic examples can enter ranking. Native V1 acquisitions
    remain quarantined. No fixture counts toward economic coverage.</p></div>
    <ul>{items}</ul>

    <small>
    Frozen O6 requirements with Option B context.
    Audit deferred only for restricted research.
    This view cannot grant access.
    </small>

    </details>"""

def dates(config):
    c=config['verified_synthetic_calendar']
    check(c['scope']=='SYNTHETIC_FIXTURE_ONLY' and c['exchange']=='XNYS','Unexpected scope')
    for obj in (config,c):
        for k in ('collection_authorized','execution_authorized','operational_authorization','observation_clock_started'):
            check(obj[k] is False,'Unexpected state for '+k)
    w,s=c['warmup_sessions'],c['sessions']
    all_days=[dt.date.fromisoformat(x) for x in w+s]
    check((len(w),len(s))==(50,120) and sorted(set(all_days))==all_days,'Calendar order or count changed')
    check([r['session'] for r in c['schedule']]==s,'Schedule mismatch')
    check([s[0],s[59],s[-1]]==[c[k] for k in ('start_session','interim_session','final_session')],'Milestone mismatch')
    check((c['minimum_interim_captured'],c['minimum_final_captured'])==(57,114),'Coverage minimum changed')
    return all_days[:50],all_days[50:]

STYLE="""
:root{background:#0a1019;color:#eef4fb;font:15px/1.5 system-ui,sans-serif}
html,body{background:#0a1019!important;color:#eef4fb!important}h1{color:#eef4fb!important}body{max-width:1160px;padding:28px;margin:auto}
.top,.line{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.top{padding-bottom:18px;border-bottom:1px solid #2c3645}
.tag,.top,b.k{font:600 12px/1.5 monospace;letter-spacing:1.3px;text-transform:uppercase;color:#87e4d5}
.top span:last-child{color:#bac7d9}h1{font-size:clamp(28px,4vw,43px);letter-spacing:-1.3px;margin:20px 0 4px}
p{margin:6px 0 12px;color:#b6c4d8}h2{margin:0 0 6px;font-size:19px}
.box,details{background:#111c2a;border:1px solid #29384a;border-radius:13px;padding:20px;margin:16px 0}
.layout{display:grid;grid-template-columns:1.7fr 1fr;gap:16px}
.layout .box{margin-bottom:0}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:23px 0 10px}
.steps div{border-top:2px solid #5fbfaf;padding-top:12px}
strong{display:block;font-size:19px;margin:6px 0}
small{font-size:13px;color:#b7c6db}
.amber{color:#ffd298}.review{border-left:3px solid #eeb467}
summary{font-weight:600;font-size:16px;cursor:pointer;color:#e1ecfa}
summary:focus-visible{outline:2px solid #83e0cf}
.dates{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:7px}
.dates span{font:13px monospace;background:#1e2a39;padding:9px;border-radius:5px}
details details{background:#0d1722}
.sections{grid-template-columns:repeat(2,minmax(0,1fr))}
footer{padding-bottom:20px}code{word-break:break-all}
@media(max-width:780px){body{padding:14px}.layout,.sections{grid-template-columns:1fr}.steps{grid-template-columns:1fr}.box,details{padding:14px}}
"""

def sample(config):
    schedule=config['verified_synthetic_calendar']['schedule'][:50]
    def at(row,minutes):
        close=dt.datetime.fromisoformat(row['closes_at'].replace('Z','+00:00'))
        return (close+dt.timedelta(minutes=minutes)).isoformat()
    histories={}
    # Deliberately fictional series. No stored observations or fitted parameters.
    for symbol,start,step,wave,volume in (
        ('SIMA',30,.22,.34,200000),('SIMB',54,.25,.06,120000),
        ('SIMC',24,.07,.08,175000),('SIMD',44,-.13,.05,130000),
        ('SIME',21,.19,.14,9000),('SIMF',2,.03,.02,900000)):
        history=[]
        for i,row in enumerate(schedule):
            price=round(start+i*step+wave*(0,1,2,-1,-2)[i%5],2)
            history.append(dict(session=row['session'],adjusted_close=price,raw_close=price,
                                volume=volume,available_at=at(row,15)))
        histories[symbol]=history
    return histories, schedule[-1]['session'], at(schedule[-1],60)

from decimal import Decimal as D, ROUND_CEILING

def policy(parts):
    strategy, design, freeze=parts
    def digest(record):
        payload={k:v for k,v in record.items() if k!='record_fingerprint'}
        return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    check(digest(freeze)==freeze['record_fingerprint']=='4488fa83140d76545ce727443310443a8abdd22207ab1a1a074ab63760ecd0c0','Freeze mismatch')
    check(digest(design)==design['record_fingerprint']==freeze['configuration_fingerprint'],'Design mismatch')
    check(digest(strategy)==design['component_fingerprints']['O6-A'],'Strategy mismatch')
    check(freeze['configuration_frozen'] is True and freeze['operational_authorization'] is False,'Unexpected freeze status')
    return strategy['portfolio'],design['fee_policy']

def explain_selection(result, ticker, included):
    """Explain the original ranking even after display sorting or filtering."""
    check(result["fixture_mode"] is True and result["status"]=="SYNTHETIC_SIGNALS_GENERATED",
          "Synthetic explanation input required")
    cfg=result["configuration"]
    matches=[a for a in result["assessments"] if a["symbol"]==ticker]
    check(len(matches)==1 and matches[0]["eligible"] is included,"Decision mismatch")
    a=matches[0]
    floor=cfg["minimum_price"]
    minimum=cfg["minimum_average_dollar_volume"]
    value=a["average_dollar_volume_20"]
    m=a["momentum_20"]
    close,fast,slow=a["adjusted_close"],a["sma20"],a["sma50"]
    passed=cfg["ranking_rule"]=="MOMENTUM_DESC_SYMBOL_ASC" and cfg["momentum_sessions"]==20
    check(passed and cfg["liquidity_sessions"]==20,"Review explanation rules")
    failures=[]
    if a["raw_close"]<floor:
        failures.append(("PRICE_BELOW_MINIMUM",f'Close ${a["raw_close"]:.2f} is below the ${floor:.2f} minimum.'))
    if value<minimum:
        failures.append(("INSUFFICIENT_LIQUIDITY",f'Average daily dollar volume was ${value:,.0f}, below the ${minimum:,.0f} minimum.'))
    if m<=0:
        failures.append(("NONPOSITIVE_MOMENTUM",f'The 20-session return was {m:+.2%}. It must be positive.'))
    if not close>fast>slow:
        failures.append(("TREND_NOT_CONFIRMED","The close must exceed SMA 20 and SMA 20 must exceed SMA 50."))
    reason=failures[0][0] if failures else "STRATEGY_ELIGIBLE"
    check(a["reason"]==reason and included==(not failures),"Reason conflicts with signals")
    ranked=result["candidates"]
    ranks=[x["rank"] for x in ranked if x["symbol"]==ticker]
    check(len(ranks)==int(included),"Rank mismatch")
    if included:
        title=f'Why it passed · Original rank {ranks[0]} of {len(ranked)}'
        text=(f'{m:+.2%} over 20 sessions. Close ${close:.2f} exceeded SMA 20 (${fast:.4f}), '
              f'which exceeded SMA 50 (${slow:.4f}). Daily dollar volume averaged ${value:,.0f}.')
    else:
        title='Why it was excluded'
        text=" ".join(x[1] for x in failures)
        if m>0:
            text+=f" A {m:+.2%} return cannot override a failed filter."
    style="ok" if included else "blocked"
    return f'<div class="why {style}"><b>{title}</b><p>{text}</p></div>'


def loss_examples(c, row, fee, cap):
    """Display-only exits relative to the synthetic close, with unchanged size."""
    n=row["shares"]
    slip=D(str(fee["primary_slippage_bps_per_side"]))/10000
    levy=D(fee["sell_assessment_usd_per_1000_executed_notional"])/1000
    check(n>0 and c.entry_cost_per_share==c.entry*slip and c.entry>c.stop>0,"Unexpected risk basis")
    def cost(px):
        return n*(c.entry+c.entry_cost_per_share-px+px*slip+px*(1-slip)*levy+D(".01"))
    baseline=cost(c.stop)
    check(baseline==row["modeled_stop_risk"] and baseline<=cap,"Risk basis mismatch")
    def dollars(v):
        return f'${v.quantize(D(".01"),rounding=ROUND_CEILING):,.2f}'
    def case(label,px):
        loss=cost(px)
        over=loss>cap
        state=("Over limit" if over else "Within limit")
        kind="over" if over else "within"
        return (f'<div class="{kind}"><small>{label} · ${px:.4f}</small>'
                f'<strong>{dollars(loss)} loss</strong><small>{state}</small></div>')
    cases=case("At stop",c.stop)
    for drop in (2,5):
        cases+=case(f"{drop}% below stop",c.stop*(1-D(drop)/100))
    return (f'<div class="stress"><b>What if the price gaps below the stop?</b>'
            f'<p>Same {n} shares · Per-trade risk limit {dollars(cap)} · Hypothetical exits</p>'
            f'<div class="lossgrid">{cases}</div>'
            f'<small>Exit references are before slippage. Estimates include {slip*10000:g} bps per side, '
            'the provisional sell assessment and a $0.01 allowance per share. '
            'These examples do not cap losses or change the simulation.</small></div>')


def capital(config,selected,cards=None):
    from app.position_sizing import CapitalProtectionLimits,CapitalCandidate,assess_portfolio_capital
    p,fee=config['desk_policy']
    histories,_,_=sample(config)
    def weight(k):return D(str(p[k]))
    total=weight('starting_capital')
    cap=total*weight('max_trade_risk_weight')
    budget=total*weight('max_portfolio_risk_weight')
    limits=CapitalProtectionLimits(max_positions=p['max_positions'],
        max_position_pct=100*weight('max_position_weight'),
        max_trade_risk_pct=100*weight('max_trade_risk_weight'),
        max_portfolio_risk_pct=100*weight('max_portfolio_risk_weight'),
        max_exposure_pct=100*min(weight('max_total_exposure'),1-weight('minimum_cash_weight')),
        max_sector_pct=100*weight('max_sector_weight'))
    def scenario(bps,concentrated):
        orders=[]
        for i,symbol in enumerate(selected,1):
            price=D(str(histories[symbol][-1]['raw_close']))
            stop=price*(1-weight('stop_pct')/100)
            slip=D(bps)/10000
            # The extra cent per share bounds rounding of the per-sell fee.
            sell_fee=stop*(1-slip)*D(fee['sell_assessment_usd_per_1000_executed_notional'])/1000+D('.01')
            orders.append(CapitalCandidate(symbol=symbol,sector='GROUP_A' if concentrated or i<3 else 'GROUP_B',
                rank=i,entry=price,stop=stop,requested_allocation_pct=limits.max_position_pct,
                approved=True,entry_cost_per_share=price*slip,exit_cost_per_share=stop*slip+sell_fee))
        book=assess_portfolio_capital(cash=total,equity=total,positions=[],candidates=orders,limits=limits)
        check(book['research_only'] is True and book['status']=='RESEARCH_CAPITAL_ASSESSED'
              and all(book[k] is False for k in ('execution_authorized','paper_trading_authorized','live_trading_authorized','production_authorized','existing_limit_breach')),'Invalid capital state')
        rows=book['decisions']
        check([r['symbol'] for r in rows]==selected and len(set(selected))==len(rows),'Candidate mismatch')
        check(book['remaining_cash']+sum(r['reserved_cash'] for r in rows)==total and book['remaining_cash']>=total*weight('minimum_cash_weight'),'Cash mismatch')
        check(sum(r['modeled_stop_risk'] for r in rows)==book['portfolio_stop_risk']<=budget,'Risk mismatch')
        check(sum(r['market_value'] for r in rows)==book['portfolio_exposure']<=total*weight('max_total_exposure'),'Exposure mismatch')
        check(max(book['sector_exposure'].values())<=total*weight('max_sector_weight') and book['position_count']<=p['max_positions'],'Sector or position breach')
        for row,c in zip(rows,orders):
            n=row['shares']
            check(type(n) is int and n>=0 and row['execution_authorized'] is False,'Invalid share decision')
            check(n*c.entry==row['market_value']<=total*weight('max_position_weight'),'Position mismatch')
            check(n*(c.entry-c.stop+c.entry_cost_per_share+c.exit_cost_per_share)==row['modeled_stop_risk']<=cap,'Position risk mismatch')
        return book,orders
    basic=fee['primary_slippage_bps_per_side']
    stress=max(fee['sensitivity_bps_per_side'])
    base,inputs=scenario(basic,False)
    high,_=scenario(stress,False)
    same,_=scenario(basic,True)
    rows=base['decisions']
    check(same['decisions'][-1]['shares']<rows[-1]['shares'],'Sector test failed')
    check(all(a['shares']<=b['shares'] for a,b in zip(high['decisions'],rows)),'Cost test failed')
    def money(x):return f'${x:,.2f}'
    def risk(x):return money(x.quantize(D('.01'),rounding=ROUND_CEILING))
    def card(title,value,note):
        return f'<div><small>{title}</small><strong>{value}</strong><small>{note}</small></div>'
    body=''
    for r,c,h,g in zip(rows,inputs,high['decisions'],same['decisions']):
        n=r['shares']
        extra=(n+1)*(c.entry-c.stop+c.entry_cost_per_share+c.exit_cost_per_share)
        check(extra>cap,'Unexpected sizing constraint')
        if cards is not None:
            summary=f'<span class="mint sizing">{n} shares &middot; {money(r["reserved_cash"])} reserved &middot; {risk(r["modeled_stop_risk"])} stop risk</span>'
            why=f'<p>5% stop at ${c.stop:.4f}. One more share raises estimated risk to {risk(extra)}, above {money(cap)}.</p>'
            cases=f'<p>Shares at 10 bps: {n} &middot; At 50 bps: {h["shares"]} &middot; In one sector: {g["shares"]}</p>'
            cards[c.symbol]=(summary,why+cases+loss_examples(c,r,fee,cap))
            continue
        body+=f'''<details class="alloc"><summary>{c.symbol} &nbsp; · &nbsp; {n} shares &nbsp; · &nbsp; {money(r['reserved_cash'])} reserved &nbsp; · &nbsp; {risk(r['modeled_stop_risk'])} stop risk</summary>
        <p>At the fictional close of {money(c.entry)}, the 5% stop reference is ${c.stop:.4f}. One more share would raise estimated risk to {risk(extra)}, above the {money(cap)} limit.</p>
        <div class="tests">{card('Base case',n,'10 bps per side')}{card('Higher costs',h['shares'],'50 bps per side')}{card('One sector',g['shares'],'40% sector limit')}</div></details>'''
    last=rows[-1]
    return f'''<section class="scanbox"><div class="line"><h2>Portfolio scenarios</h2><b class="k">Synthetic · {money(total)} starting cash</b></div>
    <div class="tests">{card('Exposure',money(base['portfolio_exposure']),f"{base['portfolio_exposure']/total:.1%} of capital")}{card('Cash remaining',money(base['remaining_cash']),'10% minimum')}{card('Estimated stop risk',risk(base['portfolio_stop_risk']),'Portfolio limit '+money(budget))}</div>
    {capital_meters(base,total,budget) if cards is not None else ""}<p>Open a position to compare share counts under higher costs or a shared sector.</p>{body}
    <p class="amber">If all three share one sector, {last['symbol']} falls from {last['shares']} to {same['decisions'][-1]['shares']} shares. The first two consume most of the {money(total*weight('max_sector_weight'))} sector allowance.</p>
    <details><summary>Assumptions and limits</summary><p>Empty simulated portfolio. The first two symbols share a fictional sector. The third starts in another. Each scenario starts over. Reference prices are synthetic closes for sizing only. No fills are assumed.</p>
    <p>Slippage is applied on both sides. The provisional sell assessment includes an extra cent per share as a conservative rounding allowance. Risk displays round up to cents. Totals use unrounded values, so displayed rows may differ by a cent. Cash reservations include entry slippage. Gaps can cause larger losses. This is a sizing illustration with no order submission or performance claim.</p></details></section>'''



def native(config):
    from app.research_prospective_signals import generate_prospective_signals, PRICE_BASIS, LIQUIDITY_BASIS
    histories,day,decision=sample(config)
    from app.research_unified_dashboard import validate_sample
    from copy import deepcopy

    validate_sample(config,histories,day,decision)

    evidence=deepcopy(dict(
        schedule=config["verified_synthetic_calendar"]["schedule"][:50],
        histories=histories,
        day=day,
        decision=decision
    ))
    result=generate_prospective_signals(histories=histories,signal_session=day,decision_at=decision,
        universe=dict(as_of=day,available_at=decision,symbols=sorted(histories)),
        price_basis=PRICE_BASIS,liquidity_basis=LIQUIDITY_BASIS,fixture_mode=True)
    check(result['signal_session']==day,'Signal date mismatch')
    check(not any(v is not False for k,v in result.items() if k.endswith('_authorized')),
          'Unexpected signal authorization')
    selected=[x['symbol'] for x in result['candidates']]
    check(selected==['SIMA','SIMB','SIMC'],'Unexpected fixture ranking '+str(selected))
    reasons={item['symbol']:item['reason'] for item in result['assessments'] if item['symbol'] not in selected}
    check(set(reasons)==set(histories)-set(selected),'Incomplete exclusions')
    print('Native synthetic ranking PASS:',', '.join(selected), '| 3 excluded')
    evidence["scanner"]=deepcopy(result)
    view=scan_view(config,selected,reasons)
    print("Portfolio limits and three synthetic scenarios PASS")
    return view,scan_view(config,selected,reasons,compact=True,signals=result),evidence

def scan_view(config,selected,reasons,preview=False,compact=False,signals=None):
    cards={} if compact else None
    portfolio=capital(config,selected,cards)
    if compact:
        check(set(cards)==set(selected),"Allocation mismatch")
        portfolio=portfolio.replace("Open a position to compare share counts under higher costs or a shared sector.","Open a candidate above to compare sizing scenarios.")
    histories,day,_=sample(config)
    parts=[]
    for pos,ticker in enumerate(selected+sorted(reasons)):
        rows=histories[ticker]
        p=[r['adjusted_close'] for r in rows]
        m=100*(p[-1]/p[-21]-1)
        fast,slow=sum(p[-20:])/20,sum(p)/50
        adv=sum(r['volume']*r['raw_close'] for r in rows[-20:])/20
        down=min(100*(p[i]/p[i-1]-1) for i in range(30,50))
        line=[100-92*(x-min(p))/(max(p)-min(p)) for x in p]
        coords=' '.join(f'{i*4},{y:.2f}' for i,y in enumerate(line))
        chart=f'<svg viewBox="0 0 196 106" aria-label="50 synthetic closes" role="img"><polyline points="{coords}" fill="none" stroke="currentColor" stroke-width="3"/></svg>'
        included=ticker in selected
        rank=f'{pos+1:02}' if included else '–'
        risk=f'{down:.2f}%' if down<0 else 'No decline'
        status=('Passed the price, liquidity and trend filters.' if included else
                'Excluded · '+escape(str(reasons[ticker]).replace('_',' ').lower()))
        tests=[('Price',f'${p[-1]:.2f} ≥ $5',p[-1]>=5),
               ('Mean daily value',f'${adv:,.0f} ≥ $1M',adv>=1000000),
               ('20-session change',f'{m:+.2f}% > 0%',m>0),
               ('Close vs SMA20',f'{p[-1]:.2f} > {fast:.2f}',p[-1]>fast),
               ('SMA20 vs SMA50',f'{fast:.2f} > {slow:.2f}',fast>slow)]
        if compact:
            tests[-2]=('Close vs SMA20',f'{p[-1]:.2f} > {fast:.4f}',p[-1]>fast)
            tests[-1]=('SMA20 vs SMA50',f'{fast:.4f} > {slow:.4f}',fast>slow)
        audit=''.join(f'<div><small>{k}</small><br>{v.replace(" ≥ "," vs ").replace(" > "," vs ")}<br><b class="{"mint" if ok else "amber"}">{"Pass" if ok else "Fail"}</b></div>' for k,v,ok in tests)
        line,extra_html="",""
        if compact:
            if included:
                line,extra_html=cards[ticker]
            else:
                line=f'<span class="amber sizing">{status} &middot; No allocation</span>'
        message=explain_selection(signals,ticker,included) if compact else "<p>"+status+"</p>"
        parts.append(f'''<details class="stock"><summary><span class="num">{rank}</span><b>{ticker}</b>
        <span class="trend">{chart}</span><span><small>Close</small>${p[-1]:.2f}</span>
        <span class="{"mint" if m>0 else "amber"}"><small>20 sessions</small>{m:+.2f}%</span>
        <span><small>Worst daily loss</small>{risk}</span><span class="toggle"></span>{line}</summary>
        <div class="explain">{message}<div class="tests">{audit}</div>{extra_html}</div></details>''')
    return f'''<div class="top"><span>SCANNER &nbsp; / &nbsp; RESEARCH</span><span>Offline · Trading locked</span></div>
    <div class="line"><h1>Candidate review</h1><b class="k">{"Illustrative preview" if preview else "Synthetic scan"} · {day}</b></div>
    <p>Fictional symbols and prices · 50 sessions · No model predictions or orders</p>
    <div class="scanbox"><div class="line"><h2>3 of 6 passed</h2><small>Ranked by 20-session momentum</small></div>
    <p>Open a row to see which rules it passed. Each chart uses its own price scale.</p>
    {''.join(parts[:3])}
    <small>Worst daily loss shows the largest close-to-close drop in the last 20 changes. It does not estimate future risk.</small>
    </div>{portfolio}<details><summary>3 excluded symbols · See failed rules</summary>{''.join(parts[3:])}</details>
    <details><summary>How to read this scan</summary><p>The price floor is $5 and average daily dollar volume must reach $1 million over 20 sessions. Momentum must be positive. The close must exceed the 20-session simple moving average, which must exceed the 50-session average.</p><p>One thinly traded example rises more than the top candidate. Its volume keeps it off the list. This demonstration does not certify identity, corporate actions or portfolio eligibility.</p></details>'''

STYLE+="""
.scanbox{padding:22px;background:#101c29;border:1px solid #29384a;border-radius:16px;margin-top:24px}
.stock{padding:0;margin:14px 0;background:#142235}
.stock summary{list-style:none;display:grid;grid-template-columns:32px 1fr 1.3fr 1fr 1fr 1.25fr 20px;align-items:center;gap:12px;padding:14px 18px;font-variant-numeric:tabular-nums}
.stock summary::-webkit-details-marker{display:none}
.stock summary:hover{background:#203149;border-radius:12px}
.stock summary small{display:block;font-size:12px;font-weight:400;margin-bottom:3px}
.stock summary b{letter-spacing:1px;font-size:19px}
.num{font:14px monospace;color:#adc2d6}
.toggle:after{content:'+';font-size:22px}
.stock[open] .toggle:after{content:'−'}
.trend svg{display:block;width:100%;max-width:120px;height:54px}
.trend,.mint{color:#77e4cd}
.explain{padding:10px 18px 18px;border-top:1px solid #34485d}
.tests{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:12px;font-size:14px}
@media(max-width:760px){.stock summary{grid-template-columns:1fr 1fr 1fr;padding:12px;font-size:13px;gap:8px}.stock .num{display:none}.stock .toggle{grid-column:3;grid-row:1;text-align:right}.scanbox{padding:12px}.stock summary small{font-size:11px}.stock summary b{font-size:15px}.stock summary span{overflow-wrap:anywhere}}
"""


def health_panel():
    from app.research_governance_workflow import (
        EXPECTED_DISPOSITION,
        assess_governance,
    )
    from app.research_model_retraining_policy import (
        recommend_retraining,
    )
    from app.research_model_rolling_performance import (
        assess_rolling_model_performance,
    )

    d=dict(
        status=EXPECTED_DISPOSITION,
        research_only=True,
        research_experiment_closed=True,
        research_model_promotion="REJECTED",
        production_champion="model_v33",
        production_champion_revalidated=False,
        production_champion_replacement=False,
        production_dataset_replacement=False,
        additional_model_fitting_authorized=False,
        additional_experiment_optimization_authorized=False,
        paper_trading_approved=False,
        production_promotion=False,
        live_trading=False,
        professional_backtesting_production_acceptance=False,
        october_reserved_evaluation=False,
        october_holdout_preserved=True,
        economic_results={"economic_acceptance":False}
    )

    data=dict(
        registry=b"Date,Model,Status\n2026-07-28 16:05:09,model_v33,Champion\n",
        champion=b"synthetic-champion-artifact",
        disposition=json.dumps(d).encode()
    )

    args={k+"_bytes":v for k,v in data.items()}

    args["expected_hashes"]={
        k:hashlib.sha256(v).hexdigest()
        for k,v in data.items()
    }

    g=assess_governance(**args)

    check(
        g["status"]=="FIXTURE_GOVERNANCE_ASSESSED"
        and g["production_champion_revalidated"] is False,
        "Governance failed"
    )

    date="2027-04-01T12:00:00Z"

    r=recommend_retraining(
        health_reports=[],
        model_id="FIXTURE_A",
        as_of=date,
        fixture_mode=True
    )

    check(
        r["recommendation"]=="COLLECT_VALID_EVIDENCE"
        and r["training_executed"] is False,
        "Training gate failed"
    )

    reports=[g,r]
    cards=""

    for name,probs,score in [
        ("A",[.2,.8,.7,.3],.315),
        ("B",[.9,.8,.2,.1],.025)
    ]:
        mid="FIXTURE_"+name

        rows=[
            dict(
                prediction_id=f"P-{i}",
                model_id=mid,
                probability=p,
                outcome=int(i<2),
                predicted_at="2027-03-20T12:00:00Z",
                outcome_available_at="2027-03-21T12:00:00Z"
            )
            for i,p in enumerate(probs)
        ]

        a=assess_rolling_model_performance(
            records=rows,
            model_id=mid,
            as_of=date,
            windows=(30,),
            minimum_samples=4,
            minimum_class_samples=2,
            fixture_mode=True
        )

        reports.append(a)
        m=a["windows"]["30"]["metrics"]

        check(
            abs(m["brier_score"]-score)<1e-9
            and m["sample_count"]==4,
            "Metric mismatch"
        )

        cards+=f'<p>Example {name} | Accuracy {m["accuracy"]:.0%} | Brier score {score:.3f}</p>'

    for report in reports:
        check(
            report["fixture_mode"] is True
            and all(
                v is False
                for k,v in report.items()
                if k.endswith("_authorized")
            ),
            "Unsafe report"
        )

    print("AI Health PASS")

    return args,(
        """<section class="box">
        <h2>AI Health</h2>
        <p>Protected champion model_v33 | Synthetic registry only</p>
        <p>Actual model health and drift | Unknown. Rollback unassessed. Promotion locked.</p>
        <p>Training stays disabled. The policy requires valid health evidence.</p>
        <details>
        <summary>Compare two fictional prediction sets</summary>
        """+cards+
        "<p>Four invented outcomes. No actual model evaluated. Lower Brier scores indicate smaller probability errors.</p></details></section>"
    )

def desk(base,config,scan,health=''):
    w,s=dates(config)
    check(base['status']=='SYNTHETIC_UNIFIED_HTML_COMPLETE' and base['research_only'] is True
          and base['fixture_mode'] is True and base['operationally_ready'] is False
          and base['economic_acceptance_established'] is False,'Unexpected dashboard status')
    for k in ('production_data_accessed','broker_connected','network_requests','live_trading_authorized','paper_trading_authorized'):
        check(base[k] is False,'Activity or authorization detected')
    page=base['html']
    check(hashlib.sha256(page.encode()).hexdigest()==base['html_sha256'],'Renderer digest mismatch')
    check(page.count('<body>')==page.count('</body>')==1 and "default-src 'none'" in page,'Unexpected HTML boundary')
    check(base['available_section_count']==(8 if health else 0) and base['unavailable_section_count']==8-(8 if health else 0),'Expected empty fixture inputs')
    def display(day):
        return day.strftime('%b %d, %Y')
    def october(day):
        return (day.year,day.month)==(2026,10)
    def grid(days):
        return '<div class="dates">'+''.join(
            '<span'+(' class="amber"' if october(d) else '')+'>'+f'{i:03}  {d.isoformat()}</span>'
            for i,d in enumerate(days,1))+'</div>'
    steps=''.join(f'<div><b class="k">{title}</b><strong>{display(s[n-1])}</strong><small>{desc}</small></div>'
      for n,title,desc in [(1,'01 / Start','First planned session'),(60,'60 / Interim','Minimum captured · 57 of 60'),(120,'120 / Final','Minimum captured · 114 of 120')])
    top=f"""
{scan}{health}
<details><summary>Research calendar · Observation off · {HEAD[:7]}</summary>
<div class="layout"><div class="box"><div class="line"><h2>Evaluation calendar</h2><b class="k">XNYS</b></div>
<div class="steps">{steps}</div><small>Capture minimums alone do not establish economic acceptance.</small></div>
<div class="box"><div class="tag">Observation</div><strong>Not started</strong>
<p>Collection and execution are locked. The planned start requires separate authorization.</p>
<small>Independent audit pending at this checkpoint.</small></div></div>
<div class="box review"><h2 class="amber">October holdout review</h2>
<p>{sum(map(october,w))} of 50 pre-start dates fall in October 2026. A rolling window ending on the first evaluation close includes {sum(map(october,w[1:]+s[:1]))}.</p>
<small>These are calendar dates only. Access to reserved data cannot be determined from this schedule.</small></div>
<details><summary>Warm-up dates &nbsp; · &nbsp; 50 sessions</summary><p>October dates appear in amber.</p>{grid(w)}</details>
<details><summary>Evaluation dates &nbsp; · &nbsp; 120 sessions</summary><p>Planned sessions in exchange order.</p>{grid(s)}</details>
</details><details><summary>Unified dashboard &nbsp; · &nbsp; {base['available_section_count']} of 8 inputs connected</summary>
<p>{'Account metrics below show the journal before the provisional sell assessment. See Simulated trades for net results. Economic evaluation uses a separate fixture.' if health else 'This view supplies no account, model or archive inputs. Missing metrics remain unavailable.'}</p>
"""
    return page.replace('</style>',STYLE+'</style>',1).replace('<body>','<body>'+top,1).replace('</body>',
        '</details><footer>Read-only snapshot from '+escape(CAL)+' and the unified renderer. No automatic refresh.</footer></body>',1)


def monitoring_demo():
    from app.research_model_health import assess_model_health
    from app.research_model_retraining_policy import recommend_retraining
    from app.research_model_version_comparison import compare_model_versions

    end="2027-04-01T12:00:00Z"
    model="FIXTURE_A"

    good=[.9,.8,.2,.1]
    bad=[.1,.2,.8,.9]

    def rows(month,values,name=model):
        return [
            dict(
                prediction_id=f"P-{month}-{i}",
                model_id=name,
                predicted_at=f"2027-{month}-20T12:00:00Z",
                outcome_available_at=f"2027-{month}-21T12:00:00Z",
                probability=value,
                outcome=int(i<2)
            )
            for i,value in enumerate(values)
        ]

    reports=[]

    for month,cutoff in [
        ("02","2027-03-02T12:00:00Z"),
        ("03",end)
    ]:
        reports.append(assess_model_health(
            records=rows("01",good)+rows(month,bad),
            model_id=model,
            reference_as_of="2027-01-31T12:00:00Z",
            current_as_of=cutoff,
            windows=(30,),
            minimum_samples=4,
            minimum_class_samples=2,
            drift_inputs=dict(
                reference_features={"RSI":[40.0]*100},
                current_features={"RSI":[70.0]*100},
                reference_predictions=[.5]*100,
                current_predictions=[.5]*100,
                expected_features=["RSI"]
            ),
            fixture_mode=True
        ))

    latest=reports[-1]

    review=recommend_retraining(
        health_reports=reports,
        model_id=model,
        as_of=end,
        fixture_mode=True
    )

    def compare(mode):
        return compare_model_versions(
            records=rows("03",bad)+rows(
                "03",good,"FIXTURE_ALTERNATIVE"
            ),
            champion_id=model,
            alternative_id="FIXTURE_ALTERNATIVE",
            comparison_mode=mode,
            as_of=end,
            window_days=30,
            minimum_samples=4,
            minimum_class_samples=2,
            fixture_mode=True
        )

    challenger=compare("CHALLENGER")
    rollback=compare("ROLLBACK_CANDIDATE")

    check(
        latest["health_status"]=="CRITICAL"
        and latest["drift_report"]["overall_status"]=="CRITICAL",
        "Drift mismatch"
    )

    check(
        review["recommendation"]=="MANUAL_RETRAINING_REVIEW",
        "Review mismatch"
    )

    check(
        challenger["recommendation"]=="MANUAL_CHALLENGER_REVIEW",
        "Challenger mismatch"
    )

    check(
        rollback["recommendation"]=="MANUAL_ROLLBACK_REVIEW"
        and rollback["rollback_executed"] is False,
        "Rollback mismatch"
    )

    for r in reports+[review,challenger,rollback]:
        check(
            r["fixture_mode"] is True
            and all(
                v is False
                for k,v in r.items()
                if k.endswith(("_authorized","_executed"))
                or k in ("registry_modified","champion_replaced")
            ),
            "Activity detected"
        )

    text="""<details><summary>Synthetic monitoring | Critical test alert</summary>
    <p>Only FIXTURE_A is under test. Its predictions deteriorated for two periods and the simulated RSI shifted from 40 to 70.</p>
    <p>The policy requests human review of retraining, a challenger and a rollback candidate. No action was taken. Real champion health remains unknown.</p></details>"""

    return dict(
        health_report=latest,
        retraining_report=review,
        comparison_report=challenger
    ),text


APP_PIN='72bcc20e8bbcd29862cecf2626b7c1d19fc5a5bf'
DESK_PINS={'app/research_unified_dashboard.py': 'de6857dd5007934bb6c828065aae2bf763df592c', 'app/research_unified_dashboard_html.py': '34a58cebdff4c3abf2f5c8eddb03e6f139cfbfa2'}
# Extra committed blobs required by the offline cycle. Keep the historical base.
CYCLE_PINS = {
    "app/research_o9_g.py": "ab15db325682a5edb9413df1e4c4c98205c79cec",
    "app/research_o9_h.py": "f8db05b4d677138cb958bd1ec97a16b73b3e38a4",
    "app/research_o9_j.py": "c7f114051a48860d6dddc981cdafe346b82beba1",
    "app/research_o9_offline.py": "1c9eb63ad9185b6ff690d5e2baac1b25d2abf3ca",
    "app/research_fidelity_execution_costs.py": "875edd5a328cec061007f1319f7f847567411267",
    "app/research_trade_execution.py": "36f4569129b03f74cf7f4fc172dff9dc2cc83ee6",
}
DESK_PINS.update(CYCLE_PINS)


def desk_curve(name, dates, lines, money=False):
    """Render all points even when scripting is unavailable."""
    check(len(dates)==(11 if money else 121) and len(set(dates))==len(dates)
          and all(len(vals)==len(dates) for _,_,vals in lines), "Curve length mismatch")
    data=[float(x) for _,_,vals in lines for x in vals]
    lo,hi=min(data),max(data)
    pad=max((hi-lo)*.08,.001)
    lo-=pad
    hi+=pad
    def x(i): return 16+674*i/(len(dates)-1)
    def y(v): return 12+184*(hi-float(v))/(hi-lo)
    def display(v): return f"${v:,.2f}" if money else f"{v:.2f}%"
    grid="".join(f'<path d="M16 {12+46*i}H690" stroke="#334860"/>'
                 f'<text x="702" y="{17+46*i}">{display(hi-(hi-lo)*i/4)}</text>' for i in range(5))
    if not money:
        grid+=f'<path d="M16 {y(0):.2f}H690" stroke="#8795a9" stroke-dasharray="3 5"/>'
    for i in (0,2,5,8,10) if money else (0,30,60,90,120):
        label = "Start" if i==0 else dates[i][5:]
        align = "start" if not i else "end" if i==len(dates)-1 else "middle"
        grid+=f'<text x="{x(i):.2f}" y="221" text-anchor="{align}">{escape(label)}</text>'
    legend,paths,values=[],[],[]
    for label,color,vals in lines:
        pts=[f"{x(i):.2f},{y(v):.2f}" for i,v in enumerate(vals)]
        dash=' stroke-dasharray="6 5"' if label=="Cash" else ""
        paths.append(f'<polyline stroke="{color}"{dash} stroke-width="2.7" fill="none" points="{" ".join(pts)}"/>')
        if money:
            paths.extend(f'<circle r="4" fill="{color}" cx="{x(i):.2f}" cy="{y(v):.2f}"><title>{escape(dates[i])} · {display(v)}</title></circle>' for i,v in enumerate(vals))
        legend.append(f'<div><span style="color:{color}">{escape(label)}</span><b>{display(vals[-1])}</b></div>')
        values.append([display(v) for v in vals])
    rows=escape(json.dumps([dates,values],separators=(",",":")),quote=True)
    return (f'<div class="deskcurve" data-readings="{rows}"><div class="line"><h3>{escape(name)}</h3>'
            f'<small>{len(dates)-1} synthetic sessions · <time>{escape(dates[-1])}</time></small></div>'
            f'<div class="readings">{"".join(legend)}</div>'
            f'<svg viewBox="0 0 800 232" role="img" aria-label="{escape(name)} by synthetic session">'
            f'{grid}{"".join(paths)}<line x1="690" x2="690" y1="8" y2="201" stroke="#dbeafe" stroke-dasharray="3 4"/></svg>'
            f'<input hidden type="range" min="0" max="{len(dates)-1}" value="{len(dates)-1}" aria-label="{escape(name)} session"></div>')


def desk_comparison(r,p):
    series=[]
    for k,name,color in (("MOMENTUM","Momentum","#84ebcf"),("SPY","SPY","#80baff"),
                         ("QQQ","QQQ","#c8a3ff"),("CASH","Cash","#c2cbd9")):
        curve=[0.]
        factor=1.
        for v in p["daily_returns"][k]:
            factor*=1+v
            curve.append(100*(factor-1))
        check(abs(curve[-1]-p["portfolios"][k]["net_return_pct"])<1e-7,"Return series disagreement")
        series.append((name,color,curve))
    chart=desk_curve("Cumulative net return",["Start"]+r["execution_sessions"],series)
    trades=p["numerical_assessment"]["existing_threshold_assessment"]["checks"]["trade_count"]
    gaps=p["benchmarks"]
    return chart + (f'<div class="pfmetrics"><div>Momentum minus SPY<strong>{gaps["SPY"]["momentum_excess_return_pp"]:+.3f} pp</strong></div>'
                    f'<div>Momentum minus QQQ<strong>{gaps["QQQ"]["momentum_excess_return_pp"]:+.3f} pp</strong></div>'
                    f'<div>Completed trades<strong>{trades["value"]} / {trades["threshold"]} minimum</strong></div></div>')


def capital_meters(base,total,budget):
    def meter(label,used,cap):
        ratio=used/cap*100
        check(0<=ratio<=100,"Display limit exceeded")
        return (f'<div>{label} · {ratio:.1f}%<div class="meter"><span style="width:{ratio:.3f}%"></span></div>'
                f'<small>${used:,.2f} of ${cap:,.2f}</small></div>')
    return ('<div class="pfmetrics">'+meter("Capital reserved",total-base["remaining_cash"],total)
            +meter("Stop risk budget",base["portfolio_stop_risk"],budget)+'</div>')


def cycle_panel(report, evidence):
    from app.research_o9_g import digest
    from app.research_o9_h import _net
    from app.research_unified_portfolio_dashboard import build_portfolio_risk_section
    check(report["report_fingerprint"] == digest({k:v for k,v in report.items()
          if k != "report_fingerprint"}), "Cycle fingerprint mismatch")
    check(report["status"] == "SYNTHETIC_CYCLE_RECONCILED" and report["fixture_mode"] is True
          and report["research_only"] is True and all(report[k] is False for k in (
              "operational_authorization", "economic_acceptance", "observation_clock_started",
              "broker_connected", "paper_trading_authorized", "live_trading_authorized")),
          "Cycle authority mismatch")
    check(report["scanner"] == evidence["scanner"]["input_fingerprint"]
          and digest({k:report[k] for k in ("scanner","entry","daily","exits","net")})
          == "f549164120a411f307d852070c2607967d67f6af007793f0582a7bd79b5a35b1",
          "Unexpected cycle fixture")
    response = report["gateway_before_sell_assessment"]
    risk = build_portfolio_risk_section(gateway_response=response, fixture_mode=True)
    result = response["result"]
    state = result["snapshot"]
    net = report["net"]
    check(result["journal_head"] == report["journal_head"]
          and result["command_count"] == report["command_count"] == 13
          and not state["reservations"] and _net(state["ledger"]) == net
          and D(risk["equity"]) == D(net["equity"]) + D(net["sell_assessment"]),
          "Cycle journal mismatch")
    orders = {o["order_id"]:o for o in state["order_book"]["orders"]}
    trades = net["transactions"]
    check(len(orders) == len(trades) == 6 and
          [t["symbol"] for t in trades[:3]] == [c["symbol"] for c in evidence["scanner"]["candidates"]],
          "Cycle selection mismatch")

    def usd(v):
        x = D(v)
        return ("−" if x < 0 else "") + f"${abs(x):,.2f}"

    def table(labels, rows):
        head = "".join('<th scope="col">'+escape(k)+'</th>' for k in labels.split("|"))
        body = "".join("<tr>"+"".join("<td>"+escape(str(c))+"</td>" for c in row)+"</tr>" for row in rows)
        return '<div class="scroll"><table><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></div>'

    reasons = {"TARGET":"Target", "STOP_GAP":"Gap below stop", "TIME_EXIT":"Time exit"}
    pairs = []
    for buy, sell, event in zip(trades[:3], trades[3:], report["exits"]):
        order = orders[buy["order_id"]]
        check(buy["symbol"] == sell["symbol"] == event["symbol"] == order["symbol"]
              and buy["quantity"] == sell["quantity"] == order["filled_quantity"], "Trade mismatch")
        pairs.append((buy["symbol"],order["quantity"],buy["quantity"],buy["price"],sell["price"],
                      reasons[event["reason"]] + " · Day " + str(event["session"]), usd(sell["net_realized"])))
    summary = table("Symbol|Ordered|Filled|Buy USD|Sell USD|Exit|Net P&L", pairs)
    daily = report["daily"]
    days = table("Close|Open positions|Cash|Realized|Unrealized|Equity",
                 [(d["session"],d["open_positions"],usd(d["cash"]),usd(d["realized_pnl"]),
                   usd(d["unrealized_pnl"]),usd(d["equity"])) for d in daily])
    fills = table("UTC|Order|Side|Shares|Fill USD|Assessment|Net cash",
                  [(t["timestamp"][:19].replace("T"," "),t["order_id"],t["side"],t["quantity"],
                    t["price"],usd(t["assessment"]),usd(t["net_cash_after"])) for t in trades])
    metrics = [("Starting cash", usd(state["ledger"]["initial_cash"])),
               ("Final cash", usd(net["cash"])), ("Net realized P&L", usd(net["realized_pnl"])),
               ("Unrealized P&L", usd(net["unrealized_pnl"])), ("Open positions", net["open_positions"])]
    initial=D(state["ledger"]["initial_cash"])
    ret=(D(net["equity"])/initial-1)*100
    metrics.insert(3,("Net return",f"{ret:+.2f}%"))
    def tone(v):
        return "loss" if v<0 else "gain" if v>0 else "flat"
    cards = "".join(f'<div><small>{k}</small><strong class="{tone(ret) if k in ("Net realized P&L","Net return") else "flat"}">{v}</strong></div>' for k,v in metrics)
    for sell in trades[3:]:
        amount = usd(sell["net_realized"])
        summary=summary.replace("<td>"+amount+"</td>",f'<td class="{tone(D(sell["net_realized"]))}">{amount}</td>',1)
    canceled = orders["GSIMC"]
    check(canceled["status"] == "CANCELED" and canceled["remaining_quantity"] == 18,
          "Cancellation mismatch")
    values = [D(state["ledger"]["initial_cash"])] + [D(x["equity"]) for x in daily]
    lo, hi = min(values), max(values)
    chart=desk_curve("Net equity",["Start"]+[d["session"] for d in daily],
                     [("Equity","#81e7d2",values)],money=True)
    chart+=f"<small>Peak {usd(hi)} · Low {usd(lo)} · Session closes and starting cash</small>"
    return f"""<section id="o9-cycle" class="scanbox">
    <div class="line"><h2>Simulated trades</h2><b class="k">Synthetic · Reconciled · Trading locked</b></div>
    <p>{daily[0]['session']} to {daily[-1]['session']} · Next-open sizing · 10 sessions</p>
    <div class="tests">{cards}</div>{chart}{summary}
    <p id="o9-recovery">Synthetic restart verified after command 6 of 13 · No duplicate fills</p>
    <p>SIMC filled 30 of 48 shares. The remaining 18 were canceled and the reservation released.</p>
    <p>Fill prices include {usd(net['slippage'])} of slippage. Cash before the provisional Fidelity
    sell assessment was {usd(risk['cash'])}. Deducting {usd(net['sell_assessment'])} once gives
    <b>{usd(net['cash'])}</b>. Figures are rounded for display.</p>
    <details><summary>Six fills and cash movements</summary>{fills}</details>
    <details><summary>Daily equity and open positions</summary>{days}</details>
    <small>Fictional price paths exercise the exit rules. This example does not measure strategy performance.</small>
    </section>"""


def check_cycle_rejections(report, evidence):
    from copy import deepcopy
    from app.research_o9_g import digest
    for key, expected in (("net","Unexpected cycle fixture"), ("day","Unexpected cycle fixture"),
                          ("authority","Cycle authority mismatch"), ("head","Cycle journal mismatch")):
        changed = deepcopy(report)
        if key == "net":
            changed["net"]["sell_assessment"] = "0"
        elif key == "day":
            changed["daily"][1]["equity"] = "9000"
        elif key == "authority":
            changed["paper_trading_authorized"] = True
        else:
            changed["journal_head"] = "0"*64
        del changed["report_fingerprint"]
        changed["report_fingerprint"] = digest(changed)
        try:
            cycle_panel(changed, evidence)
        except ValueError as exc:
            if str(exc) != expected:
                raise
        else:
            raise AssertionError("Accepted altered O9 "+key)
    print("O9-I rejection PASS 4/4")


CYCLE_CSS = """
#o9-cycle .tests{margin-bottom:18px}#o9-cycle svg{display:block;margin:8px 0}
#o9-cycle .scroll{overflow-x:auto}#o9-cycle table{width:100%;border-collapse:collapse;font-size:14px}
#o9-cycle td,#o9-cycle th{white-space:nowrap;text-align:right;padding:11px 8px;border-bottom:1px solid #324559}
#o9-cycle td:first-child,#o9-cycle th:first-child{text-align:left}#o9-cycle th{color:#8ce3d6}
#o9-cycle .tests div{background:#192c40;padding:14px;border-radius:10px}
#o9-cycle strong{display:block;font-size:21px}#o9-cycle{font-variant-numeric:tabular-nums}
"""


class CommittedApp:
    """Resolve only app modules against pinned Git blobs, never the checkout."""
    def __init__(self, reader):
        self.reader = reader
        self.paths = {}
        self.loaded = set()
        for line in git('ls-tree','-r',APP_PIN,'--','app').splitlines():
            meta, _, path = line.partition('\t')
            mode, kind, oid = meta.split()
            if kind != 'blob' or mode not in ('100644','100755'):
                continue
            if not path.endswith('.py') or not all(x.isidentifier() for x in path[:-3].split('/')):
                continue
            package = path.endswith('/__init__.py')
            name = path[:-3].replace('/','.')
            if package:
                name = name.removesuffix('.__init__')
            self.paths[name] = (path, DESK_PINS.get(path,oid), package)

        for source, oid in CYCLE_PINS.items():
            self.paths[source[:-3].replace("/", ".")] = (source, oid, False)

    def find_spec(self, fullname, path=None, target=None):
        if fullname != 'app' and not fullname.startswith('app.'):
            return None
        if fullname not in self.paths:
            raise ModuleNotFoundError('Absent at pinned checkpoint: '+fullname, name=fullname)
        source, oid, package = self.paths[fullname]
        return importlib.util.spec_from_loader(fullname, self, origin=source, is_package=package)

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        source, oid, package = self.paths[module.__name__]
        self.loaded.add(source)
        proc = self.reader
        proc.stdin.write(oid.encode('ascii') + b'\n')
        proc.stdin.flush()
        fields = proc.stdout.readline().split()
        check(len(fields)==3 and fields[:2]==[oid.encode('ascii'),b'blob'],'Missing committed source '+source)
        size = int(fields[2])
        check(0 <= size <= 16000000, 'Unexpected module size')
        raw = proc.stdout.read(size)
        check(len(raw)==size and proc.stdout.read(1)==b'\n','Incomplete Git response')
        module.__file__ = str(Path.cwd()/source)
        exec(compile(raw, module.__file__, 'exec', dont_inherit=True), module.__dict__)


def option_b_economics(raw):
    """Show the accepted synthetic report without executing research code."""
    def unique(pairs):
        obj = dict(pairs)
        check(len(obj) == len(pairs), "Duplicate report key")
        return obj
    r = json.loads(raw, object_pairs_hook=unique)
    pin = r.pop("report_fingerprint", None)
    body = json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    check(pin == "c5787b7958c258007ebafab5782d247c5a9de4d79cba9964fe97d1ea0c635154"
          and hashlib.sha256(body.encode()).hexdigest() == pin, "Option B report drift")
    check(r["source_execution_fingerprint"] == "bd6cecf40ec6a94a0b5fca53baa2c3e3568929d925e8ae20bb2d1376f56b1dfd"
          and r["binding_fingerprint"] == "0788bcc9c8419fcd35e1278fdda461df75eeebc88318c6b0603d88bdd404f645"
          and r["synthetic_rule_decision"] == "FAIL"
          and r["economic_decision"] == "NOT_EVALUABLE_OPERATIONALLY"
          and r["observation_clock_started"] is False and r["operational_authorization"] is False
          and r["economic_acceptance"] is False and r["primary_scenario"] == "10"
          and len(r["execution_sessions"]) == 120, "Unexpected Option B status")
    def table(head, rows):
        return ('<div class="ob-scroll"><table><thead><tr>' +
                ''.join('<th scope="col">'+escape(h)+'</th>' for h in head) +
                '</tr></thead><tbody>' +
                ''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows) +
                '</tbody></table></div>')
    def pct(v):
        return "Unavailable" if v is None else f"{v:.2f}%"
    def number(k, v):
        if v is None:
            return "Unavailable"
        if k == "trade_count":
            return f"{v:g}"
        if k == "profit_factor":
            return f"{v:.3f}"
        if k in ("spy_excess_return", "qqq_excess_return"):
            return f"{100*v:.3f} pp"
        return f"{100*v:.3f}%"
    names = {"MOMENTUM":"Momentum", "SPY":"SPY", "QQQ":"QQQ", "LIQUIDITY_RANKING":"Liquidity",
             "RANDOM_SELECTION":"Random (seed 42)", "CASH":"Cash"}
    labels = {"net_return":"Net return", "drawdown":"Maximum drawdown", "profit_factor":"Profit factor",
              "trade_count":"Completed trades", "spy_excess_return":"Excess over SPY",
              "qqq_excess_return":"Excess over QQQ", "profit_concentration":"Largest winner share",
              "data_coverage":"Data coverage"}
    scenarios = r["scenarios"]
    p = scenarios["10"]
    m = p["portfolios"]["MOMENTUM"]
    n = p["numerical_assessment"]
    u = p["uncertainty"]
    rules, failed = [], []
    for group, values in (("Threshold", n["existing_threshold_assessment"]["checks"]),
                          ("Strict", n["strict_positive_checks"])):
        for key, row in values.items():
            label = labels.get(key,key.replace("_"," "))
            rules.append((group, label, number(key,row["value"]),
                          row["operator"]+" "+number(key,row["threshold"]), row["status"]))
            if row["status"]=="FAIL" and label not in failed:
                failed.append(label)
    bounds = []
    for key, label in (("MOMENTUM","Momentum"),("MOMENTUM_MINUS_SPY","Momentum minus SPY"),
                       ("MOMENTUM_MINUS_QQQ","Momentum minus QQQ")):
        v = u["results"]["10"]["intervals"][key]
        status = u["primary_positive_lower_bound_checks"][key]["status"]
        if status == "FAIL":
            failed.append(label+" lower bound")
        def bp(x):
            return "Unavailable" if x is None else f"{10000*x:.3f}"
        bounds.append((label,bp(v["mean_daily_return"]),bp(v["lower_bound"]),bp(v["upper_bound"]),status))
    for key,label in (("interim_coverage_met","Interim coverage"),("final_coverage_met","Final coverage")):
        if not r["capture_coverage"][key]:
            failed.append(label)
    check(failed, "No failed rule found for negative decision")
    benchmarks, costs = [], []
    for key, label in names.items():
        v=p["portfolios"][key]
        benchmarks.append((label,pct(v["net_return_pct"]),pct(v["maximum_drawdown_pct"]),
                           f'${v["transaction_costs_usd"]:,.2f}',
                           "Baseline" if key=="MOMENTUM" else f'{p["benchmarks"][key]["momentum_excess_return_pp"]:+.3f} pp'))
    for key in ("5","10","25","50"):
        v=scenarios[key]["portfolios"]["MOMENTUM"]
        costs.append((key+(" (primary)" if key=="10" else ""),pct(v["net_return_pct"]),
                      pct(v["maximum_drawdown_pct"]),f'${v["transaction_costs_usd"]:,.2f}',
                      f'${v["sell_side_assessment_usd"]:,.2f}'))
    ensemble=p["random_ensemble"]
    return f"""<details id="ob-results" open><summary>Option B &middot; Synthetic evaluation &middot; FAIL</summary>
    <div class="ob-content"><p>Jan 14 &ndash; Jul 8, 2027 &middot; 120 simulated sessions &middot; 10 bps per side</p>
    <p class="ob-reason"><strong>Failed checks</strong> &nbsp; {escape(" / ".join(failed))}</p>
    <p>Invented prices and security histories. Operational evaluation remains blocked. Observation has not started.</p>
    {desk_comparison(r,p)}<h3>Portfolio comparison</h3>
    {table(["Portfolio","Net return","Max drawdown","Total costs","Momentum minus peer"],benchmarks)}
    <p>Random benchmark across 20 seeds &middot; median {pct(ensemble["median_net_return_pct"])} &middot; range {pct(ensemble["minimum_net_return_pct"])} to {pct(ensemble["maximum_net_return_pct"])}. Differences use percentage points (pp).</p>
    <details><summary>Economic checks</summary>{table(["Rule","Measure","Observed","Required","Status"],rules)}</details>
    <details><summary>Momentum cost sensitivity</summary>{table(["Bps per side","Net return","Max drawdown","Total costs","Sell fee included"],costs)}
    <p>Costs include the provisional sell assessment. Actual charges and slippage remain unverified.</p></details>
    <details><summary>Statistical uncertainty</summary><p>Daily returns in basis points. Each 95% interval uses 10,000 moving-block samples of length 10. Each lower bound must exceed zero. No multiple-comparison adjustment.</p>
    {table(["Series","Mean","Lower","Upper","Status"],bounds)}</details>
    <details><summary>Verified report</summary><p>Execution &middot; {r["source_execution_fingerprint"]}</p><p>Report &middot; {pin}</p>
    <p>Fixed offline fixture. The unified dashboard retains its separate original example.</p></details></div></details>"""


def compact_candidates(scan, excluded, config):
    import re
    histories, day, _ = sample(config)
    policy = config["desk_policy"][0]
    stop, target = (D(str(policy[k])) / 100 for k in ("stop_pct", "target_pct"))
    check(stop > 0 and target > 0 and day in scan, "Missing price context")
    labels = ("Symbol", "Close", "20 sessions", "Volume", "RVOL", "Stop", "Target", "Shares", "Risk USD")
    seen = set()

    def graph(rows):
        values = [float(r["adjusted_close"]) for r in rows]
        low, high = min(values), max(values)
        def y(v):
            return 16 + 96 * (high-v)/(high-low) if high > low else 64
        points = " ".join(f"{12+i*8},{y(v):.2f}" for i,v in enumerate(values))
        guides = "".join(f'<path d="M12 {h}H404" stroke="#32465a"/><text x="414" y="{h+4}" fill="#becddd">${v:.2f}</text>'
                         for h,v in ((16,high),(64,(high+low)/2),(112,low)))
        dates = escape(rows[0]["session"])+" – "+escape(rows[-1]["session"])
        return (f'<div class="qchart"><small>50 synthetic closes · {dates}</small>'
                f'<svg viewBox="0 0 482 128" role="img" aria-label="Range ${low:.2f} to ${high:.2f}">'
                f'{guides}<polyline points="{points}" stroke="#82e6cf" stroke-width="2.5" fill="none"/>'
                f'<circle cx="404" cy="{y(values[-1]):.2f}" r="4" fill="#82e6cf"/></svg></div>')

    def group(source, passed):
        columns = labels if passed else labels[:5]+("Excluded because",)
        kind = "pass" if passed else "skip"
        header = '<div class="qgrid qhead '+kind+'" aria-hidden="true">'+''.join(
            '<span>'+k+'</span>' for k in columns)+'<span></span></div>'
        def row(match):
            summary = match[1]
            def grab(pattern):
                found = re.findall(pattern, summary)
                check(len(found)==1, "Unexpected candidate field")
                return found[0]
            symbol = grab(r'<b>([A-Z]+)</b>')
            check(symbol in histories and symbol not in seen, "Unexpected symbol")
            seen.add(symbol)
            rows = histories[symbol]
            ref = D(str(rows[-1]["raw_close"]))
            vol = rows[-1]["volume"]
            mean = sum(r["volume"] for r in rows[-21:-1])/20
            check(len(rows)==50 and mean>0 and f'${ref:.2f}' in summary,"Candidate source mismatch")
            momentum = grab(r'20 sessions</small>([+0-9.%-]+)</span>')
            worst = grab(r'Worst daily loss</small>([^<]+)</span>')
            color = "amber" if momentum.startswith("-") else "mint"
            rank = grab(r'class="num">([^<]+)</span>')
            compact_vol = f"{vol//1000}K" if vol%1000==0 else f"{vol:,}"
            cells = [f'<em>{rank}</em>{symbol}',f'${ref:.2f}',f'<b class="{color}">{momentum}</b>',
                     compact_vol,f'{vol/mean:.2f}×']
            if passed:
                shares, cash, risk = grab(r'Close estimate · ([0-9]+) shares &middot; ([$0-9.,]+) reserved &middot; ([$0-9.,]+) stop risk')
                sl, tp = ref*(1-stop), ref*(1+target)
                cells.extend([f'${sl:.2f}',f'${tp:.2f}',shares,risk])
                sizing = (f'<p class="mint">{shares} shares · {cash} reserved · {risk} stop risk</p>'
                          f'<p>Stop ${sl:.4f} · Target ${tp:.4f} · Reward / risk {target/stop:.1f}× before costs</p>')
            else:
                reason = grab(r'Excluded · ([^<]+?) &middot; No allocation')
                cells.append('<span class="amber">'+reason+'</span>')
                sizing = '<p class="amber">Excluded · No allocation</p>'
            cells_html = ''.join(f'<span><small>{key}</small>{val}</span>' for key,val in zip(columns,cells,strict=True))
            return (f'<details class="qrow"><summary class="qgrid {kind}">{cells_html}<span class="qplus" aria-hidden="true"></span></summary>'
                    f'<div class="explain"><div class="qextra">{graph(rows)}<div>{sizing}'
                    f'<p>Volume {vol:,} · Prior 20-session mean {mean:,.0f}<br>Worst daily loss · {worst}</p></div></div>')
        result, count = re.subn(r'<details class="stock"><summary>(.*?)</summary>\s*<div class="explain">',row,source,flags=re.S)
        check(count==3, "Unexpected candidate count")
        return result.replace('<details class="qrow">',header+'<details class="qrow">',1)

    scan = group(scan, True)
    excluded = group(excluded, False)
    check(seen==set(histories), "Missing candidate")
    scan = scan.replace('Candidate review','Candidates',1).replace(
        'Open a row to see which rules it passed. Each chart uses its own price scale.',
        f'Close-based estimates · Reward / risk {target/stop:.1f}× before costs. Open a row for the chart and rules.')
    scan = scan.replace('<small>Worst daily loss shows','<small class="qnote">Worst daily loss shows')
    scan += '<p class="desk-note">RVOL uses the previous 20 sessions. Sample volumes are constant. Simulated orders are sized at the next open.</p>'
    return scan, excluded


def tabbed_desk(page, config):
    """Keep the offline CSP. Native radio controls work with no scripts or storage."""
    labels = ("Scanner", "Portfolio", "Performance", "System")
    start = '<div class="line"><h1>Candidate review</h1>'
    markers = [start, '<section class="scanbox"><div class="line"><h2>Portfolio scenarios',
               '<details><summary>3 excluded symbols', '<section id="o9-cycle"',
               '<section class="box">\n        <h2>AI Health', '<details id="ob-results"',
               '<details id="windows-clock"' if 'id="windows-clock"' in page else '<details id="launch-readiness"',
               '<footer>Option B v1 plan', '</body>']
    check(all(page.count(m)==1 for m in markers), "Desk panel missing or duplicated")
    pos = [page.index(m) for m in markers]
    check(pos==sorted(pos) and 'id="desk-tabs"' not in page, "Unexpected Desk order")
    head = page[:pos[0]]
    scan,book,excluded,cycle,health,results,system,foot = [page[i:j] for i,j in zip(pos,pos[1:])]
    scan, excluded = compact_candidates(scan, excluded, config)
    book = book.replace("Open a candidate above to compare sizing scenarios.",
                        "Open a candidate in Scanner to compare sizing scenarios. Entry slippage explains the gap between exposure and reserved cash.")
    panels = (scan+excluded,
              '<h1>Portfolio</h1><p>Close estimates and simulated fills use different prices.</p>'+book+cycle,
              '<h1>Performance</h1><p>Separate 120-session experiment. The ten-session trade example is in Portfolio.</p>'+results,
              '<h1>System</h1><p>Diagnostic examples only. Observation has not started.</p>'+health+system)
    css = """
    #desk-tabs{min-width:0;overflow-wrap:anywhere}
    .d-radio{position:absolute;width:1px;height:1px;clip-path:inset(50%);overflow:hidden}
    .d-nav{display:grid;grid-template-columns:repeat(4,1fr);gap:5px;padding:5px;
      background:#111e2e;border:1px solid #2c4057;border-radius:13px;margin:16px 0}
    .d-nav label{text-align:center;font-weight:650;padding:11px 4px;border-radius:9px;
      color:#b4c6dd;cursor:pointer;line-height:1.5}
    .d-nav label:hover{background:#22354a;color:white}
    .d-panel{display:none;min-width:0}
    .d-flags{display:flex;flex-wrap:wrap;gap:6px 18px;color:#ffcf96;font:600 12px/1.6 system-ui}
    .d-flags span:first-child{color:#95e6d8}
    #desk-tabs .qgrid{display:grid;grid-template-columns:1.4fr 1fr 1.25fr 1fr .85fr 1fr 1fr .85fr 1fr 18px;
      gap:8px;align-items:center;text-align:right;padding:0 12px;font-variant-numeric:tabular-nums}
    #desk-tabs .qgrid.skip{grid-template-columns:1.4fr 1fr 1.25fr 1fr .85fr 3.85fr 18px}
    #desk-tabs .qgrid>span:first-child{text-align:left}
    #desk-tabs .qhead{color:#a4bad0;font-size:12px;border-bottom:1px solid #405066;margin-top:14px;min-height:36px}
    #desk-tabs .qrow{margin:0;padding:0;border:none;border-bottom:1px solid #293b50;border-radius:0;background:transparent}
    #desk-tabs .qrow>summary{list-style:none;min-height:56px;cursor:pointer;color:#e5edf8;font-size:14px}
    #desk-tabs .qrow>summary::-webkit-details-marker{display:none}
    #desk-tabs .qrow>summary:hover,#desk-tabs .qrow[open]>summary{background:#1b3043}
    #desk-tabs .qrow[open]{background:#122131}
    .qrow em{display:inline-block;width:30px;color:#99aec4;font:12px monospace}
    .qrow summary>span:first-child{font-size:16px;letter-spacing:.5px}
    .qplus:after{content:'+';font-size:19px;color:#8fe2d2}
    .qrow[open] .qplus:after{content:'−'}
    .qgrid small{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}
    .qextra{display:grid;grid-template-columns:1.05fr 1fr;gap:22px;align-items:center;margin:8px 0 14px;font-size:14px}
    .qchart svg{display:block;width:100%;font:13px system-ui}
    .qnote{display:block;margin-top:14px}
    #desk-tabs .desk-note{font-size:13px;margin:12px 3px}
    #desk-tabs h1{font-size:clamp(25px,3vw,34px)}
    #desk-tabs .scanbox{margin-top:14px}
    @media(max-width:940px){
      #desk-tabs .qhead{display:none}
      #desk-tabs .qrow>summary.qgrid{grid-template-columns:repeat(3,minmax(0,1fr));text-align:left;
        position:relative;padding:13px 22px 13px 8px;gap:9px}
      .qgrid small{display:block;position:static;clip-path:none;width:auto;height:auto;font-size:11px;font-weight:400}
      .qplus{position:absolute;top:16px;right:4px}
      .qrow em{display:none}
      #desk-tabs .qrow .skip>span:nth-child(6){grid-column:1/-1}
      .qextra{grid-template-columns:1fr;gap:8px}
      #desk-tabs .scanbox{padding:12px}
      .d-nav label{font-size:13px}
    }
    @media(max-width:520px){.d-nav{grid-template-columns:1fr 1fr}
      #desk-tabs .tests{grid-template-columns:repeat(auto-fit,minmax(min(130px,100%),1fr))}
      #desk-tabs .qrow .explain{padding:8px}
      #desk-tabs .qrow>summary.qgrid{font-size:13px}}
    @media print{#desk-tabs .d-panel{display:block!important}.d-nav{display:none}}
    """
    controls, nav, content = [], [], []
    for i,(name,body) in enumerate(zip(labels,panels)):
        id_ = "view-"+name.lower()
        controls.append(f'<input type="radio" name="desk-view" class="d-radio" id="{id_}" aria-controls="{id_}-page"'+(' checked' if not i else '')+'>')
        nav.append(f'<label for="{id_}" id="{id_}-label">{name}</label>')
        content.append(f'<div class="d-panel" id="{id_}-page" role="region" aria-labelledby="{id_}-label">{body}</div>')
        css += f'#{id_}:checked ~ #{id_}-page{{display:block}}'
        css += f'#{id_}:checked ~ .d-nav label[for="{id_}"]{{color:#09232a;background:#85e3ce}}'
        css += f'#{id_}:focus-visible ~ .d-nav label[for="{id_}"]{{outline:3px solid #ffcf96;outline-offset:2px}}'
    html = (head.replace('</style>',css+'</style>',1)+
            '<div id="desk-tabs" role="group" aria-label="Research views">'+''.join(controls)+
            '<div class="d-nav">'+''.join(nav)+'</div>'+
            '<div class="d-flags"><span>Synthetic data · AI predictions off</span>'
            '<span>Observation off · Launch blocked</span><span>Option B · Synthetic FAIL</span>'
            '<span>Monitoring · Critical test alert</span></div>'+''.join(content)+'</div>'+foot+page[pos[-1]:])
    check("default-src 'none'" in html and '<script' not in html.lower() and
          html.count('class="qrow"')==6 and html.count('class="qgrid pass"')==3 and
          html.count('class="qchart"')==6 and html.count('class="d-panel"')==4 and
          html.count('id="o7-dated-history"')==html.count('id="o9-recovery"')==1 and
          'Trading locked' in head and 'Launch Readiness' in system and 'FAIL' in results,
          'Desk navigation validation failed')
    print('Compact Desk PASS | 4 views | 6 symbols | 3 sizing examples')
    return html


def filter_desk(html, config):
    """Filter only the displayed rows. Original rankings and simulation inputs stay intact."""
    from base64 import b64encode
    import re
    logic = '(() => {\n  "use strict";\n  const root = document.getElementById("view-scanner-page");\n  const by = key => document.getElementById("filter-" + key);\n  const fields = ["query","low","high","volume","rvol","momentum","sort"].map(by);\n  const rows = Array.from(root.querySelectorAll("details.qrow"));\n  const groups = ["pass","skip"].map(kind => rows.filter(r => r.dataset.group === kind));\n  const excluded = groups[1][0].parentElement;\n  const title = excluded.querySelector("summary");\n  const original = title.textContent;\n  let prior = null;\n  function update() {\n    const term = by("query").value.trim().toUpperCase();\n    const limits = fields.slice(1,6).map(f => f.value === "" ? null : f.valueAsNumber);\n    const [lo,hi,volume,rvol,momentum] = limits;\n    const invalid = fields.slice(1,6).some(f => !f.validity.valid) ||\n                    (lo !== null && hi !== null && lo > hi);\n    const active = Boolean(term) || limits.some(x => x !== null) || invalid;\n    const [key,dir] = by("sort").value.split(":");\n    const matches = row => {\n      const d = row.dataset;\n      return !invalid && d.symbol.includes(term) &&\n             (lo === null || +d.price >= lo) && (hi === null || +d.price <= hi) &&\n             (volume === null || +d.volume >= volume) && (rvol === null || +d.rvol >= rvol) &&\n             (momentum === null || +d.momentum >= momentum);\n    };\n    const counts = groups.map(group => {\n      const sorted = group.slice().sort((a,b) => {\n        const x = a.dataset[key], y = b.dataset[key];\n        const diff = key === "symbol" ? x.localeCompare(y) : Number(x)-Number(y);\n        return diff * Number(dir);\n      });\n      const parent = group[0].parentElement;\n      const marker = parent.querySelector(".qhead");\n      let last = marker, count = 0;\n      for (const row of sorted) {\n        row.hidden = !matches(row);\n        if (!row.hidden) count++;\n        if (last.nextElementSibling !== row) parent.insertBefore(row,last.nextSibling);\n        last = row;\n      }\n      marker.hidden = count === 0;\n      return count;\n    });\n    if (active && prior === null) prior = excluded.open;\n    if (active && counts[1] && (term || !counts[0])) excluded.open = true;\n    if (!active && prior !== null) { excluded.open = prior; prior = null; }\n    title.textContent = active ? counts[1]+" of "+groups[1].length+" excluded symbols match" : original;\n    by("status").textContent = invalid ? "Check your values. Minimum price must not exceed maximum." :\n      counts[0]+" of "+groups[0].length+" candidates shown · "+counts[1]+" of "+groups[1].length+" excluded match";\n    by("status").classList.toggle("amber",invalid);\n    by("empty").hidden = counts[0] > 0 || invalid;\n    by("empty").textContent = counts[1] ? "Only excluded symbols match. See their failed rules below." :\n      "No symbols match. Try a wider range or reset the filters.";\n  }\n  fields.forEach(f => f.addEventListener(f.tagName === "SELECT" ? "change" : "input",update));\n  by("reset").addEventListener("click",() => {\n    fields.forEach(f => f.value = f.tagName === "SELECT" ? "rank:1" : "");\n    update();\n    by("query").focus();\n  });\n  update();\n  by("bar").hidden = false;\n})();\n(() => {\n  "use strict";\n  const usd = x => x == null ? "—" : "$" + x.toFixed(2);\n  const fmt = n => n.toLocaleString("en-US");\n  const svgNode = (tag, attrs, text) => {\n    const node = document.createElementNS("http://www.w3.org/2000/svg",tag);\n    for (const [k,v] of Object.entries(attrs)) node.setAttribute(k,v);\n    if (text !== undefined) node.textContent=text;\n    return node;\n  };\n  function mount(chart) {\n    const source=JSON.parse(chart.dataset.series);\n    const name=chart.closest(".qrow").dataset.symbol;\n    const series=source.map(([date,price,volume],i) => {\n      const mean=n => i+1<n ? null : source.slice(i+1-n,i+1).reduce((sum,d)=>sum+d[1],0)/n;\n      return {date,price,volume,fast:mean(20),slow:mean(50)};\n    });\n    const box=document.createElement("div");\n    box.className="plot";\n    function add(tag,cls,text,parent=box) {\n      const el=document.createElement(tag);\n      el.className=cls;\n      if(text) el.textContent=text;\n      parent.append(el);\n      return el;\n    }\n    const top=add("div","plotbar");\n    add("b","",name+" · Synthetic closes",top);\n    const period=add("div","period",null,top);\n    const buttons=[10,20,50].map(n=>{\n      const btn=add("button","",n+" sessions",period);\n      btn.type="button";\n      btn.addEventListener("click",()=>draw(n));\n      return btn;\n    });\n    const legend=add("div","plotlegend");\n    const readouts=["Session","Close","Volume","SMA 20","SMA 50"].map(title=>{\n      const cell=add("span","",null,legend);\n      add("small","",title,cell);\n      return add("b","",null,cell);\n    });\n    const svg=svgNode("svg",{viewBox:"0 0 640 252",role:"img"});\n    box.append(svg);\n    const cursor=add("input","scrub");\n    cursor.type="range"; cursor.step="1";\n    cursor.setAttribute("aria-label",name+" session");\n    add("small","hint","Move across the plot or use the slider. Volume uses a separate scale. SMA 50 has one point in this sample.");\n    let shown, select;\n    function draw(n) {\n      shown=series.slice(-n);\n      buttons.forEach((b,i)=>b.setAttribute("aria-pressed",String([10,20,50][i]===n)));\n      const values=shown.flatMap(d=>[d.price,d.fast,d.slow]).filter(x=>x!==null);\n      const min=Math.min(...values),max=Math.max(...values);\n      const pad=Math.max((max-min)*0.06,0.005), low=min-pad, high=max+pad;\n      const peak=Math.max(1,...shown.map(d=>d.volume));\n      const x=i=>18+534*i/(n-1), y=v=>16+144*(high-v)/(high-low);\n      svg.replaceChildren();\n      svg.setAttribute("aria-label",name+" · "+n+" sessions · "+shown[0].date+" to "+shown[n-1].date);\n      function put(tag,attrs,text) {\n        const el=svgNode(tag,attrs,text);\n        svg.append(el);\n        return el;\n      }\n      const label=(x,y,text,align="start")=>put("text",{x,y,fill:"#bfd0e2","text-anchor":align},text);\n      for(let i=0;i<5;i++) {\n        const row=16+i*36;\n        put("line",{x1:18,x2:552,y1:row,y2:row,stroke:"#32465a"});\n        label(562,row+5,usd(high-i*(high-low)/4));\n      }\n      shown.forEach((d,i)=>{\n        const w=Math.min(19,360/n),h=38*d.volume/peak;\n        put("rect",{x:x(i)-w/2,y:219-h,width:w,height:h,rx:2,fill:"#416382"});\n      });\n      label(562,200,fmt(peak));\n      for(const i of [0,Math.floor((n-1)/2),n-1]) label(x(i),243,shown[i].date.slice(5),i===0?"start":i===n-1?"end":"middle");\n      for(const [key,color] of [["fast","#ffca79"],["slow","#c2a7ff"],["price","#81e7d2"]]) {\n        const pts=shown.flatMap((d,i)=>d[key]===null?[]:[[x(i),y(d[key])]]);\n        if(pts.length===1) put("circle",{cx:pts[0][0],cy:pts[0][1],r:5,fill:color});\n        else if(pts.length>1) put("polyline",{points:pts.map(p=>p.join(",")).join(" "),fill:"none",stroke:color,"stroke-width":key==="price"?3:2,"stroke-linejoin":"round"});\n      }\n      const line=put("line",{y1:8,y2:219,stroke:"#a7bfd4","stroke-dasharray":"4 4"});\n      const dot=put("circle",{r:5,fill:"#81e7d2",stroke:"#102030","stroke-width":2});\n      cursor.min="0"; cursor.max=String(n-1);\n      select=i=>{\n        const d=shown[i];\n        cursor.value=String(i);\n        const text=[d.date,usd(d.price),fmt(d.volume),d.fast==null?"—":"$"+d.fast.toFixed(4),d.slow==null?"—":"$"+d.slow.toFixed(4)];\n        text.forEach((v,j)=>readouts[j].textContent=v);\n        cursor.setAttribute("aria-valuetext",d.date+", close "+text[1]+", volume "+text[2]+", SMA 20 "+text[3]+", SMA 50 "+text[4]);\n        line.setAttribute("x1",x(i));line.setAttribute("x2",x(i));\n        dot.setAttribute("cx",x(i));dot.setAttribute("cy",y(d.price));\n      };\n      select(n-1);\n    }\n    cursor.addEventListener("input",()=>select(Number(cursor.value)));\n    function point(e) {\n      const rect=svg.getBoundingClientRect();\n      if(!rect.width) return;\n      const f=((e.clientX-rect.left)*640/rect.width-18)/534;\n      select(Math.round(Math.max(0,Math.min(1,f))*(shown.length-1)));\n    }\n    svg.addEventListener("pointermove",point);\n    svg.addEventListener("pointerdown",point);\n    draw(50);\n    chart.replaceChildren(box);\n  }\n  document.querySelectorAll(".qchart[data-series]").forEach(mount);\n})();'
    logic += '\n(() => {\n  "use strict";\n  document.querySelectorAll(".deskcurve").forEach(box => {\n    const [dates, values]=JSON.parse(box.dataset.readings);\n    const slider=box.querySelector("input");\n    const svg=box.querySelector("svg");\n    const line=svg.querySelector("line");\n    const cells=box.querySelectorAll(".readings b");\n    function show(i) {\n      const x=16+674*i/(dates.length-1);\n      line.setAttribute("x1",x);line.setAttribute("x2",x);\n      box.querySelector("time").textContent=dates[i];\n      cells.forEach((cell,k)=>cell.textContent=values[k][i]);\n      slider.value=String(i);\n      slider.setAttribute("aria-valuetext",[dates[i],...values.map(v=>v[i])].join(", "));\n    }\n    function move(event) {\n      const rect=svg.getBoundingClientRect();\n      if(!rect.width) return;\n      const fraction=((event.clientX-rect.left)*800/rect.width-16)/674;\n      show(Math.round(Math.max(0,Math.min(1,fraction))*(dates.length-1)));\n    }\n    svg.addEventListener("pointermove",move);\n    svg.addEventListener("pointerdown",move);\n    slider.addEventListener("input",()=>show(Number(slider.value)));\n    show(dates.length-1);\n    slider.hidden=false;\n  });\n})();\n'
    bar = """<div id="filter-bar" hidden>
    <div class="filters">
    <label>Symbol<input id="filter-query" type="search" autocomplete="off" placeholder="Find ticker" maxlength="32"></label>
    <label>Min price<input id="filter-low" type="number" min="0" step="any" placeholder="$0"></label>
    <label>Max price<input id="filter-high" type="number" min="0" step="any" placeholder="Any"></label>
    <label>Min volume<input id="filter-volume" type="number" min="0" step="1" placeholder="Shares"></label>
    <label>Min RVOL<input id="filter-rvol" type="number" min="0" step="any" placeholder="Any ×"></label>
    <label>Min 20-day %<input id="filter-momentum" type="number" step="any" placeholder="Any %"></label>
    </div>
    <div class="sortline"><span class="mint" id="filter-status" role="status"></span>
    <label>Sort by <select id="filter-sort">
    <option value="rank:1">Original rank</option><option value="symbol:1">Symbol A–Z</option>
    <option value="symbol:-1">Symbol Z–A</option><option value="price:1">Price ↑</option>
    <option value="price:-1">Price ↓</option><option value="momentum:-1">Momentum ↓</option>
    <option value="momentum:1">Momentum ↑</option><option value="volume:-1">Volume ↓</option>
    <option value="volume:1">Volume ↑</option><option value="rvol:-1">RVOL ↓</option>
    <option value="rvol:1">RVOL ↑</option></select></label>
    <button id="filter-reset" type="button">Reset</button></div>
    <div id="filter-empty" hidden></div></div>"""
    css = """
#desk-tabs .qextra{display:block;margin-top:16px}
    #desk-tabs .qextra>div:last-child{display:flex;flex-wrap:wrap;gap:6px 24px;margin:8px 0}
    #desk-tabs .qextra>div:last-child p{margin:2px 0}
    .plot{background:#0b1826;border:1px solid #31465c;border-radius:12px;padding:16px}
    .plotbar,.period,.plotlegend{display:flex;align-items:center;flex-wrap:wrap;gap:8px}
    .plotbar{justify-content:space-between}
    .plotbar b{font-size:16px}
    .period button{font:600 13px system-ui;padding:8px 12px;cursor:pointer;background:#182d41;
      color:#d7e6fa;border:1px solid #36516d;border-radius:8px}
    .period button[aria-pressed=true]{background:#81e7d2;color:#0a2030}
    .period button:focus-visible,.plot .scrub:focus-visible{outline:2px solid #ffd095;outline-offset:2px}
    .plotlegend{margin:16px 0 8px;gap:12px 4%;font-variant-numeric:tabular-nums}
    .plotlegend span{min-width:13%}
    .plotlegend small,.plotlegend b,.plot .hint{display:block}
    .plotlegend b{font-size:16px}
    .plotlegend span:nth-child(2) b{color:#81e7d2}
    .plotlegend span:nth-child(4) b{color:#ffca79}
    .plotlegend span:nth-child(5) b{color:#c2a7ff}
    #desk-tabs .plot svg{cursor:crosshair;display:block;width:100%;height:auto;font:14px system-ui;touch-action:pan-y}
    .plot .scrub{display:block;accent-color:#81e7d2;width:85%;margin:6px 0 9px 1.5%;cursor:pointer}
    @media(max-width:600px){.plot{padding:9px}.period{gap:4px}.period button{font-size:12px;padding:8px 6px}
      .plotlegend b{font-size:14px}#desk-tabs .plot svg{font-size:18px}.plot .hint{font-size:12px}}

    .deskcurve{margin:20px 0 14px;padding:16px;border:1px solid #30465d;border-radius:13px;background:#0b1725}
    .deskcurve h3{margin:0;font-size:17px}
    .readings,.pfmetrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(155px,100%),1fr));gap:12px;margin:14px 0;font-variant-numeric:tabular-nums}
    .readings b{display:block;font-size:19px}
    .readings span,.pfmetrics{font-size:14px}
    .deskcurve svg{display:block;width:100%;cursor:crosshair;touch-action:pan-y}
    .deskcurve text{font:14px system-ui;fill:#b9cadf}
    .deskcurve input{width:85%;margin:4px 0 0 1.5%;accent-color:#86e2ce}
    .pfmetrics>div{background:#182a3e;border-radius:10px;padding:12px 14px}
    .pfmetrics strong{color:#ffce98}
    .meter{height:8px;border-radius:6px;background:#33465b;overflow:hidden;margin:10px 0}
    .meter span{display:block;height:100%;background:#7fdfcb}
    .pfmetrics>div:nth-child(2) .meter span{background:#88baff}
    #o9-cycle .gain{color:#89ead1}
    #o9-cycle .loss{color:#ff999e}
    @media(max-width:630px){.deskcurve{padding:10px}.deskcurve text{font-size:18px}
    .readings{grid-template-columns:repeat(2,1fr)}.readings b{font-size:16px}}
    .why,.stress{padding:14px 16px;margin:16px 0;background:#0c1928;border-radius:10px}
    .why{border-left:3px solid #83e6ce}
    .why.blocked{border-color:#ffce8e}
    .why.ok b,.lossgrid .within strong{color:#83e6ce}
    .why.blocked b{color:#ffce8e}
    .why p{margin:6px 0 0}
    .lossgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(185px,100%),1fr));gap:10px;margin:10px 0}
    .lossgrid>div{background:#172b40;padding:12px;border-radius:8px;font-variant-numeric:tabular-nums}
    .lossgrid .over strong{color:#ffaaa9}
    .lossgrid strong{font-size:17px}
    #view-scanner-page [hidden]{display:none!important}
    #filter-bar{margin:16px 0 6px;font-size:13px}
    .filters{display:grid;grid-template-columns:1.35fr repeat(5,1fr);gap:10px}
    .filters label,.sortline label{color:#c0d0e6;font-size:13px;min-width:0}
    #filter-bar :is(input,select,button){box-sizing:border-box;font:inherit;color:#eff7ff;
      background:#0a1422;border:1px solid #3c526b;border-radius:7px;padding:9px;min-height:40px}
    #filter-bar input{display:block;width:100%;margin-top:5px;font-size:15px}
    #filter-bar input::placeholder{color:#93a6bd}
    #filter-bar :is(input,select,button):focus-visible{outline:2px solid #89e8d6;outline-offset:1px}
    #filter-bar button{color:#92edda;cursor:pointer;padding-inline:17px}
    #filter-bar button:hover{background:#203d49}
    .sortline{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin-top:12px}
    #filter-status{margin-right:auto}
    #filter-status.amber,#filter-empty{color:#ffcf87}
    #filter-empty{padding:12px 0}
    @media(max-width:880px){.filters{grid-template-columns:repeat(3,minmax(0,1fr))}}
    @media(max-width:570px){.filters{grid-template-columns:repeat(2,minmax(0,1fr))}
      #filter-status{width:100%}#filter-bar select{max-width:145px}}
    """
    histories,_,_ = sample(config)
    found = set()
    def decorate(m):
        kind, symbol, momentum = m.groups()
        check(symbol in histories and symbol not in found, "Filter symbol mismatch")
        series = histories[symbol]
        ref = series[-1]["raw_close"]
        vol = series[-1]["volume"]
        avg = sum(r["volume"] for r in series[-21:-1])/20
        check(avg>0 and f'${ref:.2f}' in m[0], "Filter data mismatch")
        found.add(symbol)
        attrs = (f'data-group="{kind}" data-symbol="{symbol}" data-rank="{len(found)}" '
                 f'data-price="{ref:.2f}" data-volume="{vol}" data-rvol="{vol/avg:.2f}" '
                 f'data-momentum="{float(momentum):.2f}"')
        return m[0].replace('<details class="qrow">',f'<details class="qrow" {attrs}>',1)
    pattern = (r'<details class="qrow"><summary class="qgrid (pass|skip)"><span><small>Symbol</small>'
               r'<em>[^<]+</em>([A-Z]+)</span><span><small>Close</small>[^<]+</span>'
               r'<span><small>20 sessions</small><b class="(?:mint|amber)">([+0-9.-]+)%')
    html = re.sub(pattern,decorate,html)
    def chart_data(match):
        symbol = match[1]
        rows = histories[symbol]
        data = [[x["session"],x["adjusted_close"],x["volume"]] for x in rows]
        check(len(data)==50 and all(x[1]>0 and x[2]>=0 for x in data)
              and [x[0] for x in data]==sorted(set(x[0] for x in data)), "Invalid chart data")
        safe = escape(json.dumps(data,separators=(",",":"),allow_nan=False),quote=True)
        return match[0]+' data-series="'+safe+'"'
    html, charts = re.subn(r'data-symbol="([A-Z]+)"[^>]*><summary[^>]*>.*?</summary>\s*<div class="explain"><div class="qextra"><div class="qchart"',chart_data,html,flags=re.S)
    check(charts==6,"Chart count mismatch")
    marker = '<div class="qgrid qhead pass"'
    policy = "default-src 'none';"
    check(found==set(histories) and len(found)==6 and html.count(marker)==1
          and html.count(policy)==1 and html.count('</body>')==1 and '<script' not in html.lower(),
          "Unexpected filter layout")
    pin = b64encode(hashlib.sha256(logic.encode()).digest()).decode()
    html = html.replace(policy,policy+" script-src 'sha256-"+pin+"';",1)
    html = html.replace(marker,bar+marker,1).replace('</style>',css+'</style>',1)
    html = html.replace('Ranked by 20-session momentum','Original rank · 20-session momentum',1)
    check(html.count('class="why ok"')==html.count('class="why blocked"')==3
          and html.count('class="stress"')==3 and html.count('class="over"')==6,
          'Decision and loss panel mismatch')
    print("Decision evidence 6/6 | loss cases 9/9")
    print("Interactive price charts ready | display only | 6 symbols")
    return html.replace('</body>','<script>'+logic+'</script></body>',1)


def main():
    check(sys.flags.isolated, 'Use python -I -B to isolate project imports')
    os.environ['GIT_NO_LAZY_FETCH']='1'
    os.environ['GIT_OPTIONAL_LOCKS']='0'
    check(not git('rev-parse','--show-prefix').strip(),'Run from repository root')
    current=git('rev-parse','HEAD').strip()
    git('merge-base','--is-ancestor',APP_PIN,current)
    git('merge-base','--is-ancestor',HEAD,current)
    inputs=[CAL,'docs/O6_STRATEGY_PORTFOLIO_CONFIGURATION.json',
            'docs/O6_FINAL_RESEARCH_CONFIGURATION_CANDIDATE.json',
            'docs/O6_RESEARCH_CONFIGURATION_FREEZE.json']
    check(not git('diff','--no-ext-diff','--name-only',HEAD,current,'--',*inputs).strip(),
          'Configuration changed since acceptance. Review before updating the snapshot.')
    check(not any(n=='app' or n.startswith('app.') for n in sys.modules),'Preloaded app module')
    config=json.loads(git('cat-file','blob',HEAD+':'+CAL))
    dates(config)
    path="docs/O6_D_OPTION_B_V1.json"
    b=json.loads(Path(path).read_bytes() if current=="46226ba1a3f3dadee3d82596954a934f04de87f9" else git("show",current+":"+path))
    check(hashlib.sha256(json.dumps(b,sort_keys=True,separators=(",",":")).encode()).hexdigest()=="5e3641892e665d9fe9e5e391c4ecbe7c7ad7fa8bc18023d69d280d7794bc38c1","Option B changed")
    check(not git("diff","--no-ext-diff","--name-only","46226ba1a3f3dadee3d82596954a934f04de87f9",current,"--",*b["dependencies"]).strip(),"Dependency drift")
    config["option_b"]=b

    official=json.loads(git(
        "show",
        current+":docs/O6_D_OPTION_B_OFFICIAL_VERIFICATION_V1.json"
    ))

    freeze=json.loads(git(
        "show",
        current+":docs/O6_RESEARCH_CONFIGURATION_FREEZE.json"
    ))

    path="docs/O6_OPTION_B_SYNTHETIC_BINDING_V1.json"

    ref="" if current=="cf52e0730e01e3f762befee36c2a7eaa2c91869d" else current

    manifest=json.loads(git("show",ref+":"+path))

    def verify_binding(m):

        encoded=json.dumps(
            m,
            sort_keys=True,
            separators=(",",":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()

        check(
            hashlib.sha256(encoded).hexdigest()
            =="0788bcc9c8419fcd35e1278fdda461df75eeebc88318c6b0603d88bdd404f645",
            "Binding drift"
        )

        c=b["verified_synthetic_calendar"]

        check(
            m["calendar"]==c["calendar_fingerprint"]
            and m["evaluation_sessions"]==c["sessions"]
            and m["parent_freeze"]==freeze["record_fingerprint"]
            and m["amendment"]==b["record_fingerprint"]
            and m["official_verification"]==official["record_fingerprint"]
            and m["synthetic_only"] is True
            and m["operational_data_contract_verified"] is False,
            "Option B linkage"
        )

    verify_binding(manifest)

    if "--check" in sys.argv:

        for key in (
            "operational_authorization",
            "collection_authorized",
            "operational_data_contract_verified",
        ):

            try:
                verify_binding(
                    dict(manifest,**{key:True})
                )

            except ValueError:
                continue

            raise ValueError("Unsafe binding accepted")

        print("Binding rejection PASS 3/3")

    report_path="docs/OPTION_B_SYNTHETIC_REPORT_V1.json"
    ref="" if current=="68b9d92f2921c0ac25babfaef2c468a0ec9092c8" else current
    raw_report=git("show",ref+":"+report_path)
    config["option_b_results"]=option_b_economics(raw_report)
    if "--check" in sys.argv:
        for key, value in (("economic_acceptance",True),("synthetic_rule_decision","PASS"),
                           ("source_execution_fingerprint","0"*64),("report_fingerprint","0"*64)):
            bad=json.loads(raw_report)
            bad[key]=value
            try:
                option_b_economics(json.dumps(bad))
            except ValueError:
                continue
            raise ValueError("Accepted modified report "+key)
        print("Option B report rejection PASS 4/4")

    readiness_sources = [
        "docs/O7_A_RESTRICTED_LEVEL_1_V1.json",
        "docs/O7_A_OPTION_B_OWNER_ATTESTATION_V1.json",
        "docs/O6_CONDITIONAL_EXPERIMENT_APPROVAL.json",
        "app/research_clock_evidence.py",
        "app/research_o11_offline.py",
        "app/research_option_b_exclusion.py",
        "app/research_option_b_inventory.py",
        "app/research_option_b_prestart.py",
        "app/research_restricted_level_1.py"
    ]

    check(
        not git(
            "diff", "--no-ext-diff", "--name-only",
            "7f289de943ac6357b13ce74b0b4e87394df4404b", current, "--", *readiness_sources
        ).strip(),
        "Readiness sources changed. Review required."
    )

    config["launch"]=launch_panel(b,official,freeze)

    if "--check" in sys.argv:

        for args in [
            (dict(b,collection_authorized=True),official,freeze),
            (b,dict(official,published_schedule_verified=False),freeze),
            (b,official,dict(freeze,remaining_operational_requirements={})),
        ]:
            try:
                launch_panel(*args)
            except ValueError:
                continue

            raise ValueError("Unexpected readiness acceptance")

        print("Readiness rejection PASS 3/3")
    for source, oid in CYCLE_PINS.items():
        check(git("rev-parse", current+":"+source).strip() == oid, "Cycle dependency drift "+source)
    config['desk_policy']=policy([json.loads(git('cat-file','blob',HEAD+':docs/'+name+'.json'))
        for name in ('O6_STRATEGY_PORTFOLIO_CONFIGURATION','O6_FINAL_RESEARCH_CONFIGURATION_CANDIDATE','O6_RESEARCH_CONFIGURATION_FREEZE')])
    sys.dont_write_bytecode=True
    with subprocess.Popen(['git','--no-replace-objects','cat-file','--batch'],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        finder=CommittedApp(proc)
        sys.meta_path.insert(0,finder)
        try:
            base,html=render(config)
        finally:
            sys.meta_path.remove(finder)
    check(proc.returncode==0,'Git object reader failed')
    check(not git('diff','--no-ext-diff','--name-only',APP_PIN,current,'--',*sorted(finder.loaded-set(DESK_PINS))).strip(),
          'An imported module changed since acceptance. Review before updating the snapshot.')
    check(current==git('rev-parse','HEAD').strip(),'Git checkpoint changed during rendering')
    if current!='134703e5a2a7af39a1a6961a8dd92d5038c0cb90':
        for path,oid in DESK_PINS.items():
            check(
                git('rev-parse',current+':'+path).strip()==oid,
                'Dashboard source changed '+path
            )
    print('Repository',current[:7],'| App base',APP_PIN[:7],'| Dashboard blobs',','.join(x[:7] for x in DESK_PINS.values()),'| Option B v1 | Fixture base',HEAD[:7],'| Local app edits excluded')
    history_raw = git('show', current+':'+HISTORY_FILE).strip().encode('utf-8')
    html = insert_history(html, history_raw)
    print('Dated history snapshot | synthetic only | V1 QUARANTINED')
    if '--clock' in sys.argv:
        module = Path('app/research_windows_clock_v1.py').read_bytes().replace(b'\r\n',b'\n')
        check(hashlib.sha256(module).hexdigest()=='eab511a1a5ae03901dc03b222c2d4f1410d2e1fba24675a02bf48301a7fd8a14','Local diagnostic changed')
        detail = subprocess.check_output(
            [sys.executable,'-I','-B','-X','utf8','-','--panel'],
            input=module,timeout=45).decode('utf-8').replace('\r\n','\n').strip()
        target = '<details id="launch-readiness"'
        check(detail.startswith('<details id="windows-clock">') and detail.endswith('</details>')
              and 'Operations BLOCKED' in detail and html.count(target)==1,'Clock display mismatch')
        html = html.replace(target,detail+target,1)
        print('Windows Time diagnostic only | Level 1 UNQUALIFIED | Operations BLOCKED')
    html = tabbed_desk(html, config)
    html = filter_desk(html, config)
    if '--check' in sys.argv:
        print('Snapshot SHA256:',hashlib.sha256(html.encode('utf-8')).hexdigest())
        return
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',prefix='Scanner_Desk_',suffix='.html',delete=False) as out:
        out.write(html)
    print('Offline dashboard:',out.name)
    print('Original synthetic HTML SHA256:',base['html_sha256'])
    print('Overview HTML SHA256:',hashlib.sha256(html.encode()).hexdigest())
    if sys.platform=='win32' and '--no-open' not in sys.argv:
        os.startfile(out.name)



ECONOMIC_DEMO='{"authorization_gates":{"A":false,"B":false,"C":false,"D":false,"E":false,"F":false,"G":false},"benchmarks":{"CASH":{"comparison_scope":"DESCRIPTIVE_MARKET_REFERENCE","cost_matched":false,"momentum_excess_return_pp":-0.06571428571429117,"return_pct":0.0},"LIQUIDITY_RANKING":{"comparison_scope":"COMPARABLE_SYNTHETIC_PORTFOLIO","cost_matched":true,"momentum_excess_return_pp":0.0,"return_pct":-0.06571428571429117},"QQQ":{"comparison_scope":"DESCRIPTIVE_MARKET_REFERENCE","cost_matched":false,"momentum_excess_return_pp":-0.06571428571429117,"return_pct":0.0},"RANDOM_SELECTION":{"comparison_scope":"COMPARABLE_SYNTHETIC_PORTFOLIO","cost_matched":true,"momentum_excess_return_pp":0.0,"return_pct":-0.06571428571429117},"SPY":{"comparison_scope":"DESCRIPTIVE_MARKET_REFERENCE","cost_matched":false,"momentum_excess_return_pp":-0.06571428571429117,"return_pct":0.0}},"champion_promotion_authorized":false,"collection_authorized":false,"comparison_fingerprint":"26b9e09f44c87a44773bdd075b43cc17b0aaaa3aece5456518585c3534c1d228","configuration_frozen":false,"coverage":{"all_sessions_recorded":false,"captured_session_count":1,"extended_capture_count_reached":false,"minimum_capture_count_reached":false,"missing_session_count":0,"planned_coverage":0.006944444444444444,"planned_session_count":144,"recorded_coverage":1.0,"recorded_session_count":1,"required_coverage":0.95,"structural_blockers":["MINIMUM_CAPTURE_COUNT_NOT_REACHED","EXTENDED_CAPTURE_COUNT_NOT_REACHED","PLANNED_COVERAGE_BELOW_THRESHOLD","EVALUATION_WINDOW_NOT_FULLY_RECORDED"],"structural_observation_checks_passed":false,"unknown_action_sessions":[],"unrecorded_session_count":143},"data_contract_approved":false,"decision_rule":"All fixture thresholds required","decision_rule_interpreted":false,"economic_acceptance":false,"economic_decision":"NOT_EVALUABLE","evaluation_complete":false,"evidence_head_fingerprint":"4145c24a15f6b8b48394e80e0463fad61c3131fbba15f161a2f9fd787870ab9d","evidence_scope":"SYNTHETIC_FIXTURE_ONLY","execution_authorized":false,"execution_sessions":["2027-01-04","2027-01-05","2027-01-06","2027-01-07","2027-01-08","2027-01-11"],"external_data_acquired":false,"fixture_mode":true,"historical_backtest_executed":false,"historical_data_certified":false,"historical_execution_authorized":false,"hypothesis_approved":false,"limitations":["SYNTHETIC_FLAT_EXECUTION_PRICES","NO_EXTERNAL_MARKET_DATA","DERIVED_CHAINS_NOT_ORIGINAL_CAPTURES","BENCHMARK_MANIFEST_HASHES_NOT_PERSISTED","SINGLE_SNAPSHOT_RANDOM_SEED","NO_RANDOM_ENSEMBLE_UNCERTAINTY","SECTOR_METADATA_NOT_CERTIFIED","MARKET_REFERENCES_DESCRIPTIVE_ONLY","NO_ECONOMIC_ACCEPTANCE","INCLUSIVE_NUMERICAL_COMPARISONS_ONLY","PLANNED_COVERAGE_USED_FOR_THRESHOLD","EXPOSURE_MEASURED_AT_SESSION_END","COSTS_FROM_COMPLETED_TRADES_ONLY","SYNTHETIC_NO_DIVIDEND_ACCOUNTING_SCOPE","UNDEFINED_PROFIT_FACTOR_REMAINS_UNAVAILABLE","UNCERTAINTY_NOT_ESTABLISHED","FREE_TEXT_DECISION_RULE_NOT_INTERPRETED","NO_OPERATIONAL_ECONOMIC_DECISION"],"live_trading_authorized":false,"normalized_economic_metrics":{"data_coverage":0.006944444444444444,"drawdown":0.0006571428571429117,"net_return":-0.0006571428571429117,"profit_concentration":null,"profit_factor":0.0,"qqq_excess_return":-0.0006571428571429117,"spy_excess_return":-0.0006571428571429117,"trade_count":1},"numerical_assessment":{"assessment_fingerprint":"4511d1fb69501d0a933c67a29848096d910fae1d75aaac53cb38f0b2daddc717","authorization_gates":{"A":false,"B":false,"C":false,"D":false,"E":false,"F":false,"G":false},"champion_promotion_authorized":false,"checks":{"data_coverage":{"operator":">=","status":"FAIL","threshold":0.95,"value":0.006944444444444444},"drawdown":{"operator":"<=","status":"PASS","threshold":0.15,"value":0.0006571428571429117},"net_return":{"operator":">=","status":"FAIL","threshold":0.01,"value":-0.0006571428571429117},"profit_concentration":{"operator":"<=","status":"UNAVAILABLE","threshold":0.4,"value":null},"profit_factor":{"operator":">=","status":"FAIL","threshold":1.1,"value":0.0},"qqq_excess_return":{"operator":">=","status":"FAIL","threshold":0,"value":-0.0006571428571429117},"spy_excess_return":{"operator":">=","status":"FAIL","threshold":0,"value":-0.0006571428571429117},"trade_count":{"operator":">=","status":"FAIL","threshold":30,"value":1}},"collection_authorized":false,"configuration_frozen":false,"data_contract_approved":false,"economic_acceptance":false,"evaluation_complete":false,"execution_authorized":false,"fixture_mode":true,"historical_data_certified":false,"historical_execution_authorized":false,"hypothesis_approved":false,"limitations":["SYNTHETIC_ASSESSMENT_ONLY","CALLER_SUPPLIED_METRICS","THRESHOLDS_NOT_APPROVED","UNCERTAINTY_NOT_ESTABLISHED","NO_ECONOMIC_ACCEPTANCE"],"live_trading_authorized":false,"operationally_ready":false,"paper_trading_authorized":false,"production_pipeline_authorized":false,"research_only":true,"source_evidence_verified":false,"status":"FAIL","strategy_execution_authorized":false,"technical_execution_accepted":false,"thresholds_approved":false,"training_authorized":false,"uncertainty_assessed":false},"observation_manifest_fingerprint":"d538328f2d9fa038e719aa56ace94310f7eee9ae231ca7e324c546089c295361","operational_blockers":["SYNTHETIC_EVIDENCE_ONLY","HYPOTHESIS_AND_DATA_CONTRACT_NOT_APPROVED","ACTUAL_CONFIGURATION_NOT_FROZEN","PROVIDER_USAGE_NOT_AUTHORIZED","SOURCE_ARTIFACTS_NOT_INDEPENDENTLY_VERIFIED","IMMUTABLE_STORAGE_NOT_ESTABLISHED","TRUSTED_TIMESTAMPS_NOT_ESTABLISHED","DEVELOPMENT_HISTORY_NOT_INDEPENDENTLY_VERIFIED","EXECUTION_COST_CALIBRATION_PENDING","ECONOMIC_THRESHOLDS_NOT_APPROVED","EXECUTION_AUTHORIZATION_NOT_GRANTED"],"operationally_ready":false,"paper_trading_authorized":false,"portfolios":{"LIQUIDITY_RANKING":{"average_session_end_exposure_pct":12.385021745240103,"breakeven_trade_count":0,"completed_trade_costs_usd":4.6,"completed_trade_count":1,"dollar_profit_factor":0.0,"execution_session_count":6,"final_equity_usd":6995.4,"gross_loss_usd":4.6,"gross_profit_usd":0.0,"initial_capital_usd":7000.0,"largest_winner_concentration":null,"losing_trade_count":1,"maximum_drawdown_pct":0.06571428571429117,"maximum_session_end_exposure_pct":18.577532617860154,"net_profit_loss_usd":-4.600000000000364,"net_return_pct":-0.06571428571429117,"win_rate_pct":0.0,"winning_trade_count":0},"MOMENTUM":{"average_session_end_exposure_pct":12.385021745240103,"breakeven_trade_count":0,"completed_trade_costs_usd":4.6,"completed_trade_count":1,"dollar_profit_factor":0.0,"execution_session_count":6,"final_equity_usd":6995.4,"gross_loss_usd":4.6,"gross_profit_usd":0.0,"initial_capital_usd":7000.0,"largest_winner_concentration":null,"losing_trade_count":1,"maximum_drawdown_pct":0.06571428571429117,"maximum_session_end_exposure_pct":18.577532617860154,"net_profit_loss_usd":-4.600000000000364,"net_return_pct":-0.06571428571429117,"win_rate_pct":0.0,"winning_trade_count":0},"RANDOM_SELECTION":{"average_session_end_exposure_pct":12.385021745240103,"breakeven_trade_count":0,"completed_trade_costs_usd":4.6,"completed_trade_count":1,"dollar_profit_factor":0.0,"execution_session_count":6,"final_equity_usd":6995.4,"gross_loss_usd":4.6,"gross_profit_usd":0.0,"initial_capital_usd":7000.0,"largest_winner_concentration":null,"losing_trade_count":1,"maximum_drawdown_pct":0.06571428571429117,"maximum_session_end_exposure_pct":18.577532617860154,"net_profit_loss_usd":-4.600000000000364,"net_return_pct":-0.06571428571429117,"win_rate_pct":0.0,"winning_trade_count":0}},"production_pipeline_authorized":false,"report_fingerprint":"a1a6f9a02be22d3865f0865d436715121afe1b97a17154536c5f600242e46bed","research_only":true,"schema_version":"1.0","snapshot_economic_thresholds":{"decision_rule":"All fixture thresholds required","maximum_drawdown":0.15,"maximum_profit_concentration":0.4,"minimum_data_coverage":0.95,"minimum_net_return":0.01,"minimum_profit_factor":1.1,"minimum_qqq_excess_return":0,"minimum_spy_excess_return":0,"minimum_trade_count":30,"uncertainty_method":"Fixture uncertainty method"},"snapshot_fingerprint":"b4361c011ed4000d1df4dfb372159c65afb9e2389862a3ad2e95cc8d25286e1d","status":"SYNTHETIC_EVALUATION_REPORT_COMPLETE","strategy_execution_authorized":false,"synthetic_backtest_executed":true,"technical_execution_accepted":false,"training_authorized":false,"uncertainty":{"confidence_interval":null,"method_requested":"Fixture uncertainty method","random_seed_count":1,"status":"NOT_ESTABLISHED"}}'

def render(config):
    with tempfile.TemporaryDirectory(prefix="Scanner_O9_") as root:
        path = Path(root).resolve() / "desk.synthetic.sqlite3"
        return guarded_render(config, path)


def guarded_render(config, journal):
    active=True
    writable=False
    def guard(event,args):
        if not active:
            return
        if event.startswith(('socket.','subprocess.')) or event in ('os.system','os.startfile'):
            raise PermissionError('Offline rendering only')
        if event=="sqlite3.connect":
            if not writable or args[0] != journal.as_uri()+"?mode=rw":
                raise PermissionError("Only the temporary O9 journal is permitted")
        if event=='open':
            path,mode,flags=args
            if (writable and isinstance(path,str) and path == str(journal)
                    and flags & os.O_CREAT and flags & os.O_EXCL):
                return
            if flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
                raise PermissionError('Unexpected write during rendering')
            if isinstance(path,(str,bytes)):
                p=Path(os.fsdecode(path))
                if p.name.lower().startswith('.env') or p.suffix.lower() in ('.csv','.sqlite','.sqlite3','.db','.parquet','.pkl','.joblib','.pem','.key'):
                    raise PermissionError('Archive, data or key file blocked')
    sys.addaudithook(guard)
    try:
        from app.research_o9_j import desk_cycle as cycle
        scan,compact,evidence=native(config)
        writable=True
        try:
            try:
                report=cycle(config,evidence,journal,fixture_mode=True)
            except Exception:
                print("O9-J restart FAILED | snapshot withheld", file=sys.stderr)
                raise
        finally:
            writable=False
        return render_snapshot(config, scan, compact, evidence, report)
    finally:
        active=False


def render_snapshot(config, scan, compact, evidence, report):
    from app.research_unified_dashboard_html import build_unified_html
    base=build_unified_html(fixture_mode=True)
    original=desk(base,config,scan)
    print("V4 reference SHA256:",hashlib.sha256(original.encode()).hexdigest())
    panel=cycle_panel(report,evidence)
    if "--check" in sys.argv:
        check_cycle_rejections(report,evidence)
    compact=compact.replace("No model predictions or orders","No model predictions or external orders")
    compact=compact.replace('class="mint sizing">','class="mint sizing">Close estimate · ')
    compact+=panel
    args,health=health_panel()
    monitoring,notice=monitoring_demo()
    health+=notice
    base=build_unified_html(fixture_mode=True,governance_inputs=args,monitoring_inputs=monitoring,desk_sample=evidence,ai_case="BRIER_DEMO_V1",desk_economics=json.loads(ECONOMIC_DEMO),paper_gateway_response=report["gateway_before_sell_assessment"],include_portfolio_risk=True)
    html=desk(base,config["option_b"],compact,health)
    html=html.replace("</style>",CYCLE_CSS+"</style>",1)
    for title in ("Paper Simulation","Portfolio Risk"):
        marker="<h2>"+title+"</h2>"
        html=html.replace(marker,marker+"<p>Journal amounts before the $0.12 sell assessment.</p>",1)
    check(html.count('id="o9-cycle"')==1 and "Close estimate" in html
          and "empty synthetic account" not in html and "$7,064.07" in html
          and "Six fills and cash movements" in html, "Missing O9 cycle")
    check(html.count('id="o9-recovery"') == 1, "Missing recovery status")
    print("O9-J restart PASS | 6 + 7 commands | 6 fills")
    print("O9-I cycle PASS | 6 fills | 10 sessions | net 7064.0748")
    html=html.replace("Research calendar","Option B v1 conditional calendar",1)
    html=html.replace("October dates appear in amber.","Indicator initialization only. Holdout and independence rules apply.")
    html=html.replace("Read-only snapshot from "+CAL,"Option B v1 plan with original synthetic examples from "+CAL)
    check(all(x in html for x in ("001  2027-01-14","060  2027-04-12","120  2027-07-08")),"Option B display")
    marker="<details><summary>Option B v1 conditional calendar"

    check(
        html.count(marker)==1,
        "Missing calendar panel"
    )

    html=html.replace(
        marker,
        config["launch"]+marker,
        1
    )

    check(
        html.count('id="launch-readiness"')==1
        and html.count("data-gate=")==6
        and "BLOCKED" in config["launch"],
        "Launch panel mismatch"
    )

    check(
        "Option B synthetic binding verified for 120 sessions" in html,
        "Missing binding status"
    )

    print("Option B binding display PASS")
    check(
        html.count('id="restricted-research"') == 1
        and "O11 has 16 unverified" in html
        and "85/85 recorded synthetic tests passed" in html,
        "Restricted readiness display mismatch"
    )
    print("Restricted Level 1 UNQUALIFIED | O11 BLOCKED")
    check(html.count('id="eligibility-v2"') == 1, "Missing V2 eligibility notice")
    print("Acquisition V2 fixture only | native BLOCKED")
    print("Launch Readiness PASS | BLOCKED")
    boundary='<details id="launch-readiness"'
    check(html.count(boundary)==1,"Readiness position changed")
    html=html.replace(boundary,config["option_b_results"]+boundary,1)
    html=html.replace("</style>",'#ob-results .ob-content{padding:0 20px 18px;overflow-wrap:anywhere}#ob-results .ob-scroll{overflow-x:auto}#ob-results table{width:100%;font-size:14px;border-collapse:collapse;font-variant-numeric:tabular-nums}#ob-results td,#ob-results th{text-align:right;white-space:nowrap;padding:10px;border-bottom:1px solid #33465c}#ob-results th{color:#81e2d7}#ob-results th:first-child,#ob-results td:first-child{text-align:left}#ob-results .ob-reason{color:#ffcb8a;border-left:3px solid;padding-left:12px}#ob-results details{margin:10px 0}'+ "</style>",1)
    check(html.count('id="ob-results"')==1 and "Failed checks" in html
          and "Statistical uncertainty" in html and "Momentum cost sensitivity" in html,
          "Option B results display missing")
    print("Verified Option B results PASS | synthetic FAIL | operational BLOCKED")
    print("Option B display PASS")
    css=".stock summary .sizing{grid-column:1/-1;font-size:14px;padding-top:8px;border-top:1px solid #33465c;overflow-wrap:anywhere}"
    html=html.replace("</style>",css+"</style>",1)
    check(html.count('class="mint sizing"')==3 and html.count('class="amber sizing"')==3,"Card count")
    check('class="alloc"' not in html,"Duplicate allocations")
    for symbol,n,amount,risk in [('SIMA',33,'1,324.62','69.12'),('SIMB',20,'1,323.92','68.95'),('SIMC',49,'1,337.57','69.95')]:
        row=html.split(f"<b>{symbol}</b>",1)[1].split("</summary>",1)[0]
        check(f"{n} shares" in row and amount in row and risk in row,"Card mismatch "+symbol)
    check("8 of 8 inputs connected" in html and "MANUAL_CHALLENGER_REVIEW" in html and "MANUAL_RETRAINING_REVIEW" in html,"Monitoring display missing")
    panel=html.split("<h2>Data Quality</h2>",1)[1].split("</section>",1)[0]

    digest=base["component_fingerprints"]["data_quality"]

    check(
        len(digest)==64
        and digest in panel
        and "Scanner Desk synthetic rows only" in panel
        and "<td>300</td>" in panel,
        "Quality evidence missing"
    )

    print("Unified data quality PASS")

    scanner=html.split(
        "<h2>Market Scanner</h2>",1
    )[1].split("</section>",1)[0]

    source=base["component_fingerprints"]["market_scanner"]

    check(
        len(source)==64
        and source in scanner
        and "SIMA, SIMB, SIMC" in scanner
        and "<td>3</td>" in scanner,
        "Scanner display mismatch"
    )

    if "--check" in sys.argv:

        from copy import deepcopy

        for case in ("ranking","authorization"):

            bad=deepcopy(evidence)

            if case=="ranking":
                bad["scanner"]["candidates"].reverse()
            else:
                bad["scanner"]["execution_authorized"]=True

            try:
                build_unified_html(
                    fixture_mode=True,
                    desk_sample=bad
                )
            except ValueError as exc:
                if str(exc)!="Scanner replay mismatch":
                    raise
            else:
                raise AssertionError(
                    "Accepted altered "+case
                )

        print("Scanner rejection PASS 2/2")

    print("Market Scanner PASS")

    panel=html.split(
        "<h2>AI Research</h2>",1
    )[1].split("</section>",1)[0]

    digest=base["component_fingerprints"]["ai_research"]

    check(
        len(digest)==64
        and all(x in panel for x in (
            digest,
            "50.0%",
            "87.5%",
            "0.7500",
            "0.8125",
            "RETAIN_CHAMPION",
            "BRIER_NON_REGRESSION_FAILED"
        )),
        "AI comparison mismatch"
    )

    if "--check" in sys.argv:

        for invalid in ("LIVE",True):

            try:
                build_unified_html(
                    fixture_mode=True,
                    ai_case=invalid
                )
            except ValueError as exc:
                if str(exc)!="Unknown synthetic AI case":
                    raise
            else:
                raise AssertionError(
                    "Unexpected AI input accepted"
                )

        print("AI input rejection PASS 2/2")

    print("AI Research PASS")

    for key,title in (
        ("paper_simulation","Paper Simulation"),
        ("portfolio_risk","Portfolio Risk")
    ):
        part=html.split(
            "<h2>"+title+"</h2>",1
        )[1].split("</section>",1)[0]

        fp=base["component_fingerprints"][key]

        check(
            len(fp)==64
            and fp in part
            and "$7,064.19" in part,
            "Missing "+title
        )

    if "--check" in sys.argv:

        for field in ("cash","broker"):

            bad=deepcopy(report["gateway_before_sell_assessment"])

            if field=="cash":
                bad["result"]["snapshot"]["ledger"]["cash"]="7001"

            else:
                bad["broker_connected"]=True

                from app.research_paper_orders import (
                    _fingerprint
                )

                bad.pop("report_fingerprint")
                bad["report_fingerprint"]=_fingerprint(bad)

            try:
                build_unified_html(
                    fixture_mode=True,
                    paper_gateway_response=bad,
                    include_portfolio_risk=True
                )

            except (ValueError,PermissionError) as exc:

                expected=(
                    "Gateway fingerprint mismatch"
                    if field=="cash"
                    else "External activity violation: broker_connected"
                )

                if str(exc)!=expected:
                    raise

            else:
                raise AssertionError(
                    "Accepted altered "+field
                )

        print("Recovery rejection PASS 2/2")

    print("Paper Simulation and Portfolio Risk PASS")

    panel=html.split(
        "<h2>Economic Evaluation</h2>",1
    )[1].split("</section>",1)[0]

    digest=base[
        "component_fingerprints"
    ]["economic_evaluation"]

    check(
        len(digest)==64
        and digest in panel
        and "NOT_EVALUABLE" in panel
        and "NOT_ESTABLISHED" in panel
        and len(base["component_fingerprints"])==8,
        "Economic panel mismatch"
    )

    if "--check" in sys.argv:

        for field in (
            "evaluation_complete",
            "execution_authorized"
        ):

            bad=json.loads(ECONOMIC_DEMO)
            bad[field]=True

            try:
                build_unified_html(
                    fixture_mode=True,
                    desk_economics=bad
                )

            except ValueError as exc:

                if str(exc)!="Frozen economic report mismatch":
                    raise

            else:
                raise AssertionError(
                    "Altered report accepted"
                )

        print("Economic rejection PASS 2/2")

    print("Economic Evaluation NOT_EVALUABLE | Dashboard PASS 8/8")
    print("Monitoring integration PASS")
    print("Decision cards PASS")
    check("FIXTURE_GOVERNANCE_ASSESSED" in html,"Missing governance")
    check(html.split('Warm-up dates',1)[-1].count('<span class="amber">')==0 and html.count('<div class="dates">')==2,'Date rendering failed')
    check(html.count('<section class="panel unavailable">')==0,'Section count mismatch')
    check(not any(x in html.lower() for x in ('<script','<iframe','<form','<a ','<img','<object')), 'Unexpected active content')
    for key in ('network_requests','broker_connected','production_data_accessed','live_trading_authorized','paper_trading_authorized','operationally_ready','economic_acceptance_established','html'):
        try:
            desk(dict(base,**{key:True if key!='html' else 'changed'}),config,scan,health)
        except ValueError:
            continue
        raise ValueError('Failed to reject '+key)
    print('Offline rendering and rejection checks passed')
    return base,html

if __name__=='__main__':
    main()
