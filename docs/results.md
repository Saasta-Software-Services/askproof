# Results from simulation

Everything here is simulated. It tests the maths, not real workers, real videos or real auditors. Run it again with:

```bash
python -m askproof.simulate
python -m askproof.experiments
```

## Cheaters who change their behaviour

2,000 simulated cities, 3,000 closed jobs each, 95% limit. The limit may be broken in up to 5% of cities.

| Cheating | Audited | True false rate | Reported limit | Limit broken at any time |
| --- | --- | --- | --- | --- |
| steady | 5% | 3.0% | 9.1% | 1.4% |
| bursts | 5% | 7.5% | 16.1% | 2.0% |
| hides | 5% | 7.8% | 16.4% | 1.8% |
| steady | 10% | 3.0% | 6.9% | 2.4% |
| bursts | 10% | 7.5% | 13.0% | 3.1% |
| hides | 10% | 5.7% | 10.7% | 2.5% |
| steady | 20% | 3.0% | 5.4% | 2.1% |
| bursts | 20% | 7.5% | 11.0% | 2.9% |
| hides | 20% | 3.8% | 6.4% | 2.4% |

- **steady:** 3% of closures are false
- **bursts:** honest for a while, then 30% false
- **hides:** 12% false, dropping to 0.5% for 100 jobs after being caught

## Checking the result again and again

A standard 95% interval (Clopper-Pearson) is made for one look at the end. People look at dashboards every week. Here both methods are checked after every 50 closures, with 10% audited and steady cheating.

| True false rate | Method | Broken at the last look | Broken at any look | Mean limit at the end |
| --- | --- | --- | --- | --- |
| 1% | Standard interval | 1.5% | 2.1% | 2.5% |
| 1% | AskProof | 0.0% | 0.0% | 3.6% |
| 3% | Standard interval | 2.6% | 8.8% | 5.2% |
| 3% | AskProof | 0.4% | 1.9% | 6.9% |
| 10% | Standard interval | 2.9% | 13.8% | 13.3% |
| 10% | AskProof | 0.2% | 1.9% | 16.3% |

The standard interval passes its 5% promise when it is read once. When it is read again and again, it breaks that promise at false rates of 3% and 10%. AskProof keeps it, and the price is a higher limit. If you will look only once, at a time fixed in advance, and cheating is steady, the standard interval is the better choice.

## Auditors who miss false closures

Auditors miss 30% of the false closures they visit. 10% of jobs are audited.

| Cheating | Auditor misses | Limit is told | True false rate | Reported limit | Limit broken at any time |
| --- | --- | --- | --- | --- | --- |
| steady | 30% | 0% | 3.0% | 5.5% | 7.8% |
| steady | 30% | 30% | 3.0% | 7.9% | 1.5% |
| bursts | 30% | 0% | 7.5% | 10.0% | 18.4% |
| bursts | 30% | 30% | 7.5% | 14.4% | 2.6% |
| hides | 30% | 0% | 6.8% | 9.3% | 18.6% |
| hides | 30% | 30% | 6.8% | 13.4% | 2.4% |

If the misses are ignored, the limit fails. If it is told about them, it holds and is higher.

## Picking requests from a small number of attack attempts

1,000 made-up tables with 4 requests and 5 attacks. True pass rates are random numbers from 0 to 1. Lower is better.

| Attempts per cell | Input | Claimed worst pass rate | True worst pass rate | Claim was too low |
| --- | --- | --- | --- | --- |
| 10 | raw rates | 53.9% | 60.3% | 83.7% |
| 10 | `pass_rate_limits` | 87.1% | 63.2% | 0.1% |
| 10 | equal use of all requests | - | 66.6% | - |
| 10 | single best request | - | 70.7% | - |
| 30 | raw rates | 53.6% | 57.3% | 82.4% |
| 30 | `pass_rate_limits` | 75.1% | 59.2% | 0.0% |
| 30 | equal use of all requests | - | 66.6% | - |
| 30 | single best request | - | 68.7% | - |
| 100 | raw rates | 53.7% | 55.9% | 82.1% |
| 100 | `pass_rate_limits` | 65.9% | 56.7% | 0.0% |
| 100 | equal use of all requests | - | 67.1% | - |
| 100 | single best request | - | 67.9% | - |

- Mixing requests beats using them equally and beats the single best request in these tables.
- Raw rates give a slightly better mix, but the pass rate they promise is too low about 8 times in 10.
- `pass_rate_limits` gives a promise that holds. With few attempts it is very cautious.

These tables are not real attacks, so the size of the gain says nothing about real sites.

## How many closures before the limit is low enough

If every audit comes back clean, this many closed jobs are needed. Any false closure found raises the number.

| Audit rate | Auditor misses up to | Limit 5% | Limit 2% | Limit 1% |
| --- | --- | --- | --- | --- |
| 5% | 0% | 1,580 | 3,950 | 7,900 |
| 5% | 20% | 2,000 | 5,000 | 10,000 |
| 10% | 0% | 760 | 1,900 | 3,800 |
| 10% | 20% | 980 | 2,450 | 4,900 |
| 20% | 0% | 360 | 900 | 1,800 |
| 20% | 20% | 460 | 1,150 | 2,300 |
"$PY" -m askproof.experiments  4.71s user 0.19s system 91% cpu 5.340 total
