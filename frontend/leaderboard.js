async function loadLeaderboard(){

    const response= await fetch("/leaderboard");
    const players= await response.json();
    const body= document.getElementById("leaderboard-body");

    body.innerHTML= "";

    players.forEach((player, index)=>{
        body.innerHTML += `
            <tr>
                <td>${index+1}</td>
                <td>${player.name}</td>
                <td>${player.uid}</td>
                <td>${player.elo_rating}</td>
                <td>${player.games_played}</td>
                <td>${player.games_won}</td>
                <td>${player.games_lost}</td>
                <td>${player.games_drawn}</td>
            </tr>
        `;
    });
}

loadLeaderboard();


