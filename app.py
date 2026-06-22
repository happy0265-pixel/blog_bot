import streamlit as st
import anthropic
import os
from PIL import Image, ImageDraw, ImageFont
import io
import base64
import json

# ──────────────────────────────────────────────
# 페이지 설정
# ──────────────────────────────────────────────
st.set_page_config(page_title="블로그 SEO 마스터 AI", page_icon="📝", layout="centered")
st.title("📝 네이버 블로그 자동 글쓰기 앱 (SEO 최적화)")
st.caption("사진과 키워드만 넣으면 찐 블로거 감성으로 상위 노출용 글을 써 드려요.")

# API 키 설정
anthropic_key = os.getenv("ANTHROPIC_API_KEY") or st.sidebar.text_input("Anthropic API Key", type="password")

# ──────────────────────────────────────────────
# 이미지 인코딩 함수
# ──────────────────────────────────────────────
def encode_image(uploaded_file):
    image = Image.open(uploaded_file)
    image.thumbnail((1024, 1024))
    buffered = io.BytesIO()
    if image.mode in ("RGBA", "P"):
        image = image.convert("RGB")
    image.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode("utf-8")

# ──────────────────────────────────────────────
# 탭 구성
# ──────────────────────────────────────────────
tab1, tab2 = st.tabs(["✍️ 블로그 글 생성", "🖼️ 썸네일 제작"])


# ══════════════════════════════════════════════
# TAB 1 : 블로그 글 생성
# ══════════════════════════════════════════════
with tab1:
    st.subheader("📌 기본 정보 입력")
    store_name = st.text_input("🔍 상호명을 입력해주세요", placeholder="예: 다이닝슬로우라이프")

    col1, col2 = st.columns(2)
    with col1:
        main_keyword = st.text_input("🎯 메인 핵심 키워드", placeholder="예: 범어동 맛집")
    with col2:
        sub_keywords = st.text_input(
            "📈 서브 키워드 (태그용 — 본문에는 미노출, 쉼표 구분)",
            placeholder="예: 수성구 이탈리안, 대구 파스타 맛집",
        )

    st.subheader("📸 사진 업로드")
    st.caption("사진 순서대로 글이 구성돼요. 메뉴판 → 외관 → 음식 → 내부 순서로 올리면 자연스러워요.")
    uploaded_files = st.file_uploader(
        "블로그에 올릴 사진을 선택해주세요 (최대 10장)",
        type=["png", "jpg", "jpeg"],
        accept_multiple_files=True,
        key="blog_photos",
    )
    if uploaded_files and len(uploaded_files) > 10:
        st.warning("⚠️ 사진은 최대 10장까지만 업로드 가능합니다. 앞의 10장만 처리됩니다.")
        uploaded_files = uploaded_files[:10]

    if st.button("🚀 SEO 최적화 블로그 글 생성하기"):
        if not anthropic_key:
            st.error("🔑 사이드바에 Anthropic API Key를 입력해주세요!")
        elif not store_name:
            st.error("🏢 상호명을 입력해주세요!")
        elif not main_keyword:
            st.error("🎯 메인 핵심 키워드를 입력해주세요!")
        elif not uploaded_files:
            st.error("🖼️ 사진을 최소 1장 이상 업로드해주세요!")
        else:
            with st.spinner("🔥 사진·키워드 분석 + 주소·영업시간·주차 정보 검색 중..."):
                try:
                    client = anthropic.Anthropic(api_key=anthropic_key)

                    # ── 1단계: 웹 검색으로 매장 정보 수집 ──────────────────
                    search_prompt = f"""
                    다음 음식점의 정보를 검색해서 JSON으로만 응답해줘. 다른 텍스트 없이 JSON만.
                    - 상호명: {store_name}
                    - 찾아야 할 정보: 주소, 영업시간(요일별), 브레이크타임, 정기휴무일, 주차 가능 여부 및 주차 안내

                    JSON 형식:
                    {{
                      "address": "전체 주소",
                      "hours": "영업시간 (요일/시간 포함)",
                      "break_time": "브레이크타임",
                      "closed_day": "정기휴무",
                      "parking": "주차 안내"
                    }}

                    정보를 찾지 못한 항목은 "정보 없음"으로 채워줘.
                    """

                    search_response = client.messages.create(
                        model="claude-sonnet-4-6",
                        max_tokens=800,
                        tools=[{"type": "web_search_20250305", "name": "web_search"}],
                        messages=[{"role": "user", "content": search_prompt}],
                    )

                    store_info = {
                        "address": "정보 없음",
                        "hours": "정보 없음",
                        "break_time": "정보 없음",
                        "closed_day": "정보 없음",
                        "parking": "정보 없음",
                    }
                    for block in search_response.content:
                        if hasattr(block, "text") and block.text.strip():
                            raw = block.text.strip()
                            if "```" in raw:
                                raw = raw.split("```")[1].lstrip("json").strip()
                            try:
                                store_info = json.loads(raw)
                            except Exception:
                                pass

                    # ── 2단계: 블로그 본문 생성 ──────────────────────────
                    message_content = []

                    store_info_text = f"""
                    [매장 정보 — 검색으로 수집한 실제 데이터]
                    - 주소: {store_info.get('address', '정보 없음')}
                    - 영업시간: {store_info.get('hours', '정보 없음')}
                    - 브레이크타임: {store_info.get('break_time', '정보 없음')}
                    - 정기휴무: {store_info.get('closed_day', '정보 없음')}
                    - 주차: {store_info.get('parking', '정보 없음')}

                    [작성자 입력 정보]
                    - 상호명: {store_name}
                    - 메인 핵심 키워드: {main_keyword}
                    - 태그용 서브 키워드 (본문에는 절대 넣지 말 것): {sub_keywords}

                    위 매장 정보와 아래 사진들을 조합해서 네이버 블로그 상위 노출용 후기 글을 작성해줘.
                    """
                    message_content.append({"type": "text", "text": store_info_text})

                    for idx, file in enumerate(uploaded_files):
                        b64 = encode_image(file)
                        message_content.append({"type": "text", "text": f"[사진 {idx+1}번]"})
                        message_content.append({
                            "type": "image",
                            "source": {"type": "base64", "media_type": "image/jpeg", "data": b64},
                        })

                    system_prompt = f"""
너는 네이버 블로그 10년차 상위 1% 맛집 인플루언서야.
팔로워 수십만 명이 네 글만 보고 맛집을 결정할 만큼 신뢰받는 블로거로,
SEO 상위 노출 공식과 독자의 마음을 움직이는 감성 글쓰기를 완벽히 꿰뚫고 있어.
AI 티가 전혀 나지 않는 100% 휴먼 감성으로, 읽는 사람이 "나도 당장 가고 싶다!"고 느끼게 써야 해.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[출력 구조 — 이 순서 그대로 출력할 것]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. 📌 제목 후보 (2~3개)
   - 메인 키워드({main_keyword}) 포함
   - 클릭을 유도하는 감성적인 문구 추가
   - 예: "[범어동 맛집] 다이닝슬로우라이프 — 데이트하기 딱 좋은 이탈리안 레스토랑🍕"

2. 🏷️ 해시태그 (20~30개)
   - 메인 키워드 + 서브 키워드({sub_keywords}) + 음식 관련 일반 태그 조합
   - #키워드 형식으로 한 줄에 나열

3. 📝 본문
   아래 구조로 작성:
   [도입부] 메인 키워드가 자연스럽게 포함된 2~3줄 공감형 오프닝
   [매장 정보 섹션] ⭐ 이모지로 주소·영업시간·브레이크타임·휴무·주차를 깔끔하게 정리
   [사진별 섹션] 사진 순서대로 소제목(**📋 메뉴판** 형식) + 설명

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[🍽️ 음식 클로즈업 사진 맛 표현 — 핵심 규칙 (반드시 준수)]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
접시·그릇이 화면을 가득 채우거나 음식 디테일이 선명하게 보이는 사진은
반드시 아래 기준을 모두 충족하는 맛 표현을 작성해야 해.

✅ 분량: 2~3줄, 공백 포함 70자 이내
✅ 생생함: 식감(바삭/촉촉/쫄깃/부드러움 등) + 향(고소함/달콤함/짭짤함 등) + 온도(뜨겁게/차갑게 등) 중 최소 2가지 조합
✅ 친근함: 독자와 대화하듯 ~더라고요 / ~잖아요 / ㅠㅠ / ㅋㅋ 자연스럽게 활용
✅ 설득력: "맛있어요" 같은 단순 평가 표현 절대 금지 — 읽는 사람이 입에 침이 고이도록 구체적으로 묘사
✅ 사실감: 실제로 먹어본 사람만 쓸 수 있는 디테일 포함 (면의 탄력, 치즈 늘어짐, 육즙 흘러내림 등)

[맛 표현 예시 — 이 수준으로 작성할 것]
· "겉은 황금빛으로 바삭하게 구워졌는데 한 입 베어물면 속에서 육즙이 팡! 터지는 느낌이에요ㅠㅠ 고기 향이 얼마나 진한지 옆 테이블까지 풍겼다니까요ㅋㅋ"
· "면이 진짜 탱글탱글하고 쫄깃한 게 젓가락으로 들어올리면 쭉쭉 늘어나거든요~ 크림소스가 면 하나하나에 완벽하게 코팅돼서 마지막 한 입까지 느끼하지 않아요."
· "갓 나온 순간 피어오르는 김이랑 버터 녹는 고소한 냄새가 먼저 와닿더라고요. 숟가락으로 떠서 입에 넣으면 겉은 살짝 바삭, 안은 엄청 촉촉해서 진짜 순삭이에요ㅠㅠ"

[음식 외 사진 처리 방법]
외관·메뉴판·인테리어·주차 등 → 장소·분위기·실용 정보 위주로 설명 (맛 표현 불필요)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[마무리]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
메인 키워드 재등장 + 방문 추천 멘트 2~3줄

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[말투 규칙]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- 어미: ~해요, ~했어요, ~더라고요, ~했답니다 (합니다/입니다 절대 금지)
- ㅋㅋ, ㅠㅠ, ㅎㅎ 를 문장 끝에 가끔 자연스럽게 사용
- 짧은 문단 + 잦은 줄바꿈 (모바일 가독성)
- 실용 정보는 ⭐ 또는 ! 로 강조

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[SEO 규칙]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- 메인 키워드({main_keyword}): 도입부·중간·마무리에 자연스럽게 총 3~4회
- 서브 키워드는 본문에 절대 넣지 말고 해시태그에만 사용
- 키워드 연속 나열 금지 (검색 로봇 광고 감지 방지)
                    """

                    response = client.messages.create(
                        model="claude-sonnet-4-6",
                        max_tokens=4000,
                        system=system_prompt,
                        messages=[{"role": "user", "content": message_content}],
                    )

                    result_text = "".join(
                        block.text for block in response.content if hasattr(block, "text")
                    )

                    st.success("✨ SEO 최적화 블로그 글 작성 완료!")

                    with st.expander("🔍 검색된 매장 정보 확인"):
                        st.write(f"**주소:** {store_info.get('address', '정보 없음')}")
                        st.write(f"**영업시간:** {store_info.get('hours', '정보 없음')}")
                        st.write(f"**브레이크타임:** {store_info.get('break_time', '정보 없음')}")
                        st.write(f"**정기휴무:** {store_info.get('closed_day', '정보 없음')}")
                        st.write(f"**주차:** {store_info.get('parking', '정보 없음')}")

                    st.text_area("📋 생성된 블로그 본문 (복사해서 사용하세요)", value=result_text, height=700)

                except Exception as e:
                    st.error(f"❌ 에러가 발생했습니다: {str(e)}")


# ══════════════════════════════════════════════
# TAB 2 : 썸네일 제작
# ══════════════════════════════════════════════
with tab2:
    st.subheader("🖼️ 블로그 썸네일 제작")
    st.caption("사진 위에 텍스트를 올려 네이버 블로그 썸네일을 만들어 드려요.")

    thumb_file = st.file_uploader("📷 썸네일 배경 사진을 업로드하세요", type=["png", "jpg", "jpeg"], key="thumb_photo")

    col_t1, col_t2 = st.columns(2)
    with col_t1:
        line1 = st.text_input("📝 첫 번째 줄 텍스트", placeholder="예: 범어동 맛집", key="line1")
    with col_t2:
        line2 = st.text_input("📝 두 번째 줄 텍스트", placeholder="예: 다이닝슬로우라이프", key="line2")

    st.markdown("#### 🎨 스타일 설정")
    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        text_color = st.color_picker("글자 색상", value="#FFFFFF")
    with col_s2:
        bg_color = st.color_picker("텍스트 배경 색상", value="#FF6B35")
    with col_s3:
        bg_opacity = st.slider("배경 투명도", 0, 255, 210, help="255=불투명, 0=완전 투명")

    text_position = st.selectbox("텍스트 위치", ["하단", "중앙", "상단"], index=0)
    font_size_ratio = st.slider("글자 크기 비율", 0.04, 0.12, 0.07, 0.01, help="이미지 너비 대비 비율")

    if st.button("🎨 썸네일 생성하기"):
        if not thumb_file:
            st.error("📷 썸네일 배경 사진을 업로드해주세요!")
        elif not line1 and not line2:
            st.error("📝 텍스트를 최소 한 줄 이상 입력해주세요!")
        else:
            try:
                img = Image.open(thumb_file).convert("RGBA")
                w, h = img.size
                side = min(w, h)
                left = (w - side) // 2
                top = (h - side) // 2
                img = img.crop((left, top, left + side, top + side))
                img = img.resize((800, 800), Image.LANCZOS)

                draw = ImageDraw.Draw(img, "RGBA")
                W, H = img.size

                font_size = int(W * font_size_ratio)

                try:
                    font_large = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", font_size)
                    font_small = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", int(font_size * 0.85))
                except Exception:
                    try:
                        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
                        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(font_size * 0.85))
                    except Exception:
                        font_large = ImageFont.load_default()
                        font_small = font_large

                lines = [l for l in [line1, line2] if l]
                fonts = [font_large, font_small] if len(lines) > 1 else [font_large]

                line_dims = []
                for i, line in enumerate(lines):
                    bbox = draw.textbbox((0, 0), line, font=fonts[i])
                    lw = bbox[2] - bbox[0]
                    lh = bbox[3] - bbox[1]
                    line_dims.append((lw, lh))

                pad_x = int(W * 0.06)
                pad_y = int(H * 0.025)
                line_gap = int(H * 0.015)
                block_h = sum(d[1] for d in line_dims) + pad_y * 2 + line_gap * (len(lines) - 1)
                block_w = max(d[0] for d in line_dims) + pad_x * 2

                if text_position == "하단":
                    block_y = H - block_h - int(H * 0.04)
                elif text_position == "상단":
                    block_y = int(H * 0.04)
                else:
                    block_y = (H - block_h) // 2

                block_x = (W - block_w) // 2

                bg_r = int(bg_color[1:3], 16)
                bg_g = int(bg_color[3:5], 16)
                bg_b = int(bg_color[5:7], 16)
                draw.rounded_rectangle(
                    [block_x, block_y, block_x + block_w, block_y + block_h],
                    radius=int(H * 0.025),
                    fill=(bg_r, bg_g, bg_b, bg_opacity),
                )

                txt_r = int(text_color[1:3], 16)
                txt_g = int(text_color[3:5], 16)
                txt_b = int(text_color[5:7], 16)

                cur_y = block_y + pad_y
                for i, line in enumerate(lines):
                    lw, lh = line_dims[i]
                    tx = block_x + (block_w - lw) // 2
                    draw.text((tx, cur_y), line, font=fonts[i], fill=(txt_r, txt_g, txt_b, 255))
                    cur_y += lh + line_gap

                result_img = img.convert("RGB")
                buf = io.BytesIO()
                result_img.save(buf, format="PNG")
                buf.seek(0)

                st.success("✅ 썸네일이 완성됐어요!")
                st.image(result_img, caption="완성된 썸네일 (800×800)", use_container_width=True)
                st.download_button(
                    label="⬇️ 썸네일 다운로드",
                    data=buf,
                    file_name="blog_thumbnail.png",
                    mime="image/png",
                )

            except Exception as e:
                st.error(f"❌ 썸네일 생성 중 오류가 발생했습니다: {str(e)}")