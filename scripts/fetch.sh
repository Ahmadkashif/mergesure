#!/bin/sh
# Download the conflicts (4.7 MB) into data/, one file at a time.
set -eu
mkdir -p data
for part in train validation test; do
  curl -fL -o "data/merge_$part.jsonl.gz" "https://huggingface.co/datasets/ModelTrainingProject/java-merge-conflicts/resolve/main/data/$part.jsonl.gz"
  sleep 1
done
