---
layout: project
title: "Taxi trip times, from raw files to a monitored model"
date: 2026-12-28
featured: false
weight: 2
description: "Predicts how many minutes a New York yellow taxi trip will take, at the moment of pickup, and carries that one model through cleaning, features, tuning, a tested service, a release gate and monitoring."
github: "https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi"
demo: ""
paper: ""
writeup_url: "/blog/2026/12/28/ds-pipeline-01-the-map/"
writeup_label: "How it works, in 13 parts"
status: "Runs locally"
ai_note: "I directed this code and AI coding tools wrote most of it."
platform: "Python · scikit-learn · LightGBM · MLflow · FastAPI · pytest"
role: ""
metrics:
  - { value: "4.3 min", label: "average miss, final model" }
  - { value: "9.4 min", label: "average miss, the same guess for every trip" }
  - { value: "100,000", label: "test trips, May 2024, used once" }
card_metrics: true
tags: [Python, LightGBM, Regression, Feature Engineering, MLOps]
---

## The result

Average miss in minutes, on 100,000 trips from the public New York taxi records for May 2024, the test month:

| | Minutes |
|---|---|
| The same guess for every trip | 9.4 |
| The route's usual time, no model | 5.6 |
| Model, default settings | 4.6 |
| Model, tuned | 4.4 |
| **Final model**, trained on one more month | **4.3** |

Most of the gain came before any model: the route lookup.

The model is weaker where data is thin or trips are long. It misses by 12.7 minutes on Bronx pickups, which is only 303 test
trips, and by 8.6 on trips to or from an airport.
[Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/#segments-the-model-card-and-sign-off' | relative_url }}) has every segment.

## Approach

- **Clean with a count for every rule,** so each removed row has a reason.
  [Part 3]({{ '/blog/2026/12/28/ds-pipeline-03-raw-data/#cleaning-with-a-paper-trail' | relative_url }})
- **Use only what is known at pickup.** The fare would have given the answer away.
  [Part 4]({{ '/blog/2026/12/28/ds-pipeline-04-eda-preprocessing/#leakage-measured' | relative_url }})
- **Keep one month back** and score on it once, after every choice is made.
  [Part 9]({{ '/blog/2026/12/28/ds-pipeline-09-tuning-final-model/#the-test-set-once-and-the-refit' | relative_url }})
- **Ship the features with the model,** so training and the service run the same code.
  [Part 10]({{ '/blog/2026/12/28/ds-pipeline-10-packaging/#ship-the-features-with-the-model' | relative_url }})

## What was not run

Docker, Terraform, the Airflow schedule and the three cloud deployments are written from the official docs and not run. Parts 10 to 12 say so
where they appear.

## Code and write-up

- [The code on GitHub](https://github.com/Yaksh-Patel/ds-pipeline-nyc-taxi), with the saved result files behind these numbers
- [How it works, in 13 parts]({{ '/blog/2026/12/28/ds-pipeline-01-the-map/' | relative_url }})
- [All the steps on one sheet]({{ '/blog/pipeline-sheet/' | relative_url }})
