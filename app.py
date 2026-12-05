import streamlit as st
import os
import secrets
import datetime
import pandas as pd
import requests
import cloudinary
import cloudinary.uploader

# ==========================================
# 1. إعدادات السحابة (Supabase + Cloudinary 25GB)
# ==========================================
SUPABASE_URL = "https://aoldbpzhbvbbtvbywowo.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFvbGRicHpoYnZiYnR2Ynl3b3dvIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTYwNzQyMzAsImV4cCI6MjExMTY1MDIzMH0.YTx9ms0xU7el0sp1pWQ3Reex-jFfAm1dyAnMkRZXa60"

cloudinary.config(
    cloud_name="dtn3n36b2",
    api_key="883457869113638",
    api_secret="Ra30PJXAvsTieGuUsHEmfrMpa6E",
    secure=True
)

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=minimal"
}

def db_get(table, params=""):
    try:
        r = requests.get(f"{SUPABASE_URL}/rest/v1/{table}?{params}", headers=HEADERS)
        return r.json() if (r.status_code == 200 and r.text.strip()) else []
    except Exception:
        return []

def db_insert(table, data):
    r = requests.post(f"{SUPABASE_URL}/rest/v1/{table}", headers=HEADERS, json=data)
    return r.status_code in [200, 201, 204]

def db_update(table, params, data):
    requests.patch(f"{SUPABASE_URL}/rest/v1/{table}?{params}", headers=HEADERS, json=data)

def db_delete(table, params):
    requests.delete(f"{SUPABASE_URL}/rest/v1/{table}?{params}", headers=HEADERS)

def upload_media(file_name, file_bytes):
    try:
        res = cloudinary.uploader.upload(
            file_bytes,
            public_id=file_name,
            resource_type="auto"
        )
        return res.get("secure_url", "")
    except Exception as e:
        st.error(f"خطأ أثناء رفع الملف: {e}")
        return ""

st.set_page_config(page_title="نظام توظيف مصففات الشعر", layout="wide")

st.markdown("""
    <style>
    html, body, [class*="css"]  {
        direction: rtl;
        text-align: right;
    }
    </style>
    <meta name="google" content="notranslate">
""", unsafe_allow_html=True)

def show_logo():
    if os.path.exists("logo.png"):
        st.image("logo.png", width=180)
    elif os.path.exists("logo.jpg"):
        st.image("logo.jpg", width=180)

# التقاط التوكن سواء من الرابط أو من الجلسة
raw_token = st.query_params.get("token", "")
url_token = raw_token[0] if isinstance(raw_token, list) else str(raw_token).strip()

if "salon_token" not in st.session_state:
    st.session_state.salon_token = ""

active_token = url_token if url_token else st.session_state.salon_token

# ==========================================
# 2. واجهة أصحاب الصالونات (الرابط أو الكود)
# ==========================================
if active_token:
    show_logo()
    links = db_get("links", f"token=eq.{active_token}")
    
    if not links:
        st.error("عذراً، هذا الرابط أو الكود غير صحيح.")
        if st.button("العودة للصفحة الرئيسية"):
            st.session_state.salon_token = ""
            st.rerun()
        st.stop()
        
    link_data = links[0]
    salon_name = link_data["salon_name"]
    expires_at = datetime.datetime.fromisoformat(link_data["expires_at"].replace("Z", "+00:00"))
    
    if datetime.datetime.now(datetime.timezone.utc) > expires_at:
        st.error("عذراً، انتهت صلاحية هذا الرابط. يرجى التواصل مع الإدارة للحصول على رابط جديد.")
        st.stop()

    st.title(f"مرحباً بك: {salon_name} 💇‍♀️")
    st.info(f"هذا العرض مخصص لك وصالح حتى: {expires_at.strftime('%Y-%m-%d %H:%M')} (بتوقيت جرينتش)")
    
    stylists = db_get("stylists", "status=eq.متاحة")
    
    if not stylists:
        st.warning("لا توجد مرشحات متاحات للعرض حالياً.")
    else:
        for sty in stylists:
            sty_id = sty["id"]
            acts = db_get("actions", f"token=eq.{active_token}&stylist_id=eq.{sty_id}")
            if not acts:
                db_insert("actions", {"token": active_token, "stylist_id": sty_id, "views": 1, "choice": "لا يوجد"})
                current_choice = "لا يوجد"
            else:
                act = acts[0]
                db_update("actions", f"id=eq.{act['id']}", {"views": act["views"] + 1})
                current_choice = act["choice"]

            with st.container(border=True):
                col1, col2 = st.columns(2)
                with col1:
                    st.subheader(f"كود المرشحة: {sty['code']}")
                    st.write(f"**سنوات الخبرة:** {sty['exp']} سنوات")
                    st.write(f"**الراتب المطلوب:** {sty['salary']}")
                    st.write(f"**المهارات:** {sty['skills']}")
                    st.write(f"**الكورسات والشهادات:** {sty['courses']}")
                    st.write(f"**حالة اختيارك الحالية:** `{current_choice}`")
                    
                    b1, b2, b3 = st.columns(3)
                    if b1.button("مهتم ❤️", key=f"int_{sty_id}"):
                        db_update("actions", f"token=eq.{active_token}&stylist_id=eq.{sty_id}", {"choice": "مهتم"})
                        st.rerun()
                    if b2.button("طلب مقابلة 📅", key=f"meet_{sty_id}"):
                        db_update("actions", f"token=eq.{active_token}&stylist_id=eq.{sty_id}", {"choice": "طلب مقابلة"})
                        st.rerun()
                    if b3.button("تم الاختيار ✅", key=f"sel_{sty_id}"):
                        db_update("actions", f"token=eq.{active_token}&stylist_id=eq.{sty_id}", {"choice": "تم الاختيار"})
                        db_update("stylists", f"id=eq.{sty_id}", {"status": "محجوزة"})
                        st.rerun()

                with col2:
                    media_url = sty.get("media_url", "")
                    if media_url:
                        if any(ext in media_url.lower() for ext in ['.mp4', '.mov', '.avi', '/video/']):
                            st.video(media_url)
                        else:
                            st.image(media_url, width=350)

# ==========================================
# 3. البوابة الرئيسية (دخول صالون أو إدارة)
# ==========================================
else:
    show_logo()
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.title("بوابة التوظيف - TRIPLE R 💇‍♀️")
        c_salon, c_admin = st.columns(2)
        
        with c_salon:
            with st.container(border=True):
                st.subheader("دخول أصحاب الصالونات 🏢")
                entered_code = st.text_input("أدخل كود الدخول المرسل لك:")
                if st.button("عرض المرشحات", type="primary"):
                    if entered_code.strip():
                        st.session_state.salon_token = entered_code.strip()
                        st.rerun()
                    else:
                        st.error("يرجى إدخال الكود.")
                        
        with c_admin:
            with st.container(border=True):
                st.subheader("دخول الإدارة 🔒")
                password = st.text_input("كلمة مرور الإدارة:", type="password")
                if st.button("دخول لوحة التحكم"):
                    if password == "123456":
                        st.session_state.authenticated = True
                        st.rerun()
                    else:
                        st.error("كلمة المرور غير صحيحة!")
        st.stop()

    st.title("لوحة تحكم الإدارة - نظام التوظيف 🛠️")
    
    menu = st.radio(
        "اختر القسم المطلوب:",
        [
            "➕ إضافة مرشحة",
            "📥 رفع Excel",
            "🖼️ إدارة المرشحات",
            "🔗 إنشاء رابط لصالون",
            "📊 المشاهدات والاختيارات"
        ],
        horizontal=True
    )
    st.divider()

    # القسم 1: الإضافة اليدوية
    if menu == "➕ إضافة مرشحة":
        st.subheader("إضافة بيانات وأعمال مرشحة جديدة")
        with st.form("add_stylist", clear_on_submit=True):
            c1, c2 = st.columns(2)
            code = c1.text_input("الكود التعريفي (مثال: STY-123)")
            name = c2.text_input("الاسم بالكامل (سري للإدارة فقط)")
            exp = c1.number_input("سنوات الخبرة", min_value=0, max_value=40, value=3)
            salary = c2.text_input("الراتب المطلوب (مثال: 1000 دولار)")
            skills = st.text_area("المهارات (صبغات، قص، بروتين، تسريحات...)")
            courses = st.text_area("الكورسات والشهادات الحاصلة عليها")
            uploaded_file = st.file_uploader("ارفع صورة أو فيديو من أعمالها", type=['png', 'jpg', 'jpeg', 'mp4', 'mov'])
            
            if st.form_submit_button("حفظ المرشحة"):
                if code and name:
                    media_url = ""
                    if uploaded_file:
                        file_name = f"{code}_{secrets.token_hex(4)}"
                        media_url = upload_media(file_name, uploaded_file.getvalue())
                        
                    if db_insert("stylists", {
                        "code": code,
                        "name": name,
                        "skills": skills,
                        "courses": courses,
                        "salary": salary,
                        "exp": exp,
                        "media_url": media_url,
                        "status": "متاحة"
                    }):
                        st.success(f"تم حفظ المرشحة {name} بنجاح!")
                    else:
                        st.error("حدث خطأ أثناء الاتصال بالسحابة.")
                else:
                    st.error("يرجى إدخال الكود والاسم على الأقل.")

        # القسم 2: الرفع الجماعي عبر Excel
    elif menu == "📥 رفع Excel":
        st.subheader("استيراد بيانات المرشحات من ملف Excel")
        st.info("يجب أن يحتوي ملف الإكسل على الأعمدة التالية: code, name, exp, salary, skills, courses")
        
        excel_file = st.file_uploader("اختر ملف الإكسل (.xlsx)", type=['xlsx'])
        if excel_file is not None:
            try:
                df = pd.read_excel(excel_file).fillna("غير محدد")
                st.write("معاينة البيانات التي سيتم رفعها:")
                st.dataframe(df)
                
                if st.button("تأكيد وحفظ جميع المرشحات في السحابة"):
                    records = []
                    for _, row in df.iterrows():
                        try:
                            exp_val = int(float(row.get('exp', 0)))
                        except Exception:
                            exp_val = 0
                        records.append({
                            "code": str(row.get('code', '')),
                            "name": str(row.get('name', '')),
                            "skills": str(row.get('skills', '')),
                            "courses": str(row.get('courses', '')),
                            "salary": str(row.get('salary', '')),
                            "exp": exp_val,
                            "media_url": "",
                            "status": "متاحة"
                        })
                    if db_insert("stylists", records):
                        st.success(f"تم استيراد وحفظ عدد ({len(records)}) مرشحة في السحابة بنجاح!")
                    else:
                        st.error("تعذر الحفظ في قاعدة البيانات.")
            except Exception as e:
                st.error(f"حدث خطأ أثناء قراءة الملف: {e}")

    # القسم 3: إدارة المرشحات وإرفاق الأعمال
    elif menu == "🖼️ إدارة المرشحات":
        st.subheader("تعديل بيانات المرشحات وإرفاق الصور والفيديوهات")
        all_stylists = db_get("stylists", "order=id.desc")
        
        if not all_stylists:
            st.info("لا توجد مرشحات مسجلات في النظام حالياً.")
        else:
            stylist_options = {f"{s.get('code', '')} - {s.get('name', '')} ({s.get('status', 'متاحة')})": s for s in all_stylists}
            selected_label = st.selectbox("اختر المرشحة لتعديل بياناتها أو رفع أعمالها:", list(stylist_options.keys()))
            selected_sty = stylist_options[selected_label]
            
            with st.form("edit_stylist_form"):
                ec1, ec2 = st.columns(2)
                new_code = ec1.text_input("الكود", value=selected_sty.get("code", ""))
                new_name = ec2.text_input("الاسم الحقيقي", value=selected_sty.get("name", ""))
                new_exp = ec1.number_input("سنوات الخبرة", min_value=0, max_value=40, value=int(selected_sty.get("exp", 0)))
                new_salary = ec2.text_input("الراتب المطلوب", value=selected_sty.get("salary", ""))
                new_status = st.selectbox("حالة المرشحة", ["متاحة", "محجوزة"], index=0 if selected_sty.get("status") == "متاحة" else 1)
                new_skills = st.text_area("المهارات", value=selected_sty.get("skills", ""))
                new_courses = st.text_area("الكورسات والشهادات", value=selected_sty.get("courses", ""))
                
                st.write("---")
                if selected_sty.get("media_url"):
                    st.success("يوجد صورة/فيديو مرفق حالياً لهذه المرشحة. يمكنك رفع ملف جديد لاستبداله:")
                else:
                    st.warning("لم يتم رفع صورة أو فيديو لأعمال هذه المرشحة بعد:")
                    
                new_media = st.file_uploader("ارفع صورة أو فيديو لأعمال المرشحة", type=['png', 'jpg', 'jpeg', 'mp4', 'mov'], key="edit_media")
                
                if st.form_submit_button("💾 حفظ التعديلات والمرفقات"):
                    updated_media_url = selected_sty.get("media_url", "")
                    if new_media:
                        file_name = f"{new_code}_{secrets.token_hex(4)}"
                        updated_media_url = upload_media(file_name, new_media.getvalue())
                        
                    db_update("stylists", f"id=eq.{selected_sty['id']}", {
                        "code": new_code,
                        "name": new_name,
                        "exp": new_exp,
                        "salary": new_salary,
                        "status": new_status,
                        "skills": new_skills,
                        "courses": new_courses,
                        "media_url": updated_media_url
                    })
                    st.success("تم تحديث بيانات وأعمال المرشحة بنجاح!")
                    st.rerun()

            if st.button("🗑️ حذف هذه المرشحة نهائياً", type="primary"):
                db_delete("stylists", f"id=eq.{selected_sty['id']}")
                st.warning("تم حذف المرشحة من النظام.")
                st.rerun()

    # القسم 4: إنشاء رابط مؤقت لصاحب صالون
    elif menu == "🔗 إنشاء رابط لصالون":
        st.subheader("توليد رابط وكود دخول لصاحب صالون")
        salon_name = st.text_input("اسم الصالون")
        days = st.number_input("مدة صلاحية الرابط (بالأيام)", min_value=1, max_value=30, value=7)
        base_url = st.text_input("رابط موقعك الأساسي", value="https://triple-r-agency.streamlit.app")

        
        if st.button("إنشاء الرابط والكود"):
            if salon_name:
                new_token = str(secrets.randbelow(900000) + 100000)
                exp_date = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=days)).isoformat()
                if db_insert("links", {"token": new_token, "salon_name": salon_name, "expires_at": exp_date}):
                    clean_base = base_url.rstrip("/")
                    full_link = f"{clean_base}/?token={new_token}"
                    st.success("تم الإنشاء بنجاح! انسخ الرسالة التالية بالكامل وأرسلها لصاحب الصالون على الواتساب:")
                    whatsapp_msg = f"مرحباً {salon_name} 💇‍♀️\nنرفق لكم رابط استعراض ملفات وأعمال المرشحات المتاحات (صالح لمدة {days} أيام):\n\n{full_link}\n\nأو يمكنكم الدخول عبر الرابط الرئيسي وكتابة كود الدخول: {new_token}"
                    st.code(whatsapp_msg, language="text")
                else:
                    st.error("تعذر إنشاء الرابط، يرجى المحاولة مرة أخرى.")
            else:
                st.error("يرجى كتابة اسم الصالون.")

    # القسم 5: متابعة المشاهدات والاختيارات
    elif menu == "📊 المشاهدات والاختيارات":
        st.subheader("تقرير تفاعل أصحاب الصالونات")
        if st.button("🔄 تحديث التقرير"):
            st.rerun()
            
        actions_data = db_get("actions")
        links_data = {l.get("token"): l.get("salon_name") for l in db_get("links")}
        stylists_data = {s.get("id"): (s.get("code"), s.get("name")) for s in db_get("stylists")}
        
        if actions_data:
            report = []
            for act in actions_data:
                s_code, s_name = stylists_data.get(act.get("stylist_id"), ("غير معروف", "غير معروف"))
                report.append({
                    "الصالون": links_data.get(act.get("token"), "غير معروف"),
                    "كود المرشحة": s_code,
                    "الاسم الحقيقي": s_name,
                    "عدد المشاهدات": act.get("views", 0),
                    "الإجراء المتخذ": act.get("choice", "لا يوجد")
                })
            st.dataframe(report, use_container_width=True)
        else:
            st.info("لا توجد مشاهدات أو اختيارات مسجلة حتى الآن.")
