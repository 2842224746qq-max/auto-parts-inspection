# -*- coding: utf-8 -*-
"""推理演示：图片 / 图片目录 / 视频 / 摄像头。

权重默认取本目录下 ``runs/detect/train/weights/best.pt``（训练产物），
也可以用 ``--model`` 指定其他 ``.pt``。

用法::

    uv run python yolov10/yolov10-main/datasets_new/ppredict.py --image path/to/a.jpg
    uv run python yolov10/yolov10-main/datasets_new/ppredict.py --dir path/to/images
    uv run python yolov10/yolov10-main/datasets_new/ppredict.py --video path/to/a.mp4
    uv run python yolov10/yolov10-main/datasets_new/ppredict.py --camera 0
"""

import argparse
import glob
import os

import cv2

try:
    from ultralytics import YOLO
except ImportError as exc:  # 提示装依赖而不是抛原始 ImportError
    raise SystemExit("需要 ultralytics / torch：先执行 uv sync --extra vision") from exc

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODEL = os.path.join(HERE, "runs", "detect", "train", "weights", "best.pt")


def image_load(model, image_path):
    """单张图片：画框 + 打印检测框数值。"""
    frame = cv2.imread(image_path)
    if frame is None:
        raise SystemExit("读不到图片：{0}".format(image_path))

    res = model(frame)
    # plot() 在原图上画检测框、类别与置信度，返回可直接显示的 BGR 数组
    annotated = res[0].plot()
    cv2.imshow("yolov10_image", annotated)
    cv2.waitKey(0)

    boxes = res[0].boxes
    if boxes is not None:
        print("xywh:", boxes.xywh.cpu().numpy())   # 中心点 + 宽高
        print("xyxy:", boxes.xyxy.cpu().numpy())   # 左上 + 右下
        print("conf:", boxes.conf.cpu().numpy())   # 置信度
        print("cls :", boxes.cls.cpu().numpy())    # 类别 ID


def images_load(model, images_path):
    """整个目录：逐张预测并保存带框结果。"""
    for img in glob.glob(os.path.join(images_path, "*.*")):
        if os.path.splitext(img)[1].lower() not in (".jpg", ".jpeg", ".png", ".bmp"):
            continue
        model.predict(img, save=True)


def video_load(model, video_path):
    """视频或摄像头：实时显示，按 ESC 退出。"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise SystemExit("打不开视频源：{0}".format(video_path))

    while cap.isOpened():
        ok, frame = cap.read()
        if not ok:
            break
        annotated = model(frame)[0].plot()
        cv2.imshow("yolov10_video", annotated)
        if cv2.waitKey(1) == 27:      # ESC
            break

    cap.release()
    cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description="YOLOv10 推理演示")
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
