
import hmac
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
from supabase import create_client

# ============================================================
# 1. إعدادات التطبيق
# ============================================================

st.set_page_config(
    page_title="تحدي الصلاة | يوسف وآدم",
    page_icon="🕌",
    layout="wide",
    initial_sidebar_state="auto",
)

CAIRO_TZ = ZoneInfo("Africa/Cairo")
CAIRO_CITY = "Cairo"
CAIRO_COUNTRY = "Egypt"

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
}

PRAYERS = [
    "الفجر 🌅",
    "الظهر ☀️",
    "العصر 🌤️",
    "المغرب 🌇",
    "العشاء 🌙",
]

STATUS_ON_TIME = "صلاها في وقتها"
STATUS_LATE = "صلاها متأخر"
STATUS_MISSED = "فائتة"

POINTS = {
    STATUS_ON_TIME: 5,
    STATUS_LATE: 3,
    STATUS_MISSED: 0,
}

# ============================================================
# 2. التصميم
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Cairo', sans-serif;
}

.stApp {
    background: radial-gradient(
        circle at 10% 0%,
        #202b52 0%,
        #0b1020 42%,
        #080d18 100%
    );
    color: #f8fafc;
}

.main .block-container {
    direction: rtl;
    text-align: right;
    max-width: 1250px;
    padding-top: 1.3rem;
    padding-bottom: 2.5rem;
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

.hero {
    background: linear-gradient(
        120deg,
        #172554,
        #312e81 60%,
        #164e63
    );
    border: 1px solid #53648e;
    border-radius: 22px;
    padding: 22px;
    text-align: center;
    box-shadow: 0 12px 40px #0005;
    margin-bottom: 18px;
}

.hero h1 {
    color: white;
    font-weight: 800;
    font-size: 2rem;
    margin: 0;
}

.hero p {
    color: #dbeafe;
    margin: .35rem 0 0;
}

[data-testid="stMetric"] {
    background: #17243a;
    border: 1px solid #314563;
    padding: 13px;
    border-radius: 15px;
}

[data-testid="stMetricValue"] {
    color: #6ee7b7;
}

div.stButton > button {
    border-radius: 12px;
    font-weight: 700;
    min-height: 42px;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    padding: 8px 5px;
}

h1, h2, h3 {
    color: #f8fafc;
}

.small-note {
    color: #b8c7dc;
    font-size: .9rem;
}

.prayer-card {
    background: linear-gradient(145deg, #17243a, #111b2e);
    border: 1px solid #314563;
    border-radius: 16px;
    padding: 14px;
    text-align: center;
}

@media (max-width: 768px) {
    .main .block-container {
        padding-left: 12px;
        padding-right: 12px;
        padding-top: 12px;
        padding-bottom: 25px;
    }

    .hero {
        padding: 16px;
        border-radius: 16px;
    }

    .hero h1 {
        font-size: 1.5rem;
    }

    .hero p {
        font-size: .85rem;
    }

    section[data-testid="stSidebar"] {
        max-width: 85vw;
    }

    [data-testid="stMetric"] {
        padding: 9px;
    }

    div.stButton > button {
        width: 100%;
    }
}

html, body, .stApp {
    overflow-x: hidden;
}
</style>
""", unsafe_allow_html=True)

# ============================================================
# 3. الاتصال بـ Supabase
# ============================================================

def get_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"],
    )


try:
    supabase = get_supabase()
except Exception as exc:
    st.error("مش قادرين نتصل بقاعدة البيانات.")
    st.caption(f"تفاصيل الخطأ: {exc}")
    st.stop()

# ============================================================
# 4. تسجيل الدخول
# ============================================================

query_user = str(
    st.query_params.get("user", "youssef")
).lower().strip()

if query_user not in USERS:
    query_user = "youssef"

if "logged_user" not in st.session_state:
    st.session_state.logged_user = None

if "login_attempts" not in st.session_state:
    st.session_state.login_attempts = 0

if (
    st.session_state.logged_user is not None
    and st.session_state.logged_user != query_user
):
    st.session_state.logged_user = None

if st.session_state.logged_user is None:

    user_info = USERS[query_user]

    st.markdown(
        """
        <div class="hero">
            <h1>🕌 تحدي الصلاة</h1>
            <p>كل يوم خطوة للأفضل</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader(f"أهلاً بيك يا {user_info['name']} 👋")

    st.write("اكتب رقم الـ PIN الخاص بحسابك عشان تسجل دخول.")

    with st.form("login_form"):

        pin = st.text_input(
            "PIN",
            type="password",
            max_chars=30,
            placeholder="اكتب الـ PIN",
        )

        submitted = st.form_submit_button(
            "دخول 🔐",
            use_container_width=True,
        )

    if submitted:

        try:
            correct_pin = str(
                st.secrets[user_info["pin_secret"]]
            )

        except Exception:
            st.error(
                f"أضف {user_info['pin_secret']} في Secrets الأول."
            )

        else:

            if hmac.compare_digest(pin, correct_pin):

                st.session_state.logged_user = query_user
                st.session_state.login_attempts = 0

                st.rerun()

            else:

                st.session_state.login_attempts += 1
                st.error("الـ PIN مش صحيح. حاول تاني.")

                if st.session_state.login_attempts >= 5:
                    st.warning(
                        "وصلت لخمس محاولات. اقفل الصفحة وافتحها تاني."
                    )

    st.caption(
        "حساب يوسف: ?user=youssef | حساب آدم: ?user=adam"
    )

    st.stop()

logged_user = st.session_state.logged_user
my_name = USERS[logged_user]["name"]

# ============================================================
# 5. تاريخ التحدي
# ============================================================

try:
    challenge_start = date.fromisoformat(
        str(st.secrets["CHALLENGE_START"])
    )
except Exception:
    st.error(
        "أضف CHALLENGE_START في Secrets بصيغة YYYY-MM-DD."
    )
    st.stop()

challenge_end = challenge_start + timedelta(days=13)
week1_end = challenge_start + timedelta(days=6)
week2_start = challenge_start + timedelta(days=7)

today_cairo = datetime.now(CAIRO_TZ).date()

# ============================================================
# 6. دوال البيانات والحسابات
# ============================================================

def normalize_status(raw):

    mapping = {
        "on_time": STATUS_ON_TIME,
        "late": STATUS_LATE,
        "missed": STATUS_MISSED,
        "لم يصلِّ": STATUS_MISSED,
        "لم يصلي": STATUS_MISSED,
        "صلاها في وقتها": STATUS_ON_TIME,
        "صلاها متأخر": STATUS_LATE,
        "قضاها بعد الشروق": STATUS_LATE,
        "فائتة": STATUS_MISSED,
    }

    return mapping.get(str(raw), str(raw))


def fetch_all():

    response = (
        supabase.table("prayer_logs")
        .select(
            "username, prayer_date, prayer_name, status, points, updated_at"
        )
        .gte(
            "prayer_date",
            challenge_start.isoformat(),
        )
        .lte(
            "prayer_date",
            challenge_end.isoformat(),
        )
        .order("prayer_date")
        .execute()
    )

    rows = response.data or []
    df = pd.DataFrame(rows)

    if not df.empty:

        df["prayer_date"] = pd.to_datetime(
            df["prayer_date"]
        ).dt.date

        df["points"] = pd.to_numeric(
            df["points"],
            errors="coerce",
        ).fillna(0).astype(int)

        df["display_status"] = df["status"].apply(
            normalize_status
        )

    return df


def save_log(username, prayer_day, prayer_name, status):

    payload = {
        "username": username,
        "prayer_date": prayer_day.isoformat(),
        "prayer_name": prayer_name,
        "status": status,
        "points": POINTS[status],
    }

    supabase.table("prayer_logs").upsert(
        payload,
        on_conflict="username,prayer_date,prayer_name",
    ).execute()


def points_for_period(df, username, start, end):

    if df.empty:
        return 0

    rows = df[
        (df.username == username)
        & (df.prayer_date >= start)
        & (df.prayer_date <= end)
    ]

    return int(rows.points.sum())


def day_rows(df, username, day):

    if df.empty:
        return pd.DataFrame()

    return df[
        (df.username == username)
        & (df.prayer_date == day)
    ]


def status_for(df, username, day, prayer):

    rows = day_rows(df, username, day)

    if rows.empty:
        return None

    match = rows[rows.prayer_name == prayer]

    if match.empty:
        return None

    row = match.iloc[0]

    return (
        normalize_status(row.status),
        int(row.points),
    )


def count_status(
    df,
    username,
    start,
    end,
    wanted_status=None,
):

    if df.empty:
        return 0

    rows = df[
        (df.username == username)
        & (df.prayer_date >= start)
        & (df.prayer_date <= end)
    ]

    if wanted_status:
        rows = rows[
            rows.display_status == wanted_status
        ]

    return len(rows)


def report_table(df, username, start, end):

    records = []

    for offset in range((end - start).days + 1):

        current = start + timedelta(days=offset)

        record = {
            "اليوم": current.strftime("%A %d/%m"),
            "إجمالي النقاط": points_for_period(
                df,
                username,
                current,
                current,
            ),
        }

        for prayer in PRAYERS:

            result = status_for(
                df,
                username,
                current,
                prayer,
            )

            if result:
                record[prayer] = (
                    f"{result[0]} ({result[1]} نقطة)"
                )
            else:
                record[prayer] = "لم يتسجل"

        records.append(record)

    return pd.DataFrame(records)


# ============================================================
# 7. تحميل البيانات
# ============================================================

try:
    data = fetch_all()

except Exception as exc:
    st.error(
        "حصلت مشكلة أثناء قراءة البيانات من Supabase."
    )
    st.caption(f"تفاصيل الخطأ: {exc}")
    st.stop()

# ============================================================
# 8. مواقيت الصلاة - نظام 12 ساعة
# ============================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_cairo_prayer_times(day_text):

    url = (
        f"https://api.aladhan.com/v1/timingsByCity/{day_text}"
    )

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
        raise ValueError(
            "خدمة مواقيت الصلاة رجعت استجابة غير متوقعة."
        )

    raw = payload["data"]["timings"]

    wanted = [
        "Fajr",
        "Sunrise",
        "Dhuhr",
        "Asr",
        "Maghrib",
        "Isha",
    ]

    # نحتفظ بالوقت الأصلي بالدقائق للحسابات
    # ونضيف وقت العرض بنظام 12 ساعة.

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


def time_to_minutes(value):

    hour, minute = value.split(":")[:2]

    return int(hour) * 60 + int(minute)


def render_prayer_times():

    st.header("🕰️ مواعيد الصلاة")

    st.caption(
        f"المواعيد لمدينة القاهرة — "
        f"{today_cairo.strftime('%d/%m/%Y')}"
    )

    try:

        timings = get_cairo_prayer_times(
            today_cairo.strftime("%d-%m-%Y")
        )

    except Exception as exc:

        st.error(
            "مش قادرين نجيب مواقيت الصلاة دلوقتي. "
            "اتأكد من الإنترنت وجرب تحديث الصفحة."
        )

        st.caption(f"التفاصيل التقنية: {exc}")

        return

    display_names = {
        "Fajr": "الفجر 🌅",
        "Sunrise": "الشروق ☀️",
        "Dhuhr": "الظهر ☀️",
        "Asr": "العصر 🌤️",
        "Maghrib": "المغرب 🌇",
        "Isha": "العشاء 🌙",
    }

    cols = st.columns(2)

    for index, key in enumerate(display_names):

        with cols[index % 2]:

            st.metric(
                display_names[key],
                timings[key]["12"],
            )

    # حساب الصلاة القادمة باستخدام الوقت الأصلي
    now = datetime.now(CAIRO_TZ)

    now_minutes = now.hour * 60 + now.minute

    upcoming = []

    for key in [
        "Fajr",
        "Dhuhr",
        "Asr",
        "Maghrib",
        "Isha",
    ]:

        minutes = time_to_minutes(
            timings[key]["24"]
        )

        if minutes > now_minutes:
            upcoming.append((key, minutes))

    if upcoming:

        next_key, next_minutes = upcoming[0]

        remaining = next_minutes - now_minutes

        next_label = display_names[next_key]

        next_time = timings[next_key]["12"]

        hours, mins = divmod(remaining, 60)

        st.success(
            f"الصلاة القادمة: **{next_label}** "
            f"الساعة **{next_time}** "
            f"— متبقي حوالي **{hours} ساعة و{mins} دقيقة**."
        )

    else:

        fajr_minutes = (
            time_to_minutes(timings["Fajr"]["24"]) + 24 * 60
        )

        remaining = fajr_minutes - now_minutes

        hours, mins = divmod(remaining, 60)

        st.success(
            f"الصلاة القادمة: **الفجر 🌅** "
            f"الساعة **{timings['Fajr']['12']}** "
            f"— متبقي حوالي **{hours} ساعة و{mins} دقيقة**."
        )

    st.info(
        "المواقيت بتتحدّث من الإنترنت عند فتح الصفحة، "
        "والمدينة ثابتة على القاهرة."
    )


# ============================================================
# 9. عنوان التطبيق
# ============================================================

st.markdown(
    f"""
    <div class="hero">
        <h1>🕌 تحدي الصلاة</h1>
        <p>أهلاً يا {my_name}</p>
        <p>تحدي 14 يوم بين يوسف وآدم</p>
        <p>
            من {challenge_start.strftime('%d/%m/%Y')}
            إلى {challenge_end.strftime('%d/%m/%Y')}
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# 10. القائمة الجانبية
# ============================================================

with st.sidebar:

    st.markdown("## 🕌 تحدي الصلاة")

    st.markdown(
        f"**الحساب الحالي:** {my_name}"
    )

    st.divider()

    page = st.radio(
        "اختار القسم",
        [
            "🏠 الرئيسية",
            "🕰️ مواعيد الصلاة",
            "📝 تسجيل الصلاة",
            "📊 التقارير والإحصائيات",
            "🏆 مقارنة يوسف وآدم",
            "⚙️ الإعدادات",
        ],
        label_visibility="collapsed",
        key="main_navigation",
    )

    st.divider()

    st.caption(
        "كل التسجيلات والتقارير مشتركة بين يوسف وآدم."
    )

    if st.button(
        "تسجيل خروج 🔒",
        use_container_width=True,
    ):

        st.session_state.logged_user = None

        st.rerun()


# ============================================================
# 11. حالة التحدي
# ============================================================

if today_cairo < challenge_start:

    st.info(
        "التحدي لسه ما بدأش. التسجيل هيكون متاح من يوم البداية."
    )

elif today_cairo > challenge_end:

    st.info(
        "فترة التحدي انتهت. تقدروا تراجعوا التقارير النهائية."
    )


# ============================================================
# 12. الصفحة الرئيسية
# ============================================================

if page == "🏠 الرئيسية":

    st.header("🏠 الرئيسية")

    y_total = points_for_period(
        data,
        "youssef",
        challenge_start,
        challenge_end,
    )

    a_total = points_for_period(
        data,
        "adam",
        challenge_start,
        challenge_end,
    )

    if y_total == a_total:
        leader = "تعادل 🤝"
    elif y_total > a_total:
        leader = "يوسف متقدم 🏆"
    else:
        leader = "آدم متقدم 🏆"

    c1, c2, c3 = st.columns(3)

    c1.metric("يوسف 💚", f"{y_total} / 350")
    c2.metric("آدم 💙", f"{a_total} / 350")
    c3.metric("المنافسة", leader)

    st.subheader(f"أهلاً يا {my_name} 👋")

    st.write(
        "من هنا تقدر تتابع التحدي وتدخل على أي قسم "
        "من القائمة الجانبية."
    )

    st.markdown("#### ملخص سريع")

    today_points = points_for_period(
        data,
        logged_user,
        today_cairo,
        today_cairo,
    )

    st.metric(
        "نقاطك المسجلة النهارده",
        f"{today_points} / 25",
    )

    st.caption(
        "كل صلاة في وقتها = 5 نقاط، "
        "الصلاة المتأخرة = 3 نقاط، "
        "الصلاة الفائتة = 0 نقطة."
    )

    st.info(
        "افتح «مواعيد الصلاة» لمشاهدة مواقيت القاهرة، "
        "أو «تسجيل الصلاة» لتسجيل صلواتك."
    )


# ============================================================
# 13. صفحة مواقيت الصلاة
# ============================================================

elif page == "🕰️ مواعيد الصلاة":

    render_prayer_times()


# ============================================================
# 14. صفحة تسجيل الصلاة
# ============================================================

elif page == "📝 تسجيل الصلاة":

    st.header(f"📝 تسجيل صلوات {my_name}")

    default_day = min(
        max(today_cairo, challenge_start),
        challenge_end,
    )

    selected_day = st.date_input(
        "اختار اليوم اللي هتسجل صلواته",
        value=default_day,
        min_value=challenge_start,
        max_value=challenge_end,
        format="DD/MM/YYYY",
    )

    st.caption(
        "اختار حالة كل صلاة واضغط حفظ. "
        "تقدر تعدّل التسجيل لو حصل خطأ."
    )

    for prayer in PRAYERS:

        current = status_for(
            data,
            logged_user,
            selected_day,
            prayer,
        )

        with st.container(border=True):

            st.markdown(f"### {prayer}")

            if current:

                st.caption(
                    f"التسجيل الحالي: {current[0]} "
                    f"— {current[1]} نقطة"
                )

                default_index = [
                    STATUS_ON_TIME,
                    STATUS_LATE,
                    STATUS_MISSED,
                ].index(current[0])

            else:

                st.caption(
                    "لسه مفيش تسجيل للصلاة دي."
                )

                default_index = 0

            choice = st.radio(
                "حالة الصلاة",
                [
                    STATUS_ON_TIME,
                    STATUS_LATE,
                    STATUS_MISSED,
                ],
                index=default_index,
                horizontal=True,
                key=f"status_{selected_day}_{prayer}",
                label_visibility="collapsed",
            )

            if st.button(
                "💾 حفظ التسجيل",
                key=f"save_{selected_day}_{prayer}",
                use_container_width=True,
            ):

                try:

                    save_log(
                        logged_user,
                        selected_day,
                        prayer,
                        choice,
                    )

                    st.success(
                        f"اتسجلت {prayer}: {choice} "
                        f"— {POINTS[choice]} نقاط."
                    )

                    st.rerun()

                except Exception as exc:

                    st.error(
                        f"ماقدرناش نحفظ التسجيل: {exc}"
                    )


# ============================================================
# 15. صفحة التقارير والإحصائيات
# ============================================================

elif page == "📊 التقارير والإحصائيات":

    st.header("📊 التقارير والإحصائيات")

    week_choice = st.radio(
        "اختار الفترة",
        [
            "الأسبوع الأول",
            "الأسبوع الثاني",
            "كل التحدي",
        ],
        horizontal=True,
    )

    if week_choice == "الأسبوع الأول":

        report_start = challenge_start
        report_end = week1_end
        max_points = 175

    elif week_choice == "الأسبوع الثاني":

        report_start = week2_start
        report_end = challenge_end
        max_points = 175

    else:

        report_start = challenge_start
        report_end = challenge_end
        max_points = 350

    person_tabs = st.tabs(
        [
            "💚 تقرير يوسف",
            "💙 تقرير آدم",
        ]
    )

    for tab, username in zip(
        person_tabs,
        ["youssef", "adam"],
    ):

        with tab:

            total = points_for_period(
                data,
                username,
                report_start,
                report_end,
            )

            done = count_status(
                data,
                username,
                report_start,
                report_end,
            )

            missed = count_status(
                data,
                username,
                report_start,
                report_end,
                STATUS_MISSED,
            )

            late = count_status(
                data,
                username,
                report_start,
                report_end,
                STATUS_LATE,
            )

            m1, m2, m3, m4 = st.columns(4)

            m1.metric(
                "النقاط",
                f"{total} / {max_points}",
            )

            m2.metric("صلوات متسجلة", done)
            m3.metric("صلوات متأخرة", late)
            m4.metric("صلوات فائتة", missed)

            st.dataframe(
                report_table(
                    data,
                    username,
                    report_start,
                    report_end,
                ),
                use_container_width=True,
                hide_index=True,
            )

    csv = (
        report_table(
            data,
            logged_user,
            report_start,
            report_end,
        )
        .to_csv(index=False)
        .encode("utf-8-sig")
    )

    st.download_button(
        "⬇️ تحميل تقرير حسابك CSV",
        data=csv,
        file_name="prayer_report.csv",
        mime="text/csv",
    )


# ============================================================
# 16. صفحة المقارنة
# ============================================================

elif page == "🏆 مقارنة يوسف وآدم":

    st.header("🏆 مقارنة يوسف وآدم")

    comparison_rows = []

    for username in ["youssef", "adam"]:

        comparison_rows.append(
            {
                "الاسم": USERS[username]["name"],

                "الأسبوع الأول": points_for_period(
                    data,
                    username,
                    challenge_start,
                    week1_end,
                ),

                "الأسبوع الثاني": points_for_period(
                    data,
                    username,
                    week2_start,
                    challenge_end,
                ),

                "الإجمالي": points_for_period(
                    data,
                    username,
                    challenge_start,
                    challenge_end,
                ),

                "من إجمالي": 350,
            }
        )

    comparison = pd.DataFrame(comparison_rows)

    st.dataframe(
        comparison,
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("📈 مقارنة أداء الأسبوعين")

    st.bar_chart(
        comparison.set_index("الاسم")[
            ["الأسبوع الأول", "الأسبوع الثاني"]
        ]
    )

    y_total = int(
        comparison.loc[
            comparison["الاسم"] == "يوسف",
            "الإجمالي",
        ].iloc[0]
    )

    a_total = int(
        comparison.loc[
            comparison["الاسم"] == "آدم",
            "الإجمالي",
        ].iloc[0]
    )

    if y_total > a_total:

        st.success("🏆 يوسف متصدر التحدي بالنقاط!")

    elif a_total > y_total:

        st.success("🏆 آدم متصدر التحدي بالنقاط!")

    else:

        st.info("🤝 تعادل بين يوسف وآدم!")


# ============================================================
# 17. صفحة الإعدادات
# ============================================================

elif page == "⚙️ الإعدادات":

    st.header("⚙️ الإعدادات")

    st.markdown("#### الحساب")

    st.write(
        f"أنت مسجل الدخول باسم **{my_name}**."
    )

    st.markdown("#### المدينة ومواقيت الصلاة")

    st.write("المدينة: **القاهرة، مصر**.")

    st.write(
        "طريقة الحساب: الهيئة المصرية العامة للمساحة."
    )

    st.markdown("#### نظام النقاط")

    st.write(
        "- الصلاة في وقتها: 5 نقاط\n"
        "- الصلاة المتأخرة: 3 نقاط\n"
        "- الصلاة الفائتة: 0 نقطة"
    )

    st.markdown("#### التنبيهات")

    st.warning(
        "التنبيه داخل صفحة الويب لا يضمن وصول إشعار "
        "بعد قفل التطبيق أو إغلاق المتصفح. "
        "الإشعارات في الخلفية تحتاج خدمة إشعارات "
        "وسيرفر مجدول يعمل باستمرار."
    )

    st.caption(
        "هنقدر نضيف إشعارات حقيقية للموبايل "
        "في خطوة منفصلة."
    )


# ============================================================
# 18. التذييل
# ============================================================

st.divider()

st.markdown(
    """
    <div class="hero">
        <h1>🌙 ربنا يثبتكم</h1>
        <p>
            النقاط للتشجيع والمتابعة،
            والأهم المحافظة على الصلاة وصدق النية.
        </p>
        <p>
            اللهم أعنّا على ذكرك وشكرك وحسن عبادتك 🤲
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)
