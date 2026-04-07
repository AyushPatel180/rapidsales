#!/bin/bash
# RapidSales.ai Integration Test Script
# Run this after: docker compose up -d

set -e

BASE_URL="http://localhost:8000"

echo "=== RapidSales.ai Integration Tests ==="
echo ""

# Check if API is up
echo "1. Testing health endpoint..."
for i in {1..30}; do
    if curl -s "${BASE_URL}/health" > /dev/null 2>&1; then
        echo "   ✓ API is up"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "   ✗ API failed to start"
        exit 1
    fi
    sleep 1
done

# Test health response
echo "2. Checking health and queue status..."
HEALTH=$(curl -s "${BASE_URL}/health")
echo "   Response: $HEALTH"

# Test metrics endpoint
echo ""
echo "3. Testing /metrics endpoint..."
METRICS=$(curl -s "${BASE_URL}/metrics")
echo "   Response: $METRICS"

# Test voice cache metrics
echo ""
echo "4. Voice cache metrics:"
echo "$METRICS" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(f\"   L1 Size: {data['voice_cache']['l1_size']}\")
print(f\"   Hit Rate: {data['voice_cache']['hit_rate_overall']}\")
print(f\"   Redis Connected: {data['voice_cache']['redis_connected']}\")
" 2>/dev/null || echo "   (metrics not available)"

# Test email cache metrics
echo ""
echo "5. Email cache metrics:"
echo "$METRICS" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(f\"   Hit Rate: {data['email_cache']['hit_rate']}\")
print(f\"   Hits: {data['email_cache']['hits']}\")
print(f\"   Misses: {data['email_cache']['misses']}\")
" 2>/dev/null || echo "   (metrics not available)"

# Check Celery workers
echo ""
echo "6. Checking Celery workers..."
# This would require flower or direct celery inspection
echo "   Workers should be running in celery-worker container"

# Simulate voice script pre-generation
echo ""
echo "7. Simulating voice script pre-generation..."
echo "   (This runs automatically via Celery Beat at 9pm)"
echo "   To trigger manually: docker compose exec celery-worker celery -A celery_app call tasks.voice_pregen.pre_generate_voice_scripts_task"

echo ""
echo "=== All Tests Complete ==="
echo ""
echo "Key curl commands for testing:"
echo ""
echo "Health check:"
echo "  curl http://localhost:8000/health"
echo ""
echo "Metrics:"
echo "  curl http://localhost:8000/metrics"
echo ""
echo "Trigger WhatsApp batch (mock):"
echo "  docker compose exec celery-worker celery -A celery_app call tasks.whatsapp.send_whatsapp_batch --args='[\"campaign_123\", [\"lead_001\", \"lead_002\"]]'"
echo ""
echo "View Celery worker logs:"
echo "  docker compose logs -f celery-worker"
echo ""
echo "View scheduler logs:"
echo "  docker compose logs -f celery-beat"
