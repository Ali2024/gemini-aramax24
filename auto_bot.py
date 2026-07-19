import os
import re
import csv
import requests
from urllib.parse import unquote, urlparse

# ==================== دریافت متغیرهای امنیتی ====================
WP_URL = os.environ.get("WP_URL")
WP_USER = os.environ.get("WP_USER")
WP_APP_PASSWORD = os.environ.get("WP_APP_PASSWORD")
PPLX_API_KEY = os.environ.get("PPLX_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") # کلید API اختصاصی گوگل جمنینای
GS_CSV_URL = os.environ.get("GS_CSV_URL")
WP_SITEMAP_URL = os.environ.get("WP_SITEMAP_URL")

# آدرس‌های API رسمی ابزارها
PPLX_URL = "https://api.perplexity.ai/chat/completions"
OPENAI_IMAGE_URL = "https://api.openai.com/v1/images/generations"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"

def get_urls_from_sitemap(sitemap_url):
    """استخراج آدرس‌های لایو سایت از سایت‌مپ برای لینک‌سازی داخلی خودکار"""
    if not sitemap_url:
        print("⚠️ آدرس سایت‌مپ تعریف نشده است. لینک‌سازی داخلی غیرفعال شد.")
        return []
    try:
        res = requests.get(sitemap_url, timeout=15)
        if res.status_code != 200: return []
        raw_urls = re.findall(r'<loc>(.*?)</loc>', res.text)
        url_matrix = []
        for url in raw_urls:
            if 'sitemap' in url or url.endswith('.xml'): continue
            path = urlparse(url).path.strip('/')
            slug = path.split('/')[-1] if '/' in path else path
            decoded_topic = unquote(slug).replace('-', ' ').replace('_', ' ').strip()
            if decoded_topic:
                url_matrix.append({"url": url, "inferred_topic": decoded_topic})
        return url_matrix[:120]
    except Exception as e:
        print(f"❌ خطا در خواندن سایت‌مپ: {e}"); return []

def clean_persian_typography(text):
    """اصلاح کاراکترهای عربی، تنظیم دقیق فاصله‌ها و فونتیک نیم‌فاصله‌ها در زبان فارسی"""
    if not text: return ""
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = re.sub(r'\bمی\s+(?=‌?)(ن|ت|م|د|ی|و|رس|رو|کن|خواه|نویس|ساز|بند|انجام)', r'می‌\1', text)
    text = re.sub(r'\s+ها(\s+|\b)', r'‌ها\1', text)
    text = re.sub(r'\s+([،.؟!;:])', r'\1', text)
    text = re.sub(r'([،.؟!;:])(?=[^\s\d])', r'\1 ', text)
    return text

def ai_agent_1_generate_base(keyword):
    """هوش مصنوعی اول (Perplexity): تحقیق عمیق در وب و نگارش بدنه اصلی و طولانی مقاله"""
    print("🤖 هوش مصنوعی ۱ (Perplexity): در حال تحقیق و نگارش مقاله جامع...")
    headers = {"Authorization": f"Bearer {PPLX_API_KEY}", "Content-Type": "application/json"}
    system_prompt = (
        "You are an expert SEO Scholar. Write an ultimate, exhaustive, long-form guide "
        "in Persian (minimum 2500-3000 words). You must include: "
        "1. A comprehensive HTML table (<table>) comparing key elements. "
        "2. Multiple H2 and H3 subheadings. "
        "3. Bullet points and numbered lists. "
        "Output ONLY clean inner HTML elements without markdown code blocks."
    )
    data = {
        "model": "sonar-reasoning",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"یک مقاله جامع، طولانی و فوق‌العاده عمیق سئو شده همراه با جزییات کامل بنویس درباره: {keyword}"}
        ],
        "temperature": 0.2
    }
    res = requests.post(PPLX_URL, json=data, headers=headers)
    return res.json()['choices'][0]['message']['content'] if res.status_code == 200 else None

def ai_agent_2_gemini_humanize(raw_html):
    """هوش مصنوعی دوم (Google Gemini): بازنویسی متن، انسانی‌سازی و رفع الگوهای هوش مصنوعی برای دور زدن دتکتورها"""
    print("🧠 هوش مصنوعی ۲ (Google Gemini): در حال انسانی‌سازی لحن و حذف کلیشه‌های رباتیک...")
    if not GEMINI_API_KEY:
        print("⚠️ کلید API جمنینای یافت نشد. این مرحله رد می‌شود."); return raw_html
        
    system_prompt = (
        "You are an elite Iranian chief editor. Your job is to completely rewrite the provided Persian HTML article "
        "to pass AI content detectors and sound 100% human. "
        "Rules:\n"
        "1. Break uniform sentence lengths. Mix short, punchy sentences with descriptive ones.\n"
        "2. Strictly delete AI cliché words like 'به طور کلی', 'در واقع', 'شایان ذکر است', 'امروزه', 'در نتیجه'.\n"
        "3. Use dynamic, engaging, natural Iranian copywriting style.\n"
        "4. DO NOT change or ruin the HTML tags (table, h2, h3, p). Keep them intact.\n"
        "Return ONLY the polished HTML output without any extra explanation or markdown block symbols."
    )
    
    # ساخت ساختار درخواستی استاندارد نیتیو برای API جمنینای
    payload = {
        "contents": [{
            "parts": [{"text": f"{system_prompt}\n\nHere is the HTML article:\n{raw_html}"}]
        }],
        "generationConfig": {
            "temperature": 0.75
        }
    }
    headers = {"Content-Type": "application/json"}
    
    res = requests.post(GEMINI_URL, json=payload, headers=headers)
    if res.status_code == 200:
        try:
            output = res.json()['candidates'][0]['content']['parts'][0]['text']
            # پاکسازی خطاهای احتمالی فرمت‌دهی مارک‌داون هوش مصنوعی
            output = output.replace("```html", "").replace("```", "").strip()
            return output
        except: return raw_html
    else:
        print(f"خطا در API جمنینای: {res.text}"); return raw_html

def ai_agent_3_internal_linker_and_review(humanized_html, url_map):
    """هوش مصنوعی سوم (Perplexity): تزریق طبیعی لینک‌های داخلی بر اساس ماتریس سایت‌مپ شما"""
    print("👁 هوش مصنوعی ۳ (Perplexity): در حال بررسی نهایی سئو و اعمال لینک‌سازی داخلی...")
    headers = {"Authorization": f"Bearer {PPLX_API_KEY}", "Content-Type": "application/json"}
    
    map_str = ""
    for entry in url_map:
        map_str += f"- URL: {entry['url']} | Topic Hint: {entry['inferred_topic']}\n"
        
    system_prompt = (
        "You are the Chief SEO Auditor. Insert natural internal hyperlinks (<a href='URL'>anchor text</a>) "
        f"into the Persian HTML article using this website sitemap map:\n{map_str}\n\n"
        "Rules:\n"
        "1. Link matching keywords or phrases naturally. Add between 3 to 5 links maximum.\n"
        "2. Never alter the text structure awkwardly. Output ONLY valid, final HTML."
    )
    data = {
        "model": "sonar",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": humanized_html}
        ],
        "temperature": 0.2
    }
    res = requests.post(PPLX_URL, json=data, headers=headers)
    return res.json()['choices'][0]['message']['content'] if res.status_code == 200 else humanized_html

def ai_agent_4_generate_image(keyword):
    """هوش مصنوعی چهارم (DALL-E 3): خلق تصویر شاخص گرافیکی و تجاری متناسب با موضوع"""
    print("🎨 هوش مصنوعی ۴ (DALL-E 3): در حال طراحی تصویر شاخص پست...")
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
    prompt = (
        f"A premium, realistic, architectural/lifestyle photography style featured image for an article about '{keyword}'. "
        "Modern professional aesthetic, clean presentation, no textual elements or labels inside the image, 16:9 ratio."
    )
    data = {"model": "dall-e-3", "prompt": prompt, "n": 1, "size": "1024x1024", "quality": "standard"}
    res = requests.post(OPENAI_IMAGE_URL, json=data, headers=headers)
    return res.json()['data'][0]['url'] if res.status_code == 200 else None

def upload_media_to_wordpress(image_url, keyword):
    """آپلود اتوماتیک تصویر دانلود شده به گالری رسانه‌های وردپرس و دریافت شناسه تصویر"""
    if not image_url: return None
    print("📥 در حال انتقال تصویر به سرور وردپرس...")
    try:
        img_data = requests.get(image_url).content
        headers = {"Content-Disposition": f'attachment; filename="bot-img-{hash(keyword)}.jpg"', "Content-Type": "image/jpeg"}
        res = requests.post(f"{WP_URL}/wp-json/wp/v2/media", data=img_data, headers=headers, auth=(WP_USER, WP_APP_PASSWORD))
        return res.json()['id'] if res.status_code == 201 else None
    except Exception as e:
        print(f"خطا در آپلود رسانه: {e}"); return None

def post_to_wordpress(title, content, media_id):
    """انتشار یا ذخیره نهایی مقاله به عنوان پیش‌نویس در وردپرس"""
    headers = {"Content-Type": "application/json"}
    post_data = {"title": title, "content": content, "status": "draft"}
    if media_id: post_data["featured_media"] = media_id
    res = requests.post(f"{WP_URL}/wp-json/wp/v2/posts", json=post_data, headers=headers, auth=(WP_USER, WP_APP_PASSWORD))
    return res.status_code == 201

def main():
    if not GS_CSV_URL:
        print("خطا: لینک گوگل شیت مقداردهی نشده است."); return
        
    try:
        res = requests.get(GS_CSV_URL)
        res.encoding = 'utf-8'
        reader = csv.reader(res.text.splitlines())
        next(reader, None)
        keywords = [row[0].strip() for row in reader if row and row[0].strip()]
    except Exception as e:
        print(f"خطا در دریافت اطلاعات شیت: {e}"); return
        
    processed = set()
    if os.path.exists("processed.txt"):
        with open("processed.txt", "r", encoding="utf-8") as f:
            processed = set(line.strip() for line in f if line.strip())
            
    target_keyword = next((kw for kw in keywords if kw not in processed), None)
    if not target_keyword:
        print("🎉 تمام کلمات کلیدی موجود در گوگل شیت قبلاً با موفقیت منتشر شده‌اند."); return

    print(f"🎯 شروع فرآیند پردازش کلمه کلیدی: {target_keyword}")
    
    url_map = get_urls_from_sitemap(WP_SITEMAP_URL)
    
    # اجرای گام‌به‌گام خط لوله هوش‌های مصنوعی
    base_html = ai_agent_1_generate_base(target_keyword)
    if not base_html: return
    
    human_html = ai_agent_2_gemini_humanize(base_html)
    linked_html = ai_agent_3_internal_linker_and_review(human_html, url_map)
    final_content = clean_persian_typography(linked_html)
    
    img_url = ai_agent_4_generate_image(target_keyword)
    media_id = upload_media_to_wordpress(img_url, target_keyword)
    
    success = post_to_wordpress(target_keyword, final_content, media_id)
    if success:
        print(f"✓ مقاله با موفقیت به همراه تصویر شاخص و لینک‌سازی لایو منتشر/ذخیره شد.")
        with open("processed.txt", "a", encoding="utf-8") as f:
            f.write(target_keyword + "\n")

if __name__ == "__main__":
    main()