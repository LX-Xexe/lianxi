import requests  # 爬虫
from datetime import datetime, timedelta  #内置的日历库（农历）和时间模块
import plotly.graph_objects as go  # 画图库Plotly
import os  # 用于筛选并提取图片
import random  # 随机背景
import streamlit as st  # 网页库
import base64  # 背景图片转换代码
from lunar_python import Solar #内置的日历库（黄历）
st.set_page_config(page_title="天气助手", layout="wide", page_icon="🌤️") #用于开宽页面整体的布局
import calendar     #将日历数据化为二维数据
import re         #由于星座在网站上是英文用于改为中文
import urllib.parse


#定位获取
def get_auto_location():
    try:
        res = requests.get("http://ip-api.com/json/?lang=zh-CN", timeout=5)
        data = res.json()
        if data.get("status") == "success":
            city = data.get("city", "").replace("市", "")
            return city
    except Exception:
        pass
    return None


#爬取
@st.cache_data(ttl=3600)     # 缓存1小时内数据防封(3600秒)
def fetch_weather_data(city):        #改用API不爬取别人的网页内容
    url = "https://uapis.cn/api/v1/misc/weather"
    params = {"city": city, "forecast": "true"}      #请求预报
    headers = {"User-Agent": "Mozilla/5.0"}
    weather_list = []
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()     #如果状态码不是 200，直接报错跳到    except
        data = response.json()
        forecast = data.get("forecast") or data.get("daily")   #解析预报数据
        if forecast:  #匹配URL里的数据
            today_str = datetime.now().strftime("%Y-%m-%d")   #当天日期
            tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")  # 明天日期
            for item in forecast[:7]:
                raw_date = item.get("date", "")[:10]   #只取"2026-11-19" 去掉时分秒
                if raw_date == today_str:  # 比对日期
                    show_week = "今天"
                elif raw_date == tomorrow_str:
                    show_week = "明天"
                else:
                    show_week = item.get("week", "")  # 都不是则显示原本的星期几
                short_date = raw_date[5:] if len(raw_date) > 5 else raw_date

                weather_list.append({
                    "date": short_date,  # 日期
                    "weather": item.get("weather_day", "未知"),  # 天气
                    "temp": f"{item.get('temp_max', '')}°C/{item.get('temp_min', '')}°C",  # 温度
                    "week": show_week,  # 星期
                    "wind": item.get("wind_dir_day", ""),  # 风向
                    "sunrise": item.get("sunrise", ""),  # 日出
                    "sunset": item.get("sunset", ""),  # 日落
                })
        else:  # 兜底如果没预报，就把当前的实况拼成单卡片
            if data.get("temperature") is not None:
                weather_list.append({
                    "date": "今日实况",
                    "weather": data.get("weather_day", "未知"),
                    "temp": f"{data.get('temperature')}°C"
                })
                st.info("当前接口只返回了实况数据，未能获取7天预报。")

    except Exception as e:
        print(f"API请求失败：{e}")  # 兜底API都挂了，返回假数据防止网页崩溃
        weather_list = [{
                "date": "暂无", "week": "", "weather": "接口繁忙",
                "temp": "--°C/--°C", "wind": "稍后再试",
                "sunrise": "--:--", "sunset": "--:--"} ]
    return weather_list


#排版区域
def display_weather_cards(data_list):    #数据
    if not data_list:
        st.warning("没有天气数据")
        return
    cols = st.columns(3)       #创建列，横向排布，一排三个共两排

    for i, item in enumerate(data_list):
        with cols[i % 3]:
            weather_text = item['weather']
            # 匹配 Emoji 表情
            tianqitubiao = "☀️"  # 默认晴天
            if "雨" in weather_text:
                tianqitubiao = "🌧️"
            elif "多云" in weather_text:
                tianqitubiao = "☁️"
            elif "雪" in weather_text:
                tianqitubiao = "❄️"
            elif "阴" in weather_text:
                tianqitubiao = "☁️"
            elif "雷阵雨" in weather_text:
                tianqitubiao = "⛈️"
            elif "多云转晴" in weather_text:
                tianqitubiao = "⛅️"
            elif "雾" in weather_text:
                tianqitubiao = "🌫️"
            elif "龙卷风" in weather_text:
                tianqitubiao = "🌪️"
            # 2. 拼装卡片    HTML    （直接在卡片中间放一个大号 Emoji）
            card_html = f"""                   
            <div style="
                background-color: rgba(255, 255, 255, 0.85);
                border-radius: 16px;                     /* 设置卡片圆角大小，0是直角，20是超圆 */
                padding: 25px 15px;                      /* 设置内边距（卡片内部留白）*/
                text-align: center;                      /*内容居中*/
                margin: 15px;                            /* 设置外边距（卡片和卡片之间的距离）*/
                box-shadow: 0 4px 10px rgba(0,0,0,0.2);  /*当数据缺失也不影响卡片大小并让元素上下对齐，缺失部分留白*/
                display: flex;
                flex-direction: column;
                justify-content: space-between;
            ">
                <div style="color:#333 !important; font-size:16px; font-weight:bold; margin-bottom:4px;">{item['date']}</div><div style="color:#888 !important; font-size:12px; margin-bottom:8px;">{item.get('week', '')}</div>
                 <div style="color: #666; font-size: 20px; margin-bottom: 15px;">{item['weather']}</div>
                 <div style="font-size: 80px; line-height: 1; margin-bottom: 15px;">{tianqitubiao}</div>
                 <div style="color: #ff4b4b; font-size: 25px; font-weight: bold; white-space: nowrap;">{item['temp']}</div>
                 <div style="color: #666; font-size: 16px; margin-bottom: 10px;">{item.get("wind") or "暂无风向"}</div>
                 <div style="color: #666; font-size: 15px; margin-bottom: 10px;">日出{item.get('sunrise', '--')} |  日落{item.get('sunset', '--')}</div>
             </div>
            """
            st.markdown(card_html, unsafe_allow_html=True)  # 发送到网页

#渲染画曲线图
def display_temperature_chart(data_list):     #画曲线图
    chart_data = []

    for item in data_list:
        temp_str = item['temp']     #提取温度比如 "20°C/15°C"
        try:
            parts = temp_str.split("/")     #按照 "/" 切开，分成左边和右边
            high = int(parts[0].replace("°C", "").strip())    #将左边"°C" 删掉
            low = int(parts[1].replace("°C", "").strip())     #将右边"°C" 删掉
            chart_data.append({  # 装进列表
                "日期": item['date'],
                "最高温": high,
                "最低温": low
            })
        except Exception as e:   #如果为"今日实况" 没有斜杠的数据，跳出防止报错
            continue

    if chart_data:
        import pandas as pd
        df = pd.DataFrame(chart_data)
        fig = go.Figure()  # 用 Plotly 画图
        #最高温红线
        fig.add_trace(go.Scatter(
            x=df["日期"], y=df["最高温"],
            mode='lines+markers',  #显示线和圆点
            name='最高温',
            line=dict(color='#FF4B4B', width=3),  # 用红色
            marker=dict(size=8, color='#FF4B4B', line=dict(color='white', width=2))  # 白边圆点
        ))
        #最低温蓝线
        fig.add_trace(go.Scatter(
            x=df["日期"], y=df["最低温"],
            mode='lines+markers',
            name='最低温',
            line=dict(color='#4B9BFF', width=3),  #用蓝色
            marker=dict(size=8, color='#4B9BFF', line=dict(color='white', width=2))
        ))
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',  #外部背景透明
            plot_bgcolor='rgba(0,0,0,0)',  #内部背景透明
            font=dict(color="#FFFFFF", weight="bold"),  # 全局文字数字设为白色并且加粗
            margin=dict(l=20, r=20, t=20, b=20),  #边距变小
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, bgcolor="rgba(0,0,0,0)",
                        font=dict(color="white"),  #将‘最高温‘’最低温’置顶并且设为白色

                        ))
        fig.update_xaxes(tickfont=dict(color="white", size=12))  #X/Y 轴数字和日期加粗改白
        fig.update_yaxes(tickfont=dict(color="white", size=12))
        fig.update_xaxes(
            tickangle=-45,    #X轴标签倾斜 45 度
            type='category',  #防止月变年
            showgrid=True, gridcolor='#E5E5E5',  # 灰色的网格线X轴
            zeroline=False
        )
        fig.update_yaxes(
            showgrid=True, gridcolor='#E5E5E5',  # 灰色的网格线Y轴
            zeroline=False
        )

        st.plotly_chart(fig, use_container_width=True, key=f"temp_chart_{data_list[0]['date']}")  # 渲染到网页，key改为第一天


#右侧日历的渲染
def render_floating_calendar(target_date=None):   #接收要查看的日期，不传就默认今天
    from datetime import datetime
    from lunar_python import Solar
    now = datetime.now()
    if target_date is None:
        target_date = datetime.now().date()
    year, month, selected_day = target_date.year, target_date.month, target_date.day
    cal = calendar.monthcalendar(year, month)       #获取当月日历的二维数组
    solar = Solar.fromYmd(year, month, selected_day) #获取对应日期的本地黄历信息
    lunar = solar.getLunar()
    lunar_date = lunar.toString()
    jieqi = lunar.getJieQi() or "无"
    xingzuo = solar.getXingZuo()
    yi = "、".join(lunar.getDayYi()[:5])     #取前5个宜忌，避免太长
    ji = "、".join(lunar.getDayJi()[:5])
    #组装HTML    max-width: 340px会强制它最宽只有 340 像素，margin-left: auto;自动靠右对齐
    html = f"""
<div style="                         /*卡片的排版*/
    background-color: rgba(255, 255, 255, 0.92);
    border-radius: 15px;
    padding: 16px 14px;
    box-shadow: 0 8px 20px rgba(0,0,0,0.3);
    font-family: 'Microsoft YaHei', sans-serif;
    width: 100%;                          /*卡片背景的颜色*/
    max-width: 330px;                     /*最大宽度*/
    height: 450px;                        /*锁死长度*/
    margin: 10px auto;
    box-sizing: border-box;
    color: #333 !important;
    display: flex;
    flex-direction: column;               /*内部纵向排列*/
    overflow: hidden;                     /*限死长度不撑大卡片*/
">
    <div style="text-align:center; color:#333 !important; font-size:20px; font-weight:bold; margin-bottom:6px;">📅 {year}年{month}月</div>
<!-- 给日期选择框预留空白区 -->
<div style="height: 46px;"></div>
    <div style="display: grid; grid-template-columns: repeat(7, 1fr); text-align: center; font-size: 12px; color: #888 !important; margin-bottom: 10px;">
        <div>一</div><div>二</div><div>三</div><div>四</div><div>五</div><div>六</div><div>日</div>
    </div>
    <div style="display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; text-align: center; font-size: 13px; margin-bottom: 12px;">
    """
    for week in cal:
        for day in week:
            if day == 0:
                html += "<div></div>"
            elif day == selected_day:
                #选中的日期固定宽高做正圆加选定的颜色
                html += (
                    f"<div style='"
                    f"width:28px; height:28px; line-height:28px; "
                    f"margin:0 auto; padding:0; "
                    f"background-color:{THEME_COLOR}; color:white; "
                    f"border-radius:50%; font-weight:bold;"
                    f"'>{day}</div>"
                )
            elif year == now.year and month == now.month and day == now.day:
                # 今天但未被选中：只显示主题色文字，不额外生成第二个 19
                html += f"<div style='color:{THEME_COLOR}; font-weight:bold; padding:3px 0;'>{day}</div>"
            else:
                html += f"<div style='color:#333 !important; padding:3px 0;'>{day}</div>"

    html += f"""
</div>
<hr style="border: 0; border-top: 1px dashed #ccc; margin: 15px 0;">
<div style="font-size: 13px; color: #444; line-height: 1.6;">
<div><b>农历：</b>{lunar_date}</div>
<div><b>节气：</b>{jieqi} &nbsp;|&nbsp; <b>星座：</b>{xingzuo}</div>
<div style="color: #28a745; margin-top: 5px;"><b>宜：</b>{yi}</div>
<div style="color: #dc3545;"><b>忌：</b>{ji}</div>
</div>
</div>
"""
    st.markdown(html, unsafe_allow_html=True)   #渲染

#左侧星座的渲染

#星座的字典和对应的emjio
CONSTELLATION_MAP = {
    "白羊": "aries", "金牛": "taurus", "双子": "gemini", "巨蟹": "cancer",
    "狮子": "leo", "处女": "virgo", "天秤": "libra", "天蝎": "scorpio",
    "射手": "sagittarius", "摩羯": "capricorn", "水瓶": "aquarius", "双鱼": "pisces"
}
XINGZUO_EMOJI = {
    "白羊": "♈", "金牛": "♉", "双子": "♊", "巨蟹": "♋",
    "狮子": "♌", "处女": "♍", "天秤": "♎", "天蝎": "♏",
    "射手": "♐", "摩羯": "♑", "水瓶": "♒", "双鱼": "♓"
}

def translate_to_zh(text):              #用于星座的翻译
    if not text:
        return ""
    if re.search(r'[\u4e00-\u9fa5]', text):       #已经是中文就不翻译
        return text
    encoded = urllib.parse.quote(text)
    try:               #用 MyMemory 翻译
        m_url = f"https://api.mymemory.translated.net/get?q={encoded}&langpair=en|zh-CN"
        m_res = requests.get(m_url, timeout=8)
        m_res.raise_for_status()
        translated = m_res.json().get("responseData", {}).get("translatedText", "")
        if re.search(r'[\u4e00-\u9fa5]', translated):
            return translated
    except Exception:
        pass

@st.cache_data(ttl=86400)          #缓存一天，避免频繁请求
def fetch_horoscope(sign_en, period="daily"):
    if period not in ("daily", "weekly", "monthly"):
        period = "daily"
    url = f"https://freehoroscopeapi.com/api/v1/get-horoscope/{period}"
    params = {"sign": sign_en}
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        res = requests.get(url, params=params, headers=headers, timeout=10)
        res.raise_for_status()
        data = res.json()
        return data.get("data", {}).get("horoscope", "") #接收英文再翻译
    except Exception as e:
        print(f"Horoscope API error: {e}")
        return ""

def render_constellation_card(sign_cn, period_cn="今日"):
    from datetime import datetime
    from lunar_python import Solar
    import random

    period_map = {"今日": "daily", "本周": "weekly", "本月": "monthly"}  #周期中英文映射
    period_en = period_map.get(period_cn, "daily")  #根据传入的中文拿到对应英文
    now = datetime.now()
    solar = Solar.fromYmd(now.year, now.month, now.day)
    xingzuo = solar.getXingZuo().replace("座", "")  #返回中文星座，如“射手”
    sign_en = CONSTELLATION_MAP.get(sign_cn, "sagittarius")
    yunshi = fetch_horoscope(sign_en, period_en)
    if not yunshi:
        yunshi = random.choice([
            "今天适合写代码，Bug退散！",
            "保持专注，效率不错。",
            "多休息，注意用眼。"
        ])
    #由于API没有运势所以这里的是随机生成的，星座名字的字符编码加起来加当天日期，再对 5 取余 +1
    emoji = XINGZUO_EMOJI.get(xingzuo, "✨")
    stars_count = (sum(ord(c) for c in xingzuo) + now.day) % 5 + 1
    stars = "⭐" * stars_count
    #卡片白底、圆角、固定宽高、纵向flex、超出裁掉，拼装卡片HTML
    html = f"""                                   
    <div style="
        background-color: rgba(255, 255, 255, 0.92);  /*卡片白色半透明背景*/
        border-radius: 15px;                           /*圆角*/
        padding: 18px 16px;                            /*内边距*/
        box-shadow: 0 8px 20px rgba(0,0,0,0.3);        /*阴影*/
        font-family: 'Microsoft YaHei', sans-serif;
        width: 100%;                                   /*宽度占满列*/
        max-width: 330px;                              /*最大宽度限制*/
        height: 450px;                                 /*锁死卡片高度*/
        margin: 10px auto;                             /*居中*/
        box-sizing: border-box;
        text-align: center;
        color: #333 !important;                        /*默认深色字*/
        display: flex;
        flex-direction: column;                        /*内部纵向排列*/
        overflow: hidden;                              /*超出卡片高度不撑大*/
    ">
        <!-- 标题：今日/本周/本月 星座 -->
        <div style="color:#333 !important; font-size:20px; font-weight:bold; margin-bottom:6px; text-align:center;">
            🌟 {period_cn}星座 🌟
        </div>
        <!-- 给上方三个切换按钮预留空白 -->
        <div style="height: 46px;"></div>
        <!-- 星座 emoji 和名称 -->
        <div style="font-size: 50px; margin: 4px 0;">{emoji}</div>
        <div style="font-size: 18px; font-weight: bold; color:#333 !important; margin-bottom: 8px;">{sign_cn}</div>
        <hr style="border:0; border-top:1px dashed #ccc; margin:10px 0;">
        <!-- 运势文字区：只在这个区域内滚动 -->
        <div style="
            font-size:13px;
            color:#444 !important;
            text-align:left;
            line-height:1.6;
            flex:1 1 0;                /*占满剩余高度*/
            min-height:0;              /*关键：允许收缩，才会出现滚动*/
            overflow-y:auto;           /*超出滚动*/
            padding-right:6px;
        ">
            <div style="color:#444 !important;"><b>综合运势：</b>{stars}</div>
            <div style="color:#444 !important; margin-top:5px;"><b>{period_cn}建议：</b>{yunshi}</div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)    #渲染

THEME_COLOR = "#FB8500"     #设置一个全局变量的颜色用于左右两边的卡片，暖橙 #FB8500，青蓝#2EC4B6，冰蓝#4B9BFF，紫#9B5DE5，琥珀金 #FFB703

#网页的标题和基础布局
def main():
    set_random_background()  #背景图
    col_left, col_center, col_right = st.columns([2, 3, 2], gap="small")#定义3个变量接住3列,左右日历和星座，gap="large"列之间留大空隙
    with col_left:    #左边星座运势（日，周，月）
        from lunar_python import Solar

        period_cn = st.session_state.get("period_radio", "今日")
        now = datetime.now()
        today_sign = Solar.fromYmd(now.year, now.month, now.day).getXingZuo().replace("座", "")

        with st.container(key="constellation_box"):
            render_constellation_card(today_sign, period_cn)
            st.radio(
                "周期",
                ["今日", "本周", "本月"],
                index=["今日", "本周", "本月"].index(period_cn),
                horizontal=True,
                label_visibility="collapsed",
                key="period_radio"
            )
    with col_center:                   #中间天气
        st.title("🌤️ 天气助手")
        auto_city = get_auto_location()
        import re     #服务器在国外时可能定位到英文城市比如The Dalles可过滤掉
        if auto_city and not re.search(r'[\u4e00-\u9fa5]', auto_city):
            auto_city = None
        placeholder_text = (            #定位信息不再填进，而是作为虚化的提示定位
            f"自动定位：{auto_city}（点击输入其他城市）"
            if auto_city else
            "请输入城市/省县镇街道（如北京市，广东省，天河区）"
        )
        user_input = st.text_input(
            "请输入城市/省县镇街道（如：北京市；广东省；天河区）：",
            value="",  #为空，才显示‘虚化的提示定位’
            placeholder=placeholder_text,  #灰色‘虚化的提示定位’
            key="city_input"
        )
        if st.button("查询天气"):
            raw_city = user_input.strip() or (auto_city if auto_city else "")
            city = raw_city.replace("市", "").replace("区", "").replace("县", "")
            if not city:
                st.warning("没有输入城市，请重新输入。")
            else:
                st.write(f"正在查询【{city}】的天气数据...")
                data_list = fetch_weather_data(city)
                if data_list:
                    st.success(f"{city}天气数据获取成功：")
                    display_weather_cards(data_list[:6])  # 用卡片展示为六个为美观
                    st.write("---")
                    st.markdown("<br><br><br><br><br>", unsafe_allow_html=True)
                    st.write(f"**{city}    七天气温走势**")
                    st.markdown("<br><br><br>", unsafe_allow_html=True)
                    display_temperature_chart(data_list)
                    st.markdown("<br>", unsafe_allow_html=True)
                else:
                    st.error("获取数据失败，可能是接口挂了，请稍后再试。")
    with col_right:  #右边渲染日历
        with st.container(key="calendar_box"):
            selected_date = st.date_input(
                "跳转日期",
                value=datetime.now().date(),
                label_visibility="collapsed",
                key="calendar_date"
            )
            render_floating_calendar(selected_date)
#日历板块
def get_almanac_info(date_obj=None):
    if date_obj is None:
        date_obj = datetime.now()
    solar = Solar.fromYmd(date_obj.year, date_obj.month, date_obj.day)
    lunar = solar.getLunar()
    return {
        "solar_date": solar.toYmd(),
        "lunar_date": lunar.toString(),
        "yi": lunar.getDayYi(),         #宜
        "ji": lunar.getDayJi(),         #忌
        "jieqi": lunar.getJieQi(),      #节气
        "xingzuo": solar.getXingZuo()   #星座
    }


# 背景
def set_random_background():
    tuku_folder = "tuku"  # 背景图片来源

    if not os.path.exists(tuku_folder):
        st.error(f"找不到文件夹：{tuku_folder}，请检查！")
        return
    valid_tuku = [f for f in os.listdir(tuku_folder) if f.endswith(('.jpg', '.png', '.jpeg'))]  # 拿出符合图片文件
    if not valid_tuku:
        st.warning("图库里没有找到图片文件。")
        return
    random_tuku = random.choice(valid_tuku)  # 随机轮换
    bg_path = os.path.join(tuku_folder, random_tuku)  # 无论Win还是Mac系统都能拼接完整的相对路径（比如 tuku/beijing.jpg）
    with open(bg_path, "rb") as f:  # 把图片转成 Base64 代码，用于网页直接读取
        encoded_string = base64.b64encode(f.read()).decode()
    # CSS
    css = f"""
       <style>
       [data-testid="stAppViewContainer"] {{
           background-image: linear-gradient(rgba(0,0,0,0.4), rgba(0,0,0,0.8)), url("data:image/jpeg;base64,{encoded_string}");/*铺一层黑色渐变（越往下越黑），再铺上tuku内图片 */
           background-size: cover;                              /*图片平铺 */
           background-position: center;                         /*图片居中 */
           background-attachment: fixed;                        /*固定图片*/
       }}
        h1 a, h2 a, h3 a {{ display: none !important; }}       /*将CSS的标题锚点隐藏*/
    /*大标题和输入框标签变白 */
    /* 标题变白，并往上提 */
h1, h2, h3 {{ color: white !important; }}
h1 {{
    margin-top: -40px !important;   /* 数值越负越往上*/
    padding-top: 0 !important;}}
    [data-testid="stWidgetLabel"] p {{ color: white !important; }}
    
    /*普通段落文字变白*/
    .stMarkdown p {{ color: white !important; }}
        /*输入框占位提示虚化*/
    input::placeholder {{
        color: rgba(130, 130, 130, 0.55) !important;
        font-style: italic;}}
    /*鼠标点进输入框时，虚化定位提示自动消失*/
    input:focus::placeholder {{
        color: transparent !important;
    }}
    /*按钮变半透明黑底白字 */
    .stButton>button {{
        background-color: rgba(0, 0, 0, 0.6) !important;
        color: white !important;
        border: 1px solid white !important;
    }}
        /* 以下隐藏开发者工具栏*/
    [data-testid="stToolbar"] {{ display: none !important; }}
    [data-testid="stHeader"] {{
        background-color: transparent !important; /*背景变透明*/
        height: 0px !important;                   /*高度压扁为0*/
        display: none !important;                 /*直接隐藏*/
    }}
    footer {{ visibility: hidden !important; }}
    #MainMenu {{ visibility: hidden !important; }}
    
    
    
    
        /*星座卡片内部隐藏滚动条，但保留滚动功能*/
    [class*="st-key-constellation_box"] div::-webkit-scrollbar {{
        width: 0;
        height: 0;
        display: none;
    }}
    [class*="st-key-constellation_box"] div {{
        scrollbar-width: none;      /* Firefox */
        -ms-overflow-style: none;   /* IE/Edge */
    }}

    /*星座卡片区域定位*/
        /* 父容器必须能作为定位参照 */
    .st-key-constellation_box {{
        position: relative !important;
    }}
    /* 直接按 radio 的 key 定位，别绕 data-testid */
    .st-key-period_radio {{
        position: absolute !important;
        top: 55px !important;      /*按钮的位置，越大越下，越小越上*/
        left: 50% !important;
        transform: translateX(-50%) !important;
        z-index: 99 !important;
        width: 85% !important;
    }}
    .st-key-period_radio [role="radiogroup"] {{
        display: flex !important;
        flex-direction: row !important;
        justify-content: center !important;
        gap: 6px !important;
    }}
    .st-key-period_radio label {{
        background: #f0f0f0 !important;
        border: 1px solid #ccc !important;
        border-radius: 8px !important;
        padding: 2px 10px !important;
        margin: 0 !important;
    }}
    .st-key-period_radio label > div:first-child {{
        display: none !important;
    }}
    .st-key-period_radio label p {{
        color: #333 !important;
        font-size: 12px !important;
        margin: 0 !important;
    }}
    .st-key-period_radio label:has(input:checked) {{      /*颜色*/
    background: {THEME_COLOR} !important;
    border-color: {THEME_COLOR} !important;}}
    .st-key-period_radio label:has(input:checked) p {{
        color: #fff !important;}}
          /* 日历卡片区域作为定位参照 */
    [class*="st-key-calendar_box"] {{
        position: relative !important;
    }}

    /* 把日期选择框塞进日历卡片内部空白处 */
    .st-key-calendar_date {{
        position: absolute !important;
        top: 52px !important;          /*和左边按钮高度对齐，可微调*/
        left: 50% !important;
        transform: translateX(-50%) !important;
        z-index: 20 !important;
        width: 220px !important;       /*约卡片的 2/3 宽*/
        max-width: 220px !important;
        margin: 0 !important;
    }}

    /* 输入框本身瘦一点、居中 */
    .st-key-calendar_date [data-baseweb="input"] {{
        min-height: 32px !important;
        border-radius: 8px !important;
        background-color: #f7f7f7 !important;
    }}

    .st-key-calendar_date input {{
        font-size: 13px !important;
        text-align: center !important;
        color: #333 !important;
    }}
    
    
    
        /* 把左右两个卡片整体往下移：数值越大越往下 */
    [class*="st-key-constellation_box"],
    [class*="st-key-calendar_box"] {{
        margin-top: 50px !important;   /*如30px，50px，80px*/
    }}
        </style>
       """
    st.markdown(css, unsafe_allow_html=True)


if __name__ == "__main__":  # 启动方式修改
    main()

#运行     streamlit run app.py