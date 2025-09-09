// Now Playing Widget JavaScript
let lastTrackHash = '';
let updateInterval = 1000; // Default fallback

function formatTime(seconds) {
    if (!seconds || seconds < 0) return '0:00';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return mins + ':' + (secs < 10 ? '0' : '') + secs;
}

async function updateNowPlaying() {
    try {
        const response = await fetch('/api/now-playing');
        const data = await response.json();

        // Update the interval if the server provides it
        if (data.updateInterval) {
            updateInterval = data.updateInterval;
        }

        const trackHash = `${data.artist}-${data.title}-${data.status}`;

        const titleElement = document.getElementById('track-title');
        const artistElement = document.getElementById('track-artist');
        const widget = document.getElementById('now-playing-widget');
        const albumArt = document.getElementById('album-art');
        const musicNote = document.getElementById('music-note');
        const progressFill = document.getElementById('progress-fill');
        const currentTime = document.getElementById('current-time');
        const totalTime = document.getElementById('total-time');

        if (data.status === 'Playing' && data.title !== 'No music playing') {
            titleElement.textContent = data.title;
            artistElement.textContent = data.artist;

            // Handle album art - now properly handles local file URLs
            if (data.artUrl && data.artUrl !== '' && data.artUrl !== 'Unknown') {
                albumArt.src = data.artUrl;
                albumArt.style.display = 'block';
                musicNote.style.display = 'none';
            } else {
                albumArt.style.display = 'none';
                musicNote.style.display = 'block';
            }

            // Update progress bar
            const progress = Math.min(100, Math.max(0, data.progress || 0));
            progressFill.style.width = progress + '%';
            currentTime.textContent = formatTime(data.position);
            totalTime.textContent = formatTime(data.length);

            widget.classList.remove('hidden');
            widget.classList.add('playing');
        } else {
            widget.classList.remove('playing');
            widget.classList.add('hidden');
        }

        lastTrackHash = trackHash;
    } catch (error) {
        console.error('Failed to update now playing:', error);
    }
}

// Initialize the widget
async function initWidget() {
    // Get initial data to set correct update interval
    try {
        const response = await fetch('/api/now-playing');
        const data = await response.json();
        if (data.updateInterval) {
            updateInterval = data.updateInterval;
        }
    } catch (error) {
        console.error('Failed to get initial data:', error);
    }

    // Update immediately
    await updateNowPlaying();

    // Set up regular updates with the server's interval
    setInterval(updateNowPlaying, updateInterval);
}

// Start the widget when DOM is loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initWidget);
} else {
    initWidget();
}