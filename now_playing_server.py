#!/usr/bin/env python3
"""
Server that publishes currently playing track information.
A simple HTTP server that provides currently playing track information
from MPRIS-compatible media players, to be used in OBS Studio as Browser Source, for instance.

Author: Octavio Calleya Garcia
License: GNU GPLv3
"""

import json
import subprocess
import threading
import time
import logging
import os
import hashlib
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from typing import Dict, Optional, Any
import argparse

class MediaPlayerMonitor:
    """Monitors media player state using playerctl."""

    def __init__(self, player_name: str = "strawberry", update_interval: float = 1.0):
        self.player_name = player_name
        self.update_interval = update_interval
        self.current_track = {}
        self.last_track_hash = ""
        self._running = False
        self._monitor_thread = None
        self._album_art_cache = {}  # Cache for album art file paths

        logging.info(f"Initialized MediaPlayerMonitor for player: {player_name}")

    def _get_track_info(self) -> Dict[str, Any]:
        """Fetch current track information from playerctl."""
        try:
            # Get metadata using playerctl - including position, duration, and album art
            result = subprocess.run([
                'playerctl', '--player', self.player_name, 'metadata',
                '--format', json.dumps({
                    "artist": "{{ artist }}",
                    "title": "{{ title }}",
                    "album": "{{ album }}",
                    "status": "{{ status }}",
                    "position": "{{ position }}",
                    "length": "{{ mpris:length }}",
                    "artUrl": "{{ mpris:artUrl }}"
                })
            ], capture_output=True, text=True, timeout=5)

            if result.returncode == 0 and result.stdout.strip():
                track_data = json.loads(result.stdout.strip())

                # Add timestamp and update interval
                track_data['timestamp'] = int(time.time())
                track_data['player'] = self.player_name
                track_data['updateInterval'] = int(self.update_interval * 1000)  # Convert to milliseconds

                # Convert position and length from microseconds to seconds
                try:
                    track_data['position'] = int(track_data.get('position', 0)) / 1000000 if track_data.get('position').isdigit() else 0
                    track_data['length'] = int(track_data.get('length', 0)) / 1000000 if track_data.get('length').isdigit() else 0
                except (ValueError, AttributeError):
                    track_data['position'] = 0
                    track_data['length'] = 0

                # Calculate progress percentage
                if track_data['length'] > 0:
                    track_data['progress'] = min(100, (track_data['position'] / track_data['length']) * 100)
                else:
                    track_data['progress'] = 0

                # Handle local file URLs for album art
                art_url = track_data.get('artUrl', '')
                if art_url and art_url.startswith('file://'):
                    # Convert file:// URL to our local endpoint
                    file_path = urllib.parse.unquote(art_url[7:])  # Remove 'file://' prefix
                    if os.path.exists(file_path):
                        # Create a hash of the file path for the URL
                        file_hash = hashlib.md5(file_path.encode()).hexdigest()
                        track_data['artUrl'] = f'/album-art/{file_hash}'
                        track_data['_artFilePath'] = file_path  # Store for serving
                    else:
                        track_data['artUrl'] = ''
                elif not art_url or art_url in ['', 'No players found']:
                    track_data['artUrl'] = ''

                # Clean up any empty fields
                for key in ['artist', 'title', 'album']:
                    if track_data.get(key) in ['', 'No players found']:
                        track_data[key] = 'Unknown'

                return track_data

        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, json.JSONDecodeError) as e:
            logging.warning(f"Failed to get track info: {e}")
        except FileNotFoundError:
            logging.error("playerctl not found. Please install playerctl.")

        return {
            'artist': 'No music playing',
            'title': '',
            'album': '',
            'status': 'Stopped',
            'position': 0,
            'length': 0,
            'progress': 0,
            'artUrl': '',
            'updateInterval': int(self.update_interval * 1000),
            'timestamp': int(time.time()),
            'player': self.player_name
        }

    def _monitor_loop(self):
        """Background thread that monitors track changes."""
        logging.info("Started track monitoring")

        while self._running:
            try:
                track_info = self._get_track_info()
                track_hash = f"{track_info.get('artist', '')}-{track_info.get('title', '')}-{track_info.get('status', '')}"

                # Only update if track has changed
                if track_hash != self.last_track_hash:
                    self.current_track = track_info
                    self.last_track_hash = track_hash

                    # Cache album art file path if present
                    if '_artFilePath' in track_info:
                        art_url = track_info['artUrl']
                        if art_url.startswith('/album-art/'):
                            file_hash = art_url.split('/')[-1]
                            self._album_art_cache[file_hash] = track_info['_artFilePath']

                    logging.info(f"Track changed: {track_info.get('artist', 'Unknown')} - {track_info.get('title', 'Unknown')}")
                else:
                    # Update position and progress even if the track hasn't changed
                    self.current_track.update({
                        'position': track_info['position'],
                        'progress': track_info['progress'],
                        'timestamp': track_info['timestamp']
                    })

                time.sleep(self.update_interval)

            except Exception as e:
                logging.error(f"Error in monitor loop: {e}")
                time.sleep(self.update_interval)

    def start(self):
        """Start monitoring track changes."""
        if not self._running:
            self._running = True
            self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self._monitor_thread.start()
            logging.info("Track monitoring started")

    def stop(self):
        """Stop monitoring track changes."""
        self._running = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=2)
        logging.info("Track monitoring stopped")

    def get_current_track(self) -> Dict[str, Any]:
        """Get the current track information."""
        return self.current_track.copy()


class NowPlayingHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the now playing server."""

    def __init__(self, *args, media_monitor=None, **kwargs):
        self.media_monitor = media_monitor
        super().__init__(*args, **kwargs)

    def do_GET(self):
        """Handle GET requests."""
        parsed_path = urlparse(self.path)

        try:
            if parsed_path.path == '/api/now-playing':
                self._handle_api_request()
            elif parsed_path.path == '/':
                self._serve_widget_page()
            elif parsed_path.path == '/widget.css':
                self._serve_css()
            elif parsed_path.path == '/widget.js':
                self._serve_js()
            elif parsed_path.path.startswith('/album-art/'):
                self._serve_album_art(parsed_path.path)
            else:
                self._handle_404()

        except Exception as e:
            logging.error(f"Error handling request: {e}")
            self._handle_500()

    def _handle_api_request(self):
        """Serve the current track data as JSON."""
        track_data = self.media_monitor.get_current_track()

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

        self.wfile.write(json.dumps(track_data, indent=2).encode())

    def _serve_widget_page(self):
        """Serve the HTML widget page."""
        html_content = self._get_widget_html()
        if html_content:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(html_content.encode())

    def _serve_css(self):
        """Serve the CSS stylesheet."""
        css_content = self._get_widget_css()
        if css_content:
            self.send_response(200)
            self.send_header('Content-Type', 'text/css')
            self.end_headers()
            self.wfile.write(css_content.encode())

    def _serve_js(self):
        """Serve the JavaScript file."""
        js_content = self._get_widget_js()
        if js_content:
            self.send_response(200)
            self.send_header('Content-Type', 'application/javascript')
            self.end_headers()
            self.wfile.write(js_content.encode())

    def _serve_album_art(self, path: str):
        """Serve album art images from local files."""
        try:
            file_hash = path.split('/')[-1]
            if file_hash in self.media_monitor._album_art_cache:
                file_path = self.media_monitor._album_art_cache[file_hash]
                if os.path.exists(file_path):
                    # Determine the content type based on file extension
                    if file_path.lower().endswith(('.png', '.jpg', '.jpeg')):
                        content_type = 'image/jpeg' if file_path.lower().endswith(('.jpg', '.jpeg')) else 'image/png'

                        self.send_response(200)
                        self.send_header('Content-Type', content_type)
                        self.send_header('Cache-Control', 'public, max-age=3600')  # Cache for 1 hour
                        self.end_headers()

                        with open(file_path, 'rb') as f:
                            self.wfile.write(f.read())
                        return

            self._handle_404()
        except Exception as e:
            logging.error(f"Error serving album art: {e}")
            self._handle_404()

    def _get_widget_html(self) -> str:
        """Load and return the HTML widget content."""
        try:
            with open('widget.html', 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logging.error("widget.html not found - make sure the file exists in the same directory")
            return ""

    def _get_widget_css(self) -> str:
        """Load and return the CSS widget content."""
        try:
            with open('widget.css', 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logging.error("widget.css not found - make sure the file exists in the same directory")
            return ""

    def _get_widget_js(self) -> str:
        """Load and return the JavaScript widget content."""
        try:
            with open('widget.js', 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logging.error("widget.js not found - make sure the file exists in the same directory")
            return ""

    def _handle_404(self):
        """Handle 404 errors."""
        self.send_response(404)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(b'<h1>404 - Not Found</h1>')

    def _handle_500(self):
        """Handle 500 errors."""
        self.send_response(500)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(b'<h1>500 - Internal Server Error</h1>')

    def log_message(self, format, *args):
        """Override to suppress HTTP request logging unless verbose mode is enabled."""
        if logging.getLogger().isEnabledFor(logging.DEBUG):
            logging.debug(f"{self.address_string()} - {format % args}")


def create_handler_class(media_monitor):
    """Create a handler class with the media monitor injected."""
    def handler(*args, **kwargs):
        return NowPlayingHandler(*args, media_monitor=media_monitor, **kwargs)
    return handler

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Now Playing Server for OBS Studio')
    parser.add_argument('--port', type=int, default=8080, help='Server port (default: 8080)')
    parser.add_argument('--player', type=str, default='strawberry', help='Media player name (default: strawberry)')
    parser.add_argument('--interval', type=float, default=1.0, help='Update interval in seconds (default: 1.0)')
    parser.add_argument('--host', type=str, default='localhost', help='Host to bind to (default: localhost, use 0.0.0.0 for all interfaces)')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose logging')

    args = parser.parse_args()

    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )

    # Initialize media monitor
    media_monitor = MediaPlayerMonitor(args.player, args.interval)

    # Create server
    server_address = (args.host, args.port)  # <-- This was the key missing change
    handler_class = create_handler_class(media_monitor)
    httpd = HTTPServer(server_address, handler_class)

    try:
        media_monitor.start()
        host_display = "all interfaces" if args.host == '0.0.0.0' else args.host
        logging.info(f"Now Playing Server started at http://{args.host}:{args.port} ({host_display})")
        logging.info(f"Widget URL: http://{args.host}:{args.port}")
        logging.info(f"API URL: http://{args.host}:{args.port}/api/now-playing")
        logging.info("Press Ctrl+C to stop the server")

        httpd.serve_forever()

    except KeyboardInterrupt:
        logging.info("\nShutting down server...")
    finally:
        media_monitor.stop()
        httpd.server_close()
        logging.info("Server stopped")


if __name__ == '__main__':
    main()
