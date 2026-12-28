import hmac
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
from supabase import create_client


# ============================================================
# 1) إعدادات التطبيق
# ============================================================

st.set_page_config(
    page_title="تحدي الصلاة | يوسف وآدم ومي وأحمد",
    page_icon="🕌",
    layout="wide",
    initial_sidebar_state="auto",
)

CAIRO_TZ = ZoneInfo("Africa/Cairo")
CAIRO_CITY = "Cairo"
CAIRO_COUNTRY = "Egypt"

PRAYERS = {
    "Fajr": "الفجر",
    "Dhuhr": "الظهر",
    "Asr": "العصر",
    "Maghrib": "المغرب",
    "Isha": "العشاء",
}

STATUS_POINTS = {
    "صليتها في وقتها": 5,
    "صليتها متأخر": 3,
    "لم أصلِّ": 0,
}

USERS = {
    "youssef": {
        "name": "يوسف",
        "pin_secret": "YOUSSEF_PIN",
        "color": "#34D399",
    },
    "adam": {
        "name": "آدم",
        "pin_secret": "ADAM_PIN",
        "color": "#60A5FA",
    },
    "mai": {
        "name": "مي",
        "pin_secret": "MAI_PIN",
        "color": "#F472B6",
    },
    "ahmed": {
        "name": "أحمد",
        "pin_secret": "AHMED_PIN",
        "color": "#FBBF24",
    },
}


# ============================================================
# 2) التصميم
# ============================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Cairo', sans-serif;
    }

    .stApp {
        background: linear-gradient(135deg, #07111f, #101d33);
        color: #f8fafc;
    }

    .block-container {
        direction: rtl;
        text-align: right;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    h1, h2, h3, p, label, div {
        text-align: right;
    }

    .hero {
        background: linear-gradient(120deg, #142944, #1c3655);
        border: 1px solid #304968;
        border-radius: 22px;
        padding: 25px;
        margin-bottom: 20px;
        text-align: right;
    }

    .hero h1 {
        color: #ffffff;
        font-size: 30px;
        margin-bottom: 8px;
    }

    .hero p {
        color: #cbd5e1;
        margin: 0;
    }

    .person-card {
        background: #14243a;
        border: 1px solid #2b405e;
        border-radius: 18px;
        padding: 18px;
        margin-bottom: 12px;
    }

    .person-name {
        font-size: 19px;
        font-weight: 800;
        color: #ffffff;
    }

    .person-points {
        font-size: 28px;
        font-weight: 800;
        color: #34D399;
        margin-top: 5px;
    }

    .small-note {
        color: #aabbd0;
        font-size: 13px;
    }

    section[data-testid="stSidebar"] {
        background: #101a2e;
        border-left: 1px solid #263653;
        direction: rtl;
        text-align: right;
    }

    section[data-testid="stSidebar"] > div {
        direction: rtl;
        text-align: right;
    }

    html, body, .stApp {
        overflow-x: hidden;
    }

    @media (max-width: 768px) {
        section[data-testid="stSidebar"] {
            max-width: 85vw;
        }

        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }

        .hero h1 {
            font-size: 23px;
        }
    }

    div[data-testid="stMetric"] {
        background: #14243a;
        border: 1px solid #2b405e;
        padding: 15px;
        border-radius: 15px;
    }

    div[data-testid="stMetric"] label,
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        text-align: right;
    }

    .stButton > button {
        border-radius: 12px;
        font-family: 'Cairo', sans-serif;
        font-weight: 700;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 3) الاتصال بـ SUPABASE
# ============================================================

try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    st.error("في مشكلة في إعدادات Supabase أو Secrets.")
    st.code(str(e))
    st.stop()


# ============================================================
# 4) تاريخ التحدي
# ============================================================

try:
    CHALLENGE_START = date.fromisoformat(
        str(st.secrets["CHALLENGE_START"])
    )
except Exception:
    st.error(
        "لازم تضيف CHALLENGE_START في Streamlit Secrets "
        "بصيغة YYYY-MM-DD."
    )
    st.stop()

CHALLENGE_END = CHALLENGE_START + timedelta(days=13)
TODAY = datetime.now(CAIRO_TZ).date()
MAX_POINTS = 14 * 5 * 5


# ============================================================
# 5) تسجيل الدخول
# ============================================================

if "logged_user" not in st.session_state:
    st.session_state.logged_user = None

query_user = str(
    st.query_params.get("user", "youssef")
).lower().strip()

if query_user not in USERS:
    query_user = "youssef"

if (
    st.session_state.logged_user is not None
    and st.session_state.logged_user != query_user
):
    st.session_state.logged_user = None


def login_screen():
    user_info = USERS[query_user]

    st.markdown(
        f"""
        <div class="hero">
            <h1>🕌 تحدي الصلاة</h1>
            <p>أهلاً {user_info['name']}، سجل دخولك وابدأ التحدي.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader(f"تسجيل الدخول - {user_info['name']}")

    pin = st.text_input(
        "اكتب رقم الـ PIN",
        type="password",
        max_chars=20,
    )

    if st.button("دخول", use_container_width=True):
        try:
            correct_pin = str(
                st.secrets[user_info["pin_secret"]]
            )

            if hmac.compare_digest(pin, correct_pin):
                st.session_state.logged_user = query_user
                st.rerun()
            else:
                st.error("رقم PIN غير صحيح.")

        except KeyError:
            st.error(
                f"مش لاقي {user_info['pin_secret']} في Streamlit Secrets."
            )


if st.session_state.logged_user is None:
    login_screen()
    st.stop()


# ============================================================
# 6) بيانات المستخدم الحالي
# ============================================================

current_user = st.session_state.logged_user
current_info = USERS[current_user]
current_name = current_info["name"]


# ============================================================
# 7) جلب بيانات الصلوات من SUPABASE
# ============================================================

@st.cache_data(ttl=30, show_spinner=False)
def fetch_all_logs(start_date, end_date):
    result = (
        supabase.table("prayer_logs")
        .select("*")
        .gte("prayer_date", start_date)
        .lte("prayer_date", end_date)
        .execute()
    )

    return result.data or []


def get_logs():
    try:
        rows = fetch_all_logs(
            CHALLENGE_START.isoformat(),
            CHALLENGE_END.isoformat(),
        )

        df = pd.DataFrame(rows)

        if df.empty:
            return pd.DataFrame(
                columns=[
                    "username",
                    "prayer_date",
                    "prayer_name",
                    "status",
                    "points",
                ]
            )

        df["prayer_date"] = pd.to_datetime(
            df["prayer_date"]
        ).dt.date

        df["points"] = pd.to_numeric(
            df["points"], errors="coerce"
        ).fillna(0)

        return df

    except Exception as e:
        st.error("حصلت مشكلة أثناء تحميل البيانات من Supabase.")
        st.code(str(e))
        return pd.DataFrame(
            columns=[
                "username",
                "prayer_date",
                "prayer_name",
                "status",
                "points",
            ]
        )


# ============================================================
# 8) حفظ الصلاة
# ============================================================

def save_prayer(username, prayer_day, prayer_name, status):
    points = STATUS_POINTS[status]

    record = {
        "username": username,
        "prayer_date": prayer_day.isoformat(),
        "prayer_name": prayer_name,
        "status": status,
        "points": points,
        "updated_at": datetime.now(CAIRO_TZ).isoformat(),
    }

    try:
        supabase.table("prayer_logs").upsert(
            record,
            on_conflict="username,prayer_date,prayer_name",
        ).execute()

        fetch_all_logs.clear()
        return True

    except Exception as e:
        st.error("لم نقدر نحفظ الصلاة.")
        st.code(str(e))
        return False


# ============================================================
# 9) حساب النقاط
# ============================================================

def user_total_points(df, username):
    if df.empty:
        return 0

    user_df = df[df["username"] == username]
    return int(user_df["points"].sum())


def user_prayer_count(df, username):
    if df.empty:
        return 0

    user_df = df[
        (df["username"] == username)
        & (df["status"].isin(STATUS_POINTS.keys()))
    ]

    return len(user_df)


def get_user_day_points(df, username, selected_day):
    if df.empty:
        return 0

    selected = df[
        (df["username"] == username)
        & (df["prayer_date"] == selected_day)
    ]

    return int(selected["points"].sum())


# ============================================================
# 10) مواقيت الصلاة في القاهرة
# ============================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_cairo_prayer_times(day_text):
    url = f"https://api.aladhan.com/v1/timingsByCity/{day_text}"

    response = requests.get(
        url,
        params={
            "city": CAIRO_CITY,
            "country": CAIRO_COUNTRY,
            "method": 5,
        },
        timeout=15,
    )

    response.raise_for_status()
    payload = response.json()

    if payload.get("code") != 200:
        raise ValueError("خدمة مواقيت الصلاة رجعت استجابة غير متوقعة.")

    raw = payload["data"]["timings"]

    wanted = [
        "Fajr",
        "Sunrise",
        "Dhuhr",
        "Asr",
        "Maghrib",
        "Isha",
    ]

    result = {}

    for key in wanted:
        original_time = raw[key].split(" ")[0]
        hour, minute = original_time.split(":")[:2]

        hour = int(hour)
        period = "AM" if hour < 12 else "PM"

        display_hour = hour % 12
        if display_hour == 0:
            display_hour = 12

        result[key] = {
            "24": original_time,
            "12": f"{display_hour:02d}:{minute} {period}",
        }

    return result


def render_prayer_times():
    st.subheader("🕒 مواقيت الصلاة - القاهرة")

    selected_date = st.date_input(
        "اختار اليوم",
        value=TODAY,
        key="prayer_times_date",
    )

    try:
        timings = get_cairo_prayer_times(
            selected_date.strftime("%d-%m-%Y")
        )

        prayer_order = [
            ("Fajr", "الفجر"),
            ("Sunrise", "الشروق"),
            ("Dhuhr", "الظهر"),
            ("Asr", "العصر"),
            ("Maghrib", "المغرب"),
            ("Isha", "العشاء"),
        ]

        cols = st.columns(3)

        for index, (key, arabic_name) in enumerate(prayer_order):
            with cols[index % 3]:
                st.metric(
                    arabic_name,
                    timings[key]["12"],
                )

        if selected_date == TODAY:
            now = datetime.now(CAIRO_TZ)
            upcoming = None

            for key, arabic_name in prayer_order:
                if key == "Sunrise":
                    continue

                hour, minute = map(
                    int, timings[key]["24"].split(":")
                )

                prayer_datetime = now.replace(
                    hour=hour,
                    minute=minute,
                    second=0,
                    microsecond=0,
                )

                if prayer_datetime > now:
                    upcoming = (
                        arabic_name,
                        prayer_datetime,
                        timings[key]["12"],
                    )
                    break

            if upcoming:
                arabic_name, prayer_datetime, display_time = upcoming
                remaining = prayer_datetime - now
                total_seconds = int(remaining.total_seconds())

                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60

                st.info(
                    f"الصلاة القادمة: {arabic_name} "
                    f"الساعة {display_time} "
                    f"- متبقي {hours} ساعة و{minutes} دقيقة."
                )
            else:
                st.success("انتهت صلوات اليوم. ربنا يتقبل منك ❤️")

    except Exception as e:
        st.error("مش قادرين نجيب مواقيت الصلاة دلوقتي.")
        st.caption(str(e))


# ============================================================
# 11) تحميل البيانات
# ============================================================

df = get_logs()


# ============================================================
# 12) القائمة الجانبية
# ============================================================

st.sidebar.markdown("# 🕌 تحدي الصلاة")
st.sidebar.markdown(f"أهلاً **{current_name}**")
st.sidebar.caption(
    f"من {CHALLENGE_START.strftime('%d/%m/%Y')} "
    f"إلى {CHALLENGE_END.strftime('%d/%m/%Y')}"
)

page = st.sidebar.radio(
    "اختار الصفحة",
    [
        "الرئيسية",
        "تسجيل الصلاة",
        "مواعيد الصلاة",
        "التقارير",
        "المقارنة",
        "الإعدادات",
    ],
)

st.sidebar.divider()

if st.sidebar.button("تسجيل الخروج", use_container_width=True):
    st.session_state.logged_user = None
    st.rerun()


# ============================================================
# 13) الرئيسية
# ============================================================

if page == "الرئيسية":

    st.markdown(
        f"""
        <div class="hero">
            <h1>أهلاً {current_name} 👋</h1>
            <p>استمر في التحدي، وكل صلاة بتفرق.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    my_points = user_total_points(df, current_user)
    my_count = user_prayer_count(df, current_user)

    col1, col2, col3 = st.columns(3)

    col1.metric("نقاطك", f"{my_points} / {MAX_POINTS}")
    col2.metric("الصلوات المسجلة", my_count)
    col3.metric(
        "أيام التحدي",
        f"{(CHALLENGE_END - CHALLENGE_START).days + 1}",
    )

    st.divider()
    st.subheader("🏆 ترتيب التحدي")

    ranking = []

    for username, info in USERS.items():
        ranking.append({
            "username": username,
            "name": info["name"],
            "points": user_total_points(df, username),
            "color": info["color"],
        })

    ranking.sort(
        key=lambda item: item["points"],
        reverse=True,
    )

    for position, person in enumerate(ranking, start=1):
        st.markdown(
            f"""
            <div class="person-card">
                <div class="person-name">
                    {position}. {person['name']}
                </div>
                <div class="person-points">
                    {person['points']} نقطة
                </div>
                <div class="small-note">
                    من أصل {MAX_POINTS} نقطة
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.caption(
        "النقاط: الصلاة في وقتها = 5، المتأخرة = 3، "
        "والتي لم تُصلَّ = 0."
    )


# ============================================================
# 14) تسجيل الصلاة
# ============================================================

elif page == "تسجيل الصلاة":

    st.markdown(
        f"""
        <div class="hero">
            <h1>📝 تسجيل الصلاة</h1>
            <p>سجل صلواتك اليومية يا {current_name}.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    selected_day = st.date_input(
        "اختار تاريخ الصلاة",
        value=TODAY,
        min_value=CHALLENGE_START,
        max_value=CHALLENGE_END,
        key="log_date",
    )

    if not (CHALLENGE_START <= selected_day <= CHALLENGE_END):
        st.warning("التاريخ لازم يكون داخل فترة التحدي.")
        st.stop()

    st.info(
        "اختار حالة كل صلاة، وبعدها اضغط حفظ."
    )

    existing = df[
        (df["username"] == current_user)
        & (df["prayer_date"] == selected_day)
    ] if not df.empty else pd.DataFrame()

    existing_status = {}

    if not existing.empty:
        for _, row in existing.iterrows():
            existing_status[row["prayer_name"]] = row["status"]

    selected_statuses = {}

    for prayer_key, prayer_arabic in PRAYERS.items():
        previous = existing_status.get(
            prayer_key,
            "لم أصلِّ",
        )

        options = list(STATUS_POINTS.keys())

        if previous not in options:
            previous = options[2]

        selected_statuses[prayer_key] = st.radio(
            prayer_arabic,
            options,
            index=options.index(previous),
            horizontal=True,
            key=f"{current_user}_{selected_day}_{prayer_key}",
        )

        st.divider()

    expected_points = sum(
        STATUS_POINTS[value]
        for value in selected_statuses.values()
    )

    st.metric("النقاط التي ستحصل عليها", expected_points)

    if st.button(
        "💾 حفظ صلوات اليوم",
        use_container_width=True,
    ):
        success_count = 0

        for prayer_key, status in selected_statuses.items():
            if save_prayer(
                current_user,
                selected_day,
                prayer_key,
                status,
            ):
                success_count += 1

        if success_count == 5:
            st.success("تم حفظ صلوات اليوم بنجاح ❤️")
            st.rerun()
        else:
            st.warning(
                f"تم حفظ {success_count} من أصل 5 صلوات."
            )


# ============================================================
# 15) مواعيد الصلاة
# ============================================================

elif page == "مواعيد الصلاة":
    st.markdown(
        """
        <div class="hero">
            <h1>🕒 مواعيد الصلاة</h1>
            <p>مواقيت الصلاة حسب مدينة القاهرة.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_prayer_times()


# ============================================================
# 16) التقارير
# ============================================================

elif page == "التقارير":

    st.markdown(
        """
        <div class="hero">
            <h1>📊 التقارير</h1>
            <p>تابع أداء كل شخص خلال فترة التحدي.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    report_user = st.selectbox(
        "اختار الشخص",
        options=list(USERS.keys()),
        format_func=lambda username: USERS[username]["name"],
        index=list(USERS.keys()).index(current_user),
    )

    report_name = USERS[report_user]["name"]

    user_df = (
        df[df["username"] == report_user].copy()
        if not df.empty
        else pd.DataFrame()
    )

    total = user_total_points(df, report_user)
    prayer_count = user_prayer_count(df, report_user)

    col1, col2, col3 = st.columns(3)

    col1.metric("إجمالي النقاط", total)
    col2.metric("الصلوات المسجلة", prayer_count)
    col3.metric("أقصى نقاط", MAX_POINTS)

    st.subheader(f"تقرير {report_name}")

    if user_df.empty:
        st.info("لسه مفيش صلوات مسجلة للشخص ده.")
    else:
        daily = (
            user_df.groupby("prayer_date")["points"]
            .sum()
            .reset_index()
            .sort_values("prayer_date")
        )

        daily["التاريخ"] = daily["prayer_date"].astype(str)

        chart_data = daily.set_index("التاريخ")[["points"]]
        st.bar_chart(chart_data)

        st.subheader("تفاصيل الصلوات")

        details = user_df.copy()
        details["التاريخ"] = details["prayer_date"].astype(str)
        details["الصلاة"] = details["prayer_name"].map(
            PRAYERS
        ).fillna(details["prayer_name"])

        details = details.rename(
            columns={
                "status": "الحالة",
                "points": "النقاط",
            }
        )

        st.dataframe(
            details[
                ["التاريخ", "الصلاة", "الحالة", "النقاط"]
            ].sort_values("التاريخ", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

        csv_data = details[
            ["التاريخ", "الصلاة", "الحالة", "النقاط"]
        ].to_csv(index=False).encode("utf-8-sig")

        st.download_button(
            "⬇️ تحميل التقرير Excel-compatible CSV",
            data=csv_data,
            file_name=f"{report_user}_prayer_report.csv",
            mime="text/csv",
            use_container_width=True,
        )


# ============================================================
# 17) المقارنة بين الأربعة
# ============================================================

elif page == "المقارنة":

    st.markdown(
        """
        <div class="hero">
            <h1>🏆 مقارنة التحدي</h1>
            <p>قارن النقاط بين يوسف وآدم ومي وأحمد.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    comparison_rows = []

    for username, info in USERS.items():
        user_df = (
            df[df["username"] == username]
            if not df.empty
            else pd.DataFrame()
        )

        total_points = user_total_points(df, username)

        first_week = (
            user_df[
                user_df["prayer_date"] <=
                CHALLENGE_START + timedelta(days=6)
            ]["points"].sum()
            if not user_df.empty
            else 0
        )

        second_week = (
            user_df[
                user_df["prayer_date"] >=
                CHALLENGE_START + timedelta(days=7)
            ]["points"].sum()
            if not user_df.empty
            else 0
        )

        comparison_rows.append({
            "الاسم": info["name"],
            "الأسبوع الأول": int(first_week),
            "الأسبوع الثاني": int(second_week),
            "إجمالي النقاط": int(total_points),
        })

    comparison_df = pd.DataFrame(comparison_rows)

    st.dataframe(
        comparison_df.sort_values(
            "إجمالي النقاط",
            ascending=False,
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("إجمالي النقاط")

    chart_df = comparison_df.set_index("الاسم")[
        ["إجمالي النقاط"]
    ]

    st.bar_chart(chart_df)

    st.subheader("الأسبوع الأول والثاني")

    weekly_chart = comparison_df.set_index("الاسم")[
        ["الأسبوع الأول", "الأسبوع الثاني"]
    ]

    st.bar_chart(weekly_chart)


# ============================================================
# 18) الإعدادات
# ============================================================

elif page == "الإعدادات":

    st.markdown(
        """
        <div class="hero">
            <h1>⚙️ الإعدادات</h1>
            <p>معلومات حسابك والتحدي.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write(f"**اسم الحساب:** {current_name}")
    st.write(f"**اسم المستخدم:** {current_user}")
    st.write(f"**بداية التحدي:** {CHALLENGE_START}")
    st.write(f"**نهاية التحدي:** {CHALLENGE_END}")

    st.divider()

    st.subheader("نظام النقاط")

    st.write("🟢 الصلاة في وقتها: 5 نقاط")
    st.write("🟡 الصلاة متأخرة: 3 نقاط")
    st.write("🔴 لم أصلِّ: 0 نقاط")

    st.divider()

    st.subheader("التذكيرات")

    st.info(
        "التطبيق الحالي يعرض ويسجل الصلوات ومواعيدها. "
        "الإشعارات التي تصل للموبايل حتى لو التطبيق مقفول "
        "تحتاج إعداد خدمة إشعارات خارجية ومجدول يعمل باستمرار."
    )

    st.divider()

    if st.button("تحديث البيانات", use_container_width=True):
        fetch_all_logs.clear()
        st.rerun()


# ============================================================
# 19) نهاية التطبيق
# ============================================================

st.sidebar.divider()
st.sidebar.caption("ربنا يتقبل منكم جميعاً ❤️")
