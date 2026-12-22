# Related work

The parts of AskProof are known. The question is whether they work together for physical jobs. We have not found a public benchmark for false "job done" photos or videos, but this was not a systematic review. If we missed something close, please open an issue.

## The problem is real

- India's rural ministry [told states in July 2025](https://www.downtoearth.org.in/governance/rural-ministry-backtracks-on-digital-first-attendance-system-for-mgnregs-workers-after-misuse-and-manipulation-instances) to check attendance photos by hand, after finding unrelated photos and photos taken earlier in its work-scheme app. That is attendance, not repairs, but the attack is the same.
- [CleanProof](https://github.com/lakkarsunanditha14/CleanProof) scores civic closure photos.

## Audits change behaviour

- [Monitoring Corruption: Evidence from a Field Experiment in Indonesia](https://www.nber.org/papers/w11753) (Olken): in over 600 village road projects, raising the chance of an audit from 4% to 100% cut missing spending by about eight percentage points.
- [Monitoring Works: Getting Teachers to Come to School](https://www.nber.org/papers/w11880) (Duflo and Hanna): time-stamped cameras together with pay based on attendance cut teacher absence from about 42% to 22%.
- [Optimally Auditing Adversarial Agents](https://arxiv.org/abs/2604.25085): audit policy against fraud.
- [When Does Randomized Oversight Align AI Agents That Can Conceal?](https://arxiv.org/abs/2609.38262): random audits for AI agents.

## Looking for fakes is not enough

- [AI-Generated Image Detectors Exploit Global Artifacts](https://arxiv.org/abs/2602.00192): detectors largely react to traces across the whole image, and fail when original pixels are put back around an edit.
- [DailyBench](https://arxiv.org/abs/2607.24016): detectors with 91-96% balanced accuracy on an older benchmark drop to 43-67% on object-level edits.
- [FraudBench](https://arxiv.org/abs/2605.08820): AI-made evidence for refund claims. Current multimodal models miss many of the fakes.
- [Why the C2PA Specifications Fall Short](https://arxiv.org/abs/2604.24890): a security analysis of signed media provenance.

## Asking for something live

- [GOTCHA](https://arxiv.org/abs/2210.06186): challenge and response against live deepfakes in video calls. The closest idea to our proof requests, for faces instead of places.
- [Look Again Before You Abstain](https://arxiv.org/abs/2606.16667): gathers more evidence under an error guarantee, from the same image.

## Limits that hold at every look

- [Time-uniform Chernoff bounds via nonnegative supermartingales](https://arxiv.org/abs/1808.03204): the general theory our limit follows.
- [Estimating means of bounded random variables by betting](https://arxiv.org/abs/2010.09686): tighter limits of the same family, with links to the method of mixtures.
- [RiLACS](https://arxiv.org/abs/2107.11323): the same tools for election audits.
- [Conformal Selective Acting](https://arxiv.org/abs/2605.20270): error limits for language models that stay valid at all times.

## Choosing at random against an attacker

- [Using Game Theory for Los Angeles Airport Security](https://ojs.aaai.org/index.php/aimagazine/article/view/2173): randomised checkpoints and patrols, planned as a game. Our request picker is a simpler game of this kind.
