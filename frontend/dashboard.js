// open persistent WebSocket connection to server
const ws = new WebSocket(`ws://${location.host}/ws`);

// client-side game state
let mySymbol = null;       // "X" or "O" assigned at game start
let myTurn = false;        // whether it's currently this client's turn
let gameActive = false;    // false during lobby, true during a game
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

ws.onopen = () => { statusBar.textContent = "Connected. Waiting for players..."; };
ws.onclose = () => { statusBar.textContent = "Disconnected."; };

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
        alert("Your challenge was declined.");
    }

    else if (msg.type === "game_start") {
        // server created a room - switch from lobby view to game view
        mySymbol = msg.your_symbol;
        gameActive = true;
        challengeBanner.style.display = "none";
        showGame();
        renderBoard(msg.board);
        // server sends whose turn it is by uid - check if it's ours
        myTurn = msg.turn === getMyUid();
        gameStatus.textContent = myTurn
            ? `Your turn (${mySymbol})`
            : `Opponent's turn — waiting...`;
        gameResult.textContent = "";
        btnBack.style.display = "none";
    }

    else if (msg.type === "board_update") {
        // server broadcasts this after every valid move
        renderBoard(msg.board);

        if (msg.status === "finished") {
            gameActive = false;
            const won = msg.winner === getMyUid();
            gameResult.textContent = won ? "You win!" : "You lose.";
            gameStatus.textContent = `Ratings updated.`;
            btnBack.style.display = "inline-block";
        } else if (msg.status === "draw") {
            gameActive = false;
            gameResult.textContent = "It's a draw!";
            gameStatus.textContent = "Ratings updated.";
            btnBack.style.display = "inline-block";
        } else {
            // game still ongoing - update whose turn it is
            myTurn = msg.turn === getMyUid();
            gameStatus.textContent = myTurn
                ? `Your turn (${mySymbol})`
                : `Opponent's turn — waiting...`;
        }
    }

    else if (msg.type === "opponent_disconnected") {
        // opponent closed browser mid-game - forfeit win awarded by server
        gameActive = false;
        gameResult.textContent = "Opponent disconnected. You win by forfeit!";
        btnBack.style.display = "inline-block";
    }

    else if (msg.type === "error") {
        alert(msg.detail);
    }
};

function getMyUid() {
    // returns uid fetched from /api/me on page load
    return window._myUid;
}

// fetch own uid from server using session cookie set during login
// needed to filter self from lobby and to check whose turn it is
fetch("/api/me", { credentials: "include" })
    .then(r => r.ok ? r.json() : null)
    .then(data => { if (data) window._myUid = data.uid; })
    .catch(() => {});

function renderLobby(users) {
    statusBar.textContent = `${users.length} player(s) online`;
    userGrid.innerHTML = "";
    users.forEach(u => {
        // skip our own card
        if (u.uid === window._myUid) return;
        const card = document.createElement("div");
        card.className = "user-card";
        card.innerHTML = `<div class="uname">${u.name}</div><div class="uelo">ELO: ${u.elo_rating}</div>`;
        // clicking a card sends a challenge to that player
        card.onclick = () => {
            ws.send(JSON.stringify({ type: "challenge", target: u.uid }));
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
                ws.send(JSON.stringify({ type: "move", cell: i }));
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
    ws.send(JSON.stringify({ type: "accept", challenger: pendingChallenger }));
    challengeBanner.style.display = "none";
};

document.getElementById("btn-decline").onclick = () => {
    if (!pendingChallenger) return;
    ws.send(JSON.stringify({ type: "decline", challenger: pendingChallenger }));
    challengeBanner.style.display = "none";
    pendingChallenger = null;
};

// return to lobby after game ends
btnBack.onclick = showLobby;