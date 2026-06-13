/* ================================================================
   LAST FIT — script.js
   프론트엔드 비동기 통신 및 UI 동적 렌더링
   ================================================================ */

// ── 챔피언 이미지 키 매핑 (DDragon CDN용) ─────────────────────
const CHAMPION_KEYS = {
    "세트": "Sett",
    "가렌": "Garen",
    "아트록스": "Aatrox",
    "이렐리아": "Irelia",
    "잭스": "Jax",
    "다리우스": "Darius",
    "티모": "Teemo",
    "피오라": "Fiora",
    "제이스": "Jayce",
    "말파이트": "Malphite",
    "오른": "Ornn",
    "트린다미어": "Tryndamere",
    "요네": "Yone",
    "사이온": "Sion",
    "갱플랭크": "Gangplank",
    "쉔": "Shen",
    "케일": "Kayle",
    "신지드": "Singed",
    "올라프": "Olaf",
    "우르곳": "Urgot",
    "오공": "MonkeyKing",
    "리븐": "Riven",
    "카시오페아": "Cassiopeia",
    "문도": "DrMundo",
    "일라오이": "Illaoi",
    "카밀": "Camille",
    "아칼리": "Akali",
    "판테온": "Pantheon",
    "야스오": "Yasuo",
    "요릭": "Yorick",
    "크산테": "Ksante",
    "클레드": "Kled",
    "그라가스": "Gragas",
    "자크": "Zac",
    "하이머딩거": "Heimerdinger",
    "그웬": "Gwen",
    "퀸": "Quinn",
    "레넥톤": "Renekton",
    "워윅": "Warwick",
    "베인": "Vayne",
    "블라디미르": "Vladimir",
    "애니비아": "Anivia",
    "나서스": "Nasus",
    "모데카이저": "Mordekaiser",
    "뽀삐": "Poppy",
    "케넨": "Kennen",
    "암베사": "Ambessa",
    "초가스": "Chogath",
    "나르": "Gnar",
    "럼블": "Rumble",
    "볼리베어": "Volibear",
    "탐 켄치": "TahmKench",
    "나피리": "Naafiri",
    "리산드라": "Lissandra",
    "트런들": "Trundle",
    "바루스": "Varus",
    "라이즈": "Ryze",
    "신 짜오": "XinZhao",
    "마스터 이": "MasterYi",
    "우디르": "Udyr",
    "말자하": "Malzahar",
    "오로라": "Aurora"
};

function getChampionImageUrl(name) {
    const key = CHAMPION_KEYS[name];
    if (key) return `https://ddragon.leagueoflegends.com/cdn/14.24.1/img/champion/${key}.png`;
    return "";
}

// ── 로딩 표시 토글 ───────────────────────────────────────────
function setLoading(active) {
    const overlay = document.getElementById('loading-overlay');
    const btn     = document.getElementById('btn-generate');
    if (active) {
        overlay.style.display = 'flex';
        btn.disabled = true;
    } else {
        overlay.style.display = 'none';
        btn.disabled = false;
    }
}

// ── 오류 메시지 표시 ─────────────────────────────────────────
function showError(msg) {
    const box  = document.getElementById('input-error');
    const text = document.getElementById('input-error-text');
    text.textContent = msg;
    box.style.display = 'flex';
}

function hideError() {
    document.getElementById('input-error').style.display = 'none';
}

// ── 상태 배너 업데이트 ────────────────────────────────────────
function updateStatusBanner(data) {
    document.getElementById('dash-summoner-name').textContent = data.summoner_id;
    document.getElementById('dash-last-active').textContent   =
        data.last_active === "기록 없음" ? "기록 없음" : data.last_active;
    document.getElementById('dash-diff-days').textContent     =
        data.diff_days !== null ? `${data.diff_days}일` : "—";

    const statusEl   = document.getElementById('dash-account-status');
    const statusIcon = document.getElementById('dash-status-icon');

    if (data.is_dormant) {
        statusEl.textContent   = "장기 비활성";
        statusEl.style.color   = "#ff7777";
        statusIcon.className   = "fa-solid fa-circle-xmark";
        statusIcon.style.color = "#dd4444";
    } else {
        statusEl.textContent   = "정상 조회됨";
        statusEl.style.color   = "#4caf50";
        statusIcon.className   = "fa-solid fa-circle-check";
        statusIcon.style.color = "#4caf50";
    }
}

// ── 패치 브리핑 렌더링 ────────────────────────────────────────
function renderPatchBriefing(data) {
    const { is_dormant, error_message, selected_patch, selected_patch_date, summoner_id } = data;

    // 플레이스홀더 숨기기
    document.getElementById('patch-placeholder').style.display = 'none';

    // 휴면 경고 카드
    const dormantCard = document.getElementById('dormant-warning-card');
    if (is_dormant) {
        document.getElementById('warning-title').textContent  = `'${summoner_id}' 전적 조회 불가`;
        document.getElementById('warning-detail').textContent = error_message;
        dormantCard.style.display = 'flex';
    } else {
        dormantCard.style.display = 'none';
    }

    // 패치 브리핑 카드
    const patchCard = document.getElementById('selected-patch-card');
    if (selected_patch) {
        document.getElementById('patch-version-tag').innerHTML =
            `<i class="fa-solid fa-shield-halved"></i> 패치 v${selected_patch.version}`;
        document.getElementById('patch-date-tag').innerHTML =
            `<i class="fa-regular fa-calendar-days"></i> ${selected_patch_date} 배포 기준`;

        // 핵심 변화 목록
        const changesList = document.getElementById('patch-changes-list');
        changesList.innerHTML = '';
        (selected_patch.important_changes || []).forEach(change => {
            const li = document.createElement('li');
            li.innerHTML = `<i class="fa-solid fa-circle-chevron-right text-gold"></i><span>${change}</span>`;
            changesList.appendChild(li);
        });



        patchCard.style.display = 'block';
    }
}

// ── 최신 메타 렌더링 (항상 가장 최신 패치의 메타 노출) ─────────
function renderLatestMeta(data) {
    const { selected_patch, selected_patch_date } = data;
    if (!selected_patch) return;

    const container  = document.getElementById('meta-container');
    const placeholder = document.getElementById('meta-placeholder');
    const metaList   = document.getElementById('meta-list');
    const patchLabel = document.getElementById('meta-patch-label');

    placeholder.style.display = 'none';
    patchLabel.textContent = `ACTIVE IN PATCH ${selected_patch.version}`;
    metaList.innerHTML = '';

    (selected_patch.meta || []).forEach(item => {
        const li = document.createElement('li');
        li.innerHTML = `
            <div class="meta-icon-wrap"><i class="fa-solid fa-map-location-dot"></i></div>
            <span>${item}</span>
        `;
        metaList.appendChild(li);
    });

    container.style.display = 'flex';

    // 메타 패널 부제목 업데이트
    document.getElementById('meta-panel-subtitle').textContent =
        `${selected_patch_date} 배포 v${selected_patch.version} 기준`;
}




// ── 매치업 분석기 셀렉터 초기화 ──────────────────────────────
function initMatchupAnalyzer(matchups) {
    if (!matchups || Object.keys(matchups).length === 0) return;

    const myChampSelect  = document.getElementById('my-champ-select');
    const oppChampSelect = document.getElementById('opp-champ-select');
    const placeholderCard  = document.getElementById('analyzer-placeholder');
    const resultCard       = document.getElementById('matchup-result-card');

    // 내 챔피언 목록 채우기
    myChampSelect.innerHTML = '<option value="" selected disabled>챔피언 선택</option>';
    Object.keys(matchups).forEach(champ => {
        const opt = document.createElement('option');
        opt.value = champ;
        opt.textContent = champ;
        myChampSelect.appendChild(opt);
    });

    // 이벤트: 내 챔피언 선택 변경
    myChampSelect.addEventListener('change', (e) => {
        const myChamp = e.target.value;
        oppChampSelect.innerHTML = '<option value="" selected disabled>상대 챔피언 선택</option>';
        resultCard.style.display = 'none';
        placeholderCard.style.display = 'flex';

        if (myChamp && matchups[myChamp]) {
            oppChampSelect.disabled = false;
            Object.keys(matchups[myChamp]).forEach(opp => {
                const opt = document.createElement('option');
                opt.value = opp;
                opt.textContent = opp;
                oppChampSelect.appendChild(opt);
            });
        } else {
            oppChampSelect.disabled = true;
            oppChampSelect.innerHTML = '<option value="" selected disabled>내 챔피언을 먼저 선택하세요</option>';
        }
    });

    // 이벤트: 상대 챔피언 선택 변경
    oppChampSelect.addEventListener('change', (e) => {
        const myChamp  = myChampSelect.value;
        const oppChamp = e.target.value;

        if (myChamp && oppChamp && matchups[myChamp] && matchups[myChamp][oppChamp]) {
            const detail = matchups[myChamp][oppChamp];

            document.getElementById('result-self-img').src  = getChampionImageUrl(myChamp);
            document.getElementById('result-self-img').alt  = myChamp;
            document.getElementById('result-self-name').textContent  = myChamp;

            document.getElementById('result-opp-img').src   = getChampionImageUrl(oppChamp);
            document.getElementById('result-opp-img').alt   = oppChamp;
            document.getElementById('result-opp-name').textContent  = oppChamp;

            document.getElementById('result-items-text').textContent   = detail.item;
            document.getElementById('result-tips-text').textContent    = detail.tip;
            document.getElementById('result-warning-text').textContent = detail.warning;

            placeholderCard.style.display = 'none';
            resultCard.style.display      = 'block';

            setTimeout(() => {
                resultCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            }, 100);
        } else {
            resultCard.style.display      = 'none';
            placeholderCard.style.display = 'flex';
        }
    });
}

// ── 메인: 대시보드 생성 ───────────────────────────────────────
async function generateBriefing() {
    hideError();

    const apiKey = document.getElementById('api-key-input').value.trim();
    if (!apiKey) {
        showError("API 키를 입력해 주세요.");
        return;
    }
    if (!apiKey.startsWith('RGAPI-')) {
        showError("유효한 Riot API 키 형식이 아닙니다. 'RGAPI-'로 시작하는 키를 입력하세요.");
        return;
    }

    setLoading(true);

    try {
        const response = await fetch('/api/briefing', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                api_key: apiKey,
                summoner: SUMMONER_ID   // HTML에서 Jinja2가 주입한 소환사 ID
            })
        });

        const data = await response.json();

        if (!response.ok) {
            showError(data.error || `오류가 발생했습니다. (HTTP ${response.status})`);
            setLoading(false);
            return;
        }

        // ── 대시보드 표시 ──────────────────────────────────────
        document.getElementById('dashboard-main').style.display = 'block';

        // 소환사 배지 상태 업데이트
        document.getElementById('summoner-status-display').innerHTML =
            `<span class="status-dot ${data.is_dormant ? 'error' : 'online'}"></span>` +
            (data.is_dormant ? '조회 불가 (장기 비활성)' : `${data.diff_days}일 전 마지막 접속`);

        updateStatusBanner(data);
        renderPatchBriefing(data);
        renderLatestMeta(data);

        initMatchupAnalyzer(data.matchups);

        // 대시보드로 스무스 스크롤
        setTimeout(() => {
            document.getElementById('dashboard-main').scrollIntoView({ behavior: 'smooth' });
        }, 200);

    } catch (err) {
        console.error('[LAST FIT] 오류:', err);
        showError("서버와의 통신에 실패했습니다. Flask 서버가 실행 중인지 확인하세요.");
    } finally {
        setLoading(false);
    }
}

// ── Enter 키로 대시보드 생성 지원 ────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    const apiInput = document.getElementById('api-key-input');
    if (apiInput) {
        apiInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') generateBriefing();
        });
    }

    console.log(
        "%c[LAST FIT]%c 김한율 교수님 전용 복귀 브리핑 시스템 Ready.",
        "color: #c8aa6e; font-weight: bold; font-size: 13px;",
        "color: #7a8a9a; font-size: 11px;"
    );
});
