# Page, Java API, Postgres

cd ~/Desktop/projects/event-management-system
run update ~/Desktop/projects/knowledge-centre/update.sh . frontend
API_PORT=$((PORT - 10000))

# 1. Database (skipped if it is already running)
[ -n "$(docker ps -q -f name=^ems-postgres$)" ] || run database docker compose up --no-recreate postgres &
until docker exec ems-postgres pg_isready -q -U postgres; do sleep 1; done

# 2. Java API, on its own port because 8080 is often taken
set -a; [ ! -f .env ] || . ./.env; set +a
run api java -Ddw.server.type=simple -Ddw.server.applicationContextPath=/ -Ddw.server.connector.type=http -Ddw.server.connector.bindHost=127.0.0.1 -Ddw.server.connector.port=$API_PORT -jar target/event-management-system-1.0-SNAPSHOT.jar server config.yml &
while ! (: < /dev/tcp/127.0.0.1/$API_PORT) 2>/dev/null && kill -0 $!; do sleep 1; done
kill -0 $!  # stop here if the API did not start

# 3. Page
cd frontend
export VITE_API_URL=http://127.0.0.1:$API_PORT
run page npx vite --host 127.0.0.1 --port $PORT --strictPort
