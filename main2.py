import sys
import time
import sqlite3
from PyQt6.QtCore import Qt, QAbstractTableModel
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFileDialog,
    QVBoxLayout, QHBoxLayout, QListWidget, QTextEdit, QPushButton,
    QLabel, QSplitter, QMessageBox, QTableView
)


class SqlResultsModel(QAbstractTableModel):
    def __init__(self, headers=None, rows=None):
        super().__init__()
        self.headers = headers or []
        self.rows = rows or []

    def rowCount(self, parent=None):
        return len(self.rows)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            val = self.rows[index.row()][index.column()]
            return "" if val is None else str(val)
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            if 0 <= section < len(self.headers):
                return self.headers[section]
        return str(section + 1)

    def set_results(self, headers, rows):
        self.beginResetModel()
        self.headers = headers
        self.rows = rows
        self.endResetModel()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SQLite Query Tool")
        self.resize(1100, 650)

        self.conn = None
        self.db_path = None

        # Left: Explorer
        self.db_label = QLabel("No database loaded")
        self.open_btn = QPushButton("Open DB")
        self.open_btn.clicked.connect(self.open_db)

        self.tables_list = QListWidget()
        self.tables_list.currentTextChanged.connect(self.load_columns_for_table)

        self.columns_list = QListWidget()

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(self.db_label)
        left_layout.addWidget(self.open_btn)
        left_layout.addWidget(QLabel("Tables"))
        left_layout.addWidget(self.tables_list, 2)
        left_layout.addWidget(QLabel("Columns"))
        left_layout.addWidget(self.columns_list, 2)

        # Right: Editor + Results
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("Write SQL here...\nTip: Ctrl+Enter to run.\nExample:\nSELECT * FROM sqlite_master;")

        self.run_btn = QPushButton("Run (Ctrl+Enter)")
        self.run_btn.clicked.connect(self.run_query)

        self.status = QLabel("Ready.")
        self.status.setStyleSheet("color: #666;")

        self.table_view = QTableView()
        self.results_model = SqlResultsModel()
        self.table_view.setModel(self.results_model)

        right = QWidget()
        right_layout = QVBoxLayout(right)

        editor_bar = QHBoxLayout()
        editor_bar.addWidget(self.run_btn)
        editor_bar.addStretch(1)

        right_layout.addLayout(editor_bar)
        right_layout.addWidget(self.editor, 2)
        right_layout.addWidget(QLabel("Results"))
        right_layout.addWidget(self.table_view, 3)
        right_layout.addWidget(self.status)

        splitter = QSplitter()
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)

        container = QWidget()
        layout = QHBoxLayout(container)
        layout.addWidget(splitter)
        self.setCentralWidget(container)

        # Shortcut: Ctrl+Enter
        self.editor.installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj == self.editor and event.type() == event.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                self.run_query()
                return True
        return super().eventFilter(obj, event)

    def open_db(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open SQLite DB", "", "SQLite DB (*.db *.sqlite *.sqlite3);;All Files (*)")
        if not path:
            return
        try:
            if self.conn:
                self.conn.close()
            self.conn = sqlite3.connect(path)
            self.db_path = path
            self.db_label.setText(f"Loaded: {path}")
            self.load_tables()
            self.results_model.set_results([], [])
            self.status.setText("Database loaded.")
        except Exception as e:
            self.show_error("Failed to open database", str(e))

    def load_tables(self):
        self.tables_list.clear()
        self.columns_list.clear()
        if not self.conn:
            return
        cur = self.conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
        tables = [r[0] for r in cur.fetchall()]
        self.tables_list.addItems(tables)

    def load_columns_for_table(self, table_name):
        self.columns_list.clear()
        if not self.conn or not table_name:
            return
        try:
            cur = self.conn.cursor()
            cur.execute(f"PRAGMA table_info({table_name});")
            cols = [f"{row[1]} ({row[2]})" for row in cur.fetchall()]
            self.columns_list.addItems(cols)
        except Exception as e:
            self.show_error("Failed to load columns", str(e))

    def run_query(self):
        if not self.conn:
            self.show_error("No database loaded", "Open a SQLite database first.")
            return

        sql = self.editor.toPlainText().strip()
        if not sql:
            self.status.setText("Nothing to run.")
            return

        start = time.time()
        try:
            cur = self.conn.cursor()

            # Allow multiple statements (simple split). Keep MVP safe.
            statements = [s.strip() for s in sql.split(";") if s.strip()]
            last_headers, last_rows = [], []

            total_changes_before = self.conn.total_changes

            for stmt in statements:
                cur.execute(stmt)
                if cur.description:  # SELECT-like
                    headers = [d[0] for d in cur.description]
                    rows = cur.fetchall()
                    last_headers, last_rows = headers, rows

            # Commit if any changes happened
            changes = self.conn.total_changes - total_changes_before
            if changes > 0:
                self.conn.commit()

            # Update UI
            if last_headers:
                self.results_model.set_results(last_headers, last_rows)
                elapsed = (time.time() - start) * 1000
                self.status.setText(f"OK — {len(last_rows)} rows × {len(last_headers)} cols | {elapsed:.0f} ms")
            else:
                elapsed = (time.time() - start) * 1000
                self.results_model.set_results([], [])
                self.status.setText(f"OK — {changes} rows affected | {elapsed:.0f} ms")

        except Exception as e:
            self.show_error("Query error", str(e))

    def show_error(self, title, message):
        self.status.setText(f"Error: {message}")
        QMessageBox.critical(self, title, message)


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
