import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd

# 1. 앱 설정 및 시트 연결
st.set_page_config(page_title="우리반 경매", layout="centered")

# 선생님의 시트 주소 (가장 안정적인 형식으로 수정함)
SHEET_URL = "https://docs.google.com/spreadsheets/d/1HxyYvBjJYdacbG8HBNwqmfbMZnKzIHFXH3O_0BinakE/edit#gid=0"

# 연결 설정
conn = st.connection("gsheets", type=GSheetsConnection)

# 데이터 불러오기 함수 (에러 방지를 위해 예외 처리 추가)
def load_data():
    try:
        # TTL=0은 캐시를 사용하지 않고 즉시 시트에서 읽어오라는 뜻입니다.
        return conn.read(spreadsheet=SHEET_URL, worksheet="students", ttl=0)
    except Exception as e:
        st.error(f"시트 연결 에러: {e}")
        st.info("구글 시트의 탭 이름이 'students'인지, 그리고 [공유] 설정이 [편집자]로 되어 있는지 확인해주세요.")
        return pd.DataFrame()

df = load_data()

# 데이터가 비어있지 않을 때만 실행
if not df.empty:
    # --- 화면 분류 (사이드바) ---
    st.sidebar.title("MENU")
    menu = st.sidebar.radio("이동할 화면", ["학생 입찰창", "교사 관리자"])

    # --- [학생 화면] ---
    if menu == "학생 입찰창":
        st.header("🛒 학생 입찰 시스템")
        
        # 1. 로그인 (이름 선택)
        name_choice = st.selectbox("본인의 이름을 선택하세요", df['name'].tolist())
        student_data = df[df['name'] == name_choice].iloc[0]
        
        # 2. 잔액 및 현황 표시
        col1, col2 = st.columns(2)
        with col1:
            st.metric("나의 현재 잔액", f"{int(student_data['balance']):,}원")
        with col2:
            st.metric("나의 입찰가", f"{int(student_data['bid']):,}원")
        
        # 3. 칭찬 쿠폰 등록
        with st.expander("🎫 칭찬 쿠폰 환전 (1장당 100원)"):
            coupon_count = st.number_input("쿠폰 개수", min_value=0, step=1, key="coupon")
            if st.button("잔액에 추가하기"):
                new_balance = student_data['balance'] + (coupon_count * 100)
                df.loc[df['name'] == name_choice, 'balance'] = new_balance
                conn.update(spreadsheet=SHEET_URL, data=df)
                st.success("환전 완료!")
                st.rerun()

        # 4. 입찰 진행
        st.divider()
        bid_price = st.number_input("입찰 금액 입력", 
                                    min_value=0, 
                                    max_value=int(student_data['balance']), 
                                    step=500,
                                    help="소지 금액을 초과할 수 없습니다.")
        
        if st.button("입찰하기", use_container_width=True):
            df.loc[df['name'] == name_choice, 'bid'] = bid_price
            conn.update(spreadsheet=SHEET_URL, data=df)
            st.success(f"{bid_price:,}원 입찰 성공! 선생님의 결과를 기다리세요.")
            st.rerun()

    # --- [교사 화면] ---
    else:
        st.header("👩‍🏫 경매 관리자 화면")
        
        # 실시간 입찰 현황판
        st.write("### 📊 실시간 입찰 현황")
        bidding_df = df[df['bid'] > 0][['name', 'bid', 'balance']]
        if not bidding_df.empty:
            st.dataframe(bidding_df.sort_values(by='bid', ascending=False), use_container_width=True)
        else:
            st.info("현재 입찰자가 없습니다.")
        
        st.divider()
        
        # 낙찰 결정 섹션
        st.write("### 🔨 낙찰 결정")
        if not bidding_df.empty:
            winner_name = st.selectbox("낙찰할 학생을 선택하세요", bidding_df['name'].tolist())
            
            if st.button("낙찰 확정 및 잔액 차감", type="primary", use_container_width=True):
                # 낙찰자 금액 계산
                win_bid = df.loc[df['name'] == winner_name, 'bid'].values[0]
                df.loc[df['name'] == winner_name, 'balance'] -= win_bid
                
                # 다음 경매를 위해 모든 학생의 입찰가(bid)만 0으로 초기화
                df['bid'] = 0
                
                conn.update(spreadsheet=SHEET_URL, data=df)
                st.balloons()
                st.success(f"축하합니다! {winner_name} 학생에게 {win_bid:,}원에 낙찰되었습니다.")
                st.rerun()
        else:
            st.warning("입찰자가 있어야 낙찰을 진행할 수 있습니다.")

        # 초기화 버튼 (필요 시 사용)
        if st.sidebar.button("전체 입찰가 0으로 초기화"):
            df['bid'] = 0
            conn.update(spreadsheet=SHEET_URL, data=df)
            st.rerun()
else:
    st.warning("데이터를 불러오지 못했습니다. 구글 시트 설정을 확인해주세요.")
