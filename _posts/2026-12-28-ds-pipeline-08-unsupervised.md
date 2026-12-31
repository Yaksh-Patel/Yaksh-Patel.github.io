---
title: "Part 8: Unsupervised, from groups nobody labelled to odd trips"
date: 2026-12-28
categories: [ml-systems]
tags: [data-science-pipeline, clustering, anomaly-detection, dimensionality-reduction]
series: ds-pipeline
part: 8
series_child: true
read_time: 31
math: true
excerpt: "Clustering, dimensionality reduction and anomaly detection on real taxi data, and how to tell whether the answer is any good when there are no labels."
---

This is the unsupervised track of the pipeline: what you do when there is no target
column. You arrive with clean data ([Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/' | relative_url }})),
checked and preprocessed ([Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/' | relative_url }})),
with some idea of what makes a good feature ([Part 5]({{ '/blog/2026/12/28/ds-pipeline-05-features/' | relative_url }})).
You leave with one of three things: groups somebody can use, a smaller set of columns, or
a ranked list of odd rows, each with evidence that it means something. If your data has a
target, read the [regression]({{ '/blog/2026/12/28/ds-pipeline-06-regression/' | relative_url }}) or
[classification]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) track instead. You don't need either to follow this one.

**Jump to:** [Groups](#choosing-the-number-of-groups) · [Fewer columns](#fewer-columns-pca-svd-and-nmf) · [Odd rows](#finding-odd-rows)

<aside class="in-short" aria-label="In short" markdown="1">

**In short** (zones and trips, January to March 2024, checked on April)

- I kept five groups of pickup zones. The separation is weak, silhouette 0.30, but five is the most stable choice, 0.75. [Choosing the number of groups](#choosing-the-number-of-groups)
- Two components hold 82% of the variance in 24 hourly columns. [Fewer columns](#fewer-columns-pca-svd-and-nmf)
- In April, 112 of 118 zones kept their group. [Putting it into production](#putting-it-into-production)
- For planted errors, Isolation Forest went from an average precision of 0.06 to 0.25 with better features. The best detector, a one-class SVM, reached 0.55. [Scoring a detector](#scoring-a-detector-with-almost-no-labels)
- With nothing planted, 154 of the 200 oddest trips had a fare under USD 3, a real data problem. [What turned up on its own](#what-turned-up-on-its-own)

</aside>

<details class="toc" markdown="1">
<summary>On this page</summary>

* toc
{:toc}

</details>

## The question comes first

Supervised learning has a target, and a score that says how close you got.
**Unsupervised learning** has neither. It describes the shape of the data you give it, and
it will always give an answer, including when there is nothing to find. So the discipline
moves to two places: asking a precise question before you start, and collecting evidence
afterwards.

| You want | What comes out | Taxi example in this post |
|---|---|---|
| Groups of similar rows (**clustering**) | a group label per row | pickup zones that are busy at the same hours |
| Fewer columns (**dimensionality reduction**) | a few new columns, or a map | 24 hourly shares squeezed into 2 or 3 numbers |
| Rows that don't belong (**anomaly detection**) | an oddness score per row | trips whose miles, minutes and fare don't fit together |
| Things that occur together (**association rules**) | pairs with a strength | pickup and drop-off zones linked more than chance |

With no labels, "did it work?" splits into five checks. I use all of them below.

1. **Internal:** are the groups tight and separate? (silhouette and friends)
2. **Stability:** do you get the same groups from slightly different data?
3. **External:** do the groups differ on something the algorithm never saw?
4. **Human:** can someone who knows the domain name them, and find the borderline cases sensible?
5. **Use:** does a decision change? If every group gets the same treatment, you didn't need groups.

The last one deserves an answer before any code. Mine for the zones: a fleet planner wants
a handful of shift patterns instead of 118 separate ones. That tells me what "similar"
should mean (busy at the same hours) and roughly how many groups are useful (three to
eight; nobody runs forty shift patterns).

## Build one row per thing you are grouping

The rows of the raw data are trips. The things I want to group are **zones**, so the first
job is a table with one row per zone. This is where most of the quality of a clustering is
decided.

I use every raw yellow taxi trip from January to March 2024 (the training months), with
the cleaning rules from Part 3, not the 100,000-trip monthly samples. Profiles are
averages, and quiet zones need every trip they can get.

```python
import duckdb
import numpy as np
import pandas as pd
from taxi.data import RAW, SEED, TRAIN, VALID

HOURS = [f"h{h:02d}" for h in range(24)]

def zone_table(months):
    parts = " UNION ALL ".join(
        f"""SELECT PULocationID AS zone, tpep_pickup_datetime AS t, trip_distance AS miles,
                   date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60.0 AS minutes
            FROM read_parquet('{RAW}/yellow_tripdata_{m}.parquet')
            WHERE strftime(tpep_pickup_datetime, '%Y-%m') = '{m}'
              AND trip_distance > 0 AND trip_distance < 100
              AND fare_amount > 0 AND total_amount > 0""" for m in months)
    shares = ", ".join(f"avg((hour(t) = {h})::int) AS h{h:02d}" for h in range(24))
    return duckdb.sql(f"""
        SELECT zone, count(*) AS trips, {shares},
               avg((isodow(t) >= 6)::int) AS weekend_share,
               median(minutes) AS median_min, median(miles) AS median_miles
        FROM ({parts}) WHERE minutes BETWEEN 1 AND 180 AND zone NOT IN (264, 265)
        GROUP BY zone ORDER BY zone""").df().set_index("zone")

every = zone_table(TRAIN)
zones = every[every.trips >= 1000].copy()
```

Three decisions are hiding in there.

**Shares, not counts.** Each hourly column is the fraction of that zone's pickups in that
hour. With counts, the algorithm would sort zones by size, which I could have done with
`ORDER BY`.

**A minimum number of trips.** 9.15 million trips touch 259 zones, but the median zone has
only 789 of them in three months. A share estimated from few trips is mostly noise: with
$$n$$ trips and a true share $$p$$, its standard error is $$\sqrt{p(1-p)/n}$$. At 1,000 trips
a 5% share is good to about 0.7 points either way; at 50 trips it is 3 points, and the zone
would be grouped by luck. Keeping zones with at least 1,000 trips leaves **118 zones and
99.5% of all trips**. The other 141 are "not enough data", which is an honest group of its own.

**Some columns are held back.** Weekend share, typical duration, typical distance and
volume stay out of the clustering. I will use them later as a check that the groups mean
something. Zones 264 and 265 ("unknown" and "outside the city") are dropped, since they
aren't places.

## Prepare it: scale, skew, distance

Almost every method here runs on a **distance**: one number for how different two rows
are. Whatever dominates the distance decides the result, silently.

**Scale.** Euclidean distance adds up squared differences, so a column measured in
thousands drowns one measured in fractions. I ran k-means (explained below) on
four unscaled columns: weekend share, median minutes, median miles and trip count. The
result was *identical* to clustering on trip count alone. The other three columns might as
well not have been there. Use `StandardScaler` (subtract the mean, divide by the standard
deviation) when columns have different units, or `RobustScaler` (median and
interquartile range) when there are outliers.

Scaling is also a statement about importance: after it, every column has an equal vote. When
the columns share a unit, as my 24 shares do, equal votes may be wrong, because it inflates
hours where nothing much happens.

**Skew.** One zone with 441,000 trips and many with 2,000 will make long-tailed columns act
like outlier detectors. Take logs of volumes, amounts and durations first. For shares and
counts I like the square root: the Euclidean distance between square-rooted shares is
(up to a constant) the *Hellinger distance*, a standard way to compare two distributions,
and it stops the biggest hours from dominating.

```python
X = np.sqrt(zones[HOURS].to_numpy())
```

**Correlated columns.** Two columns saying the same thing give that thing two votes. Drop
one, combine them, or run PCA first (below).

**Which distance?**

| Distance | Measures | Use it for |
|---|---|---|
| Euclidean | straight line | scaled numeric columns; what k-means assumes |
| Manhattan | sum of absolute gaps | many columns, some outliers |
| Cosine | angle, ignoring size | text and embeddings (lists of numbers a model gives to text or images) |
| Correlation | shape, ignoring level and scale | time series and profiles |
| Jaccard | overlap of two sets | yes/no columns, baskets |
| Gower | average gap per column, each on 0 to 1 | mixed numbers and categories |

**Mixed types.** Euclidean distance on one-hot categories is crude. *Gower distance* scores
each column on 0 to 1 (absolute difference over the range for numbers, 0 or 1 for
"same category or not") and averages. It's a few lines:

```python
def gower(d):
    total = np.zeros((len(d), len(d)))
    for c in d:
        v = d[c].to_numpy()
        if pd.api.types.is_numeric_dtype(d[c]):
            total += np.abs(v[:, None] - v[None, :]) / (v.max() - v.min())
        else:
            total += v[:, None] != v[None, :]
    return total / d.shape[1]
```

It has a trap. I ran it on weekend share, duration, distance and borough, and the groups
matched borough almost exactly (0.97 on a scale where 1 is identical). A category is
always all-or-nothing, while numeric gaps are usually small, so one category outvoted
three numbers. Weight the columns down if that isn't what you want. Gower also needs all
pairs of rows, so it stops being practical past a few tens of thousands.

How much do these choices matter? Same zones, same algorithm, five groups, compared with
the version I kept using the **adjusted Rand index** (ARI: how often two groupings agree
about pairs of rows, corrected so that 1 is identical and 0 is chance):

| Preparation | ARI with my version | Group sizes |
|---|---:|---|
| Square-root shares (kept) | 1.00 | 33, 30, 27, 16, 12 |
| Square-root shares, reduced to 3 PCA columns | 0.90 | 31, 30, 29, 16, 12 |
| Raw shares | 0.80 | 33, 29, 28, 19, 9 |
| Standardised shares | 0.71 | 35, 29, 29, 16, 9 |
| Raw hourly counts | 0.06 | 82, 17, 11, 5, 3 |

Reasonable variations give similar groups. Counts instead of shares gives a different
answer to a different question.

## k-means, and what it assumes

**k-means** puts $$k$$ centres in the data, assigns each row to its nearest centre, moves
each centre to the mean of its rows, and repeats until nothing changes. It minimises the
**inertia**, the total squared distance from rows to their centres:

$$
\text{inertia} = \sum_{j=1}^{k} \sum_{i \in C_j} \lVert \mathbf{x}_i - \boldsymbol{\mu}_j \rVert^2
$$

where $$C_j$$ is group $$j$$ and $$\boldsymbol{\mu}_j$$ its mean. Reading the formula tells
you the assumptions:

- **Round groups.** Distance counts the same in every direction, so long or curved groups get cut.
- **Similar spread and size.** A border sits halfway between two centres, so a wide group loses its edge to a tight neighbour.
- **Scaled numeric columns.** It needs means, and squared distances.
- **Few outliers.** Squaring gives a far point a strong pull on its centre.
- **Everyone belongs somewhere.** There is no "none of the above".
- **You choose $$k$$.**

Each step can only lower the inertia, but it can settle in a poor arrangement. The usual
start, **k-means++**, picks initial centres that are far apart, and you should still run
several. On the zones I tried 200 single starts of each kind: 58.5% of k-means++ starts and
46% of purely random ones came within 1% of the best inertia, and the worst of either was
about 25% higher. scikit-learn runs only **one** k-means++ start by default, so set
`n_init` yourself.

```python
from sklearn.cluster import KMeans

km = KMeans(n_clusters=5, n_init=20, random_state=SEED).fit(X)
```

`MiniBatchKMeans` updates centres from small random batches. Use it for hundreds of
thousands of rows or more; on 118 rows it has no purpose. There is a walk-through of
the steps in [ML Atlas: k-Means, Step by Step](https://yaksh-patel.github.io/ml-guide/#kmeansflow).

## The other clustering families

| Algorithm | Idea, and what you choose | Shapes it can find |
|---|---|---|
| k-means | nearest centre; you choose $$k$$ | round, similar size |
| Gaussian mixture (GMM) | overlapping bell-shaped clouds; $$k$$ and the covariance type | stretched ellipses |
| Hierarchical | merge the closest pair, repeat; the linkage and where to cut | depends on the linkage |
| DBSCAN | connect points in dense areas; a radius and a minimum number of neighbours | any |
| HDBSCAN | DBSCAN over every radius; a minimum group size | any, with varying density |
| Spectral | cut a graph of neighbours; $$k$$ and the number of neighbours | curved, connected |

Only DBSCAN and HDBSCAN can label a row as noise and leave it out of every group. A
Gaussian mixture has no noise label, but it gives each row a probability for each group.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds08-shapes.html %}</div>
  <figcaption>Made-up points where the right answer is known. No algorithm wins every row: each one finds the shape it assumes.</figcaption>
</figure>

**Gaussian mixture.** Each group is a bell-shaped cloud with its own centre, size and tilt,
and each row gets a probability of belonging to each. That is useful when rows really are
in between. Choose the number of clouds with the **BIC** (Bayesian information criterion,
lower is better), which charges for every parameter:

$$
\text{BIC} = p \ln n - 2 \ln \hat{L}
$$

with $$p$$ parameters, $$n$$ rows and $$\hat{L}$$ the likelihood of the fitted model. The
parameter count matters: five fully flexible clouds in 24 columns need 1,624 parameters,
and I have 118 rows. So I fitted mixtures on the first four PCA columns.

**Hierarchical.** Start with every row alone and keep merging the two closest groups. The
**dendrogram** is the tree of merges; cutting it at a height gives groups. "Closest" is the
**linkage**: *single* (nearest members) chains everything into one long group, *complete*
(farthest members) likes compact groups, *average* sits in between, and *Ward* (smallest rise in
inertia) behaves much like k-means. Ward is my first choice for a few hundred rows and an audience
who will ask why two things were grouped. Memory grows with the square of the rows, so
it doesn't suit large data.

**DBSCAN and HDBSCAN.** A point with enough neighbours within a radius `eps` is a core
point; connected core points form a group; the rest is noise. DBSCAN uses one radius for
the whole dataset, so it struggles when some groups are dense and others sparse. HDBSCAN scans all
the radii and keeps the groups that last. You then choose `min_cluster_size`, which is easier
to reason about: the smallest group you would act on. Both weaken in many columns,
where distances become alike, so reduce first.

**Spectral.** Connect each row to its neighbours and cut the graph where it is thin. Good
for curved shapes, slow beyond some thousands of rows.

## Choosing the number of groups

There is rarely a true $$k$$. There are values that the data supports and values you can use. I compute four curves.

**The elbow.** Plot inertia against $$k$$ and look for a bend. Inertia always falls as
$$k$$ grows, and real data often has no clear bend. Here it slides from 5.80 at two groups
to 2.68 at five and 1.82 at ten, with nothing I would call an elbow.

**Silhouette.** For row $$i$$, let $$a_i$$ be its average distance to its own group and
$$b_i$$ its average distance to the nearest other group:

$$
s_i = \frac{b_i - a_i}{\max(a_i, b_i)}
$$

It runs from −1 (closer to another group) through 0 (on a border) to 1 (deep inside).
Average it over rows to score a clustering.

**Gap statistic.** Compare your log inertia with what you'd get on structureless data,
drawn uniformly from the same box. Take the smallest $$k$$ whose gap is within one standard
error of the next:

$$
\text{Gap}(k) = \mathbb{E}\left[\ln W_k^{\text{uniform}}\right] - \ln W_k
$$

$$
\text{Gap}(k) \ge \text{Gap}(k+1) - s_{k+1}
$$

Here $$W_k$$ is the inertia with $$k$$ groups and $$s_{k+1}$$ the standard error from the simulated
sets. Unlike the others, it can answer "one", meaning no groups.

**Stability.** Resample the rows with replacement (a **bootstrap** sample), cluster the resample, use it to label
every original row, and compare with the original grouping by ARI. Repeat and average. If the
groups move when a few zones change, don't build a shift pattern on them.

```python
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score

def gap(X, k, refs=20):
    Z = PCA().fit_transform(X)  # a box aligned with the data
    rng = np.random.default_rng(SEED)
    own = np.log(KMeans(k, n_init=10, random_state=SEED).fit(Z).inertia_)
    ref = [np.log(KMeans(k, n_init=5, random_state=SEED)
                  .fit(rng.uniform(Z.min(0), Z.max(0), Z.shape)).inertia_) for _ in range(refs)]
    return np.mean(ref) - own, np.std(ref) * np.sqrt(1 + 1 / refs)

def stability(X, k, runs=100):
    rng = np.random.default_rng(SEED)
    full = KMeans(k, n_init=20, random_state=SEED).fit_predict(X)
    scores = []
    for r in range(runs):
        rows = rng.integers(0, len(X), len(X))
        again = KMeans(k, n_init=10, random_state=r).fit(X[rows]).predict(X)
        scores.append(adjusted_rand_score(full, again))
    return np.mean(scores)

for k in range(2, 11):
    m = KMeans(k, n_init=20, random_state=SEED).fit(X)
    print(k, m.inertia_, silhouette_score(X, m.labels_), gap(X, k), stability(X, k))
```

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds08-choose-k.html %}</div>
  <figcaption>Four checks on the same zones. They don't agree, and that is normal.</figcaption>
</figure>

| $$k$$ | Silhouette | Gap | Stability |
|---:|---:|---:|---:|
| 2 | 0.30 | 0.89 | 0.71 |
| 3 | **0.33** | 1.00 | 0.72 |
| 4 | 0.30 | 1.05 | 0.65 |
| **5** | 0.30 | **1.15** | **0.75** |
| 6 | 0.26 | 1.15 | 0.62 |
| 8 | 0.26 | 1.15 | 0.60 |
| 10 | 0.24 | 1.18 | 0.56 |

Stability is the average ARI over 100 bootstrap runs. Silhouette prefers three. The gap rule picks five, and five is also the most stable. Three
groups turn out to be nightlife, most of the city, and the rest; five splits the
city into evening and daytime, which matters to someone planning shifts. So I keep five.

Be honest about the strength of this. The silhouette is about 0.3 wherever you look, and a
common rule of thumb calls anything below 0.5 weak. The margin on stability (0.75 against 0.72) is small. These are useful cuts through a
continuum, and I would present them that way.

## Scoring a clustering

**Internal scores** use only the data and the labels.

| Score | Formula in words | Watch for |
|---|---|---|
| Inertia (low is good) | squared distance to own centre | always improves with $$k$$; compare only at equal $$k$$ and the same columns |
| Silhouette (near 1 is good) | nearest other group against own group | favours round groups; slow on many rows, so sample |
| Davies–Bouldin (near 0 is good) | average over groups of the worst (spread + spread) / centre distance | favours round groups |
| Calinski–Harabasz (high is good) | variance between groups over variance within, each per degree of freedom | no fixed scale; compare only on the same data |

**External scores** compare with labels you happen to have: a hand-labelled sample, an
older segmentation, or a category you suspect is related.

| Score | What it asks | Range |
|---|---|---|
| ARI | do the two groupings agree on pairs, beyond chance? | 1 identical, about 0 random |
| NMI (normalised mutual information) | how much does one label tell you about the other? | 0 to 1, not corrected for chance |
| Homogeneity, completeness, V-measure | is each group one class; is each class in one group; their harmonic mean | 0 to 1 |
| Purity | share of rows in their group's most common class | up to 1; rises with $$k$$ |

A real example: did I just rediscover the boroughs? Against borough, the five groups
score ARI 0.23, NMI and V-measure 0.32 (the two are the same with the usual averaging), and purity 0.75.
Purity sounds high until you notice that putting every zone in *one* group already scores
0.51, because half of these zones are in Manhattan. The groups are related to geography but
aren't a copy of it, which is what I hoped for. Low agreement with a label isn't a failure
unless that label was what you were looking for.

## Do the algorithms agree?

Same 118 zones. The mixtures use the first four PCA columns; the rest use all 24 hours. For the
density methods, ARI counts noise as one more group.

```python
from sklearn.cluster import DBSCAN, HDBSCAN, AgglomerativeClustering, SpectralClustering
from sklearn.mixture import GaussianMixture

P4 = PCA(4).fit_transform(X)
bic = {(cov, k): GaussianMixture(k, covariance_type=cov, n_init=10, random_state=SEED).fit(P4).bic(P4)
       for cov in ("full", "diag", "tied", "spherical") for k in range(1, 9)}
print(min(bic, key=bic.get))                        # ('diag', 3)

fifth = np.sort(np.linalg.norm(X[:, None] - X[None], axis=2), axis=1)[:, 5]
others = {
    "Ward": AgglomerativeClustering(5).fit_predict(X),
    "single": AgglomerativeClustering(5, linkage="single").fit_predict(X),
    "spectral": SpectralClustering(5, affinity="nearest_neighbors", random_state=SEED).fit_predict(X),
    "DBSCAN": DBSCAN(eps=np.median(fifth), min_samples=5).fit_predict(X),
    "HDBSCAN": HDBSCAN(min_cluster_size=5, copy=True).fit_predict(X),
}
print({n: adjusted_rand_score(km.labels_, l) for n, l in others.items()})
```

Every method was asked for five groups, except where the name says what it found.
"Largest" is the size of the biggest group, and ARI is agreement with k-means.

| Algorithm | Largest | Silhouette | ARI |
|---|---:|---:|---:|
| k-means | 33 | 0.30 | 1.00 |
| Spectral | 36 | 0.29 | 0.79 |
| Ward | 39 | 0.26 | 0.61 |
| GMM (BIC chose 3 groups) | 51 | 0.23 | 0.33 |
| Average linkage | 85 | 0.32 | 0.29 |
| Single linkage | 114 | 0.03 | 0.01 |
| DBSCAN (2 groups, 27 zones as noise) | 79 | 0.44 | 0.21 |
| HDBSCAN (2 groups, 29 zones as noise) | 77 | 0.45 | 0.19 |

Read this table with care, because the "best" silhouettes are misleading. Average linkage scores 0.32
by putting 85 zones in one group and peeling off a few extremes. The density methods score
highest, but only after setting aside 27 and 29 awkward zones as noise; their silhouette covers
the easy ones. Single linkage did its usual chaining: 114 zones in one group.

What the density methods *say* is more useful than their score. They see one large
connected mass and one separate dense group, which holds 12 of the 16 "morning commute" zones
below. Eight of the 12 nightlife zones are called noise: distinctive, but spread out. Ask
HDBSCAN for groups of at least ten instead of five and it calls every zone noise. That supports the earlier
reading: a gradient with thick ends, not five islands.

| Situation | Start with | Because |
|---|---|---|
| Numeric, scaled, you need $$k$$ groups for a plan | k-means | fast, easy to explain, assigns new rows |
| Rows are genuinely in between | GMM | gives probabilities |
| A few hundred rows, people will ask why | Ward, with the dendrogram | shows the merges |
| Odd shapes, noise, unknown number of groups | HDBSCAN | can leave rows out |
| Mixed categories and numbers | Gower with average linkage | a fair distance, with weights |
| Millions of rows | mini-batch k-means | cheap, constant memory |
| Text or images | embeddings, reduce, then k-means or HDBSCAN | distances on raw words or pixels mean little |

If two reasonable algorithms disagree completely, treat that as a finding about the data.

## Profile and name the groups

Now the human part. I order the groups by how much of their day is in the morning, then
describe each one.

```python
morning = zones[HOURS[6:12]].sum(axis=1)
order = morning.groupby(km.labels_).mean().sort_values().index
names = ["nightlife", "evening city", "daytime city",
         "mixed outer", "morning commute"]
name_of = dict(zip(order, names))
zones["group"] = [name_of[c] for c in km.labels_]
zones["night"] = zones[HOURS[22:] + HOURS[:5]].sum(axis=1)
zones["morning"] = morning
print(zones.groupby("group")[["night", "morning"]].mean())
print(zones.groupby("group")[["weekend_share", "median_min", "trips"]].median())
```

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds08-zones.html %}</div>
  <figcaption>Every zone on two axes, and the average day of each group. The colours touch: the arc is continuous.</figcaption>
</figure>

What the clustering saw, the hours:

| Group | Trips | Night | Morning |
|---|---:|---:|---:|
| Nightlife (12 zones) | 9.8% | 49% | 11% |
| Evening city (33) | 47.5% | 20% | 18% |
| Daytime city (27) | 41.4% | 8% | 29% |
| Mixed outer (30) | 0.9% | 17% | 34% |
| Morning commute (16) | 0.3% | 7% | 54% |

And two of the columns it never saw:

| Group | Weekend share | Typical minutes |
|---|---:|---:|
| Nightlife | 52% | 13 |
| Evening city | 30% | 13 |
| Daytime city | 26% | 11 |
| Mixed outer | 31% | 19 |
| Morning commute | 20% | 33 |

The busiest members help people recognise a group: East Village and West Village for nightlife,
Midtown Center and JFK Airport for evening city, the Upper East Side for daytime city, Stuy Town and Central
Harlem North for mixed outer, Crown Heights North and East New York for morning commute.

"Trips" is the group's share of all trips. Night is 10 pm to 5 am and morning 6 am to noon; both are group averages. Weekend share and minutes are medians over zones. Weekend days
were 28.6% of this period, so 52% is a lot and 20% is few.

**The held-back columns agree.** The groups were built from hours alone, yet they differ
strongly on weekend share, duration, distance and volume. A Kruskal–Wallis test (do several
groups come from the same distribution, using ranks) gives effect sizes of 0.45 to 0.59 on
a 0 to 1 scale. That is my best evidence that the groups carry information, because k-means
couldn't have arranged it. I quote effect sizes and not p-values. And never test the columns you
clustered on: the algorithm made those differ, so the test always passes.

**Some groups are firmer than others.** For each group I took the best overlap with any
group in each bootstrap run of the stability check, as a Jaccard score (shared zones over all zones in either).
Morning commute scores 0.96, nightlife 0.86, mixed outer 0.83, evening city 0.78 and daytime
city 0.72. Report this per group. The evening/daytime border is the soft one.

**Look at the border cases.** Three zones have a negative silhouette, meaning they sit closer
to another group: Washington Heights North, Two Bridges/Seward Park and Downtown
Brooklyn/MetroTech. Show such rows to whoever will use the groups before they find them.

**Check for boring explanations.** In the two outer groups, 28% and 25% of trips have
`payment_type` 0, against 6% to 7% in the two city groups. Those are the trips whose passenger
count and other fields are missing too, so they were recorded through a different route.
Part of what separates outer zones may be *how the trip was booked*, not when people travel. I'd say that out
loud in the write-up.

**Name them honestly.** A name is a claim. "Nightlife" and "morning commute" are guesses
about purpose; the data only shows hours. Keep the numbers beside the name, avoid names that
judge people, and never read a group's average as a fact about every member.

## Fewer columns: PCA, SVD and NMF

**Principal component analysis (PCA)** finds the direction along which the rows vary most,
then the next one at right angles to it, and so on. Each component is a weighted sum of the original columns;
the weights are its **loadings**.

```python
pca = PCA().fit(X)
print(pca.explained_variance_ratio_[:3].round(3))  # 0.528 0.292 0.055
print(pd.Series(pca.components_[0], HOURS).round(2))
```

Two components hold **82%** of the variance in 24 columns, and three hold 88%. The loadings make them
readable. The first contrasts late evening and midnight with 6 to 9 in the morning; the
second contrasts the hours before dawn with the afternoon. The sketch above is drawn on those two axes.

What PCA assumes: relationships are straight lines, variance is what matters, columns are
on comparable scales (standardise when units differ), and there are no wild outliers, since
one can own a component. The sign of a component is arbitrary. How many to keep?

- the **scree plot**, variance per component, until it flattens (here, after two or three);
- a variance target, such as 90%, when compressing for another model;
- downstream score, if there is one: treat it as a hyperparameter.

High variance and usefulness are different things. A small component may be the one that
predicts your target.

| Method | Use it when |
|---|---|
| PCA | dense numeric columns; compression, de-correlation, a first look |
| Truncated SVD | sparse data such as word counts; like PCA without centring, so zeros stay zeros |
| NMF (non-negative matrix factorisation) | counts or shares, where you want additive parts |
| Autoencoder | many rows, curved structure, images or signals; you can afford a neural network |
| t-SNE, UMAP | a picture |

**NMF** writes each row as a sum of non-negative parts, which often reads better than PCA's
pluses and minuses. Four parts on the raw hourly shares peak at 6 pm, 7 am, midnight and
3 pm, and rebuild the table with an 18% relative error. So a zone is
"so much evening, so much morning, so much night, so much afternoon", which may describe a
gradient better than five boxes do. An **autoencoder** is a neural network trained to
reproduce its input through a narrow middle layer; the middle layer is the compressed
version. With 118 rows it would only memorise. More in
[ML Atlas: Dimensionality Reduction](https://yaksh-patel.github.io/ml-guide/#dimred).

## t-SNE and UMAP: maps you can misread

**t-SNE** and **UMAP** place rows on a page so that close neighbours stay close. They're
excellent for exploring embeddings of text or images. They keep neighbourhoods by giving up
almost everything else, so there are things the picture can't tell you:

- **Size of a blob** means nothing. Dense and sparse groups are drawn alike.
- **Distance between blobs** means little.
- **Gaps** may be invented.
- **One picture is one setting.** Change the perplexity (t-SNE) or number of neighbours (UMAP), and the seed, before believing a shape.

To see the third point, I made 118 rows of pure random noise in 24 columns, with no groups at all, and
clustered it before and after mapping:

```python
from sklearn.manifold import TSNE

blob = np.random.default_rng(SEED).normal(size=(118, 24))
flat = TSNE(perplexity=5, init="pca", random_state=SEED).fit_transform(blob)
for D in (blob, flat):
    fits = [KMeans(k, n_init=10, random_state=SEED).fit(D) for k in range(2, 11)]
    print(max(silhouette_score(D, f.labels_) for f in fits))
```

| Best silhouette for $$k$$ from 2 to 10 | On the original columns | After t-SNE | After UMAP |
|---|---:|---:|---:|
| Pure noise | 0.05 | 0.39 | 0.45 |

Noise after a t-SNE map looks more clustered than my real zones do before one (0.30). So
never compute a cluster score on a t-SNE or UMAP picture, and be slow to cluster on one. If
you do cluster on UMAP output, which is common for text, use more than two dimensions and
check the groups against the original data.

For the zones, plain PCA was the better map. Ranking all pairs of zones by distance, the PCA picture
kept the order with a correlation of 0.96, against 0.80 to 0.83 for t-SNE and 0.74 to 0.85
for UMAP. When two components hold 82% of the variance, you don't need anything cleverer.

## Finding odd rows

**New question, new rows:** from here the rows are trips, not zones.

Now a different question, on trips. **Anomaly detection** scores how unusual each row is. The
moment also changes. These trips are *finished*, and I'm auditing the record, so distance, fare
and duration are all fair to use. (The supervised tracks predict at pickup, where using them would be
leakage.)

First say which kind of odd you mean:

- **point:** one value is extreme, such as a USD 680 fare;
- **contextual:** fine in general, odd here, such as 40 minutes for a route that takes 10;
- **collective:** each row is fine, the group isn't, such as fifty identical trips in a row.

The features should express the relationships you expect to hold. Logs turn "ten times too
big" into a fixed step, and the route's usual miles and minutes, learned from training
months, supply the context.

```python
from sklearn.preprocessing import RobustScaler
from taxi.data import splits
from taxi.features import ZonePairHistory

COLS = ["log_miles", "log_min", "log_fare", "miles_vs_route", "min_vs_route"]

def trip_features(d, route):
    d = route.transform(d)
    f = pd.DataFrame(index=d.index)
    f["log_miles"] = np.log(d.trip_distance.clip(lower=0.01))
    f["log_min"] = np.log(d.duration_min)
    f["log_fare"] = np.log(d.fare_amount.clip(lower=0.01))
    f["miles_vs_route"] = f.log_miles - np.log(d.pair_median_miles.clip(lower=0.1))
    f["min_vs_route"] = f.log_min - np.log(d.pair_median_min)
    return f

train, april, _ = splits()
route = ZonePairHistory().fit(train)
scale = RobustScaler().fit(trip_features(train, route)[COLS])
T = scale.transform(trip_features(train, route)[COLS])
```

The methods, from simplest up:

- **z-score and MAD.** Distance from the mean in standard deviations, one column at a time. Outliers
  inflate the standard deviation that is meant to catch them, so use the median and the MAD
  (median absolute deviation, times 1.4826 to match a standard deviation for bell-shaped data).
- **Mahalanobis distance.** Distance from the centre, allowing for spread and correlation:
  $$d(\mathbf{x}) = \sqrt{(\mathbf{x}-\boldsymbol{\mu})^T \boldsymbol{\Sigma}^{-1} (\mathbf{x}-\boldsymbol{\mu})}$$,
  with $$\boldsymbol{\Sigma}$$ the covariance matrix. Assumes one roughly elliptical cloud. A robust
  version (MCD) estimates the cloud from its most central rows.
- **Isolation Forest.** Split the data at random; odd rows get separated in few splits. Fast, few
  assumptions, handles many rows.
- **LOF (local outlier factor).** Compares a row's density with its neighbours' density. Finds rows
  that are odd for their area.
- **One-class SVM.** Draws a boundary around the bulk of the data. Sensitive to scaling and to its kernel
  width; slow on many rows, so I fitted it on 10,000.
- **Reconstruction error.** Compress with PCA or an autoencoder, rebuild, and score the
  difference. Rows that break the usual relationships rebuild badly.

<figure class="sketch sketch--wide">
  <div class="sketch-frame">{% include diagram-ds08-odd-trip.html %}</div>
  <figcaption>One real April trip. Neither its miles nor its minutes are extreme alone; the combination is.</figcaption>
</figure>

The trip in the sketch is one of 282 in the April sample that sit inside 2.5 standard deviations on both columns
and outside the 99.7% ellipse. No single-column rule at that width would see them.

## Scoring a detector with almost no labels

You rarely have labels for anomalies. There are three workable ways to judge one.

1. **Review the top.** Someone looks at the top $$m$$ rows and says useful or not. The share
   of useful ones is **precision@m**. Set $$m$$ to the number your team can check in a day.
2. **Plant errors.** Corrupt some rows in known ways and see whether they surface.
3. **Compare detectors.** Rows that several methods flag are a good place to begin reading.

I planted 500 errors in the 100,000 April trips, 125 of each of four kinds: miles times ten
(a slipped decimal), miles divided by ten, fare times ten, and 90 extra minutes (a meter left on).
Detectors were fitted on January to March.

```python
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score

rng = np.random.default_rng(SEED)
rows = rng.choice(april.index, 500, replace=False).reshape(4, 125)
dirty = april.copy()
dirty.loc[rows[0], "trip_distance"] *= 10
dirty.loc[rows[1], "trip_distance"] *= 0.1
dirty.loc[rows[2], "fare_amount"] *= 10
longer = dirty.loc[rows[3], "duration_min"] + 90
dirty.loc[rows[3], "duration_min"] = longer.clip(upper=180)
planted = dirty.index.isin(rows.ravel())

forest = IsolationForest(n_estimators=300, random_state=SEED, n_jobs=2).fit(T)
odd = -forest.score_samples(scale.transform(trip_features(dirty, route)[COLS]))
top = np.argsort(-odd)
print(average_precision_score(planted, odd))
print(planted[top[:500]].mean(), planted[top[:1000]].sum() / 500)
```

*Average precision* (AP) summarises precision over the whole ranking; random order would score 0.005 here.
In the table, "Top 500" is the share of the 500 highest-scored trips that are planted errors (precision@500),
and "Top 1,000" is the share of the 500 planted errors found among the 1,000 highest-scored (recall). The slower detectors were fitted on a random 10,000 to 30,000
training trips, the rest on all 300,000.

| Detector | AP | Top 500 | Top 1,000 |
|---|---:|---:|---:|
| Robust z (largest column) | 0.20 | 36% | 49% |
| Mahalanobis | 0.30 | 27% | 84% |
| Mahalanobis, robust | 0.23 | 25% | 46% |
| Isolation Forest | 0.06 | 2% | 5% |
| Isolation Forest, ratio columns | 0.25 | 31% | 60% |
| LOF | 0.40 | 53% | 71% |
| One-class SVM | 0.55 | 58% | 94% |
| PCA reconstruction (2 components) | 0.48 | 59% | 76% |
| Autoencoder (2-unit middle) | 0.45 | 52% | 82% |

The surprise is Isolation Forest, the usual default, coming last by a distance. It has a reason. It splits on
one column at a time, so a row is isolated fastest when it is far out on several columns at once. A genuinely
unusual trip is: 28 miles on a route that is usually two is extreme on miles, minutes, fare and both route
columns. A planted error is far out on one column or two and ordinary on the rest, or odd only as a
*combination*, so thousands of real trips rank above it.

When I replaced its three raw log columns with relationships (speed, fare per mile, fare per minute),
its average precision went from 0.06 to 0.25 with the same settings. The features mattered more than
the algorithm, as they do in supervised work.

Don't read the winner as a general ranking. I chose the errors, and I chose errors that
break relationships. Plant the kinds *you* fear, and you'll get your own table.

### What turned up on its own

Mahalanobis found none of the planted errors in its top 100. That looks like failure until you
read the rows. With nothing planted, 154 of its top 200 were trips with a
**fare under USD 3**, the amount the [TLC lists](https://www.nyc.gov/site/tlc/passengers/taxi-fare.page) as the initial
charge on the meter. There are 300 of them in the April sample, with a median fare of USD 1 for a median 2.9 miles,
and 97% have `payment_type` 0. The cleaning rule was "fare above zero", so they walked through it. That's a
data problem I'd now take back to Part 3: either these fares mean something else, or they are wrong.

This is what detectors are best at. Use them to discover a pattern, then **write the
pattern down as a rule**. A rule is cheaper, explainable and testable.

I wrote simple rules for what I saw (far too short or too long for the route, big fare with
almost no distance, fare under USD 3, and so on), and for most detectors over 90% of the top 500 was
either planted or matched a rule. But no trip was in all nine detectors' top 200, and 363 of the 773 trips
flagged by any were flagged by only one. Different detectors answer different questions. Pick
two that disagree, and read both lists.

**The threshold is a budget.** A setting such as `contamination=0.01` doesn't discover how many
anomalies there are; it flags 1% because you said so. Rank by score, and cut where the
reviewers' time runs out. Once they have labelled a few hundred, you have a target, and
[Part 7]({{ '/blog/2026/12/28/ds-pipeline-07-classification/' | relative_url }}) becomes the better tool.

## Rules and topics, briefly

**Association rules** find things that occur together. For a rule "A, then B":

$$
\text{support} = P(A \cap B)
$$

$$
\text{confidence} = P(B \mid A)
$$

$$
\text{lift} = \frac{P(B \mid A)}{P(B)}
$$

Lift is the one to rank by, with a minimum support so that you don't rank coincidences: a lift
of 1 means no link. Treating pickup and drop-off zone as A and B in the training sample, the
strongest link between different zones with at least 0.1% support is JFK Airport to outside the city: only 4% of
JFK pickups go there, but that is 11.3 times the overall rate. The algorithms you'll meet, Apriori and
FP-Growth, are efficient ways to count larger baskets. The rules describe; they don't say that A causes B.

**Topic models** do for documents what NMF did for zones: each document is a mix of topics,
and each topic is a list of words. LDA (latent Dirichlet allocation) is the classic. For short texts, embedding them, clustering the
embeddings and describing each cluster by its distinctive words usually reads better. Read a
sample from every topic before naming it.

## Tuning without a target

There is no validation score, so "maximise the silhouette" is tempting, and it leads to two big
groups or to throwing rows away as noise. What I do instead:

| Setting | Sensible range | Decide by |
|---|---|---|
| $$k$$ | 2 to about 10, or what the user can act on | gap, stability, usefulness |
| DBSCAN `eps` | near the bend in sorted distance to the $$m$$-th neighbour | share of noise you can accept |
| HDBSCAN minimum group size | smallest group worth acting on | domain, then stability |
| GMM covariance | full, tied, diagonal, spherical | BIC |
| PCA components | 80% to 95% of variance | the bend, or the downstream score |
| UMAP neighbours, t-SNE perplexity | 5 to 50 | patterns that survive several settings |
| Isolation Forest | 100 to 300 trees, 256 rows each | planted errors, reviewer precision |

If the groups feed a supervised model, there *is* a target: tune on its validation
score, as in [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}).

## Groups as features, and learning with few labels

A cluster label, the distances to each centre, PCA columns and an anomaly score can all be
features. Fit them on training data only, like any other fitted step. I added the pickup and
drop-off group to models of trip duration (validation month, mean absolute error in minutes):

| Model | Without groups | With groups |
|---|---:|---:|
| Ridge regression (a penalised linear model) | 4.88 | 4.87 |
| LightGBM (boosted trees), no zone identity | 4.14 | 4.12 |
| LightGBM, the series' full feature set, default settings | 4.10 | 4.08 |

One or two seconds per trip. Expect that little when the model already has good history features. Groups help
more when an identifier has too many values, or too few rows each, for the model to learn.

Two relatives are worth knowing. **Semi-supervised** learning uses a few labels and many
unlabelled rows: label a handful per cluster and spread them, or let a model label the
rows it is sure of. **Self-supervised** learning invents a target from the data itself, such as a hidden
word to predict; it's how the embedding models you'd use on text and images are trained. For those,
borrowing a pretrained embedding and clustering that is nearly always the right first step.

## Putting it into production

A clustering in a notebook is a picture. In production it is a model, with the same duties.

**Save everything that turns a raw row into a label:** the minimum-trips rule, the
square root, the centres, *and the mapping from number to name*. k-means numbers its groups arbitrarily,
so a refit can swap group 0 and group 3 without any error.

**Know how new rows get a label.** k-means, mini-batch k-means and GMM have `predict`.
scikit-learn's hierarchical, DBSCAN, HDBSCAN and spectral classes don't, and neither does its t-SNE have a
`transform`. For those, assign to the nearest group mean, or train a small classifier on the
labels. Give rows with too little data an explicit "unassigned".

**Watch it age.** I labelled April with the January to March centres:

```python
apr = zone_table(VALID).reindex(zones.index)
A = np.sqrt(apr[HOURS].to_numpy())
new = pd.Series([name_of[c] for c in km.predict(A)], zones.index)
print((new == zones.group).mean())  # 0.949
print(km.transform(X).min(1).mean(), km.transform(A).min(1).mean())
```

**112 of 118 zones kept their group.** The six that moved were mostly near a border already: their average
silhouette was 0.16, against 0.30 for the rest. The average distance to the nearest centre rose from
0.138 to 0.154. Some rise is expected, since the centres were fitted to the first
quarter and one month is noisier than three. But when I *refitted* on April, the agreement was
only ARI 0.73. That is the case for keeping centres fixed and assigning, and for refitting rarely and on purpose.

Monitor group sizes, the distance to the nearest centre, the share of unassigned or noise rows, and for
detectors the share above the threshold together with reviewer precision. When you do refit, match new groups to old ones by overlap
before publishing, version the labels, and tell the people who use them.

### What to carry into Part 9 and beyond

| Part | What matters to you |
|---|---|
| [9: tuning]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}) | experiment tracking, the model card; skip supervised search unless you have a downstream target |
| [10: packaging]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/' | relative_url }}) | saving the scaler, centres and names as one artefact |
| [11: deployment]({{ '/blog/2026/12/28/ds-pipeline-11-cloud-deployment/' | relative_url }}) | batch assignment, which suits most segmentations |
| [12: automation]({{ '/blog/2026/12/28/ds-pipeline-12-cicd/' | relative_url }}) | tests that the labels haven't been shuffled; refit gates |
| [13: monitoring]({{ '/blog/2026/12/28/ds-pipeline-13-monitoring/' | relative_url }}) | group sizes, distances and noise share over time |

## Mistakes I'd watch for

1. **Clustering on size by accident.** Unscaled volumes swallow every other column. Check whether one column alone gives the same groups.
2. **Reporting the best silhouette.** It can be won by one giant group, or by discarding a quarter of the rows as noise. Look at group sizes and noise first.
3. **Believing a t-SNE picture.** Pure noise forms islands. Test every group on the original columns.
4. **Proving groups differ with the columns that made them.** Use held-back columns and effect sizes.
5. **Presenting a gradient as types.** If borders are soft, say so, and give the soft groups less weight.
6. **Averaging a few rows.** Profiles from a handful of trips cluster by noise. Set a minimum.
7. **Treating `contamination` as an estimate.** It's a quota you set.
8. **Refitting every month.** The numbering and the borders both move, and every report built on them breaks.

## Checklist

- The question and the action each group would trigger are written down.
- One row per thing being grouped, with a minimum amount of data behind it.
- Skewed columns transformed, units made comparable, distance chosen on purpose.
- Some meaningful columns held back for validation.
- Several values of $$k$$ compared on gap, stability and use, not on one score.
- At least one other algorithm tried, and disagreements explained.
- Group sizes, per-group stability and border cases reported.
- Boring explanations checked: recording method, missing data, season.
- Names backed by numbers and agreed with someone who knows the domain.
- Detectors judged on planted errors and on a reviewed top $$m$$.
- Patterns found by a detector turned into rules.
- Preparation, model and names saved together, with a way to label new rows.
- Group sizes and distance to centre monitored; refits deliberate.

## Go deeper

- [scikit-learn: Clustering](https://scikit-learn.org/stable/modules/clustering.html): every algorithm and score here, with their assumptions and costs.
- [scikit-learn: Novelty and outlier detection](https://scikit-learn.org/stable/modules/outlier_detection.html): how the detectors differ, with pictures.
- [Tibshirani, Walther and Hastie: the gap statistic](https://web.stanford.edu/~hastie/Papers/gap.pdf): the original paper, readable and short.
- [How to Use t-SNE Effectively](https://distill.pub/2016/misread-tsne/): interactive demonstrations of every way the map misleads.
- [How HDBSCAN Works](https://hdbscan.readthedocs.io/en/latest/how_hdbscan_works.html): the clearest step-by-step of a density method.
- [UMAP documentation: using UMAP for clustering](https://umap-learn.readthedocs.io/en/latest/clustering.html): when it's reasonable, and the caveats.
- [ML Atlas: Clustering](https://yaksh-patel.github.io/ml-guide/#clustering): my study notes on the algorithms, for revision.
- The full scripts are `parts/part08_*.py` in the [companion repository](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi).

Next is [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/' | relative_url }}), where the three tracks meet again.
