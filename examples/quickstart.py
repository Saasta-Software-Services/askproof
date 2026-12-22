"""One job from request to audit. All counts below are made up for the example."""

from askproof import RequestBook, SecretDraw, false_closure_limit, pass_rate_limits, solve_request_mix

kinds = ["spot contact", "continuous sweep", "new angle"]
# Columns: old photo, nearby clean place, AI edit
# Times each attack passed each request, out of 100 attempts
passes = [
    [2, 30, 20],
    [5, 10, 45],
    [10, 40, 35],
]
seconds = [25, 40, 20]

limits = pass_rate_limits(passes, [[100] * 3] * 3)
mix = solve_request_mix(limits, costs=seconds, cost_weight=0.001, floor=0.05)
for kind, p in zip(kinds, mix.probabilities):
    print(f"{kind:17} {p:.0%}")
print(f"strongest attack in the table passes at most {mix.worst_pass_rate:.1%} of the time\n")

book = RequestBook(seconds=180)
request = book.issue("job-101", kinds, mix.probabilities)
print(f"ask worker: {request.kind}, code {request.code}")
print("in time and first use:", book.redeem("job-101", request.request_id) is not None)
print("same request again:   ", book.redeem("job-101", request.request_id) is not None)

draw = SecretDraw(rate=0.10)
print("\npublish today:", draw.commitment)
print("audit job-101 (keep secret):", draw.selected("job-101", closure=1))

limit = false_closure_limit(closed=3000, audited_false=9, audit_rate=0.10, audits_pending=0)
print(f"\n3,000 closed, 10% audited, all results in, 9 found false -> at most {limit:.1%} false (95% confidence)")
limit = false_closure_limit(closed=3000, audited_false=9, audit_rate=0.10, audits_pending=0, auditor_miss_rate=0.2)
print(f"if auditors may miss up to 20% of false closures -> at most {limit:.1%} false")
