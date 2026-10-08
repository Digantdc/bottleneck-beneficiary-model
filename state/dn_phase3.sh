#!/bin/zsh
# Lane D-N phase 3 (after phase 2): core 2015-17 Item 1.01 documents (tier 4) and 2015-17 announcements (tier 7).
cd "~/Trading View/bottleneck-beneficiary-model"
source ../sp500-dashboard/pipeline/env.sh
while kill -0 7692 2>/dev/null; do sleep 10; done
python3 code/build_contract_events_us.py fetch --tiers 4,7 --max-requests 1200
echo "phase3 exit $?"
