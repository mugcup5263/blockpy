import sys
import subprocess
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QListWidget, QGraphicsView, QGraphicsScene,
    QGraphicsTextItem, QSplitter, QVBoxLayout, QWidget, QPushButton, QTextEdit,
    QListWidgetItem
)
from PyQt6.QtCore import Qt, QPointF, QMimeData
from PyQt6.QtGui import QFont, QDrag

# --- 1. 코드 조각 팔레트 ---
class CodeSnippetPalette(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragEnabled(True)
        self.setFixedWidth(250)
        self.add_snippets()

    def add_snippets(self):
        snippets = [
            'print("Hello, World!")', 
            'name = "Python"', 
            'print(f"Hello, {name}")', 
            '''for i in range(5):
    print(i)''', 
            '''if True:
    print("Condition is True")''', 
            '''x = 10
y = 20
print(x + y)''',
        ]
        for snippet in snippets:
            item = QListWidgetItem(snippet)
            item.setFont(QFont("Courier New", 10))
            self.addItem(item)

    def startDrag(self, supportedActions):
        item = self.currentItem()
        if item:
            mime_data = QMimeData()
            mime_data.setText(item.text())
            
            drag = QDrag(self)
            drag.setMimeData(mime_data)
            drag.exec(Qt.DropAction.CopyAction)

# --- 2. 이동 가능한 코드 블록 ---
class CodeBlockItem(QGraphicsTextItem):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFlag(QGraphicsTextItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsTextItem.GraphicsItemFlag.ItemIsSelectable)
        self.setFont(QFont("Courier New", 11))

# --- 3. 코딩 캔버스 ---
class CodeCanvas(QGraphicsView):
    def __init__(self, scene, output_area, parent=None):
        super().__init__(scene, parent)
        self.setAcceptDrops(True)
        self.output_area = output_area
        self.output_area.setText("Canvas initialized. Drag code snippets here.")

    def dragEnterEvent(self, event):
        self.output_area.setText("DEBUG: dragEnterEvent triggered.")
        if event.mimeData().hasText():
            self.output_area.append("DEBUG: Dragged data contains text. Accepting.")
            event.acceptProposedAction()
        else:
            self.output_area.append("DEBUG: Dragged data has no text. Ignoring.")
            event.ignore()

    def dragMoveEvent(self, event):
        # This event fires continuously, so we keep it quiet.
        event.acceptProposedAction()

    def dropEvent(self, event):
        self.output_area.setText("DEBUG: dropEvent triggered.")
        if event.mimeData().hasText():
            text = event.mimeData().text()
            drop_position = self.mapToScene(event.position().toPoint())
            
            block = CodeBlockItem(text)
            block.setPos(drop_position)
            self.scene().addItem(block)
            
            self.output_area.append(f"SUCCESS: Block '{text.splitlines()[0]}...' added to canvas.")
            event.acceptProposedAction()
        else:
            self.output_area.append("DEBUG: Drop event has no text. Ignoring.")
            event.ignore()

# --- 4. 메인 애플리케이션 ---
class BlockPyApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BlockPy - Native Editor")
        self.setGeometry(100, 100, 1200, 700)

        # 중앙 위젯 및 레이아웃 설정
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # 실행 버튼 및 출력창
        self.run_button = QPushButton("Run Code")
        self.run_button.clicked.connect(self.run_code)
        
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        self.output_area.setFixedHeight(150)
        self.output_area.setFont(QFont("Courier New", 10))

        # 스플리터로 UI 분할
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        self.palette = CodeSnippetPalette()
        self.scene = QGraphicsScene()
        self.scene.setSceneRect(0, 0, 2000, 2000)  # 씬 크기를 명시적으로 설정
        self.canvas = CodeCanvas(self.scene, self.output_area)

        splitter.addWidget(self.palette)
        splitter.addWidget(self.canvas)
        splitter.setSizes([250, 950])

        main_layout.addWidget(splitter)
        main_layout.addWidget(self.run_button)
        main_layout.addWidget(self.output_area)

    def run_code(self):
        self.output_area.clear()
        
        items = [item for item in self.scene.items() if isinstance(item, CodeBlockItem)]
        # Y 좌표를 기준으로 블록 정렬
        sorted_items = sorted(items, key=lambda item: item.scenePos().y())
        
        if not sorted_items:
            self.output_area.setText("--- No code blocks on the canvas ---")
            return

        full_code = "\n".join(item.toPlainText() for item in sorted_items)
        
        self.output_area.setText(f"--- Running Code ---\n{full_code}\n\n--- Output ---")
        
        try:
            # 파이썬 코드를 자식 프로세스로 실행
            result = subprocess.run(
                [sys.executable, "-c", full_code],
                capture_output=True,
                text=True,
                timeout=5,
                check=False # 오류가 발생해도 예외를 일으키지 않음
            )
            
            if result.stdout:
                self.output_area.append(result.stdout)
            if result.stderr:
                self.output_area.append(f"--- Errors ---\n{result.stderr}")

        except subprocess.TimeoutExpired:
            self.output_area.append("\n--- Execution timed out (5 seconds) ---")
        except Exception as e:
            self.output_area.append(f"\n--- An unexpected error occurred ---\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_app = BlockPyApp()
    main_app.show()
    sys.exit(app.exec())