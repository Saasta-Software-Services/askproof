# How it works

1. A worker marks a job as done.
2. The system picks a random proof request.
3. The worker records a short live video at the site.
4. A checker passes it, or sends it to a person who closes or reopens the job.
5. Closed jobs are picked for secret site audits.
6. Audit results update the false-closure limit and show which requests get beaten.

Steps 3 and 4 are not in the code yet.

## Proof has to touch the damaged spot

A good proof shows three things together: the worker is there, the recording is new, and the damage is gone. A code in the frame shows only that the recording is new.

| Request | Example | What it adds |
| --- | --- | --- |
| Spot contact | Place the card with code 7K2X where the garbage was | The spot itself is clear |
| Continuous sweep | Film from the blue gate to the spot without stopping | Same place, no swap |
| New angle | Film again from the opposite side | The same edit has to work twice |
| Scale | Lay the marked stick across the patch | Size of the repair |

Whether these beat simpler requests is a research question. It has not been shown yet.

## Picking the request

Let P(c, a) be how often attack a passes request c. We look for probabilities π that solve

```
min over π, max over a:  Σ_c π(c) · [ P(c, a) + w · cost(c) ]
```

`cost` is the effort for an honest worker and `w` is how much it matters. A small floor keeps every request in use, because an unused request teaches us nothing.

P has to be measured, and small samples mislead: the solver picks whichever request looked good by luck. `pass_rate_limits` turns counts into upper limits that all hold together with probability 1 − δ (Clopper-Pearson, with δ split over the cells). The solved worst pass rate is then a limit as well.

The answer is only as good as the table P. A new attack that is missing from the table is not covered.

The type is drawn once per job. If a worker could ask again until an easy type came up, the mix would mean nothing, so a repeat request gets a new code and time limit but the same type. After a person accepts a skip or reopens the job, `RequestBook.clear` allows a new draw.

This has a price: a worker who asks again already knows the type and has had more time to prepare a fake. Each request carries its `attempt` number, so send jobs with many attempts to a person.

## The false-closure limit

F = 1 if a closed job is false. X = 1 if an audit catches it. Jobs are audited with fixed probability q, and an auditor passes a false closure with probability at most m. So a false closure is caught with probability at least p = q · (1 − m). For any θ > 0 let

```
κ(θ) = −log( 1 − p + p · exp(−θ) )
M(G) = average over θ of  exp( −θ · ΣX + κ(θ) · G )
```

The limit is the largest whole number G with M(G) < 1/δ. With probability at least 1 − δ, the true number of false closures is never above it, at all times together.

Why it holds:

1. Once F is fixed, a closure with F = 0 leaves `exp(−θ·ΣX + κ·ΣF)` unchanged.
2. A closure with F = 1 multiplies it by a factor with mean at most 1. The mean is exactly 1 when the chance of being caught is p, and smaller when it is higher.
3. So for each θ this is a supermartingale starting at 1. An average over θ values fixed in advance is one too.
4. Ville's inequality says such a process ever reaches 1/δ with probability at most δ.

Nothing is assumed about how F is chosen, so cheaters may react to everything they have seen so far.

An audit with no result yet is counted as false (`audits_pending`). This can only raise the limit, so it still holds. Audits that were hard to reach and never done stay in this count.

The code averages over 24 fixed values of θ from 0.05 to 8. Small values work best when many false closures are found, large ones when few are. This is the method of mixtures. It is a known tool, see [related work](related-work.md).

`auditor_miss_rate` is a promise, not something the code can check. Estimate it by sending a second auditor, or by planting closures that are known to be false, and round up. It must hold for every kind of false closure, including the ones an attacker would choose.

What breaks it:

- telling the field team which jobs will be audited
- changing the audit rate halfway
- leaving skipped or unfinished audits out of `audits_pending`
- closing a job again without a new closure number
- auditors who miss more than `auditor_miss_rate`
- choosing θ, δ or `auditor_miss_rate` after seeing the results

## Checking the audit draw

Publish `SecretDraw.commitment` before the period starts. Publish the key after it ends. Anyone can then recompute every draw with `verify_draw`. Each closure gets its own draw from the job id and a closure number: 1 for the first closure, 2 if the job is reopened and closed again. A job closed twice counts as two closures in the limit. Job ids and closure numbers must come from people or systems that do not know the key.

## Read more

- [Results from simulation](results.md)
- [Related work](related-work.md)
