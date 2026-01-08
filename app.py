import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd

# 1. 앱 설정 및 시트 연결
st.set_page_config(page_title="우리반 경매")
SHEET_URL = "https://docs.google.com/spreadsheets/d/1HxyYvBjJYdacbG8HBNwqmfbMZnKzIHFXH3O_0BinakE/edit#gid=0"
conn = st.connection("gsheets", type=GSheetsConnection)

# 데이터 불러오기 함수
def load_data():
    return conn.read(spreadsheet=SHEET_URL, worksheet="students", ttl=0)

df = load_data()

# --- 화면 분류 ---
menu = st.sidebar.selectbox("메뉴", ["학생 입찰창", "교사 관리자"])

# --- [학생 화면] ---
if menu == "학생 입찰창":
    st.header("🛒 학생 입찰 시스템")
    
    # 1. 로그인 (이름 선택)
    name_choice = st.selectbox("본인의 이름을 선택하세요", df['name'].tolist())
    student_data = df[df['name'] == name_choice].iloc[0]
    
    # 2. 칭찬 쿠폰 등록 (최초 1회)
    with st.expander("🎫 칭찬 쿠폰 환전 (1장당 100원)"):
        coupon_count = st.number_input("쿠폰 개수", min_value=0, step=1)
        if st.button("잔액에 추가하기"):
            new_balance = student_data['balance'] + (coupon_count * 100)
            df.loc[df['name'] == name_choice, 'balance'] = new_balance
            conn.update(spreadsheet=SHEET_URL, data=df)
            st.success("환전 완료!"); st.rerun()

    # 3. 입찰 진행
    st.divider()
    st.metric("나의 현재 잔액", f"{int(student_data['balance']):,}원")
    
    bid_price = st.number_input("입찰 금액 입력", min_value=0, max_value=int(student_data['balance']), step=500)
    
    if st.button("입찰하기"):
        df.loc[df['name'] == name_choice, 'bid'] = bid_price
        conn.update(spreadsheet=SHEET_URL, data=df)
        st.success(f"{bid_price:,}원 입찰 완료! 선생님의 낙찰을 기다리세요.")

# --- [교사 화면] ---
else:
    st.header("👩‍🏫 경매 관리자 화면")
    
    st.write("### 📊 실시간 입찰 현황")
    st.dataframe(df[df['bid'] > 0][['name', 'bid', 'balance']])
    
    st.divider()
    st.write("### 🔨 낙찰 결정")
    winner_name = st.selectbox("낙찰할 학생 선택", df[df['bid'] > 0]['name'].tolist())
    
    if st.button("낙찰 확정 및 잔액 차감"):
        # 낙찰자 돈 깎기
        win_bid = df.loc[df['name'] == winner_name, 'bid'].values[0]
        df.loc[df['name'] == winner_name, 'balance'] -= win_bid
        # 모든 학생 입찰가 0으로 초기화
        df['bid'] = 0
        conn.update(spreadsheet=SHEET_URL, data=df)
        st.balloons()
        st.success(f"{winner_name} 학생 낙찰! 잔액이 차감되었습니다.")
        st.rerun()