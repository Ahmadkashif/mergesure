# Data sources

## Java merge conflicts

- Source: https://huggingface.co/datasets/ModelTrainingProject/java-merge-conflicts , files `data/train.jsonl.gz`, `data/validation.jsonl.gz` and `data/test.jsonl.gz` (4.7 MB)
- By: Model Training Project. 10,480 conflicts from 609 public Java projects, mined on 29 November 2026.
- Licence, quoted from that page: "Every conflict is code from its repository and keeps that repository's licence, which the `licence` field gives: 4,917 Apache 2.0, 3,822 MIT, 1,144 BSD 3-Clause and 597 BSD 2-Clause."
- Fetched: 2026-12-31, once, by plain download of the three files.
- In this repo: no conflict and no code from any of those projects. `src/mergesure/data/weights.json` holds fitted numbers. `result.json` holds scores.

`sh scripts/fetch.sh` downloads the files into `data/`, which git ignores.

## Made-up data

`src/mergesure/data/made-up/OrderDesk.java` and every conflict in the tests are invented.
