# Measuring precision of the "high threat" score

> How the false-positive rate of `teobrain` scores ≥ 80 will be measured. **No result has been measured yet.**
> The table below stays empty until a real, hand-reviewed sample exists. Nothing here is estimated or invented.

## Procedure
1. **Sample.** From the sessions scored ≥ 80 in the review window, draw **100–300 sessions uniformly at random**
   (fixed random seed, recorded privately so the draw can be repeated).
2. **Blind review.** A human reviewer reads each session (protocol, requests, commands, downloads) **without seeing
   the score or the labels**, and marks it:
   - **TP**: clearly malicious behaviour (exploit attempt, malware download, credential attack with follow-up);
   - **FP**: benign or misdirected traffic;
   - **Unsure**: not enough data to decide.
3. **Precision** = TP / (TP + FP). "Unsure" sessions are reported separately and are **not** counted as TP.
4. **95% confidence interval**: Wilson score interval, with n = TP + FP, p̂ = TP / n, z = 1.96:

   ```
   centre = (p̂ + z²/2n) / (1 + z²/n)
   half   = z · sqrt(p̂(1−p̂)/n + z²/4n²) / (1 + z²/n)
   CI     = centre ± half
   ```
5. **Two views** once behaviour and reputation scores are separated (see [`SCORING.md`](SCORING.md) §4):
   precision of the current score, and precision of the behaviour-only score.
6. Raw sessions and reviewer notes stay private (they contain attacker IPs and payloads); only the counts below are published.

## Results

| Review window | Sample size | TP | FP | Unsure | Precision | 95% CI (Wilson) | Reviewer |
|---|---:|---:|---:|---:|---:|---|---|
| _not measured yet_ | | | | | | | |

<sub>© Teohumble · edgedev-biz.net · CC BY-NC 4.0</sub>
