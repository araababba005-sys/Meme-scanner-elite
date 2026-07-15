#!/bin/bash
echo "🚀 Deploying Meme Scanner Elite to Fly.io"
echo ""

echo "📦 Building Docker image..."
flyctl deploy --build-only

echo "☁️ Deploying to Fly.io..."
flyctl deploy

echo ""
echo "🔍 Checking deployment status..."
flyctl status

echo ""
echo "📊 View logs with: flyctl logs"
echo "🖥️ SSH into VM with: flyctl ssh console"
