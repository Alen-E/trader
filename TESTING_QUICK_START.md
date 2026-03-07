# Quick Start: Running Tests & Load Simulation

This guide provides quick steps to run the integration tests and load test simulation for the AI Trading Platform.

---

## Prerequisites

All services must be running first:

```bash
cd /path/to/ai_trader2

# Start all services
docker compose up -d

# Verify all services are healthy
docker compose ps

# Expected: All services showing "Up (healthy)"
```

---

## Run Integration Tests

Integration tests validate critical workflows across all 13 services.

### Quick Start
```bash
# Change to project root
cd /path/to/ai_trader2

# Run tests (requires Python 3.9+)
python integration_tests.py

# Expected output (5-10 minutes):
# ✓ Service Health Checks
# ✓ User Authentication
# ✓ Wallet Management
# ✓ Deposit Transaction
# ✓ AI Signal Generation
# ✓ Risk Engine Checks
# ✓ Order Execution
# ✓ Double-Entry Ledger
# ✓ Withdrawal Flow
# ✓ Audit Trail Immutability
# ✓ Rate Limiting (3/day)
# ✓ Data Consistency
#
# ✓ ALL TESTS PASSED
```

### What Tests Validate
1. **Service Health**: All 13 services responding
2. **Authentication**: JWT token generation and validation
3. **Wallet Operations**: Create, balance, deposit
4. **AI Signals**: Strategy generates signals (no direct execution)
5. **Risk Engine**: Approves or rejects trades
6. **Order Execution**: Trade execution with Binance Testnet
7. **Ledger Invariants**: Debits = Credits always
8. **Withdrawal**: Risk checks on withdrawals
9. **Audit**: Records are immutable and logged
10. **Rate Limiting**: Max 3 trades enforced
11. **Data Consistency**: User data consistent across services
12. **Complete Workflows**: End-to-end trading flow

### Troubleshooting Integration Tests

**Error: Connection refused**
```bash
# Services not running - start them:
docker compose up -d

# Wait 30 seconds for startup
sleep 30

# Verify health:
curl http://localhost:8000/health
curl http://localhost:8001/health
```

**Error: Timeout**
```bash
# Services taking too long - check logs:
docker compose logs user_service
docker compose logs wallet_service

# Increase timeout in integration_tests.py if needed
# Change: TIMEOUT = 10  →  TIMEOUT = 30
```

**Error: Authentication failed**
```bash
# Check User Service is healthy:
docker compose logs user_service

# Verify JWT_SECRET_KEY is set in infra/.env:
grep JWT_SECRET_KEY infra/.env
```

---

## Run Load Test (2000 Users)

Load test simulates 2000 concurrent users trading for 5 minutes.

### Quick Start
```bash
# Change to project root
cd /path/to/ai_trader2

# Run load test (requires Python 3.9+)
# Takes approximately 5-10 minutes
python load_test.py

# Expected output:
# ================================================================================
#                           LOAD TEST RESULTS
# ================================================================================
#
# Duration: 300.0 seconds
# Total Users Created: 2000
# Total Requests: 10000+
# Successful: 9950+
# Failed: <50
# Success Rate: 99.5%+
# RPS (Avg): 33.3+ req/sec
#
# ================================================================================
#                     RESPONSE TIME STATISTICS (ms)
# ================================================================================
#
# Min: 10.5 ms
# Max: 1500.2 ms
# Mean: 150.3 ms
# Median: 120.0 ms
# P95: 450.1 ms
# P99: 800.5 ms
# StdDev: 200.1 ms
```

### What Load Test Does
1. Creates 2000 concurrent user accounts
2. Registers and authenticates each user
3. Creates wallets and deposits funds
4. Generates AI trading signals
5. Checks risk approval
6. Executes trades when approved
7. Collects detailed performance metrics
8. Generates results file: `load_test_results.json`

### Performance Targets
- **Success Rate**: ≥ 99% (allows for some race conditions)
- **P95 Response Time**: < 500ms (95th percentile)
- **P99 Response Time**: < 1000ms (99th percentile)
- **Sustained RPS**: ≥ 25 requests/second
- **Peak Throughput**: ≥ 100 requests/second

### Interpreting Results

**Good Results** ✓
```
Success Rate: 99.5%
P95: 450ms
P99: 800ms
→ Platform can handle 2000 users
```

**Warning Zone** ⚠
```
Success Rate: 98.0%
P95: 1000ms
P99: 2000ms
→ Platform marginal, needs optimization
```

**Poor Results** ✗
```
Success Rate: 95.0%
P95: 2000ms+
P99: 5000ms+
→ Platform needs scaling/optimization
```

### Troubleshooting Load Test

**Error: Too many open files**
```bash
# Increase file descriptor limit
ulimit -n 65536

# Then run load test again
python load_test.py
```

**Load test hanging/slow**
```bash
# Check service logs:
docker compose logs -f --tail=20

# Check resource usage:
docker stats

# If services maxed out, they need more resources
# Edit docker-compose.yml and restart
```

**High failure rate (>5%)**
```bash
# Services may be overloaded or crashing
# Check individual service logs:
docker compose logs user_service
docker compose logs risk_service
docker compose logs execution_service

# Run integration tests first to isolate issues:
python integration_tests.py
```

**No requests being made**
```bash
# Check if services are running:
docker compose ps

# Verify all services show "Up (healthy)"
# If any are "Exited" or "Restarting":
docker compose logs <service-name>

# Restart services:
docker compose down
docker compose up -d
```

---

## Advanced Options

### Custom Load Test Configuration

Edit `load_test.py` to customize parameters:

```python
config = LoadTestConfig(
    num_users=2000,           # Change number of concurrent users
    duration_seconds=300,      # Change test duration (seconds)
    rps_limit=100,            # Change requests/second limit
    think_time_ms=1000        # Change time between user actions (ms)
)
```

Example: Light load test (500 users, 2 minutes)
```python
config = LoadTestConfig(
    num_users=500,
    duration_seconds=120,
    rps_limit=50,
    think_time_ms=2000
)
```

Example: Stress test (5000 users, 10 minutes)
```python
config = LoadTestConfig(
    num_users=5000,
    duration_seconds=600,
    rps_limit=200,
    think_time_ms=500
)
```

### Analyzing Load Test Results

Load test writes JSON results to `load_test_results.json`:

```bash
# View results
cat load_test_results.json

# Pretty print (requires Python)
python -m json.tool load_test_results.json

# Extract just metrics (jq required)
jq '.summary' load_test_results.json

# Filter by service errors
jq '.summary.errors_by_service' load_test_results.json
```

### Comparing Multiple Load Tests

```bash
# Run test 1
python load_test.py
cp load_test_results.json results_baseline.json

# Modify configuration in load_test.py
# Run test 2
python load_test.py
cp load_test_results.json results_modified.json

# Compare results
python -c "
import json
with open('results_baseline.json') as f:
    baseline = json.load(f)
with open('results_modified.json') as f:
    modified = json.load(f)

print('Baseline P95:', baseline['summary']['response_time']['p95_ms'])
print('Modified P95:', modified['summary']['response_time']['p95_ms'])
print('Improvement:', 
      (1 - modified['summary']['response_time']['p95_ms'] / 
           baseline['summary']['response_time']['p95_ms']) * 100, '%')
"
```

---

## Running Tests in CI/CD Pipeline

### GitHub Actions Example

```yaml
name: Integration Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      docker:
        image: docker:latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Start services
      run: |
        docker compose up -d
        sleep 60  # Wait for startup
    
    - name: Run integration tests
      run: python integration_tests.py
    
    - name: Run load test
      run: python load_test.py
    
    - name: Upload results
      uses: actions/upload-artifact@v2
      with:
        name: test-results
        path: load_test_results.json
```

### Local CI Testing

```bash
#!/bin/bash
set -e

echo "Building services..."
docker compose build

echo "Starting services..."
docker compose up -d

echo "Waiting for startup..."
sleep 60

echo "Running integration tests..."
python integration_tests.py || exit 1

echo "Running load test..."
python load_test.py || exit 1

echo "All tests passed!"
docker compose down
```

---

## Performance Optimization Tips

### If tests are failing:

1. **Check resource usage**
   ```bash
   docker stats
   # CPU and memory should not be at 100%
   ```

2. **Increase container resources**
   Edit `docker-compose.yml`:
   ```yaml
   services:
     user_service:
       deploy:
         resources:
           limits:
             cpus: '2.0'
             memory: 2G
   ```

3. **Enable debug logging**
   Edit `infra/.env`:
   ```bash
   LOG_LEVEL=DEBUG
   ```

4. **Check database performance**
   ```bash
   # SQLite may become bottleneck with many concurrent users
   # For production, migrate to PostgreSQL
   ```

5. **Network issues**
   ```bash
   # Services may not resolve each other
   # Check inter-service URLs in .env:
   USER_SERVICE_URL=http://user-service:8000
   ```

---

## Summary

| Command | Purpose | Duration | Output |
|---------|---------|----------|--------|
| `python integration_tests.py` | Validate workflows | 5-10 min | Test report + exit code |
| `python load_test.py` | Test 2000 concurrent users | 5-10 min | Performance metrics |
| `load_test_results.json` | Detailed metrics | - | JSON format |

## Next Steps

1. ✅ Run integration tests (verify workflows)
2. ✅ Run load test (verify scalability)
3. ✅ Review results
4. ✅ Deploy to staging
5. ✅ Run tests in staging
6. ✅ Deploy to production

---

**Questions?** Check the main documentation files:
- [LOCAL_SETUP_COMPREHENSIVE.md](LOCAL_SETUP_COMPREHENSIVE.md) - Setup & running
- [STAGING_DEPLOYMENT.md](STAGING_DEPLOYMENT.md) - Kubernetes deployment
- [PLATFORM_SPECIFICATION.md](PLATFORM_SPECIFICATION.md) - Architecture

