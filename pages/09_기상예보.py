import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

# ---------------------------------------------------------
# 1. 페이지 설정 및 네오-사이버 기상 HUD 스타일 CSS
# ---------------------------------------------------------
st.set_page_config(
    page_title="KMA HOLO-WEATHER HUD",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Noto+Sans+KR:wght@400;600;700&display=swap');

    .stApp {
        background: radial-gradient(circle at top right, #0f1c2e 0%, #070b14 60%, #04060a 100%);
        color: #e2e8f0;
        font-family: 'Noto Sans KR', sans-serif;
    }

    /* HUD 메인 헤더 */
    .hud-header {
        border-left: 4px solid #FF69B4;
        border-bottom: 1px solid rgba(0, 229, 255, 0.3);
        padding: 12px 20px;
        background: linear-gradient(90deg, rgba(255, 105, 180, 0.12) 0%, rgba(0, 229, 255, 0.04) 100%);
        border-radius: 0 12px 12px 0;
        margin-bottom: 20px;
    }
    .hud-title {
        font-family: 'Orbitron', 'Noto Sans KR', sans-serif;
        font-size: 1.8rem;
        font-weight: 900;
        letter-spacing: 2px;
        color: #00E5FF;
        text-shadow: 0 0 12px rgba(0, 229, 255, 0.6);
        margin: 0;
    }
    .hud-sub {
        font-size: 0.85rem;
        color: #94a3b8;
        margin-top: 4px;
    }

    /* 오늘 대형 기온 전광판 */
    .hero-panel {
        background: linear-gradient(135deg, rgba(16, 28, 48, 0.9) 0%, rgba(10, 16, 28, 0.95) 100%);
        border: 1px solid rgba(255, 105, 180, 0.5);
        box-shadow: 0 0 25px rgba(255, 105, 180, 0.15), inset 0 0 20px rgba(0, 229, 255, 0.08);
        border-radius: 16px;
        padding: 24px 30px;
        margin-bottom: 24px;
        position: relative;
        overflow: hidden;
    }
    .hero-badge {
        display: inline-block;
        background: rgba(255, 105, 180, 0.2);
        border: 1px solid #FF69B4;
        color: #FF69B4;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 20px;
        letter-spacing: 1px;
        margin-bottom: 10px;
    }
    .hero-temp {
        font-family: 'Orbitron', sans-serif;
        font-size: 4.5rem;
        font-weight: 900;
        line-height: 1.05;
        background: linear-gradient(90deg, #FF69B4, #00E5FF);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 4px 0;
    }
    .hero-meta-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
        gap: 10px;
        margin-top: 16px;
        padding-top: 16px;
        border-top: 1px dashed rgba(148, 163, 184, 0.25);
    }
    .meta-chip {
        background: rgba(15, 23, 42, 0.75);
        border: 1px solid rgba(0, 229, 255, 0.2);
        border-radius: 8px;
        padding: 8px 12px;
    }
    .meta-label {
        font-size: 0.72rem;
        color: #94a3b8;
    }
    .meta-val {
        font-size: 0.98rem;
        font-weight: 700;
        color: #f8fafc;
        margin-top: 2px;
    }

    /* 3일 예보 타임슬롯 카드 */
    .slot-card {
        background: rgba(13, 22, 38, 0.85);
        border: 1px solid rgba(0, 229, 255, 0.28);
        border-top: 3px solid #00E5FF;
        border-radius: 12px;
        padding: 16px;
        height: 100%;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .slot-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 20px rgba(0, 229, 255, 0.18);
        border-color: #FF69B4;
    }
    .slot-time {
        font-family: 'Orbitron', 'Noto Sans KR', sans-serif;
        font-size: 0.9rem;
        font-weight: 700;
        color: #00E5FF;
        letter-spacing: 0.5px;
    }
    .slot-temp {
        font-family: 'Orbitron', sans-serif;
        font-size: 2.1rem;
        font-weight: 800;
        color: #FF69B4;
        margin: 6px 0;
    }
    .slot-sky {
        font-size: 1.05rem;
        font-weight: 700;
        color: #f1f5f9;
        margin-bottom: 10px;
    }
    .slot-detail {
        font-size: 0.82rem;
        color: #cbd5e1;
        line-height: 1.65;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
        padding-top: 8px;
    }
    .slot-detail span {
        color: #7dd3fc;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. 전국 주요 행정구역 격자 좌표 (nx, ny) 데이터
# ---------------------------------------------------------
KOREA_GRID = {
    "서울특별시": {
        "종로구": (60, 127), "중구": (60, 127), "용산구": (60, 126), "성동구": (61, 127),
        "광진구": (62, 126), "동대문구": (61, 127), "중랑구": (62, 128), "성북구": (61, 127),
        "강북구": (61, 128), "도봉구": (61, 129), "노원구": (61, 129), "은평구": (59, 127),
        "서대문구": (59, 127), "마포구": (59, 127), "양천구": (58, 126), "강서구": (58, 126),
        "구로구": (58, 125), "금천구": (59, 124), "영등포구": (58, 126), "동작구": (59, 125),
        "관악구": (59, 125), "서초구": (61, 125), "강남구": (61, 126), "송파구": (62, 126),
        "강동구": (62, 126)
    },
    "부산광역시": {
        "중구·동구·영도구": (98, 74), "서구·사하구": (96, 74), "부산진구": (97, 75),
        "동래구·연제구": (98, 76), "남구·수영구": (99, 75), "북구·사상구": (96, 76),
        "해운대구": (99, 75), "금정구": (98, 77), "강서구": (96, 76), "기장군": (100, 77)
    },
    "대구광역시": {
        "중구·남구": (89, 90), "동구": (90, 91), "서구": (88, 90), "북구": (89, 91),
        "수성구": (89, 90), "달서구": (88, 90), "달성군": (86, 88), "군위군": (88, 99)
    },
    "인천광역시": {
        "중구·동구·미추홀구": (54, 125), "연수구": (55, 123), "남동구": (56, 124),
        "부평구": (55, 125), "계양구": (56, 126), "서구": (55, 126),
        "강화군": (51, 130), "옹진군(백령도)": (21, 135)
    },
    "광주광역시": {
        "동구": (60, 74), "서구": (59, 74), "남구": (59, 73), "북구": (59, 75), "광산구": (57, 74)
    },
    "대전광역시": {
        "동구": (68, 100), "중구": (68, 100), "서구": (67, 100), "유성구": (67, 101), "대덕구": (68, 100)
    },
    "울산광역시": {
        "중구": (102, 84), "남구": (102, 84), "동구": (104, 83), "북구": (103, 85), "울주군": (101, 84)
    },
    "세종특별자치시": {
        "세종시 전역": (66, 103)
    },
    "경기도": {
        "수원시": (60, 121), "성남시": (63, 124), "의정부시": (61, 130), "안양시": (59, 123),
        "부천시": (56, 125), "광명시": (58, 125), "평택시": (62, 114), "동두천시": (61, 134),
        "안산시": (58, 121), "고양시": (57, 128), "과천시": (60, 124), "구리시": (62, 127),
        "남양주시": (64, 128), "오산시": (62, 118), "시흥시": (57, 123), "군포시": (59, 122),
        "의왕시": (60, 122), "하남시": (64, 126), "용인시": (64, 119), "파주시": (56, 131),
        "이천시": (68, 121), "안성시": (65, 115), "김포시": (55, 128), "화성시": (57, 119),
        "광주시": (65, 123), "양주시": (61, 131), "포천시": (64, 134), "여주시": (71, 121),
        "연천군": (61, 138), "가평군": (69, 133), "양평군": (69, 125)
    },
    "강원특별자치도": {
        "춘천시": (73, 134), "원주시": (76, 122), "강릉시": (92, 131), "동해시": (97, 127),
        "태백시": (95, 119), "속초시": (87, 141), "삼척시": (98, 125), "홍천군": (75, 130),
        "횡성군": (77, 125), "영월군": (86, 119), "평창군": (84, 123), "정선군": (89, 123),
        "철원군": (65, 139), "화천군": (72, 139), "양구군": (77, 139), "인제군": (80, 138),
        "고성군": (85, 145), "양양군": (88, 138)
    },
    "충청북도": {
        "청주시": (69, 106), "충주시": (76, 114), "제천시": (81, 118), "보은군": (73, 103),
        "옥천군": (71, 99), "영동군": (74, 97), "증평군": (71, 110), "진천군": (68, 111),
        "괴산군": (74, 111), "음성군": (72, 113), "단양군": (84, 115)
    },
    "충청남도": {
        "천안시": (63, 110), "공주시": (63, 102), "보령시": (54, 100), "아산시": (60, 110),
        "서산시": (51, 110), "논산시": (62, 97), "계룡시": (65, 99), "당진시": (54, 112),
        "금산군": (69, 95), "부여군": (59, 99), "서천군": (55, 94), "청양군": (57, 103),
        "홍성군": (55, 106), "예산군": (58, 107), "태안군": (48, 109)
    },
    "전북특별자치도": {
        "전주시": (63, 89), "군산시": (56, 92), "익산시": (60, 91), "정읍시": (58, 83),
        "남원시": (68, 80), "김제시": (59, 88), "완주군": (63, 89), "진안군": (68, 88),
        "무주군": (72, 93), "장수군": (70, 85), "임실군": (66, 84), "순창군": (63, 79),
        "고창군": (56, 80), "부안군": (56, 87)
    },
    "전라남도": {
        "목포시": (50, 67), "여수시": (73, 66), "순천시": (70, 70), "나주시": (56, 71),
        "광양시": (73, 70), "담양군": (61, 78), "곡성군": (66, 77), "구례군": (69, 75),
        "고흥군": (66, 62), "보성군": (62, 66), "화순군": (61, 72), "장흥군": (59, 64),
        "강진군": (57, 63), "해남군": (54, 61), "영암군": (56, 66), "무안군": (52, 71),
        "함평군": (52, 72), "영광군": (52, 77), "장성군": (57, 77), "완도군": (57, 56),
        "진도군": (48, 59), "신안군": (50, 66)
    },
    "경상북도": {
        "포항시": (102, 94), "경주시": (100, 91), "김천시": (80, 96), "안동시": (91, 106),
        "구미시": (84, 96), "영주시": (89, 111), "영천시": (95, 93), "상주시": (81, 102),
        "문경시": (81, 106), "경산시": (91, 90), "의성군": (90, 101), "청송군": (96, 103),
        "영양군": (97, 108), "영덕군": (102, 103), "청도군": (91, 86), "고령군": (83, 87),
        "성주군": (83, 91), "칠곡군": (85, 93), "예천군": (86, 107), "봉화군": (90, 113),
        "울진군": (102, 115), "울릉군(울릉도)": (127, 127), "독도": (144, 123)
    },
    "경상남도": {
        "창원시": (90, 77), "진주시": (81, 75), "통영시": (87, 68), "사천시": (80, 71),
        "김해시": (95, 77), "밀양시": (92, 83), "거제시": (90, 69), "양산시": (97, 79),
        "의령군": (83, 78), "함안군": (86, 77), "창녕군": (87, 83), "고성군": (85, 71),
        "남해군": (77, 68), "하동군": (74, 73), "산청군": (76, 80), "함양군": (74, 84),
        "거창군": (77, 86), "합천군": (81, 84)
    },
    "제주특별자치도": {
        "제주시": (53, 38), "서귀포시": (52, 33), "성산(제주 동부)": (60, 37), "고산(제주 서부)": (46, 35)
    }
}

# ---------------------------------------------------------
# 3. 기상청 단기예보 API 호출 및 파싱 로직
# ---------------------------------------------------------
KST = timezone(timedelta(hours=9))

def get_latest_base_datetime(now_kst: datetime):
    """
    기상청 단기예보 발표 시각(02, 05, 08, 11, 14, 17, 20, 23시) 중
    API 제공 시각(발표 + 10분 이후)을 고려하여 가장 최신 base_date, base_time 반환
    """
    base_hours = [2, 5, 8, 11, 14, 17, 20, 23]
    # API 생성 지연(약 10~15분)을 감안해 15분 전 시각 기준으로 계산
    ref_time = now_kst - timedelta(minutes=15)
    
    valid_hours = [h for h in base_hours if h <= ref_time.hour]
    if valid_hours:
        base_date = ref_time.strftime("%Y%m%d")
        base_time = f"{max(valid_hours):02d}00"
    else:
        yesterday = ref_time - timedelta(days=1)
        base_date = yesterday.strftime("%Y%m%d")
        base_time = "2300"
    return base_date, base_time

@st.cache_data(ttl=600, show_spinner=False)
def fetch_kma_vilage_fcst(raw_api_key: str, nx: int, ny: int, base_date: str, base_time: str):
    """
    Encoding / Decoding 키 모두 자동 호환 처리하여 기상청 단기예보(getVilageFcst) 조회
    """
    # Encoding 키가 들어오면 Decoding 처리, 이미 Decoding 키면 그대로 유지
    decoded_key = unquote(raw_api_key.strip())
    
    url = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
    params = {
        "serviceKey": decoded_key,
        "pageNo": "1",
        "numOfRows": "1000",
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny
    }
    
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    
    header = data.get("response", {}).get("header", {})
    if header.get("resultCode") != "00":
        raise ValueError(f"기상청 API 오류 [{header.get('resultCode')}]: {header.get('resultMsg')}")
    
    items = data["response"]["body"]["items"]["item"]
    df = pd.DataFrame(items)
    return df

def decode_sky_pty(sky_code: str, pty_code: str):
    """하늘상태(SKY)와 강수형태(PTY) 코드를 직관적인 아이콘과 텍스트로 변환"""
    pty_map = {
        "0": None,
        "1": ("🌧️", "비"),
        "2": ("🌨️", "비/눈"),
        "3": ("❄️", "눈"),
        "4": ("🌦️", "소나기")
    }
    sky_map = {
        "1": ("☀️", "맑음"),
        "3": ("⛅", "구름많음"),
        "4": ("☁️", "흐림")
    }
    if str(pty_code) in pty_map and pty_map[str(pty_code)] is not None:
        return pty_map[str(pty_code)]
    return sky_map.get(str(sky_code), ("🌤️", "정보없음"))

def wind_deg_to_dir(deg_str: str):
    """풍향 각도(VEC)를 16방위 텍스트로 변환"""
    try:
        deg = float(deg_str)
        dirs = ["북(N)", "북북동", "북동(NE)", "동북동", "동(E)", "동남동", "남동(SE)", "남남동",
                "남(S)", "남남서", "남서(SW)", "서남서", "서(W)", "서북서", "북서(NW)", "북북서"]
        idx = int((deg + 11.25) // 22.5) % 16
        return f"{dirs[idx]} ({int(deg)}°)"
    except Exception:
        return "-"

def parse_forecast_table(df: pd.DataFrame):
    """
    단기예보 raw dataframe을 (fcstDate, fcstTime) 기준 피벗 테이블로 정제
    """
    pivoted = df.pivot_table(
        index=["fcstDate", "fcstTime"],
        columns="category",
        values="fcstValue",
        aggfunc="first"
    ).reset_index()
    
    pivoted["datetime"] = pd.to_datetime(pivoted["fcstDate"] + pivoted["fcstTime"], format="%Y%m%d%H%M")
    pivoted = pivoted.sort_values("datetime").reset_index(drop=True)
    return pivoted

# ---------------------------------------------------------
# 4. 사이드바: 지역 선택 및 시스템 상태
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### 🛰️ KMA RADAR CONTROL")
    st.caption("공공데이터포털 기상청 단기예보 실시간 연동")
    
    sido = st.selectbox("1️⃣ 시 / 도 선택", list(KOREA_GRID.keys()), index=0)
    sigungu = st.selectbox("2️⃣ 시 / 군 / 구 선택", list(KOREA_GRID[sido].keys()), index=0)
    nx, ny = KOREA_GRID[sido][sigungu]
    
    st.markdown("---")
    st.markdown(f"**선택 좌표 격자:** `X={nx}, Y={ny}`")
    if st.button("🔄 기상 데이터 강제 새로고침", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ---------------------------------------------------------
# 5. 메인 화면 렌더링
# ---------------------------------------------------------
now_kst = datetime.now(KST)
base_date, base_time = get_latest_base_datetime(now_kst)

st.markdown(f"""
<div class="hud-header">
    <div class="hud-title">🛰️ KMA ATMOSPHERIC TELEMETRY HUD</div>
    <div class="hud-sub">대상 구역: <b>{sido} {sigungu}</b> (격자 {nx}, {ny}) · 발표기준: {base_date[:4]}-{base_date[4:6]}-{base_date[6:]} {base_time[:2]}:00 KST</div>
</div>
""", unsafe_allow_html=True)

# 시크릿 키 확인
if "kma_api" not in st.secrets:
    st.error("🚨 Streamlit Secrets에 `kma_api`가 설정되어 있지 않습니다. App Settings > Secrets에서 `kma_api = \"발급받은키\"`를 추가해 주세요.")
    st.stop()

raw_key = st.secrets["kma_api"]

try:
    with st.spinner(f"🛰️ 기상청 위성/예보 서버에서 [{sido} {sigungu}] 데이터를 수신 중..."):
        raw_df = fetch_kma_vilage_fcst(raw_key, nx, ny, base_date, base_time)
        fcst_df = parse_forecast_table(raw_df)
except Exception as e:
    st.error(f"데이터 수신 중 오류가 발생했습니다: {e}")
    st.info("💡 공공데이터포털에서 '기상청_단기예보 ((구)_동네예보) 조회서비스' 활용신청 승인 상태 및 `kma_api` 키 값을 확인해 주세요.")
    st.stop()

# ---------------------------------------------------------
# 6. [섹션 1] 오늘 현재(가장 가까운 시각) 대형 기온 & 전 항목 HUD
# ---------------------------------------------------------
today_str = now_kst.strftime("%Y%m%d")
now_naive = now_kst.replace(tzinfo=None)

# 현재 시각과 가장 가까운 예보 행 찾기
fcst_df["time_diff"] = (fcst_df["datetime"] - now_naive).abs()
current_row = fcst_df.loc[fcst_df["time_diff"].idxmin()]

cur_temp = current_row.get("TMP", "-")
cur_sky_icon, cur_sky_text = decode_sky_pty(current_row.get("SKY", "1"), current_row.get("PTY", "0"))
cur_pop = current_row.get("POP", "-")
cur_pcp = current_row.get("PCP", "강수없음")
cur_sno = current_row.get("SNO", "적설없음")
cur_reh = current_row.get("REH", "-")
cur_wsd = current_row.get("WSD", "-")
cur_vec = wind_deg_to_dir(current_row.get("VEC", "-"))
cur_uuu = current_row.get("UUU", "-")
cur_vvv = current_row.get("VVV", "-")
cur_wav = current_row.get("WAV", "-")

# 오늘 일최저(TMN) / 일최고(TMX) 추출 (단기예보 데이터 내 존재 시)
today_rows = fcst_df[fcst_df["fcstDate"] == today_str]
tmn_vals = today_rows["TMN"].dropna().tolist() if "TMN" in today_rows else []
tmx_vals = today_rows["TMX"].dropna().tolist() if "TMX" in today_rows else []
tmn_disp = f"{float(tmn_vals[0]):.1f}°C" if tmn_vals else f"{today_rows['TMP'].astype(float).min():.1f}°C"
tmx_disp = f"{float(tmx_vals[0]):.1f}°C" if tmx_vals else f"{today_rows['TMP'].astype(float).max():.1f}°C"

col_hero_left, col_hero_right = st.columns([1.2, 2.3])

with col_hero_left:
    st.markdown(f"""
    <div class="hero-panel">
        <div class="hero-badge">TODAY · {now_kst.strftime('%Y.%m.%d (%a)')} · {current_row['fcstTime'][:2]}:00 기준</div>
        <div style="font-size: 1.25rem; font-weight: 700; color: #e2e8f0;">{sido} {sigungu}</div>
        <div class="hero-temp">{cur_temp}°C</div>
        <div style="font-size: 1.35rem; font-weight: 700; color: #00E5FF; margin-top: 4px;">
            {cur_sky_icon} {cur_sky_text}
        </div>
        <div style="font-size: 0.88rem; color: #94a3b8; margin-top: 8px;">
            오늘 최저 <b style="color:#38bdf8;">{tmn_disp}</b> / 오늘 최고 <b style="color:#FF69B4;">{tmx_disp}</b>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_hero_right:
    st.markdown(f"""
    <div class="hero-panel">
        <div class="hero-badge">ALL TELEMETRY PARAMETERS · 전체 기상 관측·예보 제원</div>
        <div class="hero-meta-grid">
            <div class="meta-chip"><div class="meta-label">💧 습도 (REH)</div><div class="meta-val">{cur_reh}%</div></div>
            <div class="meta-chip"><div class="meta-label">☔ 강수확률 (POP)</div><div class="meta-val">{cur_pop}%</div></div>
            <div class="meta-chip"><div class="meta-label">🌧️ 1시간 강수량 (PCP)</div><div class="meta-val">{cur_pcp}</div></div>
            <div class="meta-chip"><div class="meta-label">❄️ 1시간 신적설 (SNO)</div><div class="meta-val">{cur_sno}</div></div>
            <div class="meta-chip"><div class="meta-label">💨 풍속 (WSD)</div><div class="meta-val">{cur_wsd} m/s</div></div>
            <div class="meta-chip"><div class="meta-label">🧭 풍향 (VEC)</div><div class="meta-val">{cur_vec}</div></div>
            <div class="meta-chip"><div class="meta-label">↔️ 동서바람 (UUU)</div><div class="meta-val">{cur_uuu} m/s</div></div>
            <div class="meta-chip"><div class="meta-label">↕️ 남북바람 (VVV)</div><div class="meta-val">{cur_vvv} m/s</div></div>
            <div class="meta-chip"><div class="meta-label">🌊 파고 (WAV)</div><div class="meta-val">{cur_wav} m</div></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ---------------------------------------------------------
# 7. [섹션 2] 지금부터 3일간 예보 (아침 · 정오 · 저녁) 카드 보드
# ---------------------------------------------------------
st.markdown("### 📅 3-DAY TACTICAL FORECAST (아침 · 정오 · 저녁)")

target_dates = [(now_kst + timedelta(days=i)).strftime("%Y%m%d") for i in range(3)]
day_labels = ["오늘 (TODAY)", "내일 (TOMORROW)", "모레 (DAY +2)"]

# 시간대 슬롯 매핑 (가장 근접한 정시 예보 탐색: 아침 07~09시, 정오 12시, 저녁 18~20시)
time_slots = [
    ("🌅 아침 (08:00)", ["0800", "0900", "0700", "0600"]),
    ("☀️ 정오 (12:00)", ["1200", "1300", "1100"]),
    ("🌙 저녁 (19:00)", ["1900", "1800", "2000", "2100"])
]

for d_idx, d_str in enumerate(target_dates):
    day_df = fcst_df[fcst_df["fcstDate"] == d_str]
    pretty_date = f"{d_str[:4]}-{d_str[4:6]}-{d_str[6:]}"
    
    # 해당 날짜의 최저/최고 기온 계산
    if not day_df.empty:
        d_min = day_df["TMP"].astype(float).min()
        d_max = day_df["TMP"].astype(float).max()
        range_str = f"최저 {d_min:.1f}°C · 최고 {d_max:.1f}°C"
    else:
        range_str = "데이터 수신 대기"

    st.markdown(f"#### 🔹 {day_labels[d_idx]} — `{pretty_date}` ({range_str})")
    cols = st.columns(3)
    
    for s_idx, (slot_title, candidate_times) in enumerate(time_slots):
        with cols[s_idx]:
            matched_row = None
            for ct in candidate_times:
                sub = day_df[day_df["fcstTime"] == ct]
                if not sub.empty:
                    matched_row = sub.iloc[0]
                    break
            
            if matched_row is not None:
                t_val = matched_row.get("TMP", "-")
                s_icon, s_txt = decode_sky_pty(matched_row.get("SKY", "1"), matched_row.get("PTY", "0"))
                pop = matched_row.get("POP", "-")
                pcp = matched_row.get("PCP", "강수없음")
                sno = matched_row.get("SNO", "적설없음")
                reh = matched_row.get("REH", "-")
                wsd = matched_row.get("WSD", "-")
                vec = wind_deg_to_dir(matched_row.get("VEC", "-"))
                wav = matched_row.get("WAV", "-")
                actual_t = f"{matched_row['fcstTime'][:2]}:00"
                
                st.markdown(f"""
                <div class="slot-card">
                    <div class="slot-time">{slot_title} <small style="color:#64748b;">({actual_t} 예보)</small></div>
                    <div class="slot-temp">{t_val}°C</div>
                    <div class="slot-sky">{s_icon} {s_txt}</div>
                    <div class="slot-detail">
                        • <span>강수확률:</span> {pop}% &nbsp;|&nbsp; <span>습도:</span> {reh}%<br>
                        • <span>강수량:</span> {pcp} &nbsp;|&nbsp; <span>신적설:</span> {sno}<br>
                        • <span>바람:</span> {vec} {wsd}m/s<br>
                        • <span>파고:</span> {wav}m
                    </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="slot-card" style="opacity:0.6;">
                    <div class="slot-time">{slot_title}</div>
                    <div class="slot-temp">--°C</div>
                    <div class="slot-sky">⏳ 예보 범위 외</div>
                    <div class="slot-detail">현재 발표 시각({base_time[:2]}:00) 기준 이미 경과했거나 아직 생성되지 않은 시간대입니다.</div>
                </div>
                """, unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------
# 8. [섹션 3] 3일간 시간별 기온 & 강수확률 네온 그래프
# ---------------------------------------------------------
st.markdown("### 📈 72-HOUR THERMAL & PRECIPITATION WAVEFORM")

chart_df = fcst_df[fcst_df["fcstDate"].isin(target_dates)].copy()
if not chart_df.empty:
    chart_df["TMP_num"] = chart_df["TMP"].astype(float)
    chart_df["POP_num"] = chart_df["POP"].astype(float)

    fig = go.Figure()

    # 기온 라인 (핫핑크 네온)
    fig.add_trace(go.Scatter(
        x=chart_df["datetime"],
        y=chart_df["TMP_num"],
        mode="lines+markers",
        name="기온 (°C)",
        line=dict(color="#FF69B4", width=3),
        marker=dict(size=6, color="#FF69B4", line=dict(width=1, color="#ffffff")),
        yaxis="y1"
    ))

    # 강수확률 바 (스카이블루 반투명)
    fig.add_trace(go.Bar(
        x=chart_df["datetime"],
        y=chart_df["POP_num"],
        name="강수확률 (%)",
        marker=dict(color="rgba(0, 229, 255, 0.25)", line=dict(color="#00E5FF", width=1)),
        yaxis="y2"
    ))

    fig.update_layout(
        paper_bgcolor="rgba(10, 16, 28, 0.8)",
        plot_bgcolor="rgba(10, 16, 28, 0.4)",
        font=dict(color="#e2e8f0"),
        height=340,
        margin=dict(l=20, r=20, t=30, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(gridcolor="rgba(255,255,255,0.07)", tickformat="%m/%d %H시"),
        yaxis=dict(title="기온 (°C)", gridcolor="rgba(255,255,255,0.07)", zeroline=False),
        yaxis2=dict(title="강수확률 (%)", overlaying="y", side="right", range=[0, 100], showgrid=False)
    )
    st.plotly_chart(fig, use_container_width=True)
