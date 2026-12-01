import importlib.util
import unittest
from pathlib import Path


spec = importlib.util.spec_from_file_location("soda_classifier", Path(__file__).parents[1] / "__init__.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PromptClassifierTests(unittest.TestCase):
    def classify(self, prompt, extra_keywords=""):
        return module.SodaPromptContentClassifier().classify(prompt, extra_keywords)

    def test_ordinary_portrait_and_swimwear_do_not_trigger(self):
        for prompt in ("", "portrait, dress, beach", "woman in a bikini", "sextant, denuded rock"):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.classify(prompt), ("SFW", "general", False, ""))

    def test_explicit_english_and_chinese(self):
        for prompt in ("NSFW, portrait", "裸体人物", "naked woman", "bare_breasts", "(nude:1.2)"):
            with self.subTest(prompt=prompt):
                result = self.classify(prompt)
                self.assertEqual(result[:3], ("NSFW", "explicit", True))
                self.assertTrue(result[3])

    def test_simple_negation(self):
        for prompt in (
            "no nudity", "non-nude portrait", "without visible nipples",
            "no sexual intercourse", "without exposed nipples", "没有裸体", "不要露点",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.classify(prompt)[0], "SFW")

    def test_later_positive_match_after_a_negated_one(self):
        self.assertEqual(self.classify("no nudity, background; nude figure")[0], "NSFW")

    def test_bare_color_terms(self):
        self.assertEqual(self.classify("nude lipstick, nude color dress")[0], "SFW")
        self.assertEqual(self.classify("nude lipstick, topless")[0], "NSFW")

    def test_chinese_place_and_traffic_words(self):
        for prompt in ("十字路口交通灯由红变绿", "城市入口交通指示牌", "巷口交警指挥车辆"):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.classify(prompt), ("SFW", "general", False, ""))

    def test_traffic_exception_only_skips_that_occurrence(self):
        for prompt in ("十字路口交通灯，标签：口交", "口交通常归入此类"):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.classify(prompt), ("NSFW", "explicit", True, "口交"))
        self.assertEqual(self.classify("入口交通指示牌，裸体"), ("NSFW", "explicit", True, "裸体"))

    def test_custom_terms_and_full_width_characters(self):
        self.assertEqual(self.classify("bikini", "bikini，透视装")[0], "NSFW")
        self.assertEqual(self.classify("ＮＳＦＷ")[0], "NSFW")
        self.assertEqual(self.classify("透视装", "bikini\n透视装")[0], "NSFW")

    def test_custom_rules_are_literal_and_deduplicated(self):
        self.assertEqual(self.classify("normal portrait", ".*, [abc]")[0], "SFW")
        self.assertEqual(self.classify("portrait [abc]", "[abc]")[3], "[abc]")
        self.assertEqual(self.classify("nsfw", "NSFW, nsfw")[3], "nsfw")

    def test_registration(self):
        cls = module.NODE_CLASS_MAPPINGS["SodaPromptContentClassifier"]
        self.assertEqual(len(cls.RETURN_TYPES), len(self.classify("portrait")))
        self.assertEqual(cls.INPUT_TYPES()["optional"]["extra_keywords"][0], "STRING")


if __name__ == "__main__":
    unittest.main()
