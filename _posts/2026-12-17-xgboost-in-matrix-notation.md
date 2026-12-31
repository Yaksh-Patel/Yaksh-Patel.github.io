---
title: "XGBoost in matrix notation: the Hessian that turned into a vector"
date: 2026-12-17
categories: [mathematics]
tags: [xgboost, gradient-boosting, newton-method, convex-optimization]
contents: true
read_time: 16
math: true
excerpt: "One round of binary XGBoost written out as matrices and vectors, from a zero log-odds vector to a final prediction, and the line where an n × n Hessian quietly became n numbers."
card_include: diagram-xgb-hessian.html   # sketch thumbnail on the post card
card_viewbox: "0 12 880 440"              # frame both grids, drop the footnote
---

I have trained more XGBoost models than I can count, and tuned `eta`, `max_depth`,
`lambda` and `gamma` on most of them. Ask me what any one of them does and I'd give you
a sentence. What I could not have done is write one boosting round down, start to
finish, as matrices and vectors with every shape labelled.

So I did. One line in the middle of it rearranged everything else. Three ideas from calculus and
optimisation carry the rest: the Jacobian, Lagrange multipliers and convex optimisation. A table
[at the end](#where-the-big-three-concepts-live) shows where each one lives.

## Why this is different

Every other model I know is trained by differentiating the loss with respect to its
**weights**. Linear regression, logistic regression, a neural net: there is a parameter
vector $$\mathbf{w}$$, the loss is a function of it, and calculus moves it. XGBoost has
no such vector to move. It differentiates the loss with respect to its **predictions**:
the raw score vector $$\mathbf{z}$$, one entry per row of data. It works in function
space, not parameter space.

And it does it with Newton's method, not plain gradient descent. Newton's method
needs two things at every point:

- the **gradient**, which is the compass: which way is downhill, and how steeply;
- the **Hessian**, which is the road condition: how quickly that slope is changing,
  and so how far the compass can be trusted before the road bends.

The usual price of Newton's method is inverting the Hessian, a matrix with one row and
one column for every number being optimised. Here that's one per training row, so the
matrix is $$n \times n$$, which is hopeless for a million rows. The line that
rearranged everything is the reason XGBoost never pays that price: in binary XGBoost the
$$n \times n$$ Hessian is **diagonal**. So "invert a matrix" becomes "divide by a number",
once per leaf.

Here is the whole thing on one sheet before walking through it.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-xgb-pipeline.html %}</div>
  <figcaption>One boosting round is the purple loop; growing one tree is the green loop inside it. Every shape is in the blue margin.</figcaption>
</figure>

## The cast, and their shapes

Everything below is a matrix, a vector or a scalar, and keeping the shapes straight is
most of the work. I keep features in rows and samples in columns, so one sample is a
column vector.

<div class="table-frame" markdown="1">

| Symbol | Shape | What it is |
|---|---|---|
| $$\mathbf{X}$$ | $$m \times n$$ | the feature matrix: $$m$$ features as rows, $$n$$ samples as columns |
| $$\mathbf{x}_i$$ | $$m \times 1$$ | sample $$i \in \{1, \dots, n\}$$, column $$i$$ of $$\mathbf{X}$$ |
| $$\mathbf{X}_{k,:}$$ | $$1 \times n$$ | feature $$k \in \{1, \dots, m\}$$ across every sample, row $$k$$ of $$\mathbf{X}$$ |
| $$\mathbf{y}$$ | $$n \times 1$$ | the labels, $$\mathbf{y} = [y_1, y_2, \dots, y_n]^T \in \{0, 1\}^{n \times 1}$$ |
| $$\mathbf{z}^{(t)}, \ \mathbf{p}^{(t)}$$ | $$n \times 1$$ | raw log-odds and probabilities after round $$t$$ |
| $$\mathbf{g}^{(t)}, \ \mathbf{h}^{(t)}$$ | $$n \times 1$$ | the gradient and Hessian vectors for round $$t$$ |
| $$\mathbf{M}^{(t)}$$ | $$n \times L_t$$ | which of tree $$t$$'s $$L_t$$ leaves each sample lands in |
| $$\mathbf{w}^{(t)}$$ | $$L_t \times 1$$ | tree $$t$$'s leaf weights |

</div>

And the knobs:

- $$T$$ boosting rounds, one tree per round;
- $$D_{\max}$$, the maximum depth of a tree;
- $$\eta \in (0, 1]$$, the learning rate;
- $$\lambda > 0$$, the $$L_2$$ penalty on leaf weights. I set the $$L_1$$ penalty
  $$\alpha = 0$$, which keeps every formula clean;
- $$\gamma \ge 0$$, the minimum loss reduction a split has to earn.

One letter does two jobs: a raised $$T$$ without brackets, as in $$\mathbf{X}^T$$, is the transpose sign and has
nothing to do with the number of rounds.

The loss is binary cross-entropy, the log-loss, written on the raw scores:

$$
\mathcal{L}(\mathbf{z}) = -\sum_{i=1}^{n} \Big[ y_i \ln p_i + (1 - y_i) \ln (1 - p_i) \Big], \qquad p_i = \sigma(z_i)
$$

## Step 1: everyone starts at a coin flip

Before the first tree the model knows nothing, and it says so in log-odds:

$$
\mathbf{z}^{(0)} = \mathbf{0}_{n \times 1}
$$

Log-odds of zero means even odds, the balanced-prior assumption. To get probabilities,
apply the sigmoid to every entry:

$$
\mathbf{p}^{(0)} = \sigma\left(\mathbf{z}^{(0)}\right) = \frac{1}{1 + e^{-\mathbf{z}^{(0)}}} = \begin{bmatrix} 0.5 \\ 0.5 \\ \vdots \\ 0.5 \end{bmatrix}_{n \times 1}
$$

If the classes are far from balanced, a better start is the log-odds of the base rate,
$$z_0 = \ln\left(\frac{\bar{y}}{1 - \bar{y}}\right)$$, copied into every row. That's what
`base_score` controls (XGBoost takes it as a probability, so `base_score` $$= \bar{y}$$
gives this $$z_0$$). Nothing below changes except the starting vector. It just saves the
first few trees from spending themselves on learning the base rate.

## Step 2A: a compass and a road report for every row

Everything from here repeats once per tree, for $$t = 1, 2, \dots, T$$. Each round reads
the previous round's probabilities $$\mathbf{p}^{(t-1)}$$ and ends by producing new ones.

Differentiate the loss with respect to the raw scores. Row $$i$$'s loss depends on
$$z_i$$ only through $$p_i = \sigma(z_i)$$, and the sigmoid's own derivative,
$$\sigma(z)\left(1 - \sigma(z)\right)$$, cancels against the logs. Stacking all $$n$$ rows:

$$
\mathbf{g}^{(t)} = \nabla_{\mathbf{z}} \mathcal{L}(\mathbf{z}^{(t-1)}) = \mathbf{p}^{(t-1)} - \mathbf{y} \in \mathbb{R}^{n \times 1}
$$

$$
\mathbf{h}^{(t)} = \mathbf{p}^{(t-1)} \odot \left(\mathbf{1}_n - \mathbf{p}^{(t-1)}\right) \in \mathbb{R}^{n \times 1}
$$

where $$\odot$$ multiplies entry by entry.

The gradient is the compass. Each $$g_i = p_i - y_i$$ is a signed error: positive when
the model is too high on a negative row, negative when it's too low on a positive one.
Its sign says which way to push $$z_i$$, and its size says how wrong the model is.

The Hessian is the road condition. Each $$h_i = p_i(1 - p_i)$$ is the curvature of row
$$i$$'s loss, and it has a shape worth knowing: largest, 0.25, at $$p_i = 0.5$$, and
falling towards zero as the model grows confident in either direction. Newton's method
divides the gradient by the curvature, so a sharp bend gets a short step and a flat
stretch gets a long one.

### Why the Hessian is a vector

I wrote $$\mathbf{h}^{(t)}$$ as a vector, but the Hessian of a function of $$n$$
variables is an $$n \times n$$ matrix. It is the Jacobian of the gradient: every
$$\partial g_i / \partial z_j$$, laid out in a grid.

$$
\mathbf{H}^{(t)} = \mathbf{J}_{\mathbf{z}}\left(\mathbf{g}^{(t)}\right) = \text{diag}\left(\mathbf{h}^{(t)}\right) \in \mathbb{R}^{n \times n}
$$

The loss is a sum of per-row terms, and row $$i$$'s term depends on $$z_i$$ and nothing
else. So $$g_i = p_i - y_i$$ depends only on $$z_i$$ too. Nudge any other row's score
and $$g_i$$ doesn't move:

$$
\frac{\partial g_i}{\partial z_j} = 0 \quad (i \ne j), \qquad \frac{\partial g_i}{\partial z_i} = p_i (1 - p_i) = h_i
$$

Every off-diagonal entry is zero. Of the $$n^2$$ entries, only $$n$$ can be non-zero, and
the vector $$\mathbf{h}^{(t)}$$ stores exactly those. Nothing about this is special to
log-loss. Any loss that is a sum over rows gives a diagonal Hessian in $$\mathbf{z}$$.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-xgb-hessian.html %}</div>
  <figcaption>The same loss differentiated two ways. Logistic regression's weights tie every row to every other; XGBoost's raw scores never do.</figcaption>
</figure>

What surprised me is that the diagonal is there in logistic regression too. Its scores
are $$\mathbf{z} = \mathbf{X}^T \mathbf{w}$$ (samples are columns here, so this is $$\mathbf{X}^T \mathbf{w}$$, not $$\mathbf{X}\mathbf{w}$$), and the chain rule wraps the very same
$$\text{diag}(\mathbf{h})$$ in $$\mathbf{X}$$ on both sides:

$$
\mathbf{H}_{\mathbf{w}} = \mathbf{X} \, \text{diag}(\mathbf{h}) \, \mathbf{X}^T \in \mathbb{R}^{p \times p}
$$

with $$p = m$$ weights (one more if the intercept is a row of ones in $$\mathbf{X}$$).
Here $$p$$ is a count of weights, not a probability.
Every weight touches every row, so $$\mathbf{X}$$ folds the diagonal back into a dense
matrix, and each Newton step for logistic regression is a real $$p \times p$$ solve.
XGBoost never multiplies by $$\mathbf{X}$$. A tree decides which rows share a step, and
the diagonal survives.

## Step 2B: growing a tree on two running sums

Now build tree $$t$$. It starts as one node holding every sample and grows level by
level, for depth $$d = 0, 1, \dots, D_{\max} - 1$$.

Call the samples in the active node $$(d, j)$$, the $$j$$-th node at depth $$d$$, the
index set $$I_{d,j} \subseteq \{1, \dots, n\}$$. The root holds everyone:
$$I_{0,1} = \{1, \dots, n\}$$. From here on the node never needs the vectors again. It
needs two sums:

$$
G_{d,j} = \sum_{i \in I_{d,j}} g_i^{(t)}, \qquad H_{d,j} = \sum_{i \in I_{d,j}} h_i^{(t)}
$$

$$G$$ is the node's total push, and $$H$$ its total curvature. Since each row adds at
most 0.25 to $$H$$, it reads as an uncertainty-weighted head count, which is why XGBoost
calls its lower limit `min_child_weight`.

**Stopping check.** If $$d = D_{\max}$$, the node is a terminal leaf. It's also a leaf if
no split could leave both children with at least `min_child_weight` of Hessian.

**Split search.** Otherwise, try every feature $$k \in \{1, \dots, m\}$$ and every
candidate threshold $$\tau$$ on it, and divide the node's samples in two:

$$
I_L(k, \tau) = \{i \in I_{d,j} \mid X_{k,i} \le \tau\}, \qquad I_R(k, \tau) = \{i \in I_{d,j} \mid X_{k,i} > \tau\}
$$

Only the left side needs summing. The right side is whatever is left over:

$$
G_L = \sum_{i \in I_L} g_i^{(t)}, \quad H_L = \sum_{i \in I_L} h_i^{(t)}, \qquad G_R = G_{d,j} - G_L, \quad H_R = H_{d,j} - H_L
$$

That subtraction is why a sweep along one sorted feature costs a single pass: each step
of the threshold only moves samples from the right side to the left. Then score the candidate:

$$
\text{Gain}(k, \tau) = \frac{1}{2} \left[ \frac{G_L^2}{H_L + \lambda} + \frac{G_R^2}{H_R + \lambda} - \frac{G_{d,j}^2}{H_{d,j} + \lambda} \right] - \gamma
$$

Each $$\frac{1}{2} \frac{G^2}{H + \lambda}$$ is how much loss a group of rows can remove by
taking its own best step (Step 2C derives it). So Gain is what the two children can
remove separately, minus what the parent could remove on its own, minus a flat fee of
$$\gamma$$ for the extra leaf. Keep the best candidate:

$$
(k^*, \tau^*) = \arg\max_{k, \tau} \, \text{Gain}(k, \tau)
$$

and put it through the gate:

- If $$\text{Gain}(k^*, \tau^*) \le 0$$, no split pays for itself, and the node becomes
  a terminal leaf.
- If $$\text{Gain}(k^*, \tau^*) > 0$$, split it into two children at depth $$d + 1$$ and
  run the same search on each.

### Greedy on purpose, priced on purpose

Two different kinds of optimisation are tangled up in this step, and they behave
nothing alike.

The **structure** (which feature, which threshold, how deep) is a discrete choice. The
space of trees is combinatorial and non-convex: there's no gradient to follow, and no
promise that the best first split leads to the best tree. So XGBoost doesn't try to
find the best tree. It takes the best split it can see right now and never revisits it.
That's all "greedy" means here, and it's why Gain is scored one node at a time.

The **penalties** play a different role: they act like Lagrange multipliers. A
constrained version of the problem would say "keep the leaf weights small" and "use no
more than so many leaves". The penalised objective drops the hard limits and charges a
price instead: $$\lambda$$ per unit of squared leaf weight, $$\gamma$$ per leaf. Raise a
price and the model buys less of that thing.

## Step 2C: the leaf weights are one Newton step

Once no node can split, the tree has $$L_t$$ terminal leaves, which divide the rows into
disjoint sets $$I_1, \dots, I_{L_t}$$. Every sample in leaf $$l$$ gets the same output,
$$w_l$$, so all that's left to choose is the vector $$\mathbf{w}^{(t)} \in \mathbb{R}^{L_t}$$.

Expand the loss to second order around $$\mathbf{z}^{(t-1)}$$, add the penalties, and
group the rows by leaf. With the structure frozen, the $$\gamma L_t$$ term is a
constant and drops out. What remains is a quadratic in the leaf weights:

$$
\min_{\mathbf{w}^{(t)} \in \mathbb{R}^{L_t}} \; \tilde{\mathcal{L}}^{(t)}(\mathbf{w}^{(t)}) = \mathbf{G}^{(t)T} \mathbf{w}^{(t)} + \frac{1}{2} \mathbf{w}^{(t)T}\left(\mathbf{H}_{\text{leaf}}^{(t)} + \lambda \mathbf{I}_{L_t}\right)\mathbf{w}^{(t)}
$$

Here $$\mathbf{G}^{(t)} = [G_1, \dots, G_{L_t}]^T$$ stacks each leaf's gradient sum, and
$$\mathbf{H}_{\text{leaf}}^{(t)} = \text{diag}(H_1, \dots, H_{L_t})$$ holds its curvature
sums. Every $$H_l > 0$$ and $$\lambda > 0$$, so the matrix in the middle is positive
definite and the problem is **strictly convex**: one minimum, and nowhere else to get
stuck. On a quadratic, Newton's method doesn't approach the minimum, it lands on it in
one step:

$$
\mathbf{w}^{(t)*} = -\left(\mathbf{H}_{\text{leaf}}^{(t)} + \lambda \mathbf{I}_{L_t}\right)^{-1} \mathbf{G}^{(t)} \implies w_l^{(t)} = -\frac{G_l}{H_l + \lambda}
$$

The matrix is diagonal, so its inverse is one reciprocal per entry. That's the whole
payoff of Step 2A: a Newton step with nothing to invert. Put $$w_l$$ back into the
objective and leaf $$l$$ removes $$\frac{1}{2} \frac{G_l^2}{H_l + \lambda}$$ of loss,
which is exactly the term that Gain compares.

$$\lambda$$ earns its place here. Without a tree, each row could take its own Newton step,
$$-g_i / h_i$$, and for a confidently wrong row that's enormous. Take $$p_i = 0.99$$ with
$$y_i = 0$$: $$g_i = 0.99$$, $$h_i \approx 0.0099$$, and the step is about $$-100$$ in
log-odds. The tree makes rows share a step, so their $$G$$ and $$H$$ pool, and
$$\lambda$$ pads the denominator so that a leaf of a few confident rows can't take a wild
one. A maximally unsure row adds $$h = 0.25$$, so $$\lambda = 1$$ behaves like four
phantom rows with zero gradient sitting in every leaf.

### From leaf weights to one number per row

Tree $$t$$'s output for a row is the weight of the leaf that row landed in. In matrix
form that lookup is a product with the **routing matrix**
$$\mathbf{M}^{(t)} \in \{0, 1\}^{n \times L_t}$$, where $$M_{il} = 1$$ if sample $$i$$
landed in leaf $$l$$ and $$0$$ otherwise:

$$
\mathbf{f}_t(\mathbf{X}) = \mathbf{M}^{(t)} \mathbf{w}^{(t)} \in \mathbb{R}^{n \times 1}
$$

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-xgb-routing.html %}</div>
  <figcaption>Four samples, three leaves, round one. Each row of M is one-hot, so the product copies a leaf's weight into every row that landed there.</figcaption>
</figure>

The numbers in the sketch are a real round one. Every $$p_i = 0.5$$, so
$$g_i = 0.5 - y_i$$ and $$h_i = 0.25$$. Leaf 3 holds samples 2 and 4, both positive, so
$$G_3 = -1$$, $$H_3 = 0.5$$, and with $$\lambda = 1$$ its weight is
$$-(-1)/(0.5 + 1) \approx +0.67$$.

The same matrix also explains where $$\mathbf{G}^{(t)}$$ and
$$\mathbf{H}_{\text{leaf}}^{(t)}$$ came from. Put $$\mathbf{f}_t = \mathbf{M}^{(t)}
\mathbf{w}^{(t)}$$ into the second-order terms of the loss,
$$\mathbf{g}^{(t)T} \mathbf{f}_t + \frac{1}{2} \mathbf{f}_t^T \, \text{diag}(\mathbf{h}^{(t)}) \, \mathbf{f}_t$$,
and read off:

$$
\mathbf{G}^{(t)} = \mathbf{M}^{(t)T} \mathbf{g}^{(t)}, \qquad \mathbf{H}_{\text{leaf}}^{(t)} = \mathbf{M}^{(t)T} \, \text{diag}\left(\mathbf{h}^{(t)}\right) \mathbf{M}^{(t)}
$$

$$\mathbf{M}^T$$ adds rows up into leaves. And because no row sits in two leaves, the
$$L_t \times L_t$$ product $$\mathbf{M}^T \text{diag}(\mathbf{h}) \mathbf{M}$$ is diagonal
too. It's the same sandwich as logistic regression's
$$\mathbf{X} \, \text{diag}(\mathbf{h}) \, \mathbf{X}^T$$, but a one-hot $$\mathbf{M}$$
can't mix rows together, so the diagonal makes it from rows to leaves intact.

## Step 2D: take only part of the step

$$
\mathbf{z}^{(t)} = \mathbf{z}^{(t-1)} + \eta \, \mathbf{f}_t(\mathbf{X})
$$

$$
\mathbf{p}^{(t)} = \sigma\left(\mathbf{z}^{(t)}\right) = \frac{1}{1 + e^{-\mathbf{z}^{(t)}}}
$$

The tree worked out the full Newton step for its leaves, and $$\eta$$ takes only a
fraction of it. That's deliberate. The step is only optimal for a quadratic
approximation of the loss, around today's scores, through one greedily chosen tree.
Taking part of it leaves room for later trees to correct this one. With
$$\eta = 0.3$$, sample 2 from the sketch moves from log-odds $$0$$ to $$0.2$$, and its
probability from $$0.5$$ to about $$0.55$$.

Then $$t \leftarrow t + 1$$, and back to Step 2A with fresh gradients from
$$\mathbf{p}^{(t)}$$, until $$t = T$$.

## Step 3: prediction is a sum of lookups

After $$T$$ rounds, the model is $$T$$ trees, each a set of split rules plus a leaf-weight
vector $$\mathbf{w}^{(t)}$$. For new data $$\mathbf{X}_{\text{test}} \in
\mathbb{R}^{m \times n_{\text{test}}}$$, send every test sample down every tree. That
builds a new routing matrix per tree,
$$\mathbf{M}_{\text{test}}^{(t)} \in \{0, 1\}^{n_{\text{test}} \times L_t}$$, while the
leaf weights stay exactly as they were trained.

**Final log-odds.** Start from the base score and add up every tree's shrunken lookup:

$$
\mathbf{z}_{\text{test}}^{(T)} = \mathbf{z}_{\text{test}}^{(0)} + \eta \sum_{t=1}^{T} \mathbf{f}_t(\mathbf{X}_{\text{test}}) = \mathbf{z}_{\text{test}}^{(0)} + \eta \sum_{t=1}^{T} \mathbf{M}_{\text{test}}^{(t)} \mathbf{w}^{(t)}
$$

Here $$\mathbf{z}_{\text{test}}^{(0)} = z_0 \mathbf{1}_{n_{\text{test}}}$$ is the starting
log-odds in every row. It vanishes when $$z_0 = 0$$, but I keep it in the formula so a
non-zero `base_score` has somewhere to go.

**Final class-1 probabilities.**

$$
\mathbf{p}_{\text{test}}^{(T)} = \sigma\left(\mathbf{z}_{\text{test}}^{(T)}\right) = \frac{1}{1 + e^{-\mathbf{z}_{\text{test}}^{(T)}}}
$$

**Final labels.**

$$
\hat{\mathbf{y}}_{\text{test}} = \mathbb{I}\left(\mathbf{p}_{\text{test}}^{(T)} \ge 0.50\right) \in \{0, 1\}^{n_{\text{test}} \times 1}
$$

Two small things fall out of this. The sigmoid only ever increases, so
$$p \ge 0.5$$ exactly when $$z \ge 0$$, and the labels don't need the sigmoid at all.
And 0.5 is only the right cut-off when both kinds of mistake cost the same; the
probabilities are the real output.

Notice what is missing at prediction time: no gradients, no Hessians, no $$\lambda$$.
They shaped the weights during training. Prediction is lookups and a sum.

## What the knobs were all along

Written out like this, each hyperparameter I'd been tuning by folklore has a precise
address:

- `eta` is the fraction of each Newton step actually taken (Step 2D).
- `max_depth` is where the inner loop stops (Step 2B).
- `lambda` is curvature padding, the $$+\lambda$$ in every leaf's denominator (Step 2C).
- `gamma` is the fee a split has to clear before Gain counts as positive (Step 2B).
- `min_child_weight` is the least $$H$$ a child may hold: a minimum
  uncertainty-weighted head count (Step 2B).

## Where the big three concepts live

| Concept | Where it lives | What it does there |
|---|---|---|
| Jacobian | Step 2A | $$\mathbf{H}^{(t)} = \mathbf{J}_{\mathbf{z}}(\mathbf{g}^{(t)})$$ is diagonal because row $$i$$'s loss sees only $$z_i$$, so an $$n \times n$$ Hessian is stored as the vector $$\mathbf{h}^{(t)}$$ |
| Lagrange multipliers | Steps 2B and 2C | $$\lambda$$ prices leaf-weight size (the $$+\lambda$$ in every denominator); $$\gamma$$ prices each extra leaf (the $$-\gamma$$ in Gain) |
| Convex optimisation | Step 2C | with the tree frozen, the leaf objective is a strictly convex quadratic, so one Newton step, $$w_l = -G_l / (H_l + \lambda)$$, lands exactly on its minimum |

The only genuinely hard part of XGBoost is choosing the shape of each tree, and it's
hard because it's discrete. Everything around that choice is calculus you could check
on a napkin, and it stays napkin-sized for one reason: a loss that is a sum over rows
has a Hessian with nothing off the diagonal. The version of XGBoost I had in my head
before was a list of knobs. The version I have now is a vector of scores, two vectors
of derivatives, a tree that decides who shares a step, and a division.
