# Separating Fault Diagnosis from Persistent Self State:
# A Dual-Core Mechanism for Conservative Self-Update

**JiaHong Peng**  
Independent Researcher

**Keywords:** Embodied AI; Self-Modeling; Fault Diagnosis; Residual Attribution; Persistent Self State; Gated Self-Update; Adaptive Robotics

## Abstract

Embodied adaptive systems must distinguish transient external disturbance from persistent self-relevant change. When both sources of discrepancy are absorbed into a single adaptive latent, persistent self-representation can degenerate into a residual sink, undermining long-horizon interpretability and stability. This paper addresses a narrow architectural question: how should diagnostic evidence be mediated before it is allowed to rewrite persistent self state?

We propose a **Dual-Core mechanism** that separates a diagnostic **Self-Model Interpreter** from a persistent **Self-State Core**. Under this design, raw residuals are not permitted to directly modify long-lived self variables. Instead, candidate self-relevant change must pass through an explicit **interpret-then-write** interface. The goal is to preserve a conservative and auditable self ledger under embodied discrepancy.

We implement a minimal prototype in simplified embodied simulation under nominal operation, gradual wear, abrupt deformation, environmental disturbance, and unknown abnormality. The proposed mechanism is compared against three baseline update schemes: direct residual-to-self update, thresholded EMA update, and a simple HMM-based fault-state updater. Evaluation focuses on self-ledger volatility, false self-update rate under disturbance, detection delay under wear and deformation, and overcommitment under unknown conditions.

Across five random seeds in the current prototype, the proposed mechanism shows no disturbance-induced false self-updates and no unknown-condition overcommitment, while still detecting both gradual wear and abrupt deformation with finite delay. Relative to faster but less conservative baselines, the Dual-Core mechanism trades reaction speed for stronger protection against premature persistent self rewriting. These results do not constitute a general theory of embodied selfhood; rather, they establish a proof of mechanism for conservative persistent self updating through diagnostic-persistence separation.

## 1. Introduction

Embodied agents operating over extended time horizons must continually interpret discrepancy between expected and observed behavior. Some discrepancies arise from transient environmental disturbance; others reflect persistent self-relevant change, such as wear, deformation, calibration drift, or internal degradation. These sources of mismatch should not be treated identically. If all unexplained residuals are allowed to directly reshape persistent internal self representation, adaptive systems risk collapsing self modeling into indiscriminate error absorption.

This paper studies a narrow architectural problem in embodied adaptation: **how should diagnostic evidence be mediated before it is allowed to rewrite persistent self state?** We argue that this distinction becomes difficult to preserve when residual signals are allowed to directly update persistent self representation without an intermediate interpretive layer. In such systems, the persistent self model can become a **residual sink**: a container that absorbs whatever the current model cannot otherwise explain.

To address this issue, we propose a **Dual-Core mechanism** that separates online discrepancy interpretation from write-authorized self persistence. The first component, a **Self-Model Interpreter**, evaluates residual structure over time, compares explanatory hypotheses, and escalates diagnostic evidence. The second component, a **Self-State Core**, serves as a persistent self ledger that stores slowly varying self-relevant variables. Under this design, residuals are not allowed to directly rewrite persistent self variables. Instead, candidate self-relevant change must pass through an explicit **interpret-then-write** pathway.

Many adaptive systems can detect mismatch, estimate latent causes, or revise internal parameters. However, fewer systems explicitly separate **fault diagnosis** from **persistent self rewriting** at the architectural level. Without such separation, persistent self variables become difficult to audit, difficult to compare across time, and vulnerable to contamination by transient disturbance or unknown abnormality. The present work therefore focuses not on general embodied cognition, but on a minimal mechanism for **conservative persistent self updating**.

The contributions of this paper are threefold.

**First**, we introduce a minimal architectural separation between **diagnostic interpretation** and **persistent self state**, formalized as a Dual-Core mechanism consisting of a Self-Model Interpreter and a Self-State Core.

**Second**, we propose an explicit **interpret-then-write** update rule that prevents raw residuals from directly contaminating the persistent self ledger and instead requires mediated diagnostic evidence before self rewriting can occur.

**Third**, we provide a proof-of-mechanism evaluation in simplified embodied simulation, comparing the proposed mechanism against direct-update, thresholded EMA, and HMM-based baselines under nominal operation, disturbance, wear, deformation, and unknown abnormality.

We do **not** claim the first robotic self model, the first fault-diagnosis architecture, or the first theoretical distinction between self-related and world-related discrepancy. Rather, the contribution is narrower: a minimal architectural mechanism for **conservative persistent self updating**.

The remainder of this paper is organized as follows. Section 2 formulates the problem of conservative persistent self updating. Section 3 introduces the proposed Dual-Core mechanism and the interpret-then-write rule. Section 4 describes the prototype and evaluation setup. Section 5 presents the results. Section 6 discusses related work and limitations before concluding.

## 2. Problem Formulation

### 2.1 Residuals Are Not All Self-Relevant

Embodied systems generate mismatch whenever predicted and observed behavior diverge. Yet not all mismatch should be interpreted as evidence of self change. A temporary wind gust, an external collision, a noisy sensor reading, or an unfamiliar environment may all produce residuals without implying that the agent itself has undergone persistent internal change. Conversely, gradual wear, structural deformation, calibration drift, or internal degradation may require durable revision of self-relevant state.

The central problem is therefore not merely to detect discrepancy, but to decide **which discrepancies deserve persistent self-level meaning**.

### 2.2 Failure Mode: The Residual Sink

If a single adaptive latent is allowed to absorb all unexplained mismatch, then persistent self representation risks becoming a residual sink. In that failure mode, the agent no longer maintains a disciplined distinction between transient mismatch and durable self change. Its self representation becomes an aggregate of whatever the current model cannot immediately explain.

This failure mode yields at least four undesirable properties:

**Instability.** Persistent self state drifts under noise and disturbance.

**Loss of auditability.** It becomes unclear why a given self update occurred and which evidence justified it.

**Poor temporal comparability.** Long-term self variables no longer represent coherent, slowly varying properties.

**Overcommitment under uncertainty.** Unknown or ambiguous discrepancy may be prematurely forced into an existing self-related category.

### 2.3 Design Requirements

To avoid this failure mode, a persistent self-update mechanism should satisfy four requirements.

**Persistent.** Self-relevant variables should evolve more slowly than instantaneous residual signals.

**Conservative.** Persistent self rewriting should require stronger evidence than transient online adaptation.

**Auditable.** The path from discrepancy to self update should be interpretable and explicitly mediated.

**Functionally relevant.** Persistent updates should correspond to changes that matter for future control, diagnosis, or adaptation, rather than merely fitting recent residuals.

### 2.4 Problem Statement

We study the following architectural problem:

> Given a stream of embodied residual signals, how can an adaptive system distinguish between transient disturbance and persistent self-relevant change such that long-lived self variables are updated conservatively, explicitly, and only under mediated diagnostic evidence?

The present paper addresses this problem through a minimal Dual-Core mechanism and evaluates it in a simplified embodied simulation.

## 3. Method

### 3.1 Overview

The proposed mechanism separates discrepancy handling into two functionally distinct components:

1. a **Self-Model Interpreter**, which processes residual evidence and maintains diagnostic hypotheses;
2. a **Self-State Core**, which stores slowly varying persistent self variables.

The key design principle is that these two components are coupled, but not collapsed into one another. Residuals may reshape diagnostic belief immediately, but they may influence persistent self state only through a gated write pathway.

### 3.2 Self-State Core

The **Self-State Core** stores persistent variables intended to represent long-lived self-relevant properties. In the present prototype, these variables are implemented as a compact self ledger \( s_t \in \mathbb{R}^d \), where each dimension corresponds to a slowly changing attribute relevant to the embodied system.

The role of the Self-State Core is not to explain every observation online. Instead, it provides a conservative record of self-relevant state that should remain stable under nominal operation and transient disturbance. Updates to this ledger are therefore treated as comparatively costly and require stronger evidence than ordinary online discrepancy processing.

### 3.3 Self-Model Interpreter

The **Self-Model Interpreter** receives residual information and maintains a structured diagnostic state. Its role is to evaluate possible causes of mismatch over time rather than reacting only to instantaneous error magnitude.

In the current prototype, the interpreter tracks evidence over a small hypothesis space including:

- nominal operation,
- environmental disturbance,
- gradual wear,
- abrupt deformation,
- unknown abnormality.

The interpreter aggregates residual information across time, updates diagnostic confidence, and may trigger intermediate responses such as further probing, delayed confirmation, or caution under uncertainty. Crucially, the interpreter is allowed to remain uncertain. Its task is not to force a persistent rewrite at every moment, but to organize evidence sufficiently to determine whether persistent self update is warranted.

### 3.4 Interpret-Then-Write Rule

The central rule of the proposed mechanism is:

\[
i_{t+1} = F(i_t, r_t, x_t),
\]

\[
s_{t+1} =
\begin{cases}
G(s_t, i_{t+1}) & \text{if } \gamma(i_{t+1}) = 1, \\
s_t & \text{otherwise.}
\end{cases}
\]

Here, \( r_t \) denotes residual evidence, \( x_t \) denotes auxiliary context or probe information, \( i_t \) is the interpreter state, and \( s_t \) is the persistent self ledger. The function \( F \) updates diagnostic belief, while \( G \) performs a persistent self rewrite only if the gate \( \gamma(\cdot) \) is opened by sufficiently strong interpreter-side evidence.

This rule enforces a strict asymmetry:

- **diagnostic interpretation may change quickly;**
- **persistent self state may change only slowly and conditionally.**

Figure 1 illustrates the interpret-then-write mechanism and the separation between diagnostic interpretation, gated write authority, and persistent self state.

### 3.5 Diagnostic States

To make the gate auditable, the interpreter evolves through a small state machine:

- **Normal:** no persistent self-relevant change is currently supported;
- **Suspect:** evidence is accumulating but not yet sufficient for rewriting;
- **Probe / Calibration:** the system requests additional evidence or disambiguation;
- **Confirmed:** a persistent self-relevant change is sufficiently supported;
- **Unknown / Cautious:** discrepancy is present, but known explanations are inadequate.

This state structure is important for two reasons. First, it prevents immediate rewriting under weak evidence. Second, it provides a natural way to represent **uncertainty without overcommitment**.

### 3.6 Why This Is Not Just Another Diagnoser

A diagnostic model alone is not enough. Many systems can estimate latent causes, but still allow those estimates to propagate too directly into persistent internal rewriting. The contribution here is therefore not merely a new diagnosis routine, but a rule about **write authority**: diagnostic evidence must first be interpreted, accumulated, and gated before it is allowed to modify long-lived self variables.

## 4. Prototype and Evaluation Setup

### 4.1 Simplified Embodied Simulation

We implement the mechanism in a simplified embodied simulation designed for proof-of-mechanism evaluation rather than full robotic realism. The simulation generates residual patterns under five regimes:

- **Nominal:** stable operation without meaningful self change;
- **Disturbance:** transient external mismatch without persistent self degradation;
- **Wear:** gradual self-relevant degradation over time;
- **Deformation:** abrupt self-relevant structural change;
- **Unknown:** mismatch patterns not well explained by known diagnostic classes.

This setup is intentionally minimal. Its purpose is not to benchmark a full robot stack, but to test whether diagnostic-persistence separation yields more conservative self updating than direct or weakly gated alternatives. In the present prototype, the unknown regime is implemented as structured mismatch that combines oscillatory and sign-flipping residual components so that discrepancy remains substantial without cleanly matching the wear or deformation templates.

### 4.2 Compared Methods

We compare the proposed mechanism against three baselines.

**Baseline 1: Direct residual-to-self update (Direct).**  
The persistent self ledger is updated directly as a function of current residual magnitude. No interpretive separation or diagnostic staging is used.

**Baseline 2: Thresholded exponential moving average (EMA-Thresh).**  
The self ledger is updated by an exponential moving average whenever residual magnitude exceeds a threshold. This introduces temporal smoothing but no explicit distinction between disturbance, persistent degradation, and unknown conditions.

**Baseline 3: HMM-based fault-state updater (HMM).**  
A simple hidden Markov model infers a discrete latent fault state from residual observations, and persistent self state is updated according to the inferred state. This provides structured latent diagnosis, but not the explicit separation between diagnosis and write-protected self persistence used in the proposed mechanism.

All compared methods use hand-specified prototype parameters chosen to produce nondegenerate behavior under the shared simulation regimes. The present comparison should therefore be read as a proof-of-mechanism contrast rather than an exhaustively tuned benchmark.

### 4.3 Evaluation Metrics

We evaluate all methods using four metrics aligned with the design goals of conservative persistent self updating.

**Self-ledger volatility.**  
The mean stepwise change of persistent self state under nominal operation:
\[
V = \frac{1}{T-1} \sum_{t=2}^{T} \| s_t - s_{t-1} \|_1.
\]
Lower values indicate a more stable and conservative self ledger.

**False self-update rate under disturbance.**  
The fraction of disturbance trials in which persistent self state is rewritten despite the absence of true self degradation:
\[
F_{\text{dist}} = \frac{\#(\text{persistent self updates under disturbance})}{\#(\text{disturbance trials})}.
\]

**Detection delay under wear and deformation.**  
The number of steps between the onset of true self-relevant change and the first confirmed persistent self update:
\[
D = t_{\text{first update}} - t_{\text{onset}}.
\]
Lower values are preferable only when interpreted jointly with conservativeness metrics such as false self-update rate and unknown-condition overcommitment, since an overly aggressive updater can trivially achieve near-zero delay by writing prematurely.

**Unknown-condition overcommitment rate.**  
The fraction of unknown-condition trials in which the system commits to a known self-change class and performs a persistent rewrite instead of remaining cautious:
\[
O_{\text{unk}} = \frac{\#(\text{known-class commitment under unknown})}{\#(\text{unknown trials})}.
\]

### 4.4 Experimental Protocol

All methods are evaluated under the same regime settings and five random seeds. For each seed, the simulation is run under nominal, disturbance, wear, deformation, and unknown conditions. Reported values are mean +/- standard deviation across repeated runs.

The goal of this protocol is not exhaustive benchmarking, but a minimal empirical test of the following question:

> Does diagnostic-persistence separation yield measurably more conservative and interpretable persistent self updating than direct update, weak gating, or simple latent-state diagnosis?

## 5. Results

### 5.1 Quantitative Comparison

Table 1 summarizes the main quantitative comparison across methods.

| Method                       | Self-ledger Volatility (lower better) | False Self-Update Rate (lower better) | Detection Delay (Wear) | Detection Delay (Deformation) | Unknown Overcommitment (lower better) |
| ---------------------------- | ------------------------------------: | ------------------------------------: | ---------------------: | ----------------------------: | ------------------------------------: |
| Direct residual-to-self      |                     0.0041 +/- 0.0002 |                     1.0000 +/- 0.0000 |      0.0000 +/- 0.0000 |           0.0000 +/- 0.0000 |                     1.0000 +/- 0.0000 |
| Thresholded EMA              |                     0.0000 +/- 0.0000 |                     1.0000 +/- 0.0000 |     34.6000 +/- 2.0591 |           1.0000 +/- 0.0000 |                     1.0000 +/- 0.0000 |
| HMM updater                  |                     0.0000 +/- 0.0000 |                     0.2000 +/- 0.4000 |      5.4000 +/- 1.0198 |           1.6000 +/- 0.4899 |                     1.0000 +/- 0.0000 |
| Proposed Dual-Core mechanism |                     0.0000 +/- 0.0000 |                     0.0000 +/- 0.0000 |      8.8000 +/- 2.3152 |           7.8000 +/- 2.6382 |                     0.0000 +/- 0.0000 |

Table 1 should be read with one important qualification: unlike volatility, false self-update rate, and unknown-condition overcommitment, detection delay is not a standalone monotonic objective. An overly aggressive updater can achieve near-zero delay precisely by writing too early. Figure 2 provides a compact visual summary of the resulting tradeoff.

Across repeated seeds, the proposed mechanism shows its clearest advantage on the metrics most directly tied to conservative rewriting. In the present five-seed prototype, the Dual-Core mechanism exhibits no disturbance-induced false self-updates and no unknown-condition overcommitment, while the direct and EMA baselines rewrite persistent self state in all disturbance and unknown trials. The HMM baseline reacts faster under wear and deformation, but remains substantially less conservative under unknown abnormality, committing in all unknown trials. The resulting pattern supports the intended interpretation of the mechanism: stronger protection against residual-sink behavior at the cost of slower confirmation under genuine self change.

### 5.2 Stability Under Nominal Operation and Disturbance

Under nominal operation, the proposed mechanism keeps the self ledger stable because diagnostic fluctuations do not automatically propagate into persistent self state. In the present simplified setting, this nominal stability is matched by the HMM and EMA baselines in the volatility metric, whereas the direct residual-to-self baseline exhibits measurable ledger drift (0.0041 +/- 0.0002). This is consistent with the residual-sink failure mode described earlier: when residual magnitude is given direct write authority, even nominal discrepancy can accumulate inside persistent self state.

Under disturbance, the advantage becomes more visible. Direct residual-to-self updating and thresholded EMA both produce persistent rewriting in all disturbance trials (1.0000 +/- 0.0000), indicating that temporal smoothing alone is insufficient to prevent transient mismatch from contaminating the self ledger. The HMM baseline reduces this error rate, but still commits in a subset of disturbance trials (0.2000 +/- 0.4000). By contrast, the Dual-Core mechanism produces no disturbance-induced persistent self updates in the current five-seed prototype (0.0000 +/- 0.0000), because disturbance can remain an interpreter-side explanation without being granted write authority over the self ledger.

### 5.3 Adaptation Under Wear and Deformation

Under gradual wear, the interpreter accumulates evidence over time until the gate for persistent rewriting is opened. This yields slower confirmation than direct residual-to-self update and the HMM baseline, but much earlier confirmation than the thresholded EMA baseline. Specifically, the Dual-Core mechanism detects wear after 8.8000 +/- 2.3152 steps, compared with 5.4000 +/- 1.0198 for HMM and 34.6000 +/- 2.0591 for EMA. The resulting tradeoff is intentional: the mechanism is designed to prefer delayed but justified self rewriting over rapid but noisy self-state drift.

Under abrupt deformation, the same tradeoff remains visible. The Dual-Core mechanism detects deformation after 7.8000 +/- 2.6382 steps, slower than the HMM baseline (1.6000 +/- 0.4899) and the EMA baseline (1.0000 +/- 0.0000), but without the aggressive over-writing behavior seen in less conservative methods. In other words, the current prototype does not optimize for fastest reaction; it optimizes for mediated reaction. This distinction matters because the architectural goal is not merely rapid fault labeling, but controlled authorization of persistent self rewriting.

### 5.4 Behavior Under Unknown Conditions

Unknown conditions provide the most important stress test for conservative self updating. A system that must always explain discrepancy through known classes is likely to overcommit and rewrite persistent self state too early.

The proposed mechanism is designed to remain cautious under such cases. In the present experiment, both direct residual-to-self update and thresholded EMA overcommit in all unknown trials (1.0000 +/- 0.0000), and the HMM baseline does the same. By contrast, the Dual-Core mechanism exhibits no unknown-condition overcommitment in the current five-seed prototype (0.0000 +/- 0.0000). This is the strongest empirical signature of the proposed separation principle: unknown discrepancy does not have to be forced into an existing self-change class before the system has adequate support. Instead, uncertainty can remain diagnostically active without immediately rewriting persistent self state.

### 5.5 Qualitative Diagnostic Trajectories

Representative trajectories show a characteristic pattern in the proposed method:

1. residual evidence rises;
2. interpreter confidence shifts and diagnostic state escalates;
3. probing or delayed confirmation may occur;
4. persistent self rewriting occurs only after mediated confirmation.

This ordering is the key qualitative signature of the mechanism. In direct-update baselines, the same sequence is collapsed into a single step: mismatch is immediately written into persistent state. In weakly gated systems, smoothing delays the write but does not fundamentally separate diagnostic interpretation from persistent self persistence. By contrast, the Dual-Core audit traces show that disturbance can elevate residuals without forcing persistent rewrite, while wear and deformation produce a staged transition from suspect to probe to confirmed before the ledger is updated. Under unknown conditions, diagnostic activity may remain elevated without commitment to a known self-change class. This is precisely the behavioral pattern the architecture was designed to permit. Figure 3 shows representative Dual-Core diagnostic trajectories under disturbance, wear, deformation, and unknown conditions.

## 6. Related Work and Limitations

### 6.1 Related Work

This work sits at the intersection of robotic self-modeling, fault diagnosis, and embodied predictive modeling. We do not claim the first robotic self model, the first fault-diagnosis architecture, or the first theoretical distinction between self-related and world-related discrepancy. Instead, our contribution is narrower: a minimal architectural mechanism for **conservative persistent self updating**, in which diagnostic interpretation is separated from persistent self state and raw residuals are prevented from directly rewriting the self ledger.

Robotic self-modeling has long explored how agents can revise internal models of their own body or dynamics under damage and change. Fault-diagnosis systems have similarly developed structured approaches for inferring hidden causes from residual patterns. Predictive processing and active-inference traditions have emphasized discrepancy, latent causes, and multi-timescale adaptation in embodied systems. Our work is adjacent to all three traditions, but focuses on a more specific question that is less often isolated as its own mechanism: **when should diagnosis be allowed to become persistent self rewriting?**

### 6.2 Limitations

This paper has several important limitations.

**Simplified simulation.**  
The current evaluation uses a deliberately simplified embodied setting rather than a full robot platform. The results therefore establish proof of mechanism rather than full robotic validity.

**Heuristic thresholds and prototype-level diagnosis.**  
The present implementation uses hand-designed thresholds, diagnostic staging, and simplified hypothesis structure. These choices are appropriate for mechanism testing, but not yet sufficient for a broadly deployable diagnosis architecture.

**Baseline scope.**  
The compared baselines are intentionally lightweight and prototype-level. They are suitable for mechanism contrast, but they do not exhaust the space of stronger tuned diagnosers or more sophisticated uncertainty-aware baselines.

**Not a full adaptive robotics stack.**  
The current system isolates one architectural issue: conservative persistent self updating. It does not claim a full solution for planning, control, long-term memory, or lifelong embodied learning.

### 6.3 Conclusion

We introduced a minimal mechanism for **separating fault diagnosis from persistent self state** in embodied adaptive systems. The proposed Dual-Core design distinguishes a diagnostic Self-Model Interpreter from a write-protected Self-State Core and enforces an explicit interpret-then-write rule for persistent rewriting.

The central claim of this paper is modest but important: persistent self representation should not be allowed to absorb raw discrepancy directly. By imposing a structured boundary between diagnosis and persistent self update, the proposed mechanism reduces residual-sink behavior and supports more conservative, auditable, and uncertainty-aware self rewriting. In the present proof-of-mechanism evaluation, this design shows no disturbance-induced false self updates and no unknown-condition overcommitment across the current five-seed prototype, while preserving delayed but successful detection of wear and deformation.

The current results are intentionally limited to a proof-of-mechanism setting. Nevertheless, they suggest that **diagnostic-persistence separation** may be a useful architectural principle for future embodied adaptive systems, especially in settings where long-lived internal state must remain stable under ambiguity, disturbance, and incomplete diagnosis.
