from PyQt6.QtWidgets import QApplication, QTextEdit

app = QApplication([])
text = QTextEdit()
text.setWindowTitle("Japanese IME Test - PyQt6")
text.resize(600, 300)
text.show()
app.exec()