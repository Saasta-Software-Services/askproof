# What attackers can do

We assume the attacker is a field worker or contractor who knows the full method, has a real "before" photo, and wants a job closed without doing it.

| Attack | Main defence | State |
| --- | --- | --- |
| Reuse an old photo or video | Fresh code, single use, time limit | Code and time limit built. Reading the code from video is not |
| Film a similar clean place | Sweep from a landmark in the complaint photo | Not built |
| Edit the damage out with AI | Spot contact, new angle, short time | Not built |
| Film a screen or print | Movement and depth in the sweep | Not built |
| Fake camera or fake GPS | Device checks in the capture app | Not built |
| Half-done repair, clever framing | Scale request | Not built |
| Ask again until an easy request comes up | Type drawn once per job, new draw only through a person | Built. The caller must keep `clear` away from workers |
| Guess which jobs get audited | Secret draw with a public commitment | Built |

## Not covered

- An auditor who lies or works with the attacker. `auditor_miss_rate` allows for honest mistakes up to a set rate, not for bribes
- A real clean-up where garbage comes back later. Audit soon, and label this separately
- Someone inside the system who knows the audit key
- An attack nobody has measured yet

## What a signed photo does not prove

Signed capture and [C2PA](https://c2pa.org/) credentials record where a file came from. They do not say that the scene in front of the camera is the right place, or that the job was done. A [2026 security analysis](https://arxiv.org/abs/2604.24890) also found that the C2PA specifications miss their own security goals. They can be one signal beside a proof request, not a replacement.

Report ways around the system through [SECURITY.md](../SECURITY.md) if a live user could be harmed. Otherwise open an issue.
