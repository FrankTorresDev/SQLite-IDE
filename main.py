import sys 
from DatabaseManager import DBManager
from PyQt6.QtWidgets import (QApplication, QWidget, QLabel, QMainWindow, QTextEdit, QSplitter,
                              QListWidget, QVBoxLayout, QTabWidget, QTableView, QListView, 
                              QPlainTextEdit)
from PyQt6.QtCore import Qt


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setGeometry(0, 0, 1000, 600)
        self.show()

        splitter = QSplitter(Qt.Orientation.Horizontal)

        #layout for widgets in left container
        left_layout = QVBoxLayout()
        #widgets for left side container
        panel = QListWidget()
        left_layout.addWidget(panel)

        left_container = QWidget()
        left_container.setLayout(left_layout)
        
        #layout for widgets in right container

        #layout for right container
        right_layout = QVBoxLayout()
        right_container = QWidget()
        right_container.setLayout(right_layout)

        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_layout.addWidget(right_splitter)

        # text editor widget
        textEditor = QTextEdit()
        

        # output console widget
        outputConsole = QTabWidget()

        #tab pages
        query_output_tab = QTableView()
        messages_tab = QPlainTextEdit()
        errors_tab = QListView()

        outputConsole.addTab(query_output_tab, "Results")
        outputConsole.addTab(messages_tab, "Messages")
        outputConsole.addTab(errors_tab, "Errors")

        # add widgets to right splitter
        right_splitter.addWidget(textEditor)
        right_splitter.addWidget(outputConsole)

        right_splitter.setSizes([300, 200])


        
        # add right and left container widgets to central splitter
        splitter.addWidget(left_container)
        splitter.addWidget(right_container)
        splitter.setSizes([300, 650]) 

        self.setCentralWidget(splitter)


def main():
    app = QApplication(sys.argv) #this the entire app
    window = MainWindow() #this the gui
    window.show()
    sys.exit(app.exec()) #starts the app

if __name__ == "__main__":
    main()