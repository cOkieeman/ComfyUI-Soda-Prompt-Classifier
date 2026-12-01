"""Classify positive prompts using local keyword rules, without model files."""

import re
import unicodedata


DEFAULT_KEYWORDS = (
    "nsfw", "r18", "r 18", "rating explicit", "nude", "nudity", "naked",
    "topless", "bottomless", "fully nude", "completely naked", "bare breasts",
    "exposed breasts", "exposed nipples", "nipple", "nipples", "areola",
    "areolae", "penis", "vagina", "vulva", "pussy", "genitals", "sex",
    "sexual intercourse", "intercourse", "oral sex", "anal sex", "blowjob",
    "fellatio", "cunnilingus", "masturbation", "masturbating", "penetration",
    "cum", "semen", "ejaculation", "hentai", "porn", "pornographic",
    "裸体", "全裸", "赤裸", "裸身", "露点", "露乳", "乳头", "乳晕",
    "生殖器", "阴茎", "阴道", "阴部", "性交", "交媾", "口交", "肛交",
    "自慰", "手淫", "射精", "精液", "色情",
)

NEGATION = re.compile(
    r"(?:\b(?:no|not|without|non|avoid|exclude)\s+"
    r"(?:(?:any|visible|explicit|fully|completely|sexual|oral|anal|bare|exposed)\s+){0,3}"
    r"|(?:不要|没有|沒有|无|無|避免|禁止|不含|非)\s*)$"
)
NUDE_COLOR = re.compile(r"\s+(?:colou?r|shade|tone|palette|lipstick|makeup)\b")
# 口 ends the location and 交 starts the traffic word in phrases like 路口交通灯.
TRAFFIC_WORD_OVERLAP = re.compile(r"[路入出街巷道岔渡港门門]口交[通警管叉汇匯界]")


def normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"\s+", " ", re.sub(r"[_\-–—]", " ", text)).strip()


def find_keywords(positive_prompt, extra_keywords=""):
    text = normalize(positive_prompt)
    extras = re.split(r"[,，;；\r\n]+", extra_keywords)
    keywords = dict.fromkeys(normalize(word) for word in (*DEFAULT_KEYWORDS, *extras))
    matched = []
    for keyword in keywords:
        if not keyword:
            continue
        pattern = re.escape(keyword)
        if re.search(r"[a-z0-9]", keyword):
            pattern = rf"(?<![a-z0-9]){pattern}(?![a-z0-9])"
        for match in re.finditer(pattern, text):
            prefix = text[max(0, match.start() - 64):match.start()]
            if NEGATION.search(prefix):
                continue
            if keyword == "nude" and NUDE_COLOR.match(text[match.end():]):
                continue
            if keyword == "口交" and match.start() > 0 and TRAFFIC_WORD_OVERLAP.match(text, match.start() - 1):
                continue
            matched.append(keyword)
            break
    return matched


class SodaPromptContentClassifier:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "positive_prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "连接展开通配符后的正面提示词。不要接负面提示词或 LoRA 文件清单。",
                }),
            },
            "optional": {
                "extra_keywords": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "tooltip": "额外的 NSFW 关键词，用逗号或换行分隔；按普通文字匹配，不是正则表达式。",
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "BOOLEAN", "STRING")
    RETURN_NAMES = ("分类", "规则评级", "是否NSFW", "命中关键词")
    FUNCTION = "classify"
    CATEGORY = "Soda/Tools"
    DESCRIPTION = (
        "按正面提示词的中英文关键词分类，无模型、无联网、无第三方依赖。"
        "命中输出 NSFW/explicit，否则输出 SFW/general。"
        "只检查文字，不检查生成图片；未命中不代表图片经过安全审核。"
    )

    def classify(self, positive_prompt, extra_keywords=""):
        matched = find_keywords(positive_prompt, extra_keywords)
        is_nsfw = bool(matched)
        return (
            "NSFW" if is_nsfw else "SFW",
            "explicit" if is_nsfw else "general",
            is_nsfw,
            ", ".join(matched),
        )


NODE_CLASS_MAPPINGS = {"SodaPromptContentClassifier": SodaPromptContentClassifier}
NODE_DISPLAY_NAME_MAPPINGS = {
    "SodaPromptContentClassifier": "Soda 提示词分类（SFW/NSFW · 无模型）",
}
