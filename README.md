# AskProof: verify that field work was really done

[![CI](https://github.com/Saasta-Software-Services/askproof/actions/workflows/ci.yml/badge.svg)](https://github.com/Saasta-Software-Services/askproof/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Status: early research](https://img.shields.io/badge/status-early%20research-orange.svg)

**AskProof is an open-source Python library for checking proof of completed work, such as pothole repairs, garbage pickup and field service jobs.** It picks random proof requests that are hard to fake, runs secret random audits, and tells you how many "job done" reports could still be false.

A pothole complaint gets closed with a photo of a smooth road. Was the pothole fixed, or was the photo old, taken somewhere else, or edited with AI?

Most tools ask "does this photo look fake?" AskProof asks for something that is hard to fake at that moment: put this code where the garbage was, or film from the blue gate to the spot without stopping. Then it audits in secret to find out how often it was fooled.

```mermaid
flowchart LR
    A[Worker says done] --> B[Random proof request]
    B --> C[Live video at the site]
    C --> D{Checker}
    D -- pass --> E[Job closed]
    D -- unsure --> P[Person decides]
    P --> E
    E --> F[Secret random audit]
    F --> G[Limit on false closures]
    F -. which requests get beaten .-> B
    style C stroke-dasharray: 5 5
    style D stroke-dasharray: 5 5
```

Dashed steps are not built yet.

## What works today

| Part | What it does |
| --- | --- |
| `RequestBook` | Issues a single-use proof request with a short code and a time limit. Asking again does not change the type |
| `pass_rate_limits` | Turns a small number of test attacks into safe upper limits |
| `solve_request_mix` | Picks how often to use each request, so the strongest known attack passes as rarely as possible |
| `SecretDraw` | Picks jobs for audit in secret. Anyone can check the draw later |
| `worst_case`, `calibrated_delta` | Exact chance that the best possible cheater breaks the limit, and a tighter limit for a period of known size |
| `false_closure_limit` | Turns audit results into a limit such as "at most 7% of closures are false". Allows for unfinished audits and auditor mistakes |

**Not built yet:** the capture app, the model that checks the video, and the benchmark. There are no results from real sites. See the [plan](docs/plan.md).

## Quick start

```bash
git clone https://github.com/Saasta-Software-Services/askproof
cd askproof
pip install -e ".[dev]"
python examples/quickstart.py
pytest
```

How many of 3,000 closed jobs could be false, if 10% were audited and 9 were caught?

```python
from askproof import false_closure_limit

false_closure_limit(closed=3000, audited_false=9, audit_rate=0.10, audits_pending=0)
# 0.069: at most 6.9% are false, with 95% confidence

false_closure_limit(closed=3000, audited_false=9, audit_rate=0.10, audits_pending=0, auditor_miss_rate=0.2)
# 0.087: the same, if auditors may miss up to 20% of false closures
```

## What the simulations show

All numbers are simulated. They test the maths, not real workers. A 95% limit may be broken in up to 5% of cases.

**It holds when people change how they cheat.** 2,000 simulated cities, 3,000 closed jobs each, 10% audited:

| Cheating | Audited | True false rate | Reported limit | Limit broken at any time |
| --- | --- | --- | --- | --- |
| steady | 10% | 3.0% | 6.9% | 2.4% |
| bursts | 10% | 7.5% | 13.0% | 3.1% |
| hides | 10% | 5.7% | 10.7% | 2.5% |

**It holds when you keep checking.** With 10% of closures false and a look after every 50 jobs, a standard 95% interval was wrong at some point in 13.8% of cities. AskProof was wrong in 1.9%. The price is a higher limit: 16.3% against 13.3%.

**It holds when auditors make mistakes, if you allow for them.** When auditors missed 30% of false closures and nobody allowed for it, the limit broke in up to 18.6% of cities. With `auditor_miss_rate=0.3` it broke in at most 2.6%.

See [all results](docs/results.md), including where a standard interval is the better choice.

## When the limit is valid

1. The job is already done or not done before the audit draw.
2. The draw is random, secret and always at the same rate.
3. Auditors miss no more false closures than `auditor_miss_rate` says.

The third one is the weak point. Have two people label a share of the audits.

## Questions

### How do I check that a contractor really finished a job?

Ask for live proof that touches the damaged spot, and choose the request at random after the worker says the job is done. Then visit a secret random share of closed jobs. AskProof covers the choosing, the secret draw and the maths. You still need people to look at the proof and visit sites.

### Can AI-edited before and after photos be detected?

Not reliably. In [DailyBench](https://arxiv.org/abs/2607.24016), detectors that scored 91-96% on an older benchmark fell to 43-67% on edited objects. That is why AskProof does not depend on spotting fakes.

### Are GPS and time stamps enough?

They help, but they do not show that the work was done. A worker can stand at the right place and send an old or edited photo. GPS can be faked too.

### How many jobs do I need to audit?

If you audit 10% and every audit is clean, the limit drops below 5% after 760 closed jobs, which is about 76 audits. See [the full table](docs/results.md#how-many-closures-before-the-limit-is-low-enough).

### Who is it for?

Cities, contractors and researchers who work on civic complaints, road repair, waste collection, facility maintenance or field service. It is early research, so do not base real decisions on it yet.

## Rules for using it

- A failed check goes to a person. Never cut pay or punish anyone from a score.
- Never ask for something unsafe, such as standing in traffic or reaching into a drain. Workers can skip a request and give a reason. A person must accept the skip before a new type is drawn.
- Do not commit site recordings, faces, addresses or audit keys to this repo.

## Read more

- [Research paper (PDF)](paper/askproof.pdf): the exact worst case, and what changes when AI checks the work
- [How it works, with the proof](docs/method.md)
- [Results from simulation](docs/results.md)
- [Related work](docs/related-work.md)
- [What attackers can do](docs/threat-model.md)
- [Plan and stop points](docs/plan.md)
- [Contributing](CONTRIBUTING.md)

## Cite

Use **Cite this repository** on GitHub, or see [CITATION.cff](CITATION.cff).

## License

Apache 2.0. See [LICENSE](LICENSE).
