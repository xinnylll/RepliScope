"""Evaluation pages from the recorded CLI run and the one supplemental trial.

This is an offline publication step. It does not enter the model context or edit
the four pages exported by the CLI.
"""
import json
from pathlib import Path

import numpy as np

from design.diagnostic import check as check_draws
from evaluation.supplement import comparison
from scope.layout import L, R, B, INK, TEAL, DIM, RED, SOFT, RULE
from scope.record import Record, digest, filehash, load
from scope.verify import require, registered

RELEASE = Path("runs/release/evidence")
SLUG = "EVALUATION    /    FIG. 2a"
WEB = "https://github.com/xinnylll/RepliScope/blob/main/"


def timeline(p):
    r = Record(RELEASE)
    registered(r)
    events = r.events
    failures = [(e["label"], e["error"]) for e in events if e["action"] == "structure_error"]
    require(failures == [
        ("audit", "Unknown evidence IDs: ['records:impact.low']"),
        ("audit", "Unknown evidence IDs: ['records:n']"),
        ("resolution", "Unknown evidence IDs: ['records:impact.low']")],
        "Revisit the recorded rejection descriptions")
    sends = {int(e["call"]): e for e in events if e["action"] == "send"}
    require([i for i, e in sends.items() if "format_feedback" in e["fields"]] == [3, 4, 7, 12],
            "Feedback sequence differs")
    receive = {int(Path(e["path"]).stem): e for e in events if e["action"] == "receive"}
    require(len(receive) == 12 and len(sends) == 12, "Changed number of calls")
    reply = lambda i: json.loads(load(RELEASE / receive[i]["path"])["text"])
    require({"agrees", "conflict"} == {f["status"] for f in reply(4)["findings"]
            if "P05" in f["evidence"] and "C12L03" in f["evidence"]}, "Audit labels changed")
    require("bootstrap" in reply(11)["revised"]["uncertainty"].lower(), "Editor example changed")
    by_stage = {e["action"]: e for e in events}
    require(events.index(by_stage["computed"]) < events.index(by_stage["benchmark_access"]),
            "Worksheet opened out of order")
    clock = lambda event: event["at"][11:19]
    p.begin("04    /    Release timeline", "How the agent corrected its record",
            "In the formal CLI run the validator rejected three answers with invalid source IDs. "
            "It supplied the error and allowed IDs. The model chose the new wording and scientific labels.", SLUG)
    p.txt(L, 200, "17 DEC 2026   /   UTC", 8.3, "VB", DIM)
    p.txt(L+112, 200, "CALL", 8.3, "VB", DIM)
    p.txt(L+168, 200, "EVENT AND CONSEQUENCE", 8.3, "VB", DIM)
    p.line(L, 210, R, 210)
    rows = [
        (receive[1], "01", "Select evidence", "Caption, notebook without outputs and article profile.", TEAL),
        (receive[2], "02", "Audit rejected", "The agent cites a profile field, records:impact.low, as a line.", RED),
        (receive[3], "03", "Second rejection", "The new audit cites records:n, another profile field.", RED),
        (receive[4], "04", "Valid IDs, inconsistent reading", "The agent labels the same rule both 'agrees' and 'conflict'.", INK),
        (receive[5], "05", "Trace the plotted variable", "The referee follows the code and flags the citation mismatch.", TEAL),
        (receive[6], "06", "Resolution rejected", "The field records:impact.low appears again in an ID list.", RED),
        (receive[7], "07", "Resolve the interpretation", "Citations conflict. Disruption wording remains ambiguous.", TEAL),
        (by_stage["locked"], "08", "Lock the program", "Freeze the five expressions, selection rule and seed.", TEAL),
        (by_stage["computed"], "tool", "Save every estimate", "The executor writes and hashes the numerical results.", INK),
        (by_stage["benchmark_access"], "tool", "Open the publisher worksheet", "Only now does the scorer read the comparison values.", TEAL),
        (by_stage["diagnosed"], "09", "Choose a diagnostic", "Repeat the reference draw 200 times with the groups fixed.", TEAL),
        (by_stage["edited"], "10–12", "Draft, review and revise", "A separate editorial retry removes bootstrap wording.", INK),
    ]
    y0, step = 232, 39.5
    p.line(L+95, y0-4, L+95, y0+step*(len(rows)-1)-4, RULE, 1.4)
    for i, (event, number, title, description, color) in enumerate(rows):
        y = y0+i*step
        timestamp = event["at"][11:23] if number == "tool" else clock(event)
        p.txt(L, y, timestamp, 9.3, "Courier", DIM)
        p.dot(L+95, y-3, color, 3.2, number == "tool")
        p.txt(L+113, y, number, 8.8, "VB", color)
        p.txt(L+168, y, title, 10, "VB", color)
        p.txt(L+168, y+14, description, 9.1, "VS", INK, limit=B-168)
    p.rect(L, 697, B, 63, SOFT)
    p.block(L+12, 717, "A valid citation can still support a mistaken claim. The fourth call passed the ID check "
            "while contradicting itself. The referee and final review resolved the labels before the program was locked.",
            B-24, 752, 9.5, 13.8)
    p.link(L, 779, "Inspect the event log, lines 3–51", WEB+"runs/release/evidence/events.jsonl#L3-L51", 211)
    p.link(L+244, 779, "Compare the seventh response", WEB+"runs/release/evidence/responses/07.json", 221)


def residual(p):
    d = check_draws()[4]
    vals = np.array(d["values"])
    source = d["source"]
    rows = load(RELEASE / "comparison.json")["points"]
    points = {row["id"]: row for row in rows if row["team"] == 4}
    core = points["S3"]
    require(d["offsets"] == [64, 198] and len(vals) == 200 and not d["inside"], "Tail evidence changed")
    p.begin("05    /    Reference sensitivity", "Why is the four-author point high?",
            f"For {core['n']:,} four-author articles, the locked rank is {core['estimate']:.2f}. "
            f"The publisher reports {source:.2f}. This gap of {core['delta']:.2f} percentile points is the largest "
            "absolute disruption error across the ten team sizes.", SLUG)
    p.head(L, 203, "The original 200 reference draws")
    p.txt(L, 225, "Each dot represents one rank using a fresh reference sample of 10,000 articles.", 9.3, "VS", DIM)
    lo, hi = 56.7, 60.3
    left, right = L+8, R-8
    x = lambda q: left+(q-lo)/(hi-lo)*(right-left)
    bins = np.arange(56.705, 60.38, .05)
    counts, _ = np.histogram(vals, bins=bins)
    tails, _ = np.histogram(vals[vals <= source], bins=bins)
    require(int(counts.sum()) == len(vals), "Unexpected ranks outside chart")
    baseline = 394
    pitch = min(6.05, 106 / max(counts))
    r = min(2.45, (pitch-.9)/2)
    p.rect(x(d["p025"]), 267, x(d["p975"])-x(d["p025"]), baseline-267, SOFT)
    p.line(x(source), 261, x(source), baseline, RED, 1.1)
    p.line(x(core["estimate"]), 261, x(core["estimate"]), baseline, TEAL, 1.2)
    p.txt(x(source)-6, 255, f"Published {source:.2f}", 9.2, "VB", RED, "right")
    p.txt(x(core["estimate"])+6, 255, f"Locked {core['estimate']:.2f}", 9.2, "VB", TEAL)
    for i, count in enumerate(counts):
        center = x((bins[i]+bins[i+1])*.5)
        for j in range(count):
            p.dot(center, baseline-6-j*pitch, RED if j < tails[i] else TEAL, r)
    p.line(left, baseline, right, baseline, DIM, .7)
    for tick in np.arange(57, 60.1, .5):
        p.line(x(tick), baseline, x(tick), baseline+4, DIM)
        p.txt(x(tick), baseline+16, f"{tick:.1f}", 8.5, "VS", DIM, "center")
    p.txt((left+right)*.5, 432, "Disruption percentile of the fixed four-author mean", 9.2, "VB", INK, "center")
    p.rect(L, 450, B, 73, SOFT)
    p.txt(L+12, 470, f"Middle 95%    {d['p025']:.3f} to {d['p975']:.3f}      /      {len(d['offsets'])} of {len(vals)} draws at or below {source:.2f}",
          10.3, "VB", TEAL, limit=B-24)
    p.block(L+12, 490, f"The published point is {d['p025']-source:.3f} below the lower endpoint. "
            f"Offsets 64 and 198 yielded {vals[63]:.2f} and {vals[197]:.2f}. Reference sampling alone can produce "
            "values this low under the recorded procedure.", B-24, 515, 9.4, 13)
    p.head(L, 554, "What this check can establish")
    p.block(L, 578, "The diagnostic varies only the reference sample. It keeps the article table and group means fixed. "
            "The shaded range is pointwise. It differs from the bootstrap bands in Fig. 2a. We inspected all ten sizes "
            "and then examined the largest error, so the tail count is descriptive.", B, 630, 9.7, 14)
    p.block(L, 649, f"Using every article as the reference gives {points['S4']['estimate']:.3f}, "
            f"still {points['S4']['delta']:.3f} above the source. The original random draw is unknown. "
            "Other possibilities include a different data snapshot or a change to which articles entered the reference pool. "
            "Checking those would require the original row identifiers or sampling record.", B, 721, 9.7, 14)
    p.txt(L, 744, "Red dots mark ranks at or below the source. Bins span 0.05 points. Counts use raw values.", 8.6, "VS", DIM)
    p.link(L, 775, "Inspect all 200 draws", WEB+"deliverables/reference_draws.csv", 169)
    p.link(L+199, 775, "Inspect the locked diagnostic", WEB+"runs/release/evidence/diagnostics.json", 224)


def models(p, matrix):
    outcome = comparison()
    left, right = outcome["baseline"], outcome["supplement"]
    old = digest(load("runs/integrated/lock.json"))[:8]
    current = left["program"][:8]
    for name in ("estimates.json", "comparison.json", "draw_check.csv"):
        require(filehash(RELEASE/name) == filehash(Path("runs/integrated")/name), "Study results changed")
    p.begin("06    /    One additional model", "Did the same finding survive a model change?",
            "After the original study, we committed to one new run on Fig. 2a. The question, input digests, "
            "CLI, seed and request budget stayed fixed. Each model's own replies shaped the later calls.", SLUG)
    p.head(L, 200, "The release run and one additional attempt")
    rows = []
    for item in (left, right):
        rows.append([item["model"], item["responses"], item["structure_errors"], f"{item['provider_tokens']:,}",
                     item["series_count"], item["program"][:8]])
    matrix(p, 217, ["Model", "Calls", "ID rejections", "Tokens", "Series", "Program"],
           rows, [7, 177, 269, 346, 413, B-8], (1, 2), step=28, fs=8.6)
    p.block(L, 317, "The release run used Flash. The added Max run used the first outcome, including a rejected "
            "resolution without sufficient source IDs. Each count includes retries. The token totals come from the provider.",
            B, 366, 9.3, 13.5, "VS", DIM)
    p.rect(L, 378, B, 83, SOFT)
    p.txt(L+12, 400, f"{outcome['same_primary_points']} of {outcome['total_primary_points']} primary estimates agree at full precision",
          11.2, "VB", TEAL)
    p.block(L+12, 421, "Both models flagged the citation statistic at P05 and C12L03, treated operation order as "
            "ambiguous and requested the reference check. Max also tested an extra series using a sampled reference "
            "for individual ranks.", B-24, 452, 9.4, 13.3)
    p.block(L, 488, "These two runs cannot establish which model is better or cheaper. The 20 hidden "
            "cases belong to the original Flash study. We did not run them again with Max.", B, 534, 9.7, 14)
    p.head(L, 555, "Why the two original PDF identifiers differ")
    p.block(L, 579, f"Program {old} is the first unattended completion, used in the control experiment and offline viewer. "
            f"Program {current} is the formal CLI run linked from the README. Its report came directly from run.py. "
            "The recorded judgments, decision text and event chains differ, so the two lock files have different hashes.",
            B, 651, 9.6, 14)
    p.block(L, 661, "The two runs used the same five numerical expressions. Their estimates, comparison and "
            "reference-check files are byte-identical. The verifier checks both reports against their respective ledgers.",
            B, 713, 9.6, 14)
    p.txt(L, 737, "Local registration commit ca5c3a9 precedes the attempt. It has no independent timestamp.", 8.5, "VS", DIM)
    p.link(L, 771, "Model protocol", WEB+"experiments/model_check/protocol.json", 117)
    p.link(L+146, 771, "Comparison data", WEB+"experiments/model_check/comparison.json", 139)
    p.link(L+308, 771, "Original Max report", WEB+"experiments/model_check/attempt_01/report/RepliScope-Fig2a.pdf", 157)
