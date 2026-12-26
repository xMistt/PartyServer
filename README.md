# PartyServer
A Fortnite HTTP server emulator written in Python. Tested & confirmed to work from 1.7.2 -> 5.41.

## Installation
1. Download Python
2. Install the required dependencies using `pip install -U -r requirements.txt`
3. Launch the `PartyServer.py` file
4. Redirect all requests to `127.0.0.1:8080`. The recommended way is to place [`UserEngine.ini`](UserEngine.ini) in `\FortniteGame\Config\` and launch `FortniteClient-Win64-Shipping.exe` with the following arguments:

   ```
   -epicportal -skippatchcheck -nobe -epicapp=Localhost -AUTH_TYPE=epic -AUTH_LOGIN=InvalidMCPUser -AUTH_PASSWORD=password -log
   ```

# Screenshots
![Ingame](screenshots/ingame.png)
![Lobby](screenshots/season-5-lobby.png)
![Locker](screenshots/locker.png)
![Stats](screenshots/stats.png)
