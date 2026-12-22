async function loadLeaderboard() {
    const body = document.getElementById("leaderboard-body");
    body.innerHTML = "";

    try {
        const response = await fetch("/leaderboard");
        if (!response.ok) {
            let detail = `Failed to load leaderboard (${response.status}).`;
            try {
                const err = await response.json();
                if (err.detail) detail = err.detail;
            } catch {}
            throw new Error(detail);
        }

        const players = await response.json();
        if (!players.length) {
            const tr = document.createElement("tr");
            const td = document.createElement("td");
            td.colSpan = 8;
            td.textContent = "No players found yet. Run scraper/pipeline.py to populate the database.";
            tr.appendChild(td);
            body.appendChild(tr);
            return;
        }

        players.forEach((player, index) => {
            const tr = document.createElement("tr");
            const values = [
                index + 1,
                player.name,
                player.uid,
                player.elo_rating,
                player.games_played,
                player.games_won,
                player.games_lost,
                player.games_drawn,
            ];
            values.forEach((val) => {
                const td = document.createElement("td");
                td.textContent = val;
                tr.appendChild(td);
            });
            body.appendChild(tr);
        });
    } catch (err) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 8;
        td.style.color = "#ef4444";
        td.textContent = err.message || "Could not load leaderboard.";
        tr.appendChild(td);
        body.appendChild(tr);
    }
}

loadLeaderboard();


