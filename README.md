# OBS Now Playing Widget

A lightweight HTTP server that displays currently playing music from MPRIS-compatible media players (like Strawberry, VLC, Spotify, etc.) as a customizable widget for OBS Studio streaming.

## Purpose

This project was created to provide streamers with a clean, professional-looking "Now Playing" widget that automatically updates when songs change, without the need for complex browser extensions or third-party services. The widget integrates seamlessly with OBS Studio's Browser Source feature and works with any MPRIS-compatible media player.

## Features

- 🎵 **Real-time updates** when songs change, including the album artwork
- 🎨 **Fully customizable** HTML/CSS widget
- 🔄 **Smooth animations** and transitions
- 📱 **Responsive design** that adapts to different sizes
- 🚀 **Lightweight** with no external dependencies
- 🎛️ **RESTful API** for custom integrations

## Requirements

### System Requirements

- **Python 3.7+** (usually pre-installed on most systems)
- **playerctl** - Command-line utility to control media players
- **MPRIS-compatible media player** (Strawberry, VLC, Spotify, etc.)

### Installing playerctl

Check your package manager or visit: https://github.com/altdesktop/playerctl

## Installation & Setup

1. **Clone or download** this repository:
   ```bash
   git clone <repository-url>
   cd obs-now-playing
   ```

2. **Verify playerctl is working:**
   ```bash
   playerctl --list-all
   ```
   This should show your media players (e.g., `strawberry`, `spotify`, `vlc`)

3. **Start your media player** and play some music

4. **Test the setup:**
   ```bash
   playerctl --player=strawberry metadata --format "{{ artist }} - {{ title }}"
   ```
   Replace `strawberry` with your media player name.

## Running the Server

### Quick Start

**Using the launcher script:**
```bash
chmod +x run_server.sh
./run_server.sh
```

**Or run directly with Python:**
```bash
python3 now_playing_server.py
```

The server will start on `http://localhost:8080` by default.

### Command Line Options

```bash
python3 now_playing_server.py [OPTIONS]

Options:
  --port PORT              Server port (default: 8080)
  --player PLAYER         Media player name (default: strawberry)
  --interval SECONDS      Update interval (default: 1.0)
  --verbose               Enable detailed logging
  --help                  Show help message
```

**Examples:**
```bash
# Use Spotify instead of Strawberry
python3 now_playing_server.py --player spotify

# Run on different port
python3 now_playing_server.py --port 3000

# Faster updates (every 0.5 seconds)
python3 now_playing_server.py --interval 0.5

# Enable verbose logging for debugging
python3 now_playing_server.py --verbose
```

## Adding to OBS Studio

1. **Start the server** using one of the methods above
2. **Open OBS Studio**
3. **Add a Browser Source:**
    - Right-click in Sources → Add → Browser Source
    - Create new or select existing
4. **Configure the Browser Source:**
    - URL: `http://localhost:8080`
    - Width: `400` (adjust as needed)
    - Height: `100` (adjust as needed)
    - ✅ Check "Refresh browser when scene becomes active"
5. **Position and resize** the widget on your scene

The widget will automatically show/hide when music starts/stops playing.

## API Access

The server provides a REST API endpoint for custom integrations:

**Endpoint:** `GET http://localhost:8080/api/now-playing`

**Response example:**
```json
{
  "artist": "Pink Floyd",
  "title": "Comfortably Numb",
  "album": "The Wall",
  "status": "Playing",
  "timestamp": 1641234567,
  "player": "strawberry"
}
```

## Customizing the Widget

```css
/* Change transparency (0.0 = fully transparent, 1.0 = fully opaque) */
:root {
    --bg-transparency: 0.65;        /* Background transparency */
    --border-transparency: 0.1;     /* Border transparency */
    --progress-color: #4CAF50;      /* Progress bar color */
    --progress-bg: rgba(255, 255, 255, 0.2); /* Progress background */
}

/* Change the color scheme */
.widget-container {
    background: linear-gradient(135deg, rgba(26, 26, 26, 0.95), rgba(51, 51, 51, 0.95)); /* Dark theme */
    /* or */
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.95), rgba(240, 240, 240, 0.95)); /* Light theme */
}

/* Change text colors */
.track-title {
    color: #ff6b6b; /* Red title */
}

.track-artist {
    color: #4ecdc4; /* Teal artist */
}

/* Modify fonts */
.widget-container {
    font-family: 'Roboto', sans-serif; /* Different font */
}
```

### HTML Structure Customization

You can modify `widget.html` to:
- Add album information display
- Include progress bars
- Add additional track metadata
- Change the layout structure

### Behavior Customization

Modify the JavaScript in `widget.html` to:
- Change update intervals
- Add custom animations
- Integrate with other services
- Add click interactions

## Troubleshooting

### Common Issues

**"playerctl: command not found"**
- Install playerctl using your system's package manager (see Requirements section)

**"No players found"**
- Make sure your media player is running and playing music
- Check available players with: `playerctl --list-all`
- Try specifying the exact player name with `--player` option

**Widget not updating in OBS**
- Ensure the server is running and accessible at `http://localhost:8080`
- Try refreshing the Browser Source in OBS
- Check browser console for JavaScript errors

**"widget.html not found" error**
- Make sure you're running the server from the directory containing all files
- Verify that `widget.html` and `widget.css` exist in the same directory as the script

### Verbose Logging

For debugging issues, run with verbose logging:
```bash
python3 now_playing_server.py --verbose
```

This will show detailed information about what the server is doing.

## To-Do & Limitations

### Planned Features
- [ ] Multiple media player monitoring simultaneously
- [ ] Theme presets (dark/light/colorful)
- [ ] Playlist information
- [ ] WebSocket support for real-time updates
- [ ] Configuration file support
- [ ] Docker container option

### Current Limitations
- Only monitors one media player at a time
- Requires playerctl to be installed
- No album artwork support yet
- Limited to MPRIS-compatible players
- Server must run locally (no remote streaming support)

### Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

## License

This project is licensed under the **GNU General Public License v3.0 (GPLv3)**.

For the full license text, see: https://www.gnu.org/licenses/gpl-3.0.html