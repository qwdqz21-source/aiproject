import streamlit as st
from google import genai
from google.genai import types

# ---------------------------------------------------------
# 1. 페이지 설정 및 사이버틱 네온 HUD 커스텀 CSS
# ---------------------------------------------------------
st.set_page_config(
    page_title="CYBER-REFLECT // AI 소감문 합성기",
    page_icon="⚡",
    layout="wide",
)

CYBER_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Noto+Sans+KR:wght@300;400;500;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Noto Sans KR', sans-serif;
    background-color: #07090F;
    color: #E0F7FA;
}

.stApp {
    background: radial-gradient(circle at 15% 15%, #111936 0%, #07090F 55%, #05060A 100%);
}

/* 사이버틱 헤더 배너 */
.hud-header {
    border: 1px solid #00F5D4;
    background: linear-gradient(90deg, rgba(0,245,212,0.12) 0%, rgba(255,105,180,0.12) 100%);
    box-shadow: 0 0 18px rgba(0, 245, 212, 0.25);
    padding: 1.4rem 1.8rem;
    border-radius: 6px;
    margin-bottom: 1.5rem;
    position: relative;
}

.hud-title {
    font-family: 'Orbitron', 'Noto Sans KR', sans-serif;
    font-size: 1.85rem;
    font-weight: 900;
    letter-spacing: 2px;
    color: #00F5D4;
    text-shadow: 0 0 10px rgba(0, 245, 212, 0.7);
    margin: 0;
}

.hud-subtitle {
    font-size: 0.92rem;
    color: #FF69B4;
    letter-spacing: 1px;
    margin-top: 0.35rem;
    font-weight: 500;
}

/* 섹션 카드 */
.hud-panel {
    border: 1px solid rgba(0, 245, 212, 0.35);
    background-color: rgba(13, 19, 33, 0.75);
    border-radius: 6px;
    padding: 1.1rem 1.3rem;
    margin-bottom: 1rem;
    box-shadow: inset 0 0 12px rgba(0, 245, 212, 0.08);
}

.hud-cat-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #FF69B4;
    border-bottom: 1px dashed rgba(255, 105, 180, 0.45);
    padding-bottom: 0.4rem;
    margin-bottom: 0.75rem;
}

/* 입력 위젯 스타일링 */
.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stTextArea > div > div > textarea {
    background-color: #0D1321 !important;
    color: #00F5D4 !important;
    border: 1px solid #00F5D4 !important;
    border-radius: 4px !important;
}

/* 버튼 네온 효과 */
.stButton > button {
    width: 100%;
    font-family: 'Orbitron', 'Noto Sans KR', sans-serif;
    font-weight: 700;
    font-size: 1.05rem;
    letter-spacing: 1.5px;
    color: #07090F !important;
    background: linear-gradient(90deg, #00F5D4 0%, #FF69B4 100%) !important;
    border: none !important;
    border-radius: 4px !important;
    padding: 0.75rem 1rem !important;
    box-shadow: 0 0 16px rgba(0, 245, 212, 0.5);
    transition: all 0.2s ease-in-out;
}

.stButton > button:hover {
    box-shadow: 0 0 26px rgba(255, 105, 180, 0.85);
    transform: translateY(-1px);
}

/* 결과 출력 박스 */
.output-terminal {
    border: 1px solid #FF69B4;
    background-color: rgba(10, 14, 26, 0.92);
    box-shadow: 0 0 20px rgba(255, 105, 180, 0.25);
    border-radius: 6px;
    padding: 1.5rem;
    line-height: 1.85;
    font-size: 1.02rem;
    color: #F0F8FF;
    white-space: pre-wrap;
}

.tag-ok {
    display: inline-block;
    background: rgba(0, 245, 212, 0.15);
    border: 1px solid #00F5D4;
    color: #00F5D4;
    padding: 2px 9px;
    border-radius: 12px;
    font-size: 0.82rem;
    margin: 3px;
}

.tag-miss {
    display: inline-block;
    background: rgba(255, 105, 180, 0.12);
    border: 1px solid #FF69B4;
    color: #FF69B4;
    padding: 2px 9px;
    border-radius: 12px;
    font-size: 0.82rem;
    margin: 3px;
}
</style>
"""
st.markdown(CYBER_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. 30개 핵심 키워드 데이터 정의
# ---------------------------------------------------------
KEYWORDS_DATA = {
    "1. 동기 및 시작 (계기)": [
        ("계기", "어떤 일이 일어나거나 변화하게 된 원인"),
        ("기대감", "앞으로 다가올 일에 대한 설레는 마음"),
        ("호기심", "새롭고 신기한 것에 끌리는 마음"),
        ("설렘", "마음이 가라앉지 않고 들떠서 두근거림"),
        ("낯설음", "이전에 본 적이 없어 익숙하지 않은 느낌"),
        ("도전", "어려운 일이나 새로운 영역에 맞섬"),
    ],
    "2. 경험 및 태도 (과정)": [
        ("몰입", "어떤 일에 깊이 파고들어 빠짐"),
        ("협력", "힘을 합하여 서로 도움"),
        ("소통", "뜻이 서로 통하여 오해가 없음"),
        ("시행착오", "여러 번 실패를 거듭하면서 해결책을 찾음"),
        ("배려", "도와주거나 보살펴 주려고 마음을 씀"),
        ("책임감", "맡아서 해야 할 임무를 중히 여기는 마음"),
        ("인내심", "괴로움이나 어려움을 참고 견디는 마음"),
        ("끈기", "쉽게 단념하지 아니하고 끈질기게 견디어 나가는 기운"),
    ],
    "3. 성찰 및 변화 (깨달음)": [
        ("깨달음", "깊이 생각한 끝에 어떤 이치를 알게 됨"),
        ("성찰", "자기의 마음을 반성하고 살핌"),
        ("터닝포인트(전환점)", "어떤 상황이 다른 방향으로 바뀌는 계기"),
        ("시야", "사물을 보거나 생각하는 범위"),
        ("관점", "사물이나 현상을 관찰할 때 그 사람이 보고 생각하는 태도나 방향"),
        ("가치관", "인간이 자기를 포함한 세계나 그 속의 사상에 대하여 가지는 평가의 근본적 태도"),
        ("성장", "몸이나 마음이 자라서 성숙해짐"),
        ("보람", "어떤 일을 한 뒤에 얻어지는 좋은 결과나 만족감"),
        ("뿌듯함", "벅찬 느낌이나 만족감이 가득함"),
        ("감사함", "고맙게 여기는 마음"),
    ],
    "4. 향후 계획 (다짐)": [
        ("다짐", "앞으로 어떻게 하겠다고 굳게 마음먹음"),
        ("발판", "어떤 일의 토대나 기반이 되는 기회"),
        ("원동력", "어떤 일을 추진하는 데 근원이 되는 힘"),
        ("실천", "생각한 바를 실제로 행함"),
        ("적용", "알맞게 이용하거나 맞추어 씀"),
        ("도약", "더 높은 단계로 발전함"),
    ],
}

# ---------------------------------------------------------
# 3. 상단 HUD 헤더
# ---------------------------------------------------------
st.markdown(
    """
    <div class="hud-header">
        <div class="hud-title">⚡ CYBER-REFLECT // NEURAL LOG GENERATOR</div>
        <div class="hud-subtitle">[SYSTEM STATUS: ONLINE] 키워드 매트릭스 기반 사이버틱 소감문 합성 엔진</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 4. 기본 파라미터 입력 섹션
# ---------------------------------------------------------
col_left, col_right = st.columns([1, 1.35], gap="large")

with col_left:
    st.markdown('<div class="hud-panel">', unsafe_allow_html=True)
    st.markdown("#### 🛰️ 01. 기본 데이터 입력")
    edu_name = st.text_input(
        "교육명 (PROGRAM NAME)",
        placeholder="예: AI 데이터 분석 부트캠프, 미래 역량 강화 워크숍",
    )
    target_chars = st.number_input(
        "목표 글자수 (공백 포함 기준)",
        min_value=100,
        max_value=5000,
        value=600,
        step=50,
        help="입력한 글자수의 ±10% 오차 범위 내로 분량을 정밀 조절합니다.",
    )
    user_draft = st.text_area(
        "나의 간단 소감 메모 (선택 사항)",
        height=140,
        placeholder="교육 중 겪었던 에피소드, 느낀 점, 기억에 남는 순간을 자유롭게 입력하면 소감문 본문에 자연스럽게 융합됩니다.",
    )
    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------
# 5. 30개 키워드 매트릭스 선택 섹션
# ---------------------------------------------------------
with col_right:
    st.markdown('<div class="hud-panel">', unsafe_allow_html=True)
    st.markdown("#### 🧬 02. 핵심 키워드 선택 (최소 5개 ~ 최대 20개)")

    selected_words = []
    selected_details = []

    tabs = st.tabs(list(KEYWORDS_DATA.keys()))
    for tab, (category, items) in zip(tabs, KEYWORDS_DATA.items()):
        with tab:
            st.markdown(f'<div class="hud-cat-title">{category}</div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            for idx, (word, desc) in enumerate(items):
                target_col = c1 if idx % 2 == 0 else c2
                with target_col:
                    checked = st.checkbox(
                        f"**{word}** : {desc}",
                        key=f"kw_{category}_{word}",
                    )
                    if checked:
                        selected_words.append(word)
                        selected_details.append(f"- {word} ({desc})")

    count = len(selected_words)
    if 5 <= count <= 20:
        st.success(f"🟢 키워드 동기화 완료: 현재 **{count}개** 선택됨 (적정 범위: 5~20개)")
    elif count < 5:
        st.warning(f"🟡 키워드 부족: 현재 **{count}개** 선택됨 (최소 **{5 - count}개** 더 선택해주세요)")
    else:
        st.error(f"🔴 키워드 초과: 현재 **{count}개** 선택됨 (**{count - 20}개**를 해제해주세요)")
    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------
# 6. Gemini API 호출 및 소감문 생성 로직
# ---------------------------------------------------------
def generate_cyber_reflection(api_key: str, edu: str, length: int, keywords_info: list[str], memo: str) -> str:
    client = genai.Client(api_key=api_key)

    min_len = int(length * 0.9)
    max_len = int(length * 1.1)

    memo_section = memo.strip() if memo.strip() else "별도 사용자 메모 없음 (교육명과 선택한 키워드의 흐름을 바탕으로 완성도 높게 구성할 것)"
    keywords_str = "\n".join(keywords_info)

    prompt = f"""
당신은 미래지향적이고 세련된 감각을 지닌 '사이버틱 소감문 작성 AI 엔진'입니다.
아래 입력 정보를 바탕으로 완성도 높은 한국어 교육 소감문을 작성하세요.

[입력 데이터]
- 교육명: {edu}
- 목표 글자수: 공백 포함 {length}자 (반드시 {min_len}자 ~ {max_len}자 사이로 작성)
- 필수 포함 키워드 및 의미:
{keywords_str}
- 사용자 개인 소감 메모: {memo_section}

[작성 규칙]
1. 문체(사이버틱 톤앤매너):
   - 미래지향적이고 시스템적/감각적인 비유(예: 사고의 회로 확장, 내면의 알고리즘 업데이트, 새로운 데이터 수용, 시야의 해상도 상승, 도약을 위한 부스터 등)를 세련되게 녹여낸 진정성 있는 1인칭 소감문으로 작성하세요.
   - 과도하게 오글거리거나 기계적인 암호문처럼 쓰지 말고, 사람이 읽었을 때 감동과 논리가 살아있는 '세련된 사이버펑크/테크 감성 에세이' 톤을 유지하세요.
2. 구조:
   - 서론(동기 및 시작) → 본론(경험 및 태도, 성찰 및 변화) → 결론(향후 계획 및 다짐)의 자연스러운 문단 흐름을 갖추세요.
   - 제목이나 소제목, 글자수 안내 문구 없이 **순수 소감문 본문만** 출력하세요.
3. 키워드 반영:
   - 위에 제시된 [필수 포함 키워드]의 핵심 단어들을 빠짐없이 본문 속에 자연스럽게 녹여 쓰세요. (괄호 표기 단어인 '터닝포인트(전환점)'의 경우 '터닝포인트' 또는 '전환점' 중 자연스러운 형태로 포함 가능)
4. 분량 엄수:
   - 공백 포함 {min_len}자에서 {max_len}자 범위를 반드시 지키세요.
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.75,
        ),
    )
    return response.text.strip()


# ---------------------------------------------------------
# 7. 실행 버튼 및 결과 출력 HUD
# ---------------------------------------------------------
st.markdown("---")
generate_btn = st.button("⚡ NEURAL SYNTHESIS // 소감문 생성 실행")

if generate_btn:
    if "gemini_api" not in st.secrets:
        st.error("🚨 Streamlit Secrets에 `gemini_api` 키가 설정되어 있지 않습니다. `.streamlit/secrets.toml` 또는 Streamlit Cloud Secrets 설정을 확인하세요.")
    elif not edu_name.strip():
        st.warning("⚠️ 교육명을 입력해주세요.")
    elif not (5 <= len(selected_words) <= 20):
        st.warning("⚠️ 핵심 키워드는 최소 5개에서 최대 20개까지 선택해야 합니다.")
    else:
        with st.spinner("🔄 NEURAL ENGINE 가동 중... 선택된 키워드 매트릭스를 분석하여 소감문을 합성하고 있습니다..."):
            try:
                result_text = generate_cyber_reflection(
                    api_key=st.secrets["gemini_api"],
                    edu=edu_name.strip(),
                    length=int(target_chars),
                    keywords_info=selected_details,
                    memo=user_draft,
                )
                st.session_state["generated_reflection"] = result_text
                st.session_state["used_edu_name"] = edu_name.strip()
                st.session_state["used_keywords"] = selected_words.copy()
                st.session_state["used_target_chars"] = int(target_chars)
            except Exception as e:
                st.error(f"🚨 시스템 오류가 발생했습니다: {e}")

if "generated_reflection" in st.session_state:
    res = st.session_state["generated_reflection"]
    used_kws = st.session_state["used_keywords"]
    target_len = st.session_state["used_target_chars"]

    char_with_space = len(res)
    char_no_space = len(res.replace(" ", "").replace("\n", ""))

    # 키워드 포함 여부 체크
    included_kws = []
    missing_kws = []
    for kw in used_kws:
        check_tokens = ["터닝포인트", "전환점"] if "터닝포인트" in kw else [kw]
        if any(tok in res for tok in check_tokens):
            included_kws.append(kw)
        else:
            missing_kws.append(kw)

    st.markdown("### 📟 SYNTHESIS OUTPUT // 생성 결과 터미널")

    # 메트릭 요약
    m1, m2, m3 = st.columns(3)
    m1.metric("공백 포함 글자수", f"{char_with_space}자", f"목표 {target_len}자 대비 {char_with_space - target_len:+d}자")
    m2.metric("공백 제외 글자수", f"{char_no_space}자")
    m3.metric("키워드 반영률", f"{len(included_kws)} / {len(used_kws)}개", f"{int(len(included_kws)/len(used_kws)*100)}% 동기화")

    # 본문 터미널 박스
    st.markdown(f'<div class="output-terminal">{res}</div>', unsafe_allow_html=True)

    # 키워드 반영 태그 시각화
    st.markdown("#### 🔍 키워드 동기화 검증 로그")
    tags_html = ""
    for kw in included_kws:
        tags_html += f'<span class="tag-ok">✔ {kw}</span>'
    for kw in missing_kws:
        tags_html += f'<span class="tag-miss">✖ {kw}</span>'
    st.markdown(tags_html, unsafe_allow_html=True)

    # 원클릭 복사 및 다운로드 기능
    st.markdown("")
    dl_col, copy_col = st.columns([1, 2])
    with dl_col:
        st.download_button(
            label="💾 소감문 .TXT 파일 다운로드",
            data=res.encode("utf-8-sig"),
            file_name=f"{st.session_state['used_edu_name']}_소감문.txt",
            mime="text/plain",
        )
    with copy_col:
        with st.expander("📋 원클릭 텍스트 복사용 코드 블록 열기"):
            st.code(res, language="text")
