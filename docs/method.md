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

The answer is only as good as the table P. A new attack that is missing from the table is not covered.

The type is drawn once per job. If a worker could ask again until an easy type came up, the mix would mean nothing, so a repeat request gets a new code and time limit but the same type. After a person accepts a skip or reopens the job, `RequestBook.clear` allows a new draw.

This has a price: a worker who asks again already knows the type and has had more time to prepare a fake. Each request carries its `attempt` number, so send jobs with many attempts to a person.

## The false-closure limit

F = 1 if a closed job is false. D = 1 if it is audited, with fixed probability q. For any λ > 0, with probability at least 1 − δ, at all times together:

```
Σ F  ≤  ( λ · Σ D·F / q + log(1/δ) ) / −log( 1 − q + q · exp(−λ/q) )
```

Why it holds: once F is fixed, one step multiplies `exp(−λ·D·F/q + κ·F)` by a factor with mean 1, where κ is the bottom of the fraction. That makes it a martingale starting at 1, and Ville's inequality gives the bound. Nothing is assumed about how F is chosen, so cheaters may react to everything they have seen so far.

An audit with no result yet is counted as false (`audits_pending`). This can only raise the limit, so it still holds. Audits that were hard to reach and never done stay in this count.

The code tries five fixed values of λ and splits δ between them.

What breaks it:

- telling the field team which jobs will be audited
- changing the audit rate halfway
- leaving skipped or unfinished audits out of `audits_pending`
- closing a job again without a new closure number
- choosing λ after seeing the results

## Checking the audit draw

Publish `SecretDraw.commitment` before the period starts. Publish the key after it ends. Anyone can then recompute every draw with `verify_draw`. Each closure gets its own draw from the job id and a closure number: 1 for the first closure, 2 if the job is reopened and closed again. A job closed twice counts as two closures in the limit. Job ids and closure numbers must come from people or systems that do not know the key.

## Related work

The parts are known. The question here is whether they work together for physical jobs.

- [AI-Generated Image Detectors Exploit Global Artifacts](https://arxiv.org/abs/2602.00192): detectors lose most of their accuracy when original pixels are put back around an edit
- [Look Again Before You Abstain](https://arxiv.org/abs/2606.16667): gathers more evidence under an error guarantee, from the same image
- [Conformal Selective Acting](https://arxiv.org/abs/2605.20270): error limits that stay valid at all times
- [When Does Randomized Oversight Align AI Agents That Can Conceal?](https://arxiv.org/abs/2609.38262): random audits for AI agents
- [Optimally Auditing Adversarial Agents](https://arxiv.org/abs/2604.25085): audit policy against fraud
- [CleanProof](https://github.com/lakkarsunanditha14/CleanProof): scores civic closure photos

If we missed something close, please open an issue.
