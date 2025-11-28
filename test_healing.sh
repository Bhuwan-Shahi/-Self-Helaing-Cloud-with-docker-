#!/bin/bash

echo "======================================"
echo "TESTING AUTO-HEALING SYSTEM"
echo "======================================"
echo ""
echo "This script will:"
echo "1. Start the self-healing system (background)"
echo "2. Inject failures into test containers"
echo "3. Watch the system automatically detect and heal"
echo ""
echo "Press Enter to continue..."
read

# Start self-healing in background
echo "🚀 Starting self-healing system in dry-run mode..."
python3 healing/integrated_system.py --dry-run > healing_test.log 2>&1 &
HEALER_PID=$!
echo "   PID: $HEALER_PID"
sleep 5

echo ""
echo "⏳ Let system stabilize (10 seconds)..."
sleep 10

echo ""
echo "💥 Injecting failure #1: High CPU stress on test-cpu-worker"
docker exec test-cpu-worker sh -c "
while true; do
  dd if=/dev/zero of=/dev/null bs=1M count=1000 2>/dev/null
done
" > /dev/null 2>&1 &
STRESS_PID1=$!
echo "   Stress PID: $STRESS_PID1"

sleep 15

echo ""
echo "💥 Injecting failure #2: Memory stress on test-memory-worker"
docker exec test-memory-worker python3 -c "
a = []
while True:
    a.append(' ' * 10485760)  # Allocate 10MB chunks
" > /dev/null 2>&1 &
STRESS_PID2=$!
echo "   Stress PID: $STRESS_PID2"

sleep 15

echo ""
echo "💥 Injecting failure #3: Restart test-unstable-service"
docker restart test-unstable-service
sleep 5
docker restart test-unstable-service
sleep 5
docker restart test-unstable-service

echo ""
echo "⏳ Watching healing actions for 30 seconds..."
sleep 30

echo ""
echo "🛑 Stopping tests..."
kill $HEALER_PID 2>/dev/null
kill $STRESS_PID1 2>/dev/null
kill $STRESS_PID2 2>/dev/null
docker exec test-cpu-worker pkill -f dd 2>/dev/null
docker exec test-memory-worker pkill -f python3 2>/dev/null

echo ""
echo "======================================"
echo "TEST COMPLETE!"
echo "======================================"
echo ""
echo "📊 Check results:"
echo "   - Healing log: tail -50 healing_test.log"
echo "   - Predictions: tail data/predictions.jsonl"
echo "   - Healing actions: tail data/healing_actions.jsonl"
echo ""
echo "To view in real-time:"
echo "   tail -f healing_test.log"
