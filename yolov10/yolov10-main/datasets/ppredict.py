# -*- coding: utf-8 -*-
"""推理演示：图片 / 图片目录 / 视频 / 摄像头（4 分类数据集）。

与 ``datasets_new/ppredict.py`` 相同，只是默认权重指向本目录的训练产物。

用法::

    uv run python yolov10/yolov10-main/datasets/ppredict.py --image path/to/a.jpg
"""

import argparse
import glob
import os

import cv2

try:
    from ultralytics import YOLO
except ImportError as exc:
    raise SystemExit("需要 ultralytics / torch：先执行 uv sync --extra vision") from exc

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODEL = os.path.join(HERE, "runs", "detect", "train", "weights", "best.pt")


def image_load(model, image_path):
    frame = cv2.imread(image_path)
    if frame is None:
        raise SystemExit("读不到图片：{0}".format(image_path))
    res = model(frame)
    cv2.imshow("yolov10_image", res[0].plot())
    cv2.waitKey(0)


def images_load(model, images_path):
    for img in glob.glob(os.path.join(images_path, "*.*")):
        if os.path.splitext(img)[1].lower() not in (".jpg", ".jpeg", ".png", ".bmp"):
            continue
        model.predict(img, save=True)


def video_load(model, video_path):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise SystemExit("打不开视频源：{0}".format(video_path))
    while cap.isOpened():
        ok, frame = cap.read()
        if not ok:
            break
        cv2.imshow("yolov10_video", model(frame)[0].plot())
        if cv2.waitKey(1) == 27:
            break
    cap.release()
    cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description="YOLOv10 推理演示（4 分类）")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="权重路径（.pt）")
    parser.add_argument("--image", help="单张图片")
    parser.add_argument("--dir", help="图片目录")
    parser.add_argument("--video", help="视频文件")
    parser.add_argument("--camera", type=int, help="摄像头编号")
    args = parser.parse_args()

    if not os.path.exists(args.model):
        raise SystemExit(
            "找不到权重：{0}\n请先训练，或用 --model 指定已有的 .pt".format(args.model))

    model = YOLO(args.model)

    if args.image:
        image_load(model, args.image)
    elif args.dir:
        images_load(model, args.dir)
    elif args.video:
        video_load(model, args.video)
    elif args.camera is not None:
        video_load(model, args.camera)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
