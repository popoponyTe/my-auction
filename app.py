import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd

# 1. 앱 설정
st.set_page_config(page_title="우리반 AI 경매장", layout="centered")

# 시트 주소 (반드시 [공유]-[편집자] 설정 확인!)
SHEET_URL = "https://docs.google.com/spreadsheets/d/1HxyYvBjJYdacbG8HBNwqmfbMZnKzIHFXH3O_0BinakE/edit#gid=0"
conn = st.connection("gsheets", type=GSheetsConnection)

# 데이터 불러오기 함수
def load_all_data():
    # 학생 정보와 경매 상태 정보를 각각 가져옵니다.
    s_df = conn.read(spreadsheet=SHEET_URL, worksheet="students", ttl=0)
    a_df = conn.read(spreadsheet=SHEET_URL, worksheet="auction_state", ttl=0)
    return s_df, a_df

try:
    df_students, df_state = load_all_data()
except Exception as e:
    st.error("데이터를 불러오지 못했습니다. 탭 이름이 'students'와 'auction_state'인지 확인해주세요.")
    st.stop()

# 현재 경매 물품 번호 가져오기 (auction_state 탭의 첫 줄 데이터 사용)
current_item_no = int(df_state.iloc[0]['item_no'])

# --- 화면 분류 ---
menu = st.sidebar.radio("메뉴 선택", ["학생 입찰창", "교사 관리자"])

# --- [학생 화면] ---
if menu == "학생 입찰창":
    st.title(f"📦 제 {current_item_no}번 물품 경매")
    
    # 로그인
    name_choice = st.selectbox("본인의 이름을 선택하세요", df_students['name'].tolist())
    student_data = df_students[df_students['name'] == name_choice].iloc[0]
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("나의 현재 잔액", f"{int(student_data['balance']):,}원")
    with col2:
        st.info(f"선택된 이름: {name_choice}")

    # 칭찬 쿠폰 환전
    with st.expander("🎫 칭찬 쿠폰 환전 (1장당 100원)"):
        coupons = st.number_input("쿠폰 개수", min_value=0, step=1)
        if st.button("환전하기"):
            df_students.loc[df_students['name'] == name_choice, 'balance'] += (coupons * 100)
            conn.update(spreadsheet=SHEET_URL, worksheet="students", data=df_students)
            st.success("잔액이 업데이트되었습니다!"); st.rerun()

    st.divider()
    
    # 입찰 입력 (잔액 초과 금지)
    bid_price = st.number_input("입찰가 입력", min_value=0, max_value=int(student_data['balance']), step=500)
    if st.button("입찰하기", use_container_width=True):
        df_students.loc[df_students['name'] == name_choice, 'bid'] = bid_price
        conn.update(spreadsheet=SHEET_URL, worksheet="students", data=df_students)
        st.success(f"{bid_price:,}원 입찰 완료!")

# --- [교사 화면] ---
else:
    st.title("👩‍🏫 경매 관리자 모드")
    st.subheader(f"현재 진행 중: {current_item_no}번 물품")
    
    # 입찰 현황판
    st.write("### 📊 실시간 입찰 명단")
    bidders = df_students[df_students['bid'] > 0].sort_values(by='bid', ascending=False)
    st.dataframe(bidders[['name', 'bid', 'balance']], use_container_width=True)
    
    if not bidders.empty:
        winner = st.selectbox("낙찰자 선택", bidders['name'].tolist())
        if st.button("낙찰 확정 및 다음 물품으로", type="primary"):
            # 1. 낙찰자 잔액 차감
            win_amount = df_students.loc[df_students['name'] == winner, 'bid'].values[0]
            df_students.loc[df_students['name'] == winner, 'balance'] -= win_amount
            # 2. 모든 입찰가 초기화
            df_students['bid'] = 0
            # 3. 물품 번호 1 증가
            df_state.iloc[0, df_state.columns.get_loc('item_no')] = current_item_no + 1
            
            # 시트 업데이트
            conn.update(spreadsheet=SHEET_URL, worksheet="students", data=df_students)
            conn.update(spreadsheet=SHEET_URL, worksheet="auction_state", data=df_state)
            
            st.balloons()
            st.success(
