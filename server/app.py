import os
import json
import requests
from flask import Flask, render_template, request, jsonify
from datetime import datetime, date, timezone

# ===================================================
# Flask 앱 설정
# ===================================================
app = Flask(
    __name__,
    template_folder='../web',
    static_folder='../web',
    static_url_path=''
)

# ===================================================
# 데이터 파일 경로
# ===================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PATCH_FILE_PATH = os.path.join(BASE_DIR, 'data', 'patch.json')
MATCHUP_FILE_PATH = os.path.join(BASE_DIR, 'data', 'matchup.json')

# ===================================================
# 고정 대상 소환사 (테스트 시 URL 파라미터로 덮어쓸 수 있음)
# ===================================================
TARGET_RIOT_ID = "김한율#tuk"
# 

# ===================================================
# Riot API 서버 지역 설정
# ===================================================
ACCOUNT_REGION = "asia"    # Riot Account API (puuid 조회)
MATCH_REGION   = "asia"    # Match API (한국은 asia)
SUMMONER_REGION = "kr"     # Summoner/League API (한국 서버)


def load_json_data(file_path):
    """JSON 파일을 안전하게 읽어오는 함수"""
    if not os.path.exists(file_path):
        print(f"[Warning] File not found: {file_path}")
        return {}
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"[Error] JSON 파싱 실패 {file_path}: {e}")
        return {}
    except Exception as e:
        print(f"[Error] 파일 읽기 오류 {file_path}: {e}")
        return {}


def get_headers(api_key):
    return {"X-Riot-Token": api_key}


def select_patch(patches, last_active_date=None, is_dormant=False):
    """
    패치 데이터에서 조건에 맞는 단 1개의 패치를 반환.
    - is_dormant=True : 가장 오래된(과거) 패치 반환
    - is_dormant=False: 마지막 접속일과 가장 가까운 날짜의 패치 반환
    """
    patch_dates = []
    for date_str, info in patches.items():
        try:
            p_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            patch_dates.append((p_date, date_str, info))
        except ValueError:
            continue

    if not patch_dates:
        return None, None

    # 과거 순 정렬 (patch_dates[0]이 가장 오래된 패치)
    patch_dates.sort(key=lambda x: x[0])

    if is_dormant:
        # 장기 휴면 -> 가장 오래된 패치 (가장 포괄적인 복귀 가이드)
        chosen = patch_dates[0]
    else:
        # 정상 -> 마지막 접속일 이후에 나온 패치들 중 가장 가까운 것
        future_patches = [x for x in patch_dates if x[0] >= last_active_date]
        if future_patches:
            chosen = future_patches[0]  # 오름차순 정렬되어 있으므로 첫 번째 패치가 가장 가까운 미래 패치
        else:
            chosen = patch_dates[-1]    # 마지막 접속일이 모든 패치 배포일보다 최신인 경우 가장 최신 패치 선택

    return chosen[1], chosen[2]  # (date_str, patch_info)


# ===================================================
# 라우트 1: 메인 페이지 (정적 HTML 서빙)
# ===================================================
@app.route('/')
def index():
    matchups = load_json_data(MATCHUP_FILE_PATH)
    # 테스트용 파라미터 지원
    summoner_id = request.args.get('summoner', TARGET_RIOT_ID)
    return render_template('index.html', matchups=matchups, summoner_id=summoner_id)


# ===================================================
# 라우트 2: 브리핑 API (POST)
# ===================================================
@app.route('/api/briefing', methods=['POST'])
def briefing():
    """
    프론트엔드로부터 api_key를 받아 Riot API 3단계 호출 후
    소환사 마지막 접속일 계산 → 패치 매칭 → JSON 반환
    """
    payload = request.get_json()
    if not payload or not payload.get('api_key'):
        return jsonify({"error": "API 키가 누락되었습니다."}), 400

    api_key = payload['api_key'].strip()
    # 테스트용 소환사 ID 오버라이드 지원
    summoner_raw = payload.get('summoner', TARGET_RIOT_ID)

    # 닉네임#태그 파싱
    if '#' in summoner_raw:
        game_name, tag_line = summoner_raw.rsplit('#', 1)
    else:
        return jsonify({"error": "소환사 ID 형식이 올바르지 않습니다. (예: 닉네임#태그)"}), 400

    headers = get_headers(api_key)
    today = date.today()

    try:
        # ── STEP 1: PUUID 조회 ──────────────────────────────────
        account_url = (
            f"https://{ACCOUNT_REGION}.api.riotgames.com"
            f"/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
        )
        r1 = requests.get(account_url, headers=headers, timeout=10)
        if r1.status_code == 401:
            return jsonify({"error": "API 키가 유효하지 않습니다. Riot Developer Portal에서 발급된 키를 확인하세요."}), 401
        if r1.status_code == 404:
            return jsonify({"error": f"소환사 '{summoner_raw}'를 찾을 수 없습니다. 닉네임#태그를 다시 확인하세요."}), 404
        if r1.status_code != 200:
            return jsonify({"error": f"PUUID 조회 실패 (HTTP {r1.status_code})"}), 502

        puuid = r1.json().get('puuid')

        # ── STEP 2: 최근 매치 리스트 조회 ────────────────────────
        match_list_url = (
            f"https://{MATCH_REGION}.api.riotgames.com"
            f"/lol/match/v5/matches/by-puuid/{puuid}/ids"
            f"?queue=420&start=0&count=1"
        )
        r2 = requests.get(match_list_url, headers=headers, timeout=10)
        if r2.status_code != 200:
            return jsonify({"error": f"매치 리스트 조회 실패 (HTTP {r2.status_code})"}), 502

        match_ids = r2.json()

        patches = load_json_data(PATCH_FILE_PATH)
        matchups = load_json_data(MATCHUP_FILE_PATH)

        # ── 매치 기록 없음 → 즉시 휴면 처리 ──────────────────────
        if not match_ids:
            print(f"[Info] '{summoner_raw}' — 매치 기록 없음 → 장기 휴면 처리")
            patch_date_str, patch_info = select_patch(patches, is_dormant=True)
            return jsonify({
                "summoner_id": summoner_raw,
                "is_dormant": True,
                "last_active": "기록 없음",
                "diff_days": None,
                "error_message": f"'{summoner_raw}' 님의 최근 솔로 랭크 전적이 존재하지 않아 조회할 수 없습니다.",
                "selected_patch_date": patch_date_str,
                "selected_patch": patch_info,
                "matchups": matchups
            })

        # ── STEP 3: 최근 매치 상세 조회 → 게임 종료 시간 파악 ──────
        match_detail_url = (
            f"https://{MATCH_REGION}.api.riotgames.com"
            f"/lol/match/v5/matches/{match_ids[0]}"
        )
        r3 = requests.get(match_detail_url, headers=headers, timeout=10)
        if r3.status_code != 200:
            return jsonify({"error": f"매치 상세 조회 실패 (HTTP {r3.status_code})"}), 502

        match_data = r3.json()
        # gameEndTimestamp: epoch milliseconds
        game_end_ms = match_data['info'].get('gameEndTimestamp', 0)
        last_active_dt = datetime.fromtimestamp(game_end_ms / 1000, tz=timezone.utc).date()
        diff_days = (today - last_active_dt).days

        print(f"[Info] '{summoner_raw}' — 마지막 접속: {last_active_dt} ({diff_days}일 전)")

        # ── 휴면 판단 (120일 초과) ─────────────────────────────
        is_dormant = diff_days > 120
        patch_date_str, patch_info = select_patch(patches, last_active_date=last_active_dt, is_dormant=is_dormant)

        error_message = None
        if is_dormant:
            error_message = (
                f"마지막 접속일({last_active_dt})로부터 {diff_days}일이 경과하여 "
                f"'{summoner_raw}' 님의 전적을 실시간 조회할 수 없습니다. (기준: 4개월/120일)"
            )

        return jsonify({
            "summoner_id": summoner_raw,
            "is_dormant": is_dormant,
            "last_active": str(last_active_dt),
            "diff_days": diff_days,
            "error_message": error_message,
            "selected_patch_date": patch_date_str,
            "selected_patch": patch_info,
            "matchups": matchups
        })

    except requests.exceptions.Timeout:
        return jsonify({"error": "Riot API 서버 응답 시간 초과. 잠시 후 다시 시도해 주세요."}), 504
    except requests.exceptions.ConnectionError:
        return jsonify({"error": "네트워크 연결 오류. 인터넷 연결을 확인해 주세요."}), 503
    except Exception as e:
        print(f"[Error] 예기치 않은 오류: {e}")
        return jsonify({"error": f"서버 내부 오류가 발생했습니다: {str(e)}"}), 500


# ===================================================
# 서버 실행
# ===================================================
if __name__ == '__main__':
    print("=" * 52)
    print(" 교수님 전용 롤 복귀 브리핑 서버 시작")
    print(" 접속 주소: http://127.0.0.1:5000")
    print("=" * 52)
    app.run(host='127.0.0.1', port=5000, debug=True)
