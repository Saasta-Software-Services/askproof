# AskProof: check that a physical job was really done

![License: Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![Status: early research](https://img.shields.io/badge/status-early%20research-orange.svg)

A pothole complaint gets closed with a photo of a smooth road. Was the pothole fixed, or was the photo edited?

Most tools ask "does this photo look fake?" AskProof asks for something that is hard to fake at that moment: put this code where the garbage was, or film from the blue gate to the spot without stopping. Then it sends secret random audits to find out how often it was fooled.

## What works today

| Part | What it does |
| --- | --- |
| `solve_request_mix` | Picks how often to use each proof request, so the strongest known attack passes as rarely as possible |
| `RequestBook` | Issues a single-use request with a short code and a time limit. Asking again does not change the type |
| `SecretDraw` | Picks jobs for audit in secret. Anyone can check the draw later |
| `false_closure_limit` | Turns audit results into a limit such as "at most 7% of closures are false" |

**Not built yet:** the capture app, the model that checks the video, and the benchmark. There are no results from real sites. See the [plan](docs/plan.md).

## Try it

```bash
git clone https://github.com/Saasta-Software-Services/askproof
cd askproof
pip install -e ".[dev]"
python examples/quickstart.py
pytest
```

## Does the limit hold when people change how they cheat?

In simulation, yes. Each row is 2,000 simulated cities with 3,000 closed jobs each, and a 95% limit, so it may be broken in up to 5% of cities.

| Cheating | Audited | True false rate | Reported limit | Limit broken at any time |
| --- | --- | --- | --- | --- |
| steady | 10% | 3.0% | 7.0% | 1.4% |
| bursts | 10% | 7.5% | 13.1% | 1.9% |
| hides after being caught | 10% | 5.7% | 10.9% | 1.7% |

Run `python -m askproof.simulate` for the full table.

This tests the maths, not real workers. Audits with no result yet count as false, so the limit starts high and falls as clean results come in.

The limit needs three things to be true:

1. The job is already done or not done before the audit draw.
2. The draw is random, secret and always at the same rate.
3. The auditor is right.

The third one is the weak point. Have two people label a share of the audits.

## Rules for using it

- A failed check goes to a person. Never cut pay or punish anyone from a score.
- Never ask for something unsafe, such as standing in traffic or reaching into a drain. Workers can skip a request and give a reason. A person must accept the skip before a new type is drawn.
- Do not commit site recordings, faces, addresses or audit keys to this repo.

## Read more

- [How it works](docs/method.md)
- [What attackers can do](docs/threat-model.md)
- [Plan and stop points](docs/plan.md)
- [Contributing](CONTRIBUTING.md)

## License

Apache 2.0. See [LICENSE](LICENSE).
