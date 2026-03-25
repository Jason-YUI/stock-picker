"""Streamlit前端界面"""
import streamlit as st
import requests
import pandas as pd
from datetime import datetime

# 页面配置
st.set_page_config(
    page_title="StockPicker - 尾盘选股宝",
    page_icon="📈",
    layout="wide"
)

# API地址
API_BASE = "http://localhost:8000"


def get_api(endpoint: str):
    """调用API"""
    try:
        response = requests.get(f"{API_BASE}{endpoint}", timeout=30)
        return response.json()
    except Exception as e:
        st.error(f"API请求失败: {e}")
        return None


def post_api(endpoint: str, data: dict):
    """POST请求"""
    try:
        response = requests.post(f"{API_BASE}{endpoint}", json=data, timeout=30)
        return response.json()
    except Exception as e:
        st.error(f"API请求失败: {e}")
        return None


# ============ 页面函数 ============

def page_home():
    """首页 - 今日推荐"""
    st.title("📈 今日股票推荐")
    st.markdown(f"**日期**: {datetime.now().strftime('%Y-%m-%d')}")

    # 刷新按钮 - 使用session state强制刷新
    if 'force_refresh' not in st.session_state:
        st.session_state.force_refresh = False

    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("🔄 刷新推荐"):
            st.session_state.force_refresh = True

    # 获取推荐数据
    with st.spinner("正在选股..."):
        # 强制刷新时绕过缓存
        if st.session_state.force_refresh:
            endpoint = "/api/recommend?force=true"
            st.session_state.force_refresh = False  # Reset after use
        else:
            endpoint = "/api/recommend"
        data = get_api(endpoint)

    if data and data.get('recommendations'):
        recommendations = data['recommendations']

        st.success(f"✅ 精选 {len(recommendations)} 只股票")

        # 显示推荐表格
        df = pd.DataFrame(recommendations)

        # 格式化显示
        display_cols = ['code', 'name', 'price', 'change_pct', 'strategy', 'reason', 'buy_range', 'confidence']
        df_display = df[display_cols].copy()

        df_display.columns = ['代码', '名称', '价格', '涨跌幅', '策略', '推荐理由', '买入区间', '置信度']
        df_display['涨跌幅'] = df_display['涨跌幅'].apply(lambda x: f"{x:+.2f}%")
        df_display['置信度'] = df_display['置信度'].apply(lambda x: f"{x}%")

        st.dataframe(
            df_display,
            use_container_width=True,
            hide_index=True
        )

        # 详细卡片展示
        st.markdown("---")
        st.subheader("📋 推荐详情")

        for i, rec in enumerate(recommendations, 1):
            with st.expander(f"{i}. {rec['code']} {rec['name']} ({rec['strategy']})"):
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("当前价格", f"{rec.get('price', 0):.2f}", f"{rec.get('change_pct', 0):+.2f}%")

                with col2:
                    st.metric("买入区间", rec.get('buy_range', '-'))

                with col3:
                    st.metric("止损价", rec.get('stop_loss', '-'))

                with col4:
                    st.metric("置信度", f"{rec.get('confidence', 0)}%")

                st.markdown(f"**推荐理由**: {rec.get('reason', '-')}")

        # 风险提示
        st.markdown("---")
        st.warning("⚠️ 风险提示：所有推荐仅供参考，投资需谨慎，盈亏自负！")

    else:
        st.warning("暂无推荐数据，请稍后刷新")


def page_sector():
    """板块热点页面"""
    st.title("🔥 板块热点")

    # 刷新按钮
    if st.button("🔄 刷新"):
        st.rerun()

    # 获取数据
    with st.spinner("加载中..."):
        data = get_api("/api/sector/hot")

    if data and data.get('sectors'):
        sectors = data['sectors']

        # 转换为DataFrame
        df = pd.DataFrame(sectors)
        df.columns = ['板块代码', '板块名称', '涨跌幅', '领涨股票']
        df['涨跌幅'] = df['涨跌幅'].apply(lambda x: f"{x:+.2f}%")

        st.dataframe(df, use_container_width=True, hide_index=True)

    else:
        st.warning("暂无板块数据")


def page_watchlist():
    """自选股页面"""
    st.title("⭐ 自选股监控")

    # 添加自选股表单
    with st.expander("➕ 添加自选股", expanded=False):
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            code = st.text_input("股票代码", placeholder="如: 600519")
        with col2:
            name = st.text_input("股票名称", placeholder="如: 贵州茅台")
        with col3:
            target_price = st.number_input("目标价", min_value=0.0, step=0.01)
        with col4:
            alert_pct = st.number_input("提醒涨跌幅", min_value=0.0, step=0.5)

        if st.button("添加"):
            if code and name:
                result = post_api("/api/watchlist", {
                    "code": code,
                    "name": name,
                    "target_price": target_price if target_price > 0 else None,
                    "alert_pct": alert_pct if alert_pct > 0 else None
                })
                if result:
                    st.success("添加成功!")
                    st.rerun()
            else:
                st.error("请填写股票代码和名称")

    # 显示自选股列表
    with st.spinner("加载中..."):
        data = get_api("/api/watchlist")

    if data and data.get('stocks'):
        stocks = data['stocks']

        for stock in stocks:
            col1, col2, col3, col4, col5 = st.columns([1, 2, 2, 2, 1])

            with col1:
                st.markdown(f"**{stock['code']}**")

            with col2:
                st.markdown(stock['name'])

            with col3:
                if stock.get('price'):
                    change = stock.get('change_pct', 0)
                    st.metric("现价", f"{stock['price']:.2f}", f"{change:+.2f}%")
                else:
                    st.write("-")

            with col4:
                if stock.get('target_price'):
                    st.write(f"目标价: {stock['target_price']:.2f}")
                else:
                    st.write("-")

            with col5:
                if st.button("🗑️", key=f"del_{stock['code']}"):
                    requests.delete(f"{API_BASE}/api/watchlist/{stock['code']}")
                    st.rerun()

    else:
        st.info("暂无自选股，请添加")


def page_backtest():
    """回测页面"""
    st.title("📊 策略回测")

    # 回测表单
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        strategy = st.selectbox(
            "选择策略",
            ['资金流向', '涨停回封', '趋势突破', '热点跟风']
        )

    with col2:
        start_date = st.date_input("开始日期", value=pd.to_datetime("2025-01-01"))

    with col3:
        end_date = st.date_input("结束日期", value=datetime.now())

    with col4:
        initial_capital = st.number_input("初始资金", value=100000, step=10000)

    if st.button("🚀 开始回测"):
        with st.spinner("回测进行中..."):
            result = post_api("/api/backtest", {
                "strategy": strategy,
                "start_date": start_date.strftime('%Y%m%d'),
                "end_date": end_date.strftime('%Y%m%d'),
                "initial_capital": initial_capital
            })

            if result:
                st.success("回测完成!")

                # 显示统计结果
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("交易次数", result.get('total_trades', 0))

                with col2:
                    st.metric("胜率", f"{result.get('win_rate', 0):.1f}%")

                with col3:
                    st.metric("总收益率", f"{result.get('total_return', 0):.1f}%")

                with col4:
                    st.metric("最终资金", f"¥{result.get('final_capital', 0):,.0f}")

                # 显示交易记录
                if result.get('trades'):
                    st.subheader("📋 交易记录")
                    trades_df = pd.DataFrame(result['trades'])
                    trades_df.columns = ['日期', '代码', '名称', '买入价', '卖出价', '收益率']
                    st.dataframe(trades_df, use_container_width=True)
            else:
                st.error("回测失败")


def page_tracker():
    """胜率追踪页面"""
    st.title("📊 胜率追踪")

    # 获取统计数据
    result = get_api("/api/tracker/statistics")

    if result and result.get('statistics'):
        stats = result['statistics']

        # 胜率概览
        st.subheader("📈 胜率概览")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("总推荐", stats.get('total', 0))
        with col2:
            st.metric("盈利", stats.get('wins', 0))
        with col3:
            st.metric("亏损", stats.get('losses', 0))
        with col4:
            win_rate = stats.get('win_rate', 0)
            color = "normal" if win_rate >= 50 else "inverse"
            st.metric("胜率", f"{win_rate}%", delta_color=color)

        # 平均收益/亏损
        col1, col2 = st.columns(2)
        with col1:
            avg_gain = stats.get('avg_gain', 0)
            st.metric("平均盈利", f"+{avg_gain}%" if avg_gain > 0 else f"{avg_gain}%")
        with col2:
            avg_loss = stats.get('avg_loss', 0)
            st.metric("平均亏损", f"{avg_loss}%")

        # Pending数量
        pending = stats.get('pending', 0)
        if pending > 0:
            st.warning(f"⏳ 有 {pending} 条待验证记录")

        # 成功案例
        st.subheader("✅ 成功案例")
        win_details = stats.get('win_details', [])
        if win_details:
            win_df = pd.DataFrame(win_details)
            win_df.columns = ['推荐日期', '代码', '名称', '推荐价格', '次日开盘', '涨跌幅']
            st.dataframe(win_df, use_container_width=True)
        else:
            st.info("暂无成功案例")

        # 失败案例分析
        st.subheader("❌ 失败案例分析")
        loss_details = stats.get('loss_details', [])
        if loss_details:
            loss_df = pd.DataFrame(loss_details)
            loss_df.columns = ['推荐日期', '代码', '名称', '推荐价格', '次日开盘', '涨跌幅', '失败原因']
            st.dataframe(loss_df, use_container_width=True)

            # 失败原因统计
            st.subheader("📉 失败原因统计")
            reasons = {}
            for item in loss_details:
                reason = item.get('reason', '未知')
                reasons[reason] = reasons.get(reason, 0) + 1

            if reasons:
                reason_df = pd.DataFrame(list(reasons.items()), columns=['失败原因', '次数'])
                reason_df = reason_df.sort_values('次数', ascending=False)
                st.bar_chart(reason_df.set_index('失败原因'))
        else:
            st.info("暂无失败案例")

        # 手动更新次日价格
        st.markdown("---")
        st.subheader("🔄 更新次日价格")

        # 自动获取次日价格
        if st.button("自动获取次日价格"):
            with st.spinner("获取中..."):
                fetch_result = post_api("/api/tracker/fetch-next-prices", {})
                if fetch_result:
                    st.success(fetch_result.get('message', '完成'))
                    st.rerun()

        # 待更新列表
        pending_result = get_api("/api/tracker/pending")
        if pending_result and pending_result.get('stocks'):
            st.markdown("### 待更新股票")
            for stock in pending_result[:5]:  # Show max 5
                col1, col2, col3 = st.columns([1, 1, 2])
                with col1:
                    st.write(f"**{stock['code']}** {stock.get('name', '')}")
                with col2:
                    price = stock.get('price', 0)
                    st.write(f"推荐价: {price}")
                with col3:
                    new_price = st.number_input(
                        f"次日开盘价 {stock['code']}",
                        min_value=0.0,
                        value=float(price) if price else 0.0,
                        key=f"price_{stock['code']}"
                    )
                    if st.button(f"更新", key=f"btn_{stock['code']}"):
                        result = post_api("/api/tracker/update-price", {
                            "code": stock['code'],
                            "next_open": new_price
                        })
                        if result:
                            st.success(f"已更新 {stock['code']}")
                            st.rerun()
    else:
        st.info("暂无数据，请先获取推荐并等待次日验证")


def page_settings():
    """设置页面"""
    st.title("⚙️ 设置")

    st.subheader("微信推送配置")

    st.info("""
    配置方式：
    1. **企业微信webhook**: 在企业微信群添加机器人，获取webhook地址
    2. **Server酱**: 访问 http://sc.ftqq.com/ 注册并获取sckey

    配置后，每日14:30会自动推送推荐到微信
    """)

    with st.expander("环境变量说明"):
        st.code("""
# 企业微信webhook
WECHAT_WEBHOOK=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxxx

# Server酱sckey
SERVERCHAN_SCKEY=xxxxx
        """)


# ============ 主程序 ============

# 侧边栏
st.sidebar.title("🏠 导航")
page = st.sidebar.radio(
    "选择页面",
    ["今日推荐", "板块热点", "自选股", "策略回测", "胜率追踪", "设置"]
)

# 页面路由
if page == "今日推荐":
    page_home()
elif page == "板块热点":
    page_sector()
elif page == "自选股":
    page_watchlist()
elif page == "策略回测":
    page_backtest()
elif page == "胜率追踪":
    page_tracker()
elif page == "设置":
    page_settings()

# 底部信息
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: gray;'>"
    "📈 StockPicker - 尾盘选股宝 | "
    "数据来源: AkShare + 新浪财经 + 东方财富"
    "</div>",
    unsafe_allow_html=True
)