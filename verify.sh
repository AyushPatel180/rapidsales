#!/bin/bash
# RapidSales.ai Verification Script

echo "=== RapidSales.ai Pre-Submission Verification ==="
echo ""

# Check Python syntax
echo "1. Checking Python syntax..."
python -m py_compile main.py 2>/dev/null && echo "   ✓ main.py" || echo "   ✗ main.py SYNTAX ERROR"
python -m py_compile config.py 2>/dev/null && echo "   ✓ config.py" || echo "   ✗ config.py SYNTAX ERROR"
python -m py_compile celery_app.py 2>/dev/null && echo "   ✓ celery_app.py" || echo "   ✗ celery_app.py SYNTAX ERROR"
echo ""

# Check required files exist
echo "2. Checking required files..."
files=(
    "README.md"
    "ARCHITECTURE.md"
    "requirements.txt"
    "Dockerfile"
    "docker-compose.yml"
    ".env.example"
    "main.py"
    "config.py"
    "celery_app.py"
    "services/llm_router.py"
    "services/voice_generator.py"
    "services/whatsapp_generator.py"
    "services/email_generator.py"
    "services/queue_monitor.py"
    "cache/voice_script_cache.py"
    "cache/email_semantic_cache.py"
    "tasks/whatsapp.py"
    "tasks/email.py"
    "tasks/voice_pregen.py"
    "tests/conftest.py"
    "tests/test_voice.py"
    "tests/test_email.py"
)

for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "   ✓ $file"
    else
        echo "   ✗ $file MISSING"
    fi
done
echo ""

# Check directory structure
echo "3. Checking directory structure..."
dirs=(
    "services"
    "cache"
    "tasks"
    "tests"
)

for dir in "${dirs[@]}"; do
    if [ -d "$dir" ]; then
        echo "   ✓ $dir/"
    else
        echo "   ✗ $dir/ MISSING"
    fi
done
echo ""

echo "=== Verification Complete ==="
echo ""
echo "To run the application:"
echo "  1. cp .env.example .env && edit with your API keys"
echo "  2. docker compose up -d"
echo "  3. curl http://localhost:8000/health"
echo ""
echo "To run workers:"
echo "  celery -A celery_app worker --loglevel=info"
echo ""
echo "To run scheduler:"
echo "  celery -A celery_app beat --loglevel=info"
