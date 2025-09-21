# gui.py
import sys
import json
import requests
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QHBoxLayout,
    QGraphicsView, QGraphicsScene, QGraphicsEllipseItem, QGraphicsTextItem, QLabel, QSpinBox
)
from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QPen, QBrush, QColor

BACKEND_URL = "http://127.0.0.1:8000/dfs"

NODE_RADIUS = 20

class NodeItem(QGraphicsEllipseItem):
    def __init__(self, x, y, label):
        super().__init__(-NODE_RADIUS, -NODE_RADIUS, NODE_RADIUS*2, NODE_RADIUS*2)
        self.setPos(x, y)
        self.label = QGraphicsTextItem(label, parent=self)
        self.label.setPos(-10, -10)
        self.default_brush = QBrush(Qt.white)
        self.visited_brush = QBrush(QColor("lightgreen"))
        self.current_brush = QBrush(QColor("yellow"))
        self.setBrush(self.default_brush)
        self.setPen(QPen(Qt.black, 2))

class EdgeItem:
    def __init__(self, scene, a: NodeItem, b: NodeItem):
        self.a = a
        self.b = b
        line = scene.addLine(a.x(), a.y(), b.x(), b.y(), QPen(Qt.black, 1))
        self.graphic = line

    def highlight(self, on=True):
        if on:
            self.graphic.setPen(QPen(QColor("red"), 3))
        else:
            self.graphic.setPen(QPen(Qt.black, 1))

class DFSVisualizer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DFS 可视化（前后端分离示例）")
        self.resize(900, 600)
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.play_btn = QPushButton("播放")
        self.pause_btn = QPushButton("暂停")
        self.step_btn = QPushButton("单步")
        self.reset_btn = QPushButton("重置")
        self.load_example_btn = QPushButton("加载示例图")
        self.status_label = QLabel("状态：就绪")
        self.speed_spin = QSpinBox(); self.speed_spin.setRange(100, 2000); self.speed_spin.setValue(600)
        speed_layout = QHBoxLayout(); speed_layout.addWidget(QLabel("步时(ms)")); speed_layout.addWidget(self.speed_spin)

        controls = QHBoxLayout()
        controls.addWidget(self.load_example_btn)
        controls.addWidget(self.play_btn)
        controls.addWidget(self.pause_btn)
        controls.addWidget(self.step_btn)
        controls.addWidget(self.reset_btn)
        controls.addLayout(speed_layout)
        controls.addStretch()
        controls.addWidget(self.status_label)

        layout = QVBoxLayout()
        layout.addWidget(self.view)
        layout.addLayout(controls)
        self.setLayout(layout)

        # internal
        self.node_items = {}  # label -> NodeItem
        self.edge_items = []  # list of EdgeItem
        self.steps = []
        self.cur_step = -1
        self.timer = QTimer()
        self.timer.timeout.connect(self.play_next_step)

        # connect
        self.load_example_btn.clicked.connect(self.load_example_graph)
        self.play_btn.clicked.connect(self.start_play)
        self.pause_btn.clicked.connect(self.pause_play)
        self.step_btn.clicked.connect(self.play_next_step)
        self.reset_btn.clicked.connect(self.reset_visual)

        # auto load example
        self.load_example_graph()

    def clear_scene(self):
        self.scene.clear()
        self.node_items.clear()
        self.edge_items.clear()
        self.steps = []
        self.cur_step = -1

    def load_example_graph(self):
        # 一个示例图，若需不同布局，可替换 nodes/edges 或手动加载 JSON
        nodes = ["A","B","C","D","E","F"]
        edges = [["A","B"], ["A","C"], ["B","D"], ["B","E"], ["C","F"], ["E","F"]]
        self.build_graph(nodes, edges)
        # 自动请求后端生成步骤
        self.request_steps(nodes, edges, start="A")

    def build_graph(self, nodes, edges):
        self.clear_scene()
        # 简单圆形布局
        center = QPointF(0, 0)
        radius = 200
        n = len(nodes)
        coords = {}
        for i, label in enumerate(nodes):
            angle = 2 * 3.14159 * i / max(1, n)
            x = center.x() + radius * (1.0 * (1.0) * 0.5 + 1.0) * 0.5 + radius * 0.9 * (Qt.cos(angle) if hasattr(Qt, 'cos') else __import__('math').cos(angle))
            # simpler: use math.cos/sin instead
        # better layout with math:
        import math
        for i, label in enumerate(nodes):
            angle = 2 * math.pi * i / max(1, n)
            x = 350 + radius * math.cos(angle)
            y = 250 + radius * math.sin(angle)
            coords[label] = (x, y)

        # create nodes
        for label, (x, y) in coords.items():
            item = NodeItem(x, y, label)
            self.scene.addItem(item)
            self.node_items[label] = item

        # create edges (undirected for visualization)
        for u, v in edges:
            a = self.node_items.get(u)
            b = self.node_items.get(v)
            if a and b:
                e = EdgeItem(self.scene, a, b)
                self.edge_items.append(((u, v), e))

        self.status_label.setText("状态：图已加载")

    def request_steps(self, nodes, edges, start="A"):
        payload = {"nodes": nodes, "edges": edges, "start": start, "directed": False}
        try:
            resp = requests.post(BACKEND_URL, json=payload, timeout=5)
            data = resp.json()
            if "steps" in data:
                self.steps = data["steps"]
                self.cur_step = -1
                self.status_label.setText(f"状态：已获取 {len(self.steps)} 步")
            else:
                self.status_label.setText("状态：后端返回异常")
        except Exception as e:
            self.status_label.setText(f"状态：请求后端失败：{e}")

    def start_play(self):
        if not self.steps:
            self.status_label.setText("状态：无步骤，先加载图并请求后端")
            return
        interval = self.speed_spin.value()
        self.timer.start(interval)
        self.status_label.setText("状态：播放中")

    def pause_play(self):
        self.timer.stop()
        self.status_label.setText("状态：已暂停")

    def reset_visual(self):
        # 恢复节点颜色、边高亮
        for item in self.node_items.values():
            item.setBrush(item.default_brush)
        for _, e in self.edge_items:
            e.highlight(False)
        self.cur_step = -1
        self.timer.stop()
        self.status_label.setText("状态：已重置")

    def find_edge_item(self, u, v):
        for (a,b), e in self.edge_items:
            if (a==u and b==v) or (a==v and b==u):
                return e
        return None

    def play_next_step(self):
        self.cur_step += 1
        if self.cur_step >= len(self.steps):
            self.timer.stop()
            self.status_label.setText("状态：已完成")
            return
        ev = self.steps[self.cur_step]
        etype = ev.get("type")
        # handle event types: enter, exit, seen_neighbor, skip
        if etype == "enter":
            node = ev["node"]
            item = self.node_items.get(node)
            if item:
                item.setBrush(item.current_brush)
            # highlight edge from parent if any
            parent = ev.get("from")
            if parent:
                e = self.find_edge_item(parent, node)
                if e: e.highlight(True)
            self.status_label.setText(f"enter {node}")
        elif etype == "exit":
            node = ev["node"]
            item = self.node_items.get(node)
            if item:
                item.setBrush(item.visited_brush)
            parent = ev.get("from")
            if parent:
                e = self.find_edge_item(parent, node)
                if e: e.highlight(False)
            self.status_label.setText(f"exit {node}")
        elif etype == "seen_neighbor":
            # briefly flash the edge
            a = ev.get("from"); b = ev.get("to")
            e = self.find_edge_item(a, b)
            if e:
                e.highlight(True)
            self.status_label.setText(f"seen neighbor {a}->{b}")
        elif etype == "skip":
            node = ev.get("node")
            self.status_label.setText(f"skip {node}")
        else:
            self.status_label.setText(f"event {ev}")

def main():
    app = QApplication(sys.argv)
    w = DFSVisualizer()
    w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
