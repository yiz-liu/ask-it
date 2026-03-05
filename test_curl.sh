#!/bin/bash

echo "Testing Ask-It API..."

# 健康检查
echo "1. Testing health endpoint:"
curl -X GET http://localhost:16384/health
echo -e "\n"

# 测试聊天端点
echo "2. Testing chat endpoint with authorized user:"
curl -X POST http://localhost:16384/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_user_1",
    "message": "Hello, what is your name?"
  }'
echo -e "\n"

# 测试未授权用户
echo "3. Testing chat endpoint with unauthorized user:"
curl -X POST http://localhost:16384/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "unauthorized_user",
    "message": "Hello"
  }'
echo -e "\n"

# 测试缺少参数
echo "4. Testing chat endpoint with missing parameters:"
curl -X POST http://localhost:16384/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_user_1"
  }'
echo -e "\n"