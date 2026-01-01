#!/bin/bash
# Setup audio access for Docker on macOS

echo "🎤 Setting up microphone access for Docker on macOS..."
echo ""
echo "⚠️  Note: Docker Desktop on macOS has limited audio support."
echo "This script will set up PulseAudio for network audio streaming."
echo ""

# Check if Homebrew is installed
if ! command -v brew &> /dev/null; then
    echo "❌ Homebrew not found. Please install from https://brew.sh"
    exit 1
fi

# Install PulseAudio
echo "📦 Installing PulseAudio..."
brew install pulseaudio

# Create PulseAudio config
echo "⚙️  Configuring PulseAudio..."
mkdir -p ~/.config/pulse

cat > ~/.config/pulse/default.pa << 'EOF'
# Load necessary modules
load-module module-native-protocol-tcp auth-ip-acl=127.0.0.1;172.16.0.0/12
load-module module-native-protocol-unix
load-module module-esound-protocol-unix

# Load audio drivers
.include /opt/homebrew/Cellar/pulseaudio/*/etc/pulse/default.pa
EOF

echo "✅ PulseAudio configured"
echo ""
echo "🚀 To start PulseAudio server, run:"
echo "   pulseaudio --load=module-native-protocol-tcp --exit-idle-time=-1 --daemon"
echo ""
echo "🐳 Then rebuild Docker container:"
echo "   docker-compose down"
echo "   docker-compose up --build"
echo ""
echo "⚠️  ALTERNATIVE: Run app locally (easier for development):"
echo "   docker-compose down"
echo "   pip install -r requirements.txt"
echo "   uvicorn app:app --reload"
echo ""
echo "📖 For production deployment (Linux servers), audio works natively!"
