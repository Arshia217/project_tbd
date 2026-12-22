let ws = null;

// client-side game state
let mySymbol = null;          // "X" or "O" assigned at game start
let myTurn = false;           // whether it's currently this client's turn
let gameActive = false;       // false during lobby, true during a game
let pendingChallenger = null; // uid of whoever challenged us, waiting on accept/decline

// DOM references
const lobbyView = document.getElementById("lobby-view");
const gameView = document.getElementById("game-view");
const userGrid = document.getElementById("user-grid");
const statusBar = document.getElementById("status-bar");
const gameStatus = document.getElementById("game-status");
const gameResult = document.getElementById("game-result");
const boardEl = document.getElementById("board");
const challengeBanner = document.getElementById("challenge-banner");
const challengeText = document.getElementById("challenge-text");
const btnBack = document.getElementById("btn-back");

function getMyUid() {
    return window._myUid;
}

function sendWs(payload) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(payload));
    }
}

function formatRatingText(msg) {
    const uid = getMyUid();
    if (msg.rating_updates && msg.rating_updates[uid] !== undefined) {
        return `Your new Elo rating: ${msg.rating_updates[uid]}`;
    }
    return "Ratings updated.";
}

function connectWebSocket() {
    // Match page protocol so HTTPS deployments use wss:// instead of blocked ws://
    const wsProtocol = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${wsProtocol}//${location.host}/ws`);

    ws.onopen = () => {
        statusBar.textContent = "Connected. Waiting for players...";
    };

    ws.onclose = (event) => {
        if (event.code === 4001) {
            window.location.href = "/login.html";
            return;
        }
        statusBar.textContent = "Disconnected from server.";
    };

    ws.onerror = () => {
        statusBar.textContent = "WebSocket connection error.";
    };

    // handle all incoming server messages
    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);

        if (msg.type === "lobby_update") {
            // server pushes this whenever anyone connects or disconnects
            renderLobby(msg.users);
        }

        else if (msg.type === "challenge_received") {
            // someone clicked our card in the lobby - show accept/decline banner
            pendingChallenger = msg.challenger;
            challengeText.textContent = `${msg.challenger_name} is challenging you!`;
            challengeBanner.style.display = "block";
        }

        else if (msg.type === "challenge_declined") {
            statusBar.textContent = `${msg.by_name || msg.by} declined your challenge.`;
        }

        else if (msg.type === "game_start") {
            // server created a room - switch from lobby view to game view
            mySymbol = msg.your_symbol;
            gameActive = true;
            pendingChallenger = null;
            challengeBanner.style.display = "none";
            showGame();
            myTurn = msg.turn === getMyUid();
            renderBoard(msg.board);
            // server sends whose turn it is by uid - check if it's ours
            gameStatus.textContent = myTurn
                ? `Your turn (${mySymbol}) vs ${msg.opponent_name}`
                : `${msg.opponent_name}'s turn — waiting...`;
            gameResult.textContent = "";
            btnBack.style.display = "none";
        }

        else if (msg.type === "board_update") {
            // server broadcasts this after every valid move
            if (msg.status === "finished") {
                gameActive = false;
                myTurn = false;
                renderBoard(msg.board);
                const won = msg.winner === getMyUid();
                gameResult.textContent = won ? "You win!" : "You lose.";
                gameStatus.textContent = formatRatingText(msg);
                btnBack.style.display = "inline-block";
            } else if (msg.status === "draw") {
                gameActive = false;
                myTurn = false;
                renderBoard(msg.board);
                gameResult.textContent = "It's a draw!";
                gameStatus.textContent = formatRatingText(msg);
                btnBack.style.display = "inline-block";
            } else {
                // game still ongoing - update whose turn it is
                myTurn = msg.turn === getMyUid();
                renderBoard(msg.board);
                gameStatus.textContent = myTurn
                    ? `Your turn (${mySymbol})`
                    : `Opponent's turn — waiting...`;
            }
        }

        else if (msg.type === "opponent_disconnected") {
            // opponent closed browser mid-game - forfeit win awarded by server
            gameActive = false;
            myTurn = false;
            gameResult.textContent = "Opponent disconnected. You win by forfeit!";
            gameStatus.textContent = "Ratings updated.";
            btnBack.style.display = "inline-block";
        }

        else if (msg.type === "error") {
            statusBar.textContent = msg.detail || "Action failed.";
        }
    };
}

// Fetch own uid FIRST before opening WebSocket so the very first lobby_update
// always filters out our own user card cleanly.
fetch("/api/me", { credentials: "include" })
    .then(r => {
        if (!r.ok) {
            window.location.href = "/login.html";
            return null;
        }
        return r.json();
    })
    .then(data => {
        if (!data) return;
        window._myUid = data.uid;
        connectWebSocket();
    })
    .catch(() => {
        statusBar.textContent = "Failed to verify session. Is the server running?";
    });

function renderLobby(users) {
    statusBar.textContent = `${users.length} player(s) online`;
    userGrid.innerHTML = "";
    const others = users.filter(u => u.uid !== window._myUid);

    if (others.length === 0) {
        const empty = document.createElement("p");
        empty.className = "empty-lobby";
        empty.textContent = "No other players in the lobby yet. Have a friend log in!";
        userGrid.appendChild(empty);
        return;
    }

    others.forEach(u => {
        const card = document.createElement("div");
        card.className = "user-card";
        const nameEl = document.createElement("div");
        nameEl.className = "uname";
        nameEl.textContent = u.name;
        const eloEl = document.createElement("div");
        eloEl.className = "uelo";
        eloEl.textContent = `ELO: ${u.elo_rating}`;
        card.appendChild(nameEl);
        card.appendChild(eloEl);
        // clicking a card sends a challenge to that player
        card.onclick = () => {
            sendWs({ type: "challenge", target: u.uid });
            statusBar.textContent = `Challenge sent to ${u.name}...`;
        };
        userGrid.appendChild(card);
    });
}

function renderBoard(board) {
    boardEl.innerHTML = "";
    board.forEach((cell, i) => {
        const div = document.createElement("div");
        div.className = "cell" + (cell ? ` taken ${cell}` : "");
        div.textContent = cell || "";
        // only attach click handler if cell is empty and it's our turn
        if (!cell && gameActive && myTurn) {
            div.onclick = () => {
                // send move to server - server validates and broadcasts result
                sendWs({ type: "move", cell: i });
            };
        }
        boardEl.appendChild(div);
    });
}

function showGame() {
    lobbyView.classList.remove("active");
    gameView.classList.add("active");
}

function showLobby() {
    // reset all game state and return to lobby
    gameView.classList.remove("active");
    lobbyView.classList.add("active");
    gameActive = false;
    myTurn = false;
    mySymbol = null;
}

document.getElementById("btn-accept").onclick = () => {
    if (!pendingChallenger) return;
    // tell server we accepted - it will create the room and send game_start to both
    sendWs({ type: "accept", challenger: pendingChallenger });
    pendingChallenger = null;
    challengeBanner.style.display = "none";
};

document.getElementById("btn-decline").onclick = () => {
    if (!pendingChallenger) return;
    sendWs({ type: "decline", challenger: pendingChallenger });
    challengeBanner.style.display = "none";
    pendingChallenger = null;
};

// return to lobby after game ends
btnBack.onclick = showLobby;