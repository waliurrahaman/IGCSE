#!/bin/bash

# IGCSE Chapter Sorter - Setup Script
# This script sets up both backend and frontend for local development

set -e

echo "==================================="
echo "IGCSE Computer Science Chapter Sorter"
echo "Local Development Setup"
echo "==================================="
echo ""

# Check Python
echo "🔍 Checking Python..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.8+"
    exit 1
fi
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo "✅ Python $PYTHON_VERSION found"
echo ""

# Check Node
echo "🔍 Checking Node.js..."
if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 16+"
    exit 1
fi
NODE_VERSION=$(node --version)
echo "✅ Node.js $NODE_VERSION found"
echo ""

# Setup Backend
echo "================================"
echo "Setting up Backend..."
echo "================================"
cd backend
echo "📦 Installing Python dependencies..."
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
echo "✅ Backend dependencies installed"
cd ..
echo ""

# Setup Frontend
echo "================================"
echo "Setting up Frontend..."
echo "================================"
cd frontend
echo "📦 Installing npm dependencies..."
npm install
echo "✅ Frontend dependencies installed"

# Create .env.local if not exists
if [ ! -f .env.local ]; then
    echo "VITE_API_BASE_URL=http://127.0.0.1:8000" > .env.local
    echo "✅ Created .env.local"
fi
cd ..
echo ""

echo "================================"
echo "✅ Setup Complete!"
echo "================================"
echo ""
echo "Next steps:"
echo ""
echo "1️⃣  Terminal 1 - Start Backend:"
echo "   cd backend"
echo "   uvicorn app.main:app --reload"
echo ""
echo "2️⃣  Terminal 2 - Start Frontend:"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "3️⃣  Open: http://127.0.0.1:5173"
echo ""
