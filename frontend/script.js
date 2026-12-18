
document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // 1. GET HTML ELEMENTS
    // ==========================================

    const startButton = document.getElementById("startButton");
    const studioStartButton = document.getElementById("studioStartButton");
    const stopButton = document.getElementById("stopButton");

    const playButton = document.getElementById("playButton");
    const previousButton = document.getElementById("previousButton");
    const nextButton = document.getElementById("nextButton");

    const trackTitle = document.getElementById("trackTitle");
    const trackArtist = document.getElementById("trackArtist");
    const albumCover = document.getElementById("albumCover");

    const currentTime = document.getElementById("currentTime");
    const totalTime = document.getElementById("totalTime");
    const progressFill = document.getElementById("progressFill");


    // ==========================================
    // 2. PAGE NAVIGATION
    // ==========================================

    const pageSections = {
        home: document.getElementById("homeView"),
        gesture: document.getElementById("gestureView"),
        "now-playing": document.getElementById("nowPlayingView"),
        recent: document.getElementById("recentView"),
        liked: document.getElementById("likedView")
    };


    function showPage(pageName) {

        // Hide all pages
        Object.values(pageSections).forEach(section => {

            if (section) {
                section.hidden = true;
            }

        });

        // Show selected page
        const selectedPage = pageSections[pageName];

        if (selectedPage) {
            selectedPage.hidden = false;
        }

        // Update active sidebar link
        document.querySelectorAll(".nav-link").forEach(link => {

            link.classList.toggle(
                "active",
                link.dataset.page === pageName
            );

        });

        // Load songs when opening library pages
        if (pageName === "recent") {
            loadRecentlyPlayed();
        }

        if (pageName === "liked") {
            loadLikedSongs();
        }

        // Refresh current track
        if (pageName === "now-playing") {
            updateCurrentTrack();
        }

    }


    // Sidebar navigation
    document.querySelectorAll(".nav-link").forEach(link => {

        link.addEventListener("click", event => {

            event.preventDefault();

            const pageName = link.dataset.page;

            if (pageName && pageSections[pageName]) {
                showPage(pageName);
            }

        });

    });


    // Quick access navigation
    document.querySelectorAll(".quick-card").forEach(card => {

        card.addEventListener("click", () => {

            const pageName = card.dataset.page;

            if (pageName && pageSections[pageName]) {
                showPage(pageName);
            }

        });

    });



    // ==========================================
    // 3. FORMAT DATE
    // ==========================================

    function formatDate(dateValue) {

        if (!dateValue) {
            return "—";
        }

        const date = new Date(dateValue);

        if (Number.isNaN(date.getTime())) {
            return "—";
        }

        return date.toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
            year: "numeric"
        });

    }



    // ==========================================
    // 4. DISPLAY SONGS
    // ==========================================

    function displaySongs(songs, containerId, countId, dateKey) {

        const container = document.getElementById(containerId);
        const countElement = document.getElementById(countId);

        if (!container) return;

        container.innerHTML = "";

        // Handle missing song data
        if (!Array.isArray(songs)) {
            songs = [];
        }

        // Update song count
        if (countElement) {

            countElement.textContent =
                `${songs.length} ${songs.length === 1 ? "song" : "songs"}`;

        }

        // Empty library
        if (songs.length === 0) {

            container.textContent = "No songs found.";

            return;
        }


        // Create individual song rows
        songs.forEach((song, index) => {

            const songRow = document.createElement("div");
            songRow.className = "song-row";


            // Song number
            const number = document.createElement("span");

            number.className = "song-number";
            number.textContent = index + 1;


            // Main song information
            const main = document.createElement("div");

            main.className = "song-main";


            // Album artwork
            const image = document.createElement("img");

            image.className = "song-art";
            image.alt = "Album artwork";

            if (song.album_art) {

                image.src = song.album_art;

            } else {

                image.style.visibility = "hidden";

            }


            // Song details
            const details = document.createElement("div");

            details.className = "song-details";


            const title = document.createElement("h3");

            title.textContent = song.title || "Unknown Track";


            const artist = document.createElement("p");

            artist.textContent = song.artist || "Unknown Artist";


            details.appendChild(title);
            details.appendChild(artist);

            main.appendChild(image);
            main.appendChild(details);


            // Album name
            const album = document.createElement("span");

            album.className = "song-album";
            album.textContent = song.album || "Unknown Album";


            // Date played or added
            const date = document.createElement("span");

            date.className = "song-date";

            date.textContent = formatDate(song[dateKey]);


            // Add everything to song row
            songRow.appendChild(number);
            songRow.appendChild(main);
            songRow.appendChild(album);
            songRow.appendChild(date);

            container.appendChild(songRow);

        });

    }



    // ==========================================
    // 5. RECENTLY PLAYED
    // ==========================================

    async function loadRecentlyPlayed() {

        const container = document.getElementById("recentSongsList");

        if (!container) return;

        container.textContent = "Loading recently played songs...";

        try {

            const response = await fetch(
                "http://127.0.0.1:8000/spotify/recently-played"
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Could not load recently played songs"
                );

            }

            displaySongs(
                data.songs,
                "recentSongsList",
                "recentSongCount",
                "played_at"
            );

        } catch (error) {

            console.error("Recently played error:", error);

            container.textContent = error.message;

        }

    }



    // ==========================================
    // 6. LIKED SONGS
    // ==========================================

    async function loadLikedSongs() {

        const container = document.getElementById("likedSongsList");

        if (!container) return;

        container.textContent = "Loading liked songs...";

        try {

            const response = await fetch(
                "http://127.0.0.1:8000/spotify/liked"
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Could not load liked songs"
                );

            }

            displaySongs(
                data.songs,
                "likedSongsList",
                "likedSongCount",
                "added_at"
            );

        } catch (error) {

            console.error("Liked songs error:", error);

            container.textContent = error.message;

        }

    }



    // ==========================================
    // 7. FORMAT PLAYBACK TIME
    // ==========================================

    function formatTime(milliseconds) {

        const totalSeconds = Math.floor(milliseconds / 1000);

        const minutes = Math.floor(totalSeconds / 60);

        const seconds = totalSeconds % 60;

        return `${minutes}:${String(seconds).padStart(2, "0")}`;

    }



    // ==========================================
    // 8. UPDATE CURRENT TRACK
    // ==========================================

    async function updateCurrentTrack() {

        try {

            const response = await fetch(
                "http://127.0.0.1:8000/spotify/current"
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Could not get Spotify track"
                );

            }

            const track = data.track;


            // No song playing
            if (!track) {

                trackTitle.textContent = "No song playing";

                trackArtist.textContent = "Play something on Spotify";

                albumCover.innerHTML =
                    '<i class="fa-solid fa-music"></i>';

                currentTime.textContent = "0:00";

                totalTime.textContent = "0:00";

                progressFill.style.width = "0%";

                playButton.innerHTML =
                    '<i class="fa-solid fa-play"></i>';


                const nowTitle =
                    document.getElementById("nowPlayingTitle");

                const nowArtist =
                    document.getElementById("nowPlayingArtist");

                const nowCover =
                    document.getElementById("nowPlayingCover");

                if (nowTitle) {
                    nowTitle.textContent = "No song playing";
                }

                if (nowArtist) {
                    nowArtist.textContent = "Play something on Spotify";
                }

                if (nowCover) {
                    nowCover.innerHTML =
                        '<i class="fa-solid fa-music"></i>';
                }

                return;

            }


            // Update title and artist
            trackTitle.textContent =
                track.title || "Unknown Track";

            trackArtist.textContent =
                track.artist || "Unknown Artist";


            // Update album artwork
            if (track.album_art) {

                albumCover.innerHTML = `
                    <img src="${track.album_art}" alt="Album Cover">
                `;

            } else {

                albumCover.innerHTML =
                    '<i class="fa-solid fa-music"></i>';

            }


            // Update Now Playing page
            const nowTitle =
                document.getElementById("nowPlayingTitle");

            const nowArtist =
                document.getElementById("nowPlayingArtist");

            const nowCover =
                document.getElementById("nowPlayingCover");


            if (nowTitle) {
                nowTitle.textContent = track.title || "Unknown Track";
            }

            if (nowArtist) {
                nowArtist.textContent = track.artist || "Unknown Artist";
            }

            if (nowCover) {

                if (track.album_art) {

                    nowCover.innerHTML = `
                        <img src="${track.album_art}" alt="Album Cover">
                    `;

                } else {

                    nowCover.innerHTML =
                        '<i class="fa-solid fa-music"></i>';

                }

            }


            // Playback progress
            const progress = track.progress_ms || 0;

            const duration = track.duration_ms || 0;


            currentTime.textContent = formatTime(progress);

            totalTime.textContent = formatTime(duration);


            const percentage = duration > 0
                ? (progress / duration) * 100
                : 0;


            progressFill.style.width = `${percentage}%`;


            // Play / Pause icon
            if (track.is_playing) {

                playButton.innerHTML =
                    '<i class="fa-solid fa-pause"></i>';

            } else {

                playButton.innerHTML =
                    '<i class="fa-solid fa-play"></i>';

            }

        } catch (error) {

            console.error("Spotify update error:", error);

        }

    }



    // ==========================================
    // 9. GESTURE CONTROL
    // ==========================================

    async function startGestureControl() {

        try {

            const response = await fetch(
                "http://127.0.0.1:8000/gesture/start",
                {
                    method: "POST"
                }
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Could not start gestures"
                );

            }

            const status = document.getElementById("gestureStatus");

            if (status) {
                status.textContent = "Gesture control is active.";
            }

            alert(data.message);

        } catch (error) {

            alert(error.message);

        }

    }


    if (startButton) {

        startButton.addEventListener(
            "click",
            startGestureControl
        );

    }


    if (studioStartButton) {

        studioStartButton.addEventListener(
            "click",
            startGestureControl
        );

    }


    // Stop gesture control
    if (stopButton) {

        stopButton.addEventListener("click", async () => {

            try {

                const response = await fetch(
                    "http://127.0.0.1:8000/gesture/stop",
                    {
                        method: "POST"
                    }
                );

                const data = await response.json();

                if (!response.ok) {

                    throw new Error(
                        data.detail || "Could not stop gestures"
                    );

                }

                const status =
                    document.getElementById("gestureStatus");

                if (status) {
                    status.textContent = "Gesture control is inactive.";
                }

                alert(data.message);

            } catch (error) {

                alert(error.message);

            }

        });

    }



    // ==========================================
    // 10. SPOTIFY PLAYER ACTIONS
    // ==========================================

    async function spotifyAction(action) {

        try {

            const response = await fetch(
                `http://127.0.0.1:8000/spotify/${action}`,
                {
                    method: "POST"
                }
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.detail || "Spotify action failed"
                );

            }

            console.log(data.message);

            // Refresh track after Spotify action
            setTimeout(updateCurrentTrack, 500);

        } catch (error) {

            alert(error.message);

        }

    }


    // Play / Pause
    if (playButton) {

        playButton.addEventListener("click", async () => {

            const icon = playButton.querySelector("i");

            const isPlaying = icon &&
                icon.classList.contains("fa-pause");

            await spotifyAction(
                isPlaying ? "pause" : "play"
            );

        });

    }


    // Previous track
    if (previousButton) {

        previousButton.addEventListener("click", () => {

            spotifyAction("previous");

        });

    }


    // Next track
    if (nextButton) {

        nextButton.addEventListener("click", () => {

            spotifyAction("next");

        });

    }



    // ==========================================
    // 11. INITIALIZATION
    // ==========================================

    // Open Home page
    showPage("home");

    // Load current Spotify track
    updateCurrentTrack();

    // Refresh player every 2 seconds
    setInterval(updateCurrentTrack, 2000);

});
