#!/bin/bash
# Now Playing Server Launcher Script
# License: GNU GPLv3

# Default configuration
DEFAULT_PORT=8080
DEFAULT_PLAYER="strawberry"
DEFAULT_INTERVAL=1.0
DEFAULT_HOST="localhost"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Now Playing Server for OBS Studio${NC}"
echo "=================================="

# Check if playerctl is installed
if ! command -v playerctl &> /dev/null; then
    echo -e "${RED}Error: playerctl is not installed${NC}"
    echo "Please install it with: sudo pacman -S playerctl"
    exit 1
fi

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed${NC}"
    exit 1
fi

# Check if the server script exists
if [ ! -f "now_playing_server.py" ]; then
    echo -e "${RED}Error: now_playing_server.py not found${NC}"
    echo "Make sure you're running this script from the correct directory"
    exit 1
fi

# Check if required widget files exist
missing_files=()
if [ ! -f "widget.html" ]; then
    missing_files+=("widget.html")
fi
if [ ! -f "widget.css" ]; then
    missing_files+=("widget.css")
fi
if [ ! -f "widget.js" ]; then
    missing_files+=("widget.js")
fi

if [ ${#missing_files[@]} -gt 0 ]; then
    echo -e "${RED}Error: Missing required widget files:${NC}"
    printf '%s\n' "${missing_files[@]}"
    echo "Make sure all widget files are in the same directory as the server script"
    exit 1
fi

# Parse command line arguments
PORT=$DEFAULT_PORT
PLAYER=$DEFAULT_PLAYER
INTERVAL=$DEFAULT_INTERVAL
HOST=$DEFAULT_HOST
VERBOSE=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--port)
            PORT="$2"
            shift 2
            ;;
        --player)
            PLAYER="$2"
            shift 2
            ;;
        -i|--interval)
            INTERVAL="$2"
            shift 2
            ;;
        --host)
            HOST="$2"
            shift 2
            ;;
        -v|--verbose)
            VERBOSE="--verbose"
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS]"
            echo "Options:"
            echo "  -p, --port PORT      Server port (default: $DEFAULT_PORT)"
            echo "  --player PLAYER      Media player name (default: $DEFAULT_PLAYER)"
            echo "  -i, --interval SEC   Update interval (default: $DEFAULT_INTERVAL)"
            echo "  --host HOST          Host to bind to (default: $DEFAULT_HOST, use 0.0.0.0 for network access)"
            echo "  -v, --verbose        Enable verbose logging"
            echo "  -h, --help          Show this help message"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Display configuration
echo "Configuration:"
echo "  Host: $HOST"
echo "  Port: $PORT"
echo "  Player: $PLAYER"
echo "  Update Interval: ${INTERVAL}s"
echo ""

# Check if the specified player is available
if ! playerctl --list-all | grep -q "^${PLAYER}$"; then
    echo -e "${YELLOW}Warning: Player '$PLAYER' not found in available players${NC}"
    echo "Available players:"
    playerctl --list-all | sed 's/^/  - /'
    echo ""
    echo -e "${YELLOW}The server will start anyway, but may not show track info until the player is running${NC}"
    echo ""
fi

# Start the server
echo -e "${GREEN}Starting server...${NC}"
if [ "$HOST" = "0.0.0.0" ]; then
    echo "Access the widget from any device on your network at: http://[YOUR_IP]:$PORT"
    echo "From this machine: http://localhost:$PORT"
else
    echo "Access the widget at: http://$HOST:$PORT"
fi
echo "Press Ctrl+C to stop"
echo ""

python3 now_playing_server.py --host "$HOST" --port "$PORT" --player "$PLAYER" --interval "$INTERVAL" $VERBOSE
