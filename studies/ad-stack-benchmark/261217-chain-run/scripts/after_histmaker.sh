#!/bin/bash
# 12-17 orchestrator: wait for the (re)launched histmaker, then card, then model test (as in this task's Result).
T=/home/submit/lavezzo/alphaS/WRemnantsHelpers/studies/ad-stack-benchmark/261217-chain-run; cd $T
while pgrep -u lavezzo -f "scripts/histmakers/mz_dilepton.py" >/dev/null; do sleep 60; done
if grep -q "Exit status: 0" logs/histmaker_hqs24.log && grep -q "Output saved in" logs/histmaker_hqs24.log; then
  echo "$(date -Is) histmaker OK -> card"
  bash scripts/run_card.sh > logs/card_hqs24.log 2>&1; rc=$?; echo "$(date -Is) card exit $rc"
  [ $rc -eq 0 ] || exit 1
  bash scripts/run_model_test.sh > logs/model_test_gate.log 2>&1; echo "$(date -Is) model test exit $?"
else
  echo "$(date -Is) histmaker did NOT finish cleanly"; tail -5 logs/histmaker_hqs24.log
fi
