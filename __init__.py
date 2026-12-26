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

ASCII_ALNUM = r"[a-z0-9]"
WORD_START = rf"(?<!{ASCII_ALNUM})"
WORD_END = rf"(?!{ASCII_ALNUM})"
TAG_SEPARATORS = re.compile(r"[\s_–—-]+")
NEGATION = re.compile(
    rf"(?:{WORD_START}(?:no|not|without|non|avoid|exclude)\s+"
    r"(?:(?:any|visible|explicit|fully|completely|sexual|oral|anal|bare|exposed)\s+){0,3}"
    r"|(?:不要|没有|沒有|无|無|避免|禁止|不含|非)\s*)$"
)
NUDE_COLOR = re.compile(rf"\s+(?:colou?r|shade|tone|palette|lipstick|makeup){WORD_END}")
# Each pattern starts one character before the candidate, e.g. 路口|交通 or 女性|交谈.
WORD_OVERLAPS = {
    "口交": re.compile(r"[路入出街巷道岔渡港门門]口交[通警管叉汇匯界]"),
    "性交": re.compile(r"[男女]性交[谈談流]"),
}


def normalize(text, *, literal=False):
    text = unicodedata.normalize("NFKC", text).casefold()
    if not literal:
        text = TAG_SEPARATORS.sub(" ", text)
    return text.strip()


def find_keywords(positive_prompt, extra_keywords=""):
    text_by_keyword = dict.fromkeys(DEFAULT_KEYWORDS, normalize(positive_prompt))
    if extra_keywords:
        literal_text = normalize(positive_prompt, literal=True)
        for word in re.split(r"[,，;；\r\n]+", extra_keywords):
            keyword = normalize(word, literal=True)
            if keyword:
                text_by_keyword.setdefault(keyword, literal_text)

    matched = []
    for keyword, text in text_by_keyword.items():
        pattern = re.escape(keyword)
        if re.search(ASCII_ALNUM, keyword):
            pattern = f"{WORD_START}{pattern}{WORD_END}"
        overlap = WORD_OVERLAPS.get(keyword)
        for match in re.finditer(pattern, text):
            prefix = text[max(0, match.start() - 64):match.start()]
            # Keep non- and no_ negations even when the keyword itself is literal.
            if NEGATION.search(TAG_SEPARATORS.sub(" ", prefix)):
                continue
            if keyword == "nude" and NUDE_COLOR.match(text[match.end():]):
                continue
            if overlap and match.start() > 0 and overlap.match(text, match.start() - 1):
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
