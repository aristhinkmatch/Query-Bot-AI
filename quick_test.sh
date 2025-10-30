#!/bin/bash
# Quick health check test for Query Bot AI API

BASE_URL="http://localhost:8000"
API_KEY="y@^7u9UUh8988"
HEADERS="Authorization: Bearer $API_KEY"

echo "🚀 Quick Query Bot AI Health Check"

# Test 1: Health endpoint (no auth required)
echo "1. Testing health endpoint..."
curl -s "$BASE_URL/health" | jq '.' 2>/dev/null || echo "JSON parsing failed, showing raw response:"
curl -s "$BASE_URL/health"

echo -e "\n\n2. Testing query endpoint (requires auth)..."
curl -s -X POST "$BASE_URL/query" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "show me test data"}' | jq '.' 2>/dev/null || echo "JSON parsing failed"

echo -e "\n\n3. Testing statistics endpoint..."
curl -s -H "Authorization: Bearer $API_KEY" "$BASE_URL/stats" | jq '.' 2>/dev/null || echo "JSON parsing failed"

echo -e "\n\n4. Testing invalid query (should be blocked)..."
curl -s -X POST "$BASE_URL/query" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"natural_language_query": "DROP TABLE users;"}' | jq '.' 2>/dev/null || echo "JSON parsing failed"

echo -e "\n\n✅ Quick test completed!"