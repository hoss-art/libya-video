#!/usr/bin/env python3
"""
مولّد فيديو: "إيش يصير لو اختفى الفساد في ليبيا؟"
يعتمد على أدوات مفتوحة المصدر (GitHub):
  - edge-tts: لتحويل النص إلى تعليق صوتي عربي
  - moviepy / ffmpeg: لتجميع المشاهد والصوت وتصدير MP4
  - Pillow + arabic-reshaper + python-bidi: لرسم النصوص العربية بشكل سليم ومتّصل

طريقة التشغيل:
  1) تثبيت المتطلبات:
     pip install edge-tts moviepy pillow arabic-reshaper python-bidi

  2) تشغيل السكربت:
     python3 build_libya_video.py

ملاحظة: يمكن استبدال أي صورة خلفية بوضع صورك داخل مجلد images/ بأسماء scene_01.jpg ... scene_06.jpg
"""

import asyncio
import os
import textwrap
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
from moviepy import AudioFileClip, ImageClip, concatenate_videoclips

# إعدادات الفيديو (عمودي 9:16 مناسب لـ YouTube Shorts / Reels)
WIDTH, HEIGHT = 1080, 1920
FPS = 24
VOICE = "ar-LY-OmarNeural"  # صوت عربي ليبي إن كان متاحاً، أو بدّله إلى "ar-EG-ShakirNeural"
OUTPUT_DIR = Path("output_video")
SCENES_DIR = OUTPUT_DIR / "scenes"
AUDIO_DIR = OUTPUT_DIR / "audio"
IMAGES_DIR = Path("images")
FINAL_VIDEO = OUTPUT_DIR / "libya_without_corruption.mp4"

# مشاهد الفيديو الكاملة (المدة التقريبية: أكثر من 3 دقائق مع وقفات السرد)
SCENES = [
    {
        "id": "scene_01",
        "title": "تخيّل تصحى الصبح…",
        "subtitle": "والكهرباء ما انقطعت!",
        "bg": (18, 24, 38),
        "accent": (245, 158, 11),
        "text": (
            "تخيّل تصحى الصبح في طرابلس، أو بنغازي، أو سبها، أو طبرق، وتلاقي شغلة وحدة ما صارت. "
            "الكهرباء ما انقطعت! تفتح الحنفية، فيه مي. تمشي للمحطة، ما فيه طابور بنزين، "
            "ولا السوق السوداء بتبيع الديزل بحدعشر دينار. "
            "تقف دقيقة وتقول: أني نحلم، وإلا شن صار؟ "
            "اللي صار ببساطة: الفساد اختفى ليلة البارح."
        ),
    },
    {
        "id": "scene_02",
        "title": "6.7 مليار دولار",
        "subtitle": "ترجع لخزينة الدولة كل سنة",
        "bg": (15, 38, 46),
        "accent": (16, 185, 129),
        "text": (
            "خلّينا نحسبها بالورقة والقلم، وبلا فلسفة. "
            "في الوضع العادي، أكثر من نص الوقود اللي تستورده ليبيا يطلع لبرا قبل ما يوصلك، "
            "ويتحوّل عبر شبكات تهريب تكلف البلد قرابة ستة فاصلة سبعة مليار دولار في السنة، "
            "يعني في ثلاث سنوات بس، طاروا حوالي عشرين مليار دولار في الهوا. "
            "تخيّل الصبح لما المبلغ هذا يبطّل يهرب. "
            "فجأة محطات الكهرباء تلقى وقودها كامل، ومشاريع الصيانة ما تتعطّلش، "
            "وتوقف مهزلة إنك تملك نفط الدنيا وتقعد في الظلام ساعات طويلة."
        ),
    },
    {
        "id": "scene_03",
        "title": "ديوان المحاسبة",
        "subtitle": "فجأة ما عنده ما يكتب!",
        "bg": (38, 24, 32),
        "accent": (239, 68, 68),
        "text": (
            "موظف ديوان المحاسبة اللي متعود يطلع كل سنة بتقرير من مئات الصفحات يفضح فيه تجاوزات، "
            "وملايين، وعقود وهمية في أكثر من خمسمية جهة حكومية، يخش المكتب الصبح ويلقى ما عنده ما يكتب. "
            "الميزانية اللي كان الدعم يبلع منها أكثر من ثلاثة أضعاف ميزانية التنمية تتنظم فجأة. "
            "ما عاد فيه رواتب مزدوجة، ولا موظفين أشباح، ولا شركات ورقية تاخذ فلوس مشاريع "
            "ما انحفرت فيها حفرة وحدة."
        ),
    },
    {
        "id": "scene_04",
        "title": "من ترقيع… إلى دولة",
        "subtitle": "مستشفيات • جامعات • طرق",
        "bg": (20, 32, 54),
        "accent": (59, 130, 246),
        "text": (
            "تخيل شن تقدر تدير بالستة فاصلة سبعة مليار دولار سنوياً بس لو صرفتها صح، "
            "وبلا عمولة الوسيط، وبلا نسبة فوق العقد. "
            "مستشفيات فيها أجهزة تخدم مش ديكور، وجامعات ما تحتاجش واسطة عشان تتخرج وتلقى شغل، "
            "وطرق ساحلية تربط الشرق بالغرب والجنوب وما تاخذش فيها عمرك كله وتفقد فيها سيارتك. "
            "المستثمر الأجنبي بدل ما يسمع كلمة الوضع معقّد، يلقى قانون واحد، ومنافسة شريفة، "
            "وبنك مركزي واضح وأرقامه وحدة."
        ),
    },
    {
        "id": "scene_05",
        "title": "منو اللي حيتضايق؟",
        "subtitle": "شعورهم الصبح: «ولا شي!»",
        "bg": (42, 32, 18),
        "accent": (234, 179, 8),
        "text": (
            "بس دقيقة، قبل ما تفرح زيادة، فكّر شوية: "
            "لو اختفى الفساد فجأة، منو أول ناس بتبكي؟ "
            "تاجر الاعتمادات اللي يطلع مليون دينار وهو في الكافيه؟ "
            "صاحب المحل اللي يحسب الديزل بالسوق السوداء؟ "
            "المقاول اللي يبني المدرسة بنص الخرسانة ويقبض حقها كامل؟ "
            "والسياسي اللي ما يعرفش يشتري الولاء إلا بتوزيع الفلوس من خزينة الدولة؟ "
            "هذوما كلهم حيصحوا الصبح ويحسوا بنفس الإحساس: ولا شي! بس من الصدمة."
        ),
    },
    {
        "id": "scene_06",
        "title": "ليبيا بلا واسطة",
        "subtitle": "هل إنت مستعد؟",
        "bg": (12, 22, 34),
        "accent": (56, 189, 248),
        "text": (
            "ليبيا عمرها ما كانت بلد فقير. المشكلة ما كانتش في قلة النفط، "
            "ولا في صغر السكان، ولا في موقع البلد على البحر المتوسط. "
            "المشكلة كانت دايماً في إن الثروة اللي كان المفروض تبني بيتك ومدرستك ومستشفاك، "
            "كانت تمر من باب خلفي قبل ما توصلك. "
            "فلو اختفى الفساد الصبح، مش بس الكهرباء بتولّي، "
            "بل بتكتشف إنك عايش في وحدة من أغنى دول المنطقة، بس كانت مسروقة من تحت رجليك. "
            "السؤال الوحيد: إنت مستعد تدفع ثمن ليبيا بلا واسطة؟"
        ),
    },
]


def shape_ar(text: str) -> str:
    """تهيئة النص العربي ليتصل بشكل صحيح داخل Pillow."""
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def find_arabic_font() -> str | None:
    """البحث عن خط يدعم العربية على النظام."""
    candidates = [
        "fonts/Cairo-Bold.ttf",
        "fonts/Tajawal-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def make_scene_image(scene: dict, index: int, total: int, out_path: Path) -> None:
    """إنشاء صورة المشهد مع خلفية مخصصة أو تصميم أنيق."""
    custom_img = IMAGES_DIR / f"{scene['id']}.jpg"
    if custom_img.exists():
        img = Image.open(custom_img).convert("RGB").resize((WIDTH, HEIGHT))
        # تعتيم خفيف لضمان وضوح النص فوق الصورة
        overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 145))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    else:
        img = Image.new("RGB", (WIDTH, HEIGHT), scene["bg"])

    draw = ImageDraw.Draw(img)
    accent = scene["accent"]

    # شريط علوي وخطوط تصميمية
    draw.rectangle([0, 0, WIDTH, 18], fill=accent)
    draw.rectangle([0, HEIGHT - 18, WIDTH, HEIGHT], fill=accent)

    # شريط التقدم أعلى الشاشة
    progress_w = int(WIDTH * (index / total))
    draw.rectangle([0, 18, progress_w, 30], fill=(255, 255, 255))

    font_path = find_arabic_font()
    if font_path:
        title_font = ImageFont.truetype(font_path, 86)
        sub_font = ImageFont.truetype(font_path, 52)
        badge_font = ImageFont.truetype(font_path, 38)
        body_font = ImageFont.truetype(font_path, 42)
    else:
        title_font = ImageFont.load_default()
        sub_font = ImageFont.load_default()
        badge_font = ImageFont.load_default()
        body_font = ImageFont.load_default()

    # رقم المشهد
    badge = shape_ar(f"{index} / {total}")
    draw.rounded_rectangle([WIDTH // 2 - 90, 110, WIDTH // 2 + 90, 185], radius=30, fill=accent)
    draw.text((WIDTH // 2, 148), badge, fill=(15, 23, 42), font=badge_font, anchor="mm")

    # العنوان الرئيسي
    title_text = shape_ar(scene["title"])
    draw.text((WIDTH // 2, 520), title_text, fill=(255, 255, 255), font=title_font, anchor="mm")

    # العنوان الفرعي
    sub_text = shape_ar(scene["subtitle"])
    draw.text((WIDTH // 2, 650), sub_text, fill=accent, font=sub_font, anchor="mm")

    # فاصل أنيق
    draw.rectangle([WIDTH // 2 - 140, 740, WIDTH // 2 + 140, 748], fill=accent)

    # مقتطف نصي من السرد (ملخص بصري سريع)
    wrapped = textwrap.wrap(scene["text"], width=36)[:6]
    y = 880
    for line in wrapped:
        draw.text((WIDTH // 2, y), shape_ar(line), fill=(226, 232, 240), font=body_font, anchor="mm")
        y += 85

    # تذييل
    footer = shape_ar("إيش يصير لو اختفى الفساد في ليبيا؟")
    draw.text((WIDTH // 2, HEIGHT - 120), footer, fill=(148, 163, 184), font=badge_font, anchor="mm")

    img.save(out_path, quality=95)


async def generate_audio(text: str, out_path: Path) -> None:
    """توليد الصوت العربي باستخدام edge-tts."""
    communicate = edge_tts.Communicate(text, VOICE, rate="+4%")
    await communicate.save(str(out_path))


async def main() -> None:
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    clips = []
    total = len(SCENES)

    for idx, scene in enumerate(SCENES, start=1):
        img_path = SCENES_DIR / f"{scene['id']}.png"
        audio_path = AUDIO_DIR / f"{scene['id']}.mp3"

        print(f"[{idx}/{total}] إنشاء المشهد والصوت: {scene['id']}...")
        make_scene_image(scene, idx, total, img_path)
        await generate_audio(scene["text"], audio_path)

        audio_clip = AudioFileClip(str(audio_path))
        img_clip = ImageClip(str(img_path)).with_duration(audio_clip.duration + 0.4)
        img_clip = img_clip.with_audio(audio_clip)
        clips.append(img_clip)

    print("جاري دمج المشاهد وتصدير الفيديو النهائي...")
    final = concatenate_videoclips(clips, method="compose")
    final.write_videofile(
        str(FINAL_VIDEO),
        fps=FPS,
        codec="libx264",
        audio_codec="aac",
        threads=4,
    )
    print(f"تم! الفيديو جاهز في: {FINAL_VIDEO}")


if __name__ == "__main__":
    asyncio.run(main())