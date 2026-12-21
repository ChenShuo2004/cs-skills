import unittest
from prompt_review import review, gate

class ReviewTests(unittest.TestCase):
    def test_felt(self):
        self.assertEqual(review("酒红礼服，裸色鞋，拍照时露齿笑，纸箱打包","C01"),[])
    def test_qualified(self):
        hit=review("正常\n避免血 腥画面","N02")[0]
        self.assertEqual((hit["line"],hit["context"],hit["level"]),(2,"可能为排除项","复核"))
    def test_gate(self):
        with self.assertRaises(ValueError):
            gate(review("未成年人性暗示","C03"))
    def test_redaction(self):
        self.assertEqual(review("１３８００００００００","N01")[0]["term"],"已遮盖")
    def test_empty(self):
        with self.assertRaises(ValueError):
            review(" ","N01")
