#!/bin/bash
# Demo script to show data collection in action

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  Self-Healing Cloud Infrastructure - Data Collection Demo    ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Check if containers are running
echo "📊 Container Status:"
echo "-------------------------------------------------------------------"
docker-compose ps
echo ""

# Show current metrics count
if [ -f "data/metrics_log.csv" ]; then
    LINES=$(wc -l < data/metrics_log.csv)
    RECORDS=$((LINES - 1))
    echo "✅ Metrics collected so far: $RECORDS records"
    echo ""
    echo "📈 Latest metrics (last 5 entries):"
    echo "-------------------------------------------------------------------"
    tail -n 5 data/metrics_log.csv | column -t -s,
    echo ""
else
    echo "⚠️  No metrics file found yet. Start collection first!"
    echo ""
fi

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  Available Commands                                           ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""
echo "1️⃣  Start metrics collection:"
echo "   source venv/bin/activate && python3 scripts/collect_metrics.py --interval 10"
echo ""
echo "2️⃣  Inject CPU stress (in another terminal):"
echo "   source venv/bin/activate && python3 scripts/inject_failure.py test-cpu-worker --type cpu --duration 60"
echo ""
echo "3️⃣  Inject memory stress:"
echo "   source venv/bin/activate && python3 scripts/inject_failure.py test-memory-worker --type memory --duration 60"
echo ""
echo "4️⃣  Run automated scenarios:"
echo "   source venv/bin/activate && python3 scripts/run_scenarios.py --cycles 5"
echo ""
echo "5️⃣  View live metrics:"
echo "   watch -n 2 'tail -n 10 data/metrics_log.csv | column -t -s,'"
echo ""
echo "6️⃣  Stop containers:"
echo "   docker-compose down"
echo ""
