import streamlit as pd
import streamlit as st
from anthropic import Anthropic
from PIL import Image
import io
import base64

# 1. 스트림릿 앱 기본 설정
st.set_page_config(page_title="네이버 블로그 SEO 자동 글쓰기 봇", layout="wide")

st.title("✍️ 네이버 블로그 SEO 최적화 자동 글쓰기 봇")
st.write("상호명, 키워드, 그리고 사진 10장을 넣으면 AI가 SEO에 맞춰 블로그 포스팅을 자동 생성합니다.")

# 2. 사이드바 - Anthropic API 키 입력 창
st.sidebar.header("🔑 API 설정")
api_key = st.sidebar.text_input("Anthropic API Key를 입력하세요", type="password", help="sk-ant-...로 시작하는 키를 입력하세요.")

# 3. 본문 입력 양식 (상호명, 키워드)
st.header("📋 정보 입력")
col1, col2, col3 = st.columns(3)

with col1:
    company_name = st.text_input("상호명 / 병원명 / 매장명", placeholder="예: 대구 수성구 OO맛집, OO정형외과")
with col2:
    main_keyword = st.text_input("메인 핵심 키워드 (1개)", placeholder="예: 수성구 맛집, 범어동 도수치료")
with col3:
    sub_keywords = st.text_input("서브 키워드 (여러 개 가능, 쉼표로 구분)", placeholder="예: 분위기 좋은, 야간진료, 친절한")

# 4. 이미지 업로드 섹션 (최대 10장)
st.header("📸 사진 업로드 (최대 10장)")
uploaded_files = st.file_uploader("블로그에 올릴 사진을 선택해주세요 (최대 10장)", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

if uploaded_files and len(uploaded_files) > 10:
    st.error("⚠️ 사진은 최대 10장까지만 업로드 가능합니다. 초과된 사진을 제외해주세요.")

# 헬퍼 함수: 용량 초과(413 에러) 방지를 위해 해상도 축소 및 압축 후 base64 변환
def encode_image(uploaded_file):
    image = Image.open(uploaded_file)
    
    # [수정 구간] 대용량 이미지 리사이징 (최대 해상도 1024px로 제한하여 용량 최적화)
    max_size = 1024
    if max(image.size) > max_size:
        image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        
    # API 전송을 위해 포맷을 JPEG로 통일 및 압축률 소폭 조정 (quality 85 -> 80)
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=80)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")

# 5. 실행 버튼 및 AI 로직
if st.button("🚀 SEO 최적화 블로그 글 생성하기"):
    if not api_key:
        st.error("❌ 사이드바에 Anthropic API Key를 입력해주세요.")
    elif not company_name or not main_keyword:
        st.error("❌ 상호명과 메인 핵심 키워드는 필수 입력 사항입니다.")
    elif not uploaded_files:
        st.error("❌ 블로그에 사용할 사진을 최소 1장 이상 업로드해주세요.")
    elif len(uploaded_files) > 10:
        st.error("❌ 사진이 10장을 초과했습니다.")
    else:
        with st.spinner("🤖 AI가 사진을 분석하고 찐 블로거 바이브로 글을 작성하고 있습니다... 약 30초 소요"):
            try:
                # 앤트로픽 클라이언트 초기화
                client = Anthropic(api_key=api_key)
                
                # 이미지들을 API 메시지 구조에 맞게 변환
                message_content = []
                for i, file in enumerate(uploaded_files):
                    base64_image = encode_image(file)
                    message_content.append({
                        "type": "text",
                        "text": f"[사진 {i+1}에 대한 묘사 및 관련 내용 배치 구역]"
                    })
                    message_content.append({
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": base64_image
                        }
                    })
                
                # 프롬프트에 사용자 입력 데이터 결합
                user_info_prompt = f"\n\n[사용자 입력 정보]\n- 상호명: {company_name}\n- 메인 키워드: {main_keyword}\n- 서브 키워드: {sub_keywords}\n\n위 정보를 바탕으로 업로드된 총 {len(uploaded_files)}장의 사진 흐름에 맞추어 네이버 블로그 글을 작성해줘."
                message_content.append({
                    "type": "text",
                    "text": user_info_prompt
                })
                
                # 시스템 프롬프트 (사진 순서 일치 및 가독성 최적화)
                system_prompt = """
                당신은 10년 차 네이버 파워블로거이자 대행사 출신의 상위 노출 전문가입니다. 
                제공된 사진들과 정보를 바탕으로, 실제 사람이 직접 방문하여 가볍게 기록한 듯한 '찐 리뷰' 바이브의 포스팅을 작성하세요.

                [⚠️ 핵심 가독성 및 사진 순서 지침 - 필수 준수]
                1. 반드시 사용자가 업로드하여 제공된 사진의 인덱스 순서([사진 1] -> [사진 2] -> [사진 3] ...) 그대로 본문 글의 전개 순서를 구성하세요. 순서를 뒤섞거나 임의로 바꾸면 절대 안 됩니다.
                2. 본문은 각 사진 배치 구역당 딱 '3줄', 한 줄당 '60자 내외'로 매우 짧고 명확하게 작성하세요.
                3. 줄바꿈을 적극적으로 사용하여 모바일 화면에서 한눈에 쏙 들어오도록 가독성을 극대화하세요. Long text 형태의 긴 문단은 절대 금지합니다.

                [인간미 넘치는 말투 지침]
                1. 어조는 반드시 친근하고 담백한 "~요!", "~하셔야 해요", "~이더라고요" 형태의 일상 구어체를 사용하세요.
                2. "ㅋㅋㅋ", "ㅠㅠ" 같은 자연스러운 자음 표현과 적절한 이모지를 문장 속에 녹여내세요.
                3. 예시와 같이 필요할 때 문장 뒤나 중간에 '(아가리어터)', '(면러버 남편)' 같은 위트 있는 괄호 표현을 적극적으로 사용하세요.

                [필수 SEO 가이드라인]
                1. 제목은 메인 키워드가 자연스럽게 포함되도록 1줄로 임팩트 있게 뽑아주세요.
                2. 본문 중간중간에 [사진 1], [사진 2] 위치를 명시하고 해당 사진 문단 속에 메인 키워드와 서브 키워드를 자연스럽게 스며들게 하세요.
                3. 글 맨 아래에 관련 태그(#키워드)를 5개 추천해 주세요.
                """
                
                # 최신 Sonnet 모델 호출로 변경
                response = client.messages.create(
                model="claude-sonnet-4-6",  
                max_tokens=4000,
                    system=system_prompt,
                    messages=[{"role": "user", "content": message_content}]
                )
                
                # 결과 출력
                st.success("✨ 블로그 글 생성이 완료되었습니다!")
                st.subheader("📝 추천 제목 및 본문 내용")
                st.write(response.content[0].text)
                
            except Exception as e:
                st.error(f"❌ 에러가 발생했습니다: {e}")