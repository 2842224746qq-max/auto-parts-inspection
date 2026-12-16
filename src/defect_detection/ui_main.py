# -*- coding: utf-8 -*-
"""缺陷检测界面（PyQt5）。

本文件是**手写**的界面代码（不是 pyuic5 生成的），可以直接改；
后续若要可视化维护，建议在 Qt Designer 里重建 ``.ui`` 再用 pyuic5 生成。

控件对照
--------
===============  ==================================================
控件              含义
===============  ==================================================
model_btn        选择模型文件        model_path_label 当前模型文件名
confidence_spinbox 置信度（0.1~0.99） iou_spinbox     IoU 阈值（0.1~0.99）
image_btn        图片检测            video_btn       视频检测
camera_btn       摄像头检测          stop_btn        停止检测
save_btn         保存结果
original_image_label 原始画面         result_image_label 检测结果画面
table_widget     检测结果表（类别 / 置信度 / 中心X / 中心Y）
statusbar        状态提示
===============  ==================================================
"""
"""
UI界面定义文件 - YOLOv10目标检测工具
使用PyQt5绘制界面布局，包含界面布局和基础UI操作方法
"""
from PyQt5 import QtCore, QtGui, QtWidgets


class UiMainWindow(object):
    """
    主窗口UI类，负责界面布局和组件初始化
    包含：配置栏、功能按钮、图像显示区、结果表格、状态栏
    """
    def setupUi(self, MainWindow):
        """
        初始化UI布局和组件
        :param MainWindow: 主窗口实例（QMainWindow）
        """
        # 设置主窗口基本属性
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1200, 800)  # 默认窗口大小
        MainWindow.setMinimumSize(QtCore.QSize(1000, 700))  # 最小窗口大小
        # 中心窗口部件
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")

        # 1. 主布局（垂直布局）：包含所有子布局
        self.main_layout = QtWidgets.QVBoxLayout(self.centralwidget)
        self.main_layout.setContentsMargins(10, 10, 10, 10)  # 内边距
        self.main_layout.setSpacing(10)  # 组件间距
        self.main_layout.setObjectName("main_layout")

        # 2. 配置栏布局（水平布局）：模型选择+置信度+IoU调节
        self.config_layout = QtWidgets.QHBoxLayout()
        self.config_layout.setSpacing(20)  # 组件间距
        self.config_layout.setObjectName("config_layout")

        # 2.1 模型选择标签
        self.model_label = QtWidgets.QLabel(self.centralwidget)
        self.model_label.setObjectName("model_label")
        self.config_layout.addWidget(self.model_label)

        # 2.2 模型选择按钮（替换下拉框，支持本地.pt文件选择）
        self.model_btn = QtWidgets.QPushButton(self.centralwidget)
        self.model_btn.setMinimumSize(QtCore.QSize(150, 30))  # 最小尺寸
        self.model_btn.setObjectName("model_btn")
        self.config_layout.addWidget(self.model_btn)

        # 2.3 模型路径显示标签（仅显示文件名）
        self.model_path_label = QtWidgets.QLabel(self.centralwidget)
        self.model_path_label.setMinimumSize(QtCore.QSize(200, 30))  # 最小尺寸
        # 设置样式：灰色文字、12号字体
        self.model_path_label.setStyleSheet("color: #666; font-size: 12px;")
        self.model_path_label.setObjectName("model_path_label")
        self.config_layout.addWidget(self.model_path_label)

        # 2.4 置信度调节标签
        self.confidence_label = QtWidgets.QLabel(self.centralwidget)
        self.confidence_label.setObjectName("confidence_label")
        self.config_layout.addWidget(self.confidence_label)

        # 2.5 置信度调节数值框
        self.confidence_spinbox = QtWidgets.QDoubleSpinBox(self.centralwidget)
        self.confidence_spinbox.setMinimumSize(QtCore.QSize(80, 30))  # 最小尺寸
        self.confidence_spinbox.setRange(0.1, 0.99)  # 取值范围
        self.confidence_spinbox.setSingleStep(0.05)  # 步长
        self.confidence_spinbox.setValue(0.8)  # 默认值
        self.confidence_spinbox.setObjectName("confidence_spinbox")
        self.config_layout.addWidget(self.confidence_spinbox)

        # 2.6 IoU阈值调节标签
        self.iou_label = QtWidgets.QLabel(self.centralwidget)
        self.iou_label.setObjectName("iou_label")
        self.config_layout.addWidget(self.iou_label)

        # 2.7 IoU阈值调节数值框
        self.iou_spinbox = QtWidgets.QDoubleSpinBox(self.centralwidget)
        self.iou_spinbox.setMinimumSize(QtCore.QSize(80, 30))  # 最小尺寸
        self.iou_spinbox.setRange(0.1, 0.99)  # 取值范围
        self.iou_spinbox.setSingleStep(0.05)  # 步长
        self.iou_spinbox.setValue(0.5)  # 默认值
        self.iou_spinbox.setObjectName("iou_spinbox")
        self.config_layout.addWidget(self.iou_spinbox)

        # 配置栏添加伸缩项（右对齐）
        self.config_layout.addStretch(1)
        # 将配置栏添加到主布局
        self.main_layout.addLayout(self.config_layout)

        # 3. 功能按钮布局（水平布局）
        self.btn_layout = QtWidgets.QHBoxLayout()
        self.btn_layout.setSpacing(15)  # 按钮间距
        self.btn_layout.setObjectName("btn_layout")

        # 3.1 图片检测按钮
        self.image_btn = QtWidgets.QPushButton(self.centralwidget)
        self.image_btn.setMinimumSize(QtCore.QSize(100, 35))  # 按钮最小尺寸
        self.image_btn.setObjectName("image_btn")
        self.btn_layout.addWidget(self.image_btn)

        # 3.2 视频检测按钮
        self.video_btn = QtWidgets.QPushButton(self.centralwidget)
        self.video_btn.setMinimumSize(QtCore.QSize(100, 35))
        self.video_btn.setObjectName("video_btn")
        self.btn_layout.addWidget(self.video_btn)

        # 3.3 摄像头检测按钮
        self.camera_btn = QtWidgets.QPushButton(self.centralwidget)
        self.camera_btn.setMinimumSize(QtCore.QSize(100, 35))
        self.camera_btn.setObjectName("camera_btn")
        self.btn_layout.addWidget(self.camera_btn)

        # 3.4 停止检测按钮
        self.stop_btn = QtWidgets.QPushButton(self.centralwidget)
        self.stop_btn.setMinimumSize(QtCore.QSize(100, 35))
        self.stop_btn.setObjectName("stop_btn")
        self.btn_layout.addWidget(self.stop_btn)

        # 3.5 保存结果按钮
        self.save_btn = QtWidgets.QPushButton(self.centralwidget)
        self.save_btn.setMinimumSize(QtCore.QSize(100, 35))
        self.save_btn.setObjectName("save_btn")
        self.btn_layout.addWidget(self.save_btn)

        # 按钮布局添加伸缩项（右对齐）
        self.btn_layout.addStretch(1)
        # 将按钮布局添加到主布局
        self.main_layout.addLayout(self.btn_layout)

        # 4. 图像显示布局（水平布局：原始图 + 检测结果图）
        self.image_layout = QtWidgets.QHBoxLayout()
        self.image_layout.setSpacing(10)  # 图片区域间距
        self.image_layout.setObjectName("image_layout")

        # 4.1 原始图像显示标签
        self.original_image_label = QtWidgets.QLabel(self.centralwidget)
        self.original_image_label.setMinimumSize(QtCore.QSize(400, 300))  # 最小显示尺寸
        self.original_image_label.setStyleSheet("border: 1px solid #cccccc;")  # 灰色边框
        self.original_image_label.setAlignment(QtCore.Qt.AlignCenter)  # 居中对齐
        self.original_image_label.setObjectName("original_image_label")
        self.image_layout.addWidget(self.original_image_label)

        # 4.2 检测结果图像显示标签
        self.result_image_label = QtWidgets.QLabel(self.centralwidget)
        self.result_image_label.setMinimumSize(QtCore.QSize(400, 300))
        self.result_image_label.setStyleSheet("border: 1px solid #cccccc;")
        self.result_image_label.setAlignment(QtCore.Qt.AlignCenter)
        self.result_image_label.setObjectName("result_image_label")
        self.image_layout.addWidget(self.result_image_label)

        # 将图像布局添加到主布局
        self.main_layout.addLayout(self.image_layout)

        # 5. 检测结果表格
        self.table_widget = QtWidgets.QTableWidget(self.centralwidget)
        self.table_widget.setMinimumSize(QtCore.QSize(0, 150))  # 最小高度
        self.table_widget.setObjectName("table_widget")
        # 设置表格列数（类别、置信度、中心X、中心Y）
        self.table_widget.setColumnCount(4)
        # 设置表头标签
        self.table_widget.setHorizontalHeaderLabels(["检测类别", "置信度", "中心X", "中心Y"])
        # 表头自适应：最后一列拉伸填充剩余空间
        self.table_widget.horizontalHeader().setStretchLastSection(True)
        # 所有列自适应拉伸
        self.table_widget.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        # 将表格添加到主布局
        self.main_layout.addWidget(self.table_widget)

        # 设置中心部件
        MainWindow.setCentralWidget(self.centralwidget)

        # 6. 状态栏
        self.statusbar = QtWidgets.QStatusBar(MainWindow)
        self.statusbar.setObjectName("statusbar")
        MainWindow.setStatusBar(self.statusbar)

        # 翻译UI文本（支持多语言）
        self.retranslateUi(MainWindow)
        # 自动连接信号槽
        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        """
        设置UI组件的文本内容（支持国际化）
        :param MainWindow: 主窗口实例
        """
        _translate = QtCore.QCoreApplication.translate
        # 窗口标题
        MainWindow.setWindowTitle(_translate("MainWindow", "YOLOv10 目标检测工具"))
        # 模型选择标签
        self.model_label.setText(_translate("MainWindow", "选择模型："))
        # 模型选择按钮文本
        self.model_btn.setText(_translate("MainWindow", "选择模型文件"))
        # 模型路径标签默认文本
        self.model_path_label.setText(_translate("MainWindow", "未选择模型"))
        # 置信度标签
        self.confidence_label.setText(_translate("MainWindow", "置信度："))
        # IoU阈值标签
        self.iou_label.setText(_translate("MainWindow", "IoU阈值："))
        # 图片检测按钮
        self.image_btn.setText(_translate("MainWindow", "图片检测"))
        # 视频检测按钮
        self.video_btn.setText(_translate("MainWindow", "视频检测"))
        # 摄像头检测按钮
        self.camera_btn.setText(_translate("MainWindow", "摄像头检测"))
        # 停止检测按钮
        self.stop_btn.setText(_translate("MainWindow", "停止检测"))
        # 保存结果按钮
        self.save_btn.setText(_translate("MainWindow", "保存结果"))
        # 原始图像标签默认文本
        self.original_image_label.setText(_translate("MainWindow", "原始图像"))
        # 检测结果标签默认文本
        self.result_image_label.setText(_translate("MainWindow", "检测结果"))

    # ------------------------ 业务逻辑依赖的UI操作方法 ------------------------
    def display_image(self, label, image):
        """
        将numpy数组格式的图像显示到QLabel组件
        :param label: 目标QLabel组件
        :param image: numpy数组（RGB格式）
        """
        # 获取图像尺寸和通道数
        h, w, ch = image.shape
        # 计算每行字节数
        bytes_per_line = ch * w
        # 将numpy数组转换为Qt QImage格式（RGB888）
        qt_image = QtGui.QImage(image.data, w, h, bytes_per_line, QtGui.QImage.Format_RGB888)
        # 转换为QPixmap并按标签大小缩放（保持宽高比，平滑缩放）
        pixmap = QtGui.QPixmap.fromImage(qt_image).scaled(
            label.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation
        )
        # 设置到标签显示
        label.setPixmap(pixmap)

    def clear_results(self):
        """清空检测结果表格的所有行"""
        self.table_widget.setRowCount(0)

    def add_detection_result(self, class_name, confidence, x, y):
        """
        向检测结果表格添加一行数据
        :param class_name: 检测类别名称
        :param confidence: 置信度（0-1）
        :param x: 目标中心X坐标
        :param y: 目标中心Y坐标
        """
        # 获取当前表格行数（新行索引）
        row = self.table_widget.rowCount()
        # 插入新行
        self.table_widget.insertRow(row)
        # 设置单元格内容：类别名称
        self.table_widget.setItem(row, 0, QtWidgets.QTableWidgetItem(class_name))
        # 设置单元格内容：置信度（保留2位小数）
        self.table_widget.setItem(row, 1, QtWidgets.QTableWidgetItem(f"{confidence:.2f}"))
        # 设置单元格内容：中心X坐标（保留2位小数）
        self.table_widget.setItem(row, 2, QtWidgets.QTableWidgetItem(f"{x:.2f}"))
        # 设置单元格内容：中心Y坐标（保留2位小数）
        self.table_widget.setItem(row, 3, QtWidgets.QTableWidgetItem(f"{y:.2f}"))

    def update_status(self, msg):
        """
        更新状态栏显示信息
        :param msg: 要显示的文本
        :param duration: 显示时长（毫秒），5000=5秒，0=永久显示
        """
        self.statusbar.showMessage(msg, 5000)  # 5秒后自动消失


if __name__ == "__main__":
    """
    测试UI界面（独立运行）
    用于验证界面布局和组件是否正常显示
    """
    import sys
    # 创建Qt应用程序实例
    app = QtWidgets.QApplication(sys.argv)
    # 创建主窗口实例
    MainWindow = QtWidgets.QMainWindow()
    # 初始化UI
    ui = UiMainWindow()
    ui.setupUi(MainWindow)
    # 显示窗口
    MainWindow.show()
    # 运行应用程序
    sys.exit(app.exec_())