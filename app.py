import streamlit as st
import os
import secrets
import datetime
import pandas as pd
from supabase import create_client, Client

SUPABASE_URL = "https://supabase.co"
SUPABASE_KEY = "ا"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFvbGRicHpoYnZiYnR2Ynl3b3dvIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTYwNzQyMzAsImV4cCI6MjExMTY1MDIzMH0.YTx9ms0xU7el0sp1pWQ3Reex-jFfAm1dyAnMkRZXa60
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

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

query_params = st.query_params
token = query_params.get("token", None)

# ==========================================
# 1. واجهة أصحاب الصالونات (الرابط المؤقت)
# ==========================================
if token:
    show_logo()
    res = supabase.table("links").select("*").eq("token", token).execute()
    
    if not res.data:
        st.error("عذراً، هذا الرابط غير صحيح.")
        st.stop()
        
    link_data = res.data[0]
    salon_name = link_data["salon_name"]
    expires_at = datetime.datetime.fromisoformat(link_data["expires_at"].replace("Z", "+00:00"))
    
    if datetime.datetime.now(datetime.timezone.utc) > expires_at:
        st.error("عذراً، انتهت صلاحية هذا الرابط. يرجى التواصل مع الإدارة للحصول على رابط جديد.")
        st.stop()

    st.title(f"مرحباً بك: {salon_name} 💇‍♀️")
    st.info(f"هذا الرابط مخصص لك وصالح حتى: {expires_at.strftime('%Y-%m-%d %H:%M')} (بتوقيت جرينتش)")
    
    stylists_res = supabase.table("stylists").select("*").eq("status", "متاحة").execute()
    stylists = stylists_res.data
    
    if not stylists:
        st.warning("لا توجد مرشحات متاحات للعرض حالياً.")
    else:
        for sty in stylists:
            sty_id = sty["id"]
            act_res = supabase.table("actions").select("*").eq("token", token).eq("stylist_id", sty_id).execute()
            if not act_res.data:
                supabase.table("actions").insert({
                    "token": token, 
                    "stylist_id": sty_id, 
                    "views": 1, 
                    "choice": "لا يوجد"
                }).execute()
                current_choice = "لا يوجد"
            else:
                act = act_res.data[0]
                supabase.table("actions").update({"views": act["views"] + 1}).eq("id", act["id"]).execute()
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
                        supabase.table("actions").update({"choice": "مهتم"}).eq("token", token).eq("stylist_id", sty_id).execute()
                        st.rerun()
                    if b2.button("طلب مقابلة 📅", key=f"meet_{sty_id}"):
                        supabase.table("actions").update({"choice": "طلب مقابلة"}).eq("token", token).eq("stylist_id", sty_id).execute()
                        st.rerun()
                    if b3.button("تم الاختيار ✅", key=f"sel_{sty_id}"):
                        supabase.table("actions").update({"choice": "تم الاختيار"}).eq("token", token).eq("stylist_id", sty_id).execute()
                        supabase.table("stylists").update({"status": "محجوزة"}).eq("id", sty_id).execute()
                        st.rerun()

                with col2:
                    media_url = sty.get("media_url", "")
                    if media_url:
                        if media_url.lower().endswith(('.mp4', '.mov', '.avi')):
                            st.video(media_url)
                        else:
                            st.image(media_url, width=350)

# ==========================================
# 2. لوحة تحكم الإدارة
# ==========================================
else:
    show_logo()
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.title("تسجيل دخول الإدارة 🔒")
        password = st.text_input("أدخل كلمة المرور للدخول للوحة التحكم:", type="password")
        if st.button("دخول"):
            if password == "123456":
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("كلمة المرور غير صحيحة!")
        st.stop()

    st.title("لوحة تحكم الإدارة - نظام التوظيف 🛠️")
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "➕ إضافة مرشحة يدوياً", 
        "📥 رفع جماعي (Excel)", 
        "🖼️ إدارة المرشحات وإرفاق الأعمال",
        "🔗 إنشاء رابط لصالون", 
        "📊 متابعة المشاهدات والاختيارات"
    ])
    
    # التبويب 1: الإضافة اليدوية
    with tab1:
        st.subheader("إضافة بيانات وأعمال مرشحة جديدة")
        with st.form("add_stylist", clear_on_submit=True):
            c1, c2 = st.columns(2)
            code = c1.text_input("الكود التعريفي (مثال: STY-101)")
            name = c2.text_input("الاسم بالكامل (سري للإدارة فقط)")
            exp = c1.number_input("سنوات الخبرة", min_value=0, max_value=40, value=3)
            salary = c2.text_input("الراتب المطلوب (مثال: 5000 جنيه أو 2500 ريال)")
            skills = st.text_area("المهارات (صبغات، قص، بروتين، تسريحات...)")
            courses = st.text_area("الكورسات والشهادات الحاصلة عليها")
            uploaded_file = st.file_uploader("ارفع صورة أو فيديو من أعمالها", type=['png', 'jpg', 'jpeg', 'mp4', 'mov'])
            
            if st.form_submit_button("حفظ المرشحة"):
                if code and name:
                    media_url = ""
                    if uploaded_file:
                        file_ext = uploaded_file.name.split('.')[-1]
                        file_name = f"{code}_{secrets.token_hex(4)}.{file_ext}"
                        file_bytes = uploaded_file.getvalue()
                        supabase.storage.from_("media").upload(
                            path=file_name, 
                            file=file_bytes, 
                            file_options={"content-type": uploaded_file.type}
                        )
                        media_url = supabase.storage.from_("media").get_public_url(file_name)
                        
                    supabase.table("stylists").insert({
                        "code": code,
                        "name": name,
                        "skills": skills,
                        "courses": courses,
                        "salary": salary,
                        "exp": exp,
                        "media_url": media_url,
                        "status": "متاحة"
                    }).execute()
                    st.success(f"تم حفظ المرشحة {name} ورفع أعمالها على السحابة بنجاح!")
                else:
                    st.error("يرجى إدخال الكود والاسم على الأقل.")

    # التبويب 2: الرفع الجماعي عبر Excel
    with tab2:
        st.subheader("استيراد بيانات المرشحات من ملف Excel")
        st.info("يجب أن يحتوي ملف الإكسل على الأعمدة التالية: code, name, exp, salary, skills, courses")
        
        excel_file = st.file_uploader("اختر ملف الإكسل (.xlsx)", type=['xlsx'])
        if excel_file is not None:
            try:
                df = pd.read_excel(excel_file)
                st.write("معاينة البيانات التي سيتم رفعها:")
                st.dataframe(df)
                
                if st.button("تأكيد وحفظ جميع المرشحات في السحابة"):
                    records = []
                    for _, row in df.iterrows():
                        records.append({
                            "code": str(row.get('code', '')),
                            "name": str(row.get('name', '')),
                            "skills": str(row.get('skills', '')),
                            "courses": str(row.get('courses', '')),
                            "salary": str(row.get('salary', '')),
                            "exp": int(row.get('exp', 0)),
                            "media_url": "",
                            "status": "متاحة"
                        })
                    supabase.table("stylists").insert(records).execute()
                    st.success(f"تم استيراد وحفظ عدد ({len(records)}) مرشحة في السحابة بنجاح!")
            except Exception as e:
                st.error(f"حدث خطأ أثناء قراءة الملف: {e}")

    # التبويب 3: إدارة المرشحات وإرفاق الصور والفيديوهات
    with tab3:
        st.subheader("تعديل بيانات المرشحات وإرفاق الصور والفيديوهات")
        all_stylists = supabase.table("stylists").select("*").order("id", desc=True).execute().data
        
        if not all_stylists:
            st.info("لا توجد مرشحات مسجلات في النظام حالياً.")
        else:
            stylist_options = {f"{s['code']} - {s['name']} ({s['status']})": s for s in all_stylists}
            selected_label = st.selectbox("اختر المرشحة لتعديل بياناتها أو رفع أعمالها:", list(stylist_options.keys()))
            selected_sty = stylist_options[selected_label]
            
            with st.form("edit_stylist_form"):
                ec1, ec2 = st.columns(2)
                new_code = ec1.text_input("الكود", value=selected_sty.get("code", ""))
                new_name = ec2.text_input("الاسم الحقيقي", value=selected_sty.get("name", ""))
                new_exp = ec1.number_input("سنوات الخبرة", min_value=0, max_value=40, value=int(selected_sty.get("exp", 0)))
