from paddleocr import PaddleOCR

ocr = PaddleOCR(use_angle_cls=False, use_gpu=True, show_log=False, lang='ch')  # 'ch' 就是识别中文
img_path = r"../../data/samples/sample_shi.png"
# img_path = r"../../data/samples/img.png"
result = ocr.ocr(img_path, cls=False)
print(result)
for line in result[0]:
    print(line[1][0])