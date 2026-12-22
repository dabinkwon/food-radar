#!/usr/bin/env bash
# 내 컴퓨터(Git Bash)에서 실행해 AWS 서버에 배포한다.
#
#   ./deploy/deploy.sh frontend   화면만 빌드해서 올린다
#   ./deploy/deploy.sh backend    서버 코드만 올리고 재시작한다
#   ./deploy/deploy.sh all        둘 다
#   ./deploy/deploy.sh backup     서버의 db.sqlite3를 내려받는다
#
# 서버 주소와 키 파일이 다르면 환경 변수로 바꾼다.
#   DEPLOY_HOST=1.2.3.4 DEPLOY_KEY=/c/경로/키.pem ./deploy/deploy.sh all
set -euo pipefail

HOST="${DEPLOY_HOST:-16.178.144.94}"
KEY="${DEPLOY_KEY:-/c/Users/SSAFY/Downloads/food-radar-key.pem}"
REMOTE="ubuntu@${HOST}"
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new)
SCP=(scp -i "$KEY" -o StrictHostKeyChecking=accept-new)

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

[ -f "$KEY" ] || { echo "키 파일을 찾을 수 없습니다: $KEY"; exit 1; }

# master의 최신 커밋만 배포한다. 머지되지 않은 작업이 서버에 올라가는 것을 막는다.
check_master() {
  local branch
  branch="$(git rev-parse --abbrev-ref HEAD)"
  if [ "$branch" != "master" ]; then
    echo "master 브랜치에서만 배포합니다. 지금은 '$branch' 입니다. (git checkout master && git pull)"
    exit 1
  fi
  git fetch -q origin
  if [ "$(git rev-parse HEAD)" != "$(git rev-parse origin/master)" ]; then
    echo "로컬 master가 서버(origin/master)와 다릅니다. git pull 후 다시 실행하세요."
    exit 1
  fi
  if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "커밋하지 않은 변경이 있습니다. 화면 빌드에는 포함되지만 서버 코드에는 포함되지 않습니다."
  fi
}

deploy_frontend() {
  echo "== 프론트 빌드"
  # node_modules가 없을 때만 설치한다. 윈도우에서는 npm ci가 node_modules를 지우다가
  # 다른 프로그램(VS Code, 개발 서버)이 쓰는 파일 때문에 중간에 실패해 폴더가 망가질 수 있다.
  if [ ! -d frontend/node_modules ]; then
    (cd frontend && npm ci)
  fi
  (cd frontend && npm run build)
  echo "== 프론트 업로드"
  "${SCP[@]}" -rq frontend/dist "$REMOTE:~/frontend-dist.new"
  # 새 폴더를 올린 뒤 한 번에 바꿔서, 올리는 동안에도 사이트가 끊기지 않게 한다.
  "${SSH[@]}" "$REMOTE" 'rm -rf ~/frontend-dist.old && { [ -d ~/frontend-dist ] && mv ~/frontend-dist ~/frontend-dist.old || true; } && mv ~/frontend-dist.new ~/frontend-dist && rm -rf ~/frontend-dist.old'
  echo "프론트 배포 완료"
}

deploy_backend() {
  echo "== 백엔드 압축"
  local zip="$ROOT/.deploy-food-radar.zip"
  git archive --format=zip -o "$zip" HEAD
  echo "== 백엔드 업로드"
  "${SCP[@]}" -q "$zip" "$REMOTE:~/food-radar.zip"
  rm -f "$zip"
  echo "== 서버에서 적용"
  # .env와 db.sqlite3는 zip에 들어 있지 않아 덮어써지지 않는다.
  "${SSH[@]}" "$REMOTE" 'set -e
    cd ~/app && unzip -oq ~/food-radar.zip
    cd backend
    ./venv/bin/pip install -q -r requirements.txt
    ./venv/bin/python manage.py migrate --noinput
    ./venv/bin/python manage.py collectstatic --noinput > /dev/null
    sudo systemctl restart food-radar
    sleep 2
    sudo systemctl is-active food-radar
    curl -s -o /dev/null -w "API 응답: %{http_code}\n" -H "Host: '"$HOST"'" http://127.0.0.1:8000/api/v1/ingredients/'
  echo "백엔드 배포 완료"
}

backup_db() {
  local out="$HOME/db-backup-$(date +%Y%m%d-%H%M%S).sqlite3"
  "${SCP[@]}" -q "$REMOTE:~/app/backend/db.sqlite3" "$out"
  echo "백업 저장: $out (사용자 정보가 들어 있으니 git에 올리지 마세요)"
}

case "${1:-}" in
  frontend) check_master; deploy_frontend ;;
  backend)  check_master; deploy_backend ;;
  all)      check_master; deploy_backend; deploy_frontend ;;
  backup)   backup_db ;;
  *) echo "사용법: ./deploy/deploy.sh [frontend|backend|all|backup]"; exit 1 ;;
esac

echo "확인: http://${HOST}"
