# Spaarpot

Dashboard voor terugkerende kosten, met opslag in SQLite.

## Starten op de Raspberry Pi

    git clone https://github.com/arjan-io/spaarpot.git
    cd spaarpot
    docker compose up -d --build

Open daarna http://<ip-van-de-pi>:8180

- Bijwerken: `git pull && docker compose up -d --build`
- Back-up: `docker compose stop && cp data/spaarpot.db spaarpot-backup.db && docker compose start`

Er is geen wachtwoord: alleen voor je thuisnetwerk, zet poort 8180 niet open naar internet.
