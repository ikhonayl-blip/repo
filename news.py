import os
import requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import feedparser
import arabic_reshaper
from bidi.algorithm import get_display
from datetime import datetime

BACKGROUND_FILE = "background.jpg"
FONT_FILE = "custom_font.ttf"
OUTPUT_FOLDER = "output"
IMAGE_SIZE = (1080, 1080)
NEWS_IMAGE_SIZE = (1080, 600)

HEADLINE_FONT_SIZE = 60
SOURCE_FONT_SIZE = 40
TEXT_COLOR = "black"
TEXT_START_X = 40
TEXT_END_X = 1080
HEADLINE_Y = 550
SOURCE_Y = 740

# إعدادات RSS
RSS_URL = "https://www.omandaily.om/rssFeed/0"
# إنشاء مجلد الإخراج إذا لم يكن موجود
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def fetch_all_news():
    feed = feedparser.parse(RSS_URL)
    if not feed.entries:
        raise Exception("❌ لم يتم العثور على أخبار في المصدر المحدد.")
    
    news_list = []
    for entry in feed.entries:
        title = entry.title
        link = entry.link
        image_url = None

        if 'media_content' in entry:
            image_url = entry.media_content[0]['url']
        elif 'summary' in entry and 'img src="' in entry.summary:
            start = entry.summary.find('img src="') + len('img src="')
            end = entry.summary.find('"', start)
            image_url = entry.summary[start:end]

        news_list.append({
            "title": title,
            "link": link,
            "image_url": image_url,
            "source": "جريدة عمان"
        })
    
    return news_list

    # محاولة استخراج صورة من المحتوى
    if 'media_content' in entry:
        image_url = entry.media_content[0]['url']
    elif 'summary' in entry and 'img src="' in entry.summary:
        start = entry.summary.find('img src="') + len('img src="')
        end = entry.summary.find('"', start)
        image_url = entry.summary[start:end]

    return {
        "title": title,
        "link": link,
        "image_url": image_url,
        "source": "وكالة الأنباء العمانية"
    }
def wrap_text_to_fit(text, font, max_width, line_spacing=10):
    words = text.split()
    lines = []
    line = ""

    for word in words:
        test_line = line + word + " "
        bbox = font.getbbox(test_line)
        width = bbox[2] - bbox[0]

        if width <= max_width:
            line = test_line
        else:
            if line:
                reshaped_line = reshape_arabic_text(line.strip())
                lines.append(reshaped_line)
            line = word + " "

    if line:
        reshaped_line = reshape_arabic_text(line.strip())
        lines.append(reshaped_line)

    return lines

def reshape_arabic_text(text):
    reshaped_text = arabic_reshaper.reshape(text)
    return get_display(reshaped_text)
    
def reshape_arabic_text(text):
    reshaped_text = arabic_reshaper.reshape(text)
    bidi_text = get_display(reshaped_text)
    return bidi_text

def download_image(url):
    response = requests.get(url)
    if response.status_code != 200:
        raise Exception("❌ فشل تحميل صورة الخبر.")
    return Image.open(BytesIO(response.content)).convert("RGB")

def search_alternative_image(query):
    print("🔍 جاري البحث عن صورة بديلة باستخدام عنوان الخبر...")
    search_url = f"https://www.bing.com/images/search?q={query}&qft=+filterui:photo-photo"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(search_url, headers=headers)

    if response.status_code == 200:
        html = response.text
        start = html.find('murl":"') + len('murl":"')
        end = html.find('"', start)
        image_url = html[start:end]
        return image_url
    return None


def generate_news_image(news_data, filename):
    background = Image.open(BACKGROUND_FILE).convert("RGB").resize(IMAGE_SIZE)

    image_url = news_data["image_url"]
    if image_url:
        try:
            news_image = download_image(image_url).resize(NEWS_IMAGE_SIZE)
            background.paste(news_image, (0, 0))
        except Exception as e:
            print(f"⚠️ فشل تحميل الصورة: {e}")

    draw = ImageDraw.Draw(background)

    original_font_size = HEADLINE_FONT_SIZE
    font_size = original_font_size
    min_font_size = 28
    available_height = IMAGE_SIZE[1] - HEADLINE_Y - 180

    while font_size >= min_font_size:
        font_headline = ImageFont.truetype(FONT_FILE, font_size)
        lines = wrap_text_to_fit(news_data["title"], font_headline, TEXT_END_X - TEXT_START_X, available_height)

        joined_lines = ''.join(line.replace(' ', '') for line in lines)
        original_text = reshape_arabic_text(news_data["title"].replace(' ', ''))

        if joined_lines == original_text:
            break
        else:
            font_size -= 2

    if font_size < min_font_size:
        font_size = original_font_size
        font_headline = ImageFont.truetype(FONT_FILE, font_size)
        lines = wrap_text_to_fit(news_data["title"], font_headline, TEXT_END_X - TEXT_START_X, available_height)

    line_heights = []
    for line in lines:
        bbox = font_headline.getbbox(line)
        line_height = bbox[3] - bbox[1]
        line_heights.append(line_height)

    total_text_height = sum(line_heights) + (len(lines) - 1) * 10
    y_position = HEADLINE_Y + max(10, (available_height - total_text_height) // 2)

    for i, line in enumerate(lines):
        bbox = font_headline.getbbox(line)
        line_width = bbox[2] - bbox[0]
        line_height = bbox[3] - bbox[1]

        x_position = (IMAGE_SIZE[0] - line_width) // 2
        draw.text((x_position, y_position), line, font=font_headline, fill=TEXT_COLOR)
        y_position += line_height + 20

    output_path = os.path.join(OUTPUT_FOLDER, filename)
    background.save(output_path)
    print(f"✅ تم إنشاء الصورة بنجاح: {output_path}")

try:
    print("📡 جاري جلب جميع الأخبار من جريدة عمان...")
    all_news = fetch_all_news()
    print(f"📰 تم العثور على {len(all_news)} خبر، جاري إنشاء الصور...")

    for i, news in enumerate(all_news, start=1):
        print(f"\n🖼 [{i}/{len(all_news)}] العنوان: {news['title']}")

        published_at = news.get('published_at', '')
        try:
            dt = datetime.strptime(published_at, "%Y-%m-%d %H:%M:%S")
        except:
            dt = datetime.now()
        timestamp = dt.strftime("%Y-%m-%d_%H-%M")  # التاريخ + الساعة + الدقيقة
        safe_title = "".join(c for c in news['title'] if c.isalnum() or c in " _-").strip()
        image_filename = f"{safe_title}_{timestamp}.jpg"

        generate_news_image(news, filename=image_filename)

        with open("news_texts.txt", "a", encoding="utf-8") as f:
            f.write(f"📌 العنوان: {news['title'].strip()}\n")
            f.write(f"🕒 وقت النشر: {published_at}\n")
            f.write(f"📝 النص:\n{news.get('content', '').strip()}\n")
            f.write("-" * 40 + "\n\n")

except Exception as e:
    print(str(e))
