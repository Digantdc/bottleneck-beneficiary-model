#!/bin/zsh
# Lane D-N phase 2 (runs after the tier 0-2 fetch): full-text sweep -> tail -> fetch tiers 3 and 5. Sequential: one
# process at a time keeps the SEC rate under 5 requests/second.
cd "~/Trading View/bottleneck-beneficiary-model"
source ../sp500-dashboard/pipeline/env.sh
while kill -0 6749 2>/dev/null; do sleep 15; done
python3 code/build_contract_events_us.py sweep --max-requests 600 && \
python3 code/build_contract_events_us.py tail --max-requests 400 && \
python3 code/build_contract_events_us.py fetch --tiers 3,5 --max-requests 1500
echo "phase2 exit $?"
