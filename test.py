from datetime import datetime
import requests

# ================= 설정 구역 =================
# 1. 라이엇 개발자 사이트(developer.riotgames.com)에서 로그인 후 받은 키를 넣으세요.
# (⚠️ 주의: 개발자 키는 24시간마다 만료되므로 안 되면 새로 발급받아야 합니다!)
API_KEY = "RGAPI-c608bf98-8160-4ce9-9fb8-169d992799ed"

# 2. 조회하고 싶은 롤 닉네임과 태그를 적으세요.
RIOT_ID = "김한율#tuk"
# ============================================

def get_latest_lol_info(riot_id, api_key):
    # '#' 기준으로 닉네임과 태그 분리
    name, tag = riot_id.split('#')
    headers = {"X-Riot-Token": api_key}
    
    print(f"🔍 [{riot_id}] 사용자의 정보를 조회하는 중...")

    # [1단계] Riot ID로 고유 식별자(PUUID) 찾기
    account_url = f"https://asia.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{name}/{tag}"
    res = requests.get(account_url, headers=headers)
    if res.status_code != 200:
        return f"❌ 사용자 조회 실패 (에러 코드: {res.status_code})"
    puuid = res.json().get("puuid")

    # [2단계] PUUID로 가장 최근 플레이한 매치 ID 1개 가져오기
    match_url = f"https://asia.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids?start=0&count=1"
    res = requests.get(match_url, headers=headers)
    if res.status_code != 200 or not res.json():
        return "❌ 최근 매치 기록을 찾을 수 없거나 휴면 계정입니다."
    latest_match_id = res.json()[0]

    # [3단계] 매치 ID로 게임 종료 시간 및 패치 버전 가져오기
    detail_url = f"https://asia.api.riotgames.com/lol/match/v5/matches/{latest_match_id}"
    res = requests.get(detail_url, headers=headers)
    if res.status_code != 200:
        return "❌ 매치 상세 정보 조회 실패"
    
    info = res.json().get("info", {})
    
    # 밀리초 단위를 초 단위로 바꾸어 날짜 변환 (예: 2026-06-12)
    timestamp = info.get("gameEndTimestamp") / 1000
    last_date = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d')
    
    # 전체 버전 스트링(예: 15.24.11.22)에서 앞의 두 자리 패치 번호만 추출 (예: 15.24)
    v_parts = info.get("gameVersion", "0.0").split('.')
    patch_ver = f"{v_parts[0]}.{v_parts[1]}"

    # 결과물 출력용 텍스트 반환
    return f"\n✅ 조회 완료!\n- 마지막 접속일: {last_date}\n- 마지막 패치 버전: {patch_ver}"


# 프로그램 실행
if __name__ == "__main__":
    if "여기_안에_" in API_KEY:
        print("⚠️ 에러: 코드를 실행하기 전에 API_KEY 변수에 실제 라이엇 발급 키를 넣어주세요!")
    else:
        result_message = get_latest_lol_info(RIOT_ID, API_KEY)
        print(result_message)