import os
import sys
import winreg
from PIL import Image
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QPixmap, QDragEnterEvent, QDropEvent, QFont, QColor
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QListWidgetItem, QFileDialog,
    QMessageBox, QProgressBar, QComboBox, QLineEdit, QFrame,
    QGraphicsDropShadowEffect, QAbstractItemView, QRadioButton
)

def get_desktop_path():
    """Finds the true Windows Desktop path, including OneDrive synced directories."""
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        )
        path, _ = winreg.QueryValueEx(key, "Desktop")
        path = os.path.expandvars(path)
        return path
    except Exception:
        # Fallback to standard locations
        home = os.path.expanduser("~")
        for folder in ["Desktop", "Masaüstü", r"OneDrive\Desktop", r"OneDrive\Masaüstü"]:
            full_path = os.path.join(home, folder)
            if os.path.exists(full_path):
                return full_path
        return os.path.join(home, "Desktop")


class DragDropZone(QFrame):
    """Custom Drag and Drop zone for dropping JPG/JPEG/PNG files."""
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setAcceptDrops(True)
        self.setObjectName("DragDropZone")
        self.setMinimumHeight(180)
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(10)
        
        # Icon
        self.icon_label = QLabel(self)
        self.icon_label.setText("📁")
        self.icon_label.setStyleSheet("font-size: 52px; margin-bottom: 5px;")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon_label)
        
        # Text
        self.text_label = QLabel("JPG Görsellerini Buraya Sürükleyin ve Bırakın\nveya", self)
        self.text_label.setStyleSheet("color: #475569; font-size: 13px; font-weight: 500; line-height: 18px;")
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.text_label)
        
        # Select Button
        self.btn_select = QPushButton("Görsel Seç", self)
        self.btn_select.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_select.setObjectName("selectBtn")
        self.btn_select.clicked.connect(self.main_window.select_files)
        layout.addWidget(self.btn_select, alignment=Qt.AlignmentFlag.AlignCenter)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            has_images = False
            for url in event.mimeData().urls():
                ext = os.path.splitext(url.toLocalFile())[1].lower()
                if ext in ['.jpg', '.jpeg', '.png']:
                    has_images = True
                    break
            if has_images:
                event.acceptProposedAction()
                self.setStyleSheet("border: 2px dashed #d4af37; background-color: #fdfbf7;")
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setStyleSheet("")

    def dropEvent(self, event: QDropEvent):
        self.setStyleSheet("")
        files = []
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            ext = os.path.splitext(file_path)[1].lower()
            if ext in ['.jpg', '.jpeg', '.png']:
                files.append(file_path)
        if files:
            self.main_window.add_files(files)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.selected_files = []
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle("JPG to PDF Dönüştürücü - Av. Emircan Tepecik")
        self.resize(900, 680)
        self.setMinimumSize(850, 620)
        
        # Icon
        icon_path = os.path.join(os.path.dirname(__file__), "assets", "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
            
        # Central widget and layout
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 1. Header (Premium Banner)
        self.header_label = QLabel("EMİRCAN TEPECİK TARAFINDAN MESLEKTAŞLAR İÇİN ÖZENLE GELİŞTİRİLMİŞTİR")
        self.header_label.setObjectName("HeaderLabel")
        self.header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.header_label)
        
        # 2. Workspace (Side-by-side Cards)
        workspace = QWidget()
        workspace_layout = QHBoxLayout(workspace)
        workspace_layout.setContentsMargins(25, 25, 25, 25)
        workspace_layout.setSpacing(25)
        
        # --- LEFT PANEL (Controls & Settings) ---
        self.left_card = QFrame()
        self.left_card.setObjectName("LeftCard")
        # Apply shadow
        shadow_left = QGraphicsDropShadowEffect()
        shadow_left.setBlurRadius(15)
        shadow_left.setColor(QColor(0, 0, 0, 15))
        shadow_left.setOffset(0, 4)
        self.left_card.setGraphicsEffect(shadow_left)
        
        left_layout = QVBoxLayout(self.left_card)
        left_layout.setContentsMargins(20, 20, 20, 20)
        left_layout.setSpacing(15)
        
        left_title = QLabel("Belge Yükleme ve Ayarlar")
        left_title.setObjectName("CardTitle")
        left_layout.addWidget(left_title)
        
        # Drag and drop zone
        self.drag_drop_zone = DragDropZone(self)
        left_layout.addWidget(self.drag_drop_zone)
        
        # Form inputs
        form_layout = QVBoxLayout()
        form_layout.setSpacing(12)
        
        # Output PDF File Name
        name_label = QLabel("Çıktı PDF Dosya Adı:")
        name_label.setStyleSheet("color: #475569; font-weight: 600; font-size: 12px;")
        self.txt_pdf_name = QLineEdit()
        self.txt_pdf_name.setPlaceholderText("Belge_Birleştirildi")
        self.txt_pdf_name.setText("Birlesmis_Belge")
        form_layout.addWidget(name_label)
        form_layout.addWidget(self.txt_pdf_name)
        
        # Compression Presets
        compression_label = QLabel("PDF Boyut / Kalite Seçeneği:")
        compression_label.setStyleSheet("color: #475569; font-weight: 600; font-size: 12px;")
        self.combo_compression = QComboBox()
        self.combo_compression.addItem("Yüksek Kalite (Sıkıştırmasız - Orijinal)")
        self.combo_compression.addItem("Standart Kalite (Önerilen - Optimize)")
        self.combo_compression.addItem("UYAP Uyumlu (Maksimum Sıkıştırma - Düşük Boyut)")
        self.combo_compression.setCurrentIndex(1) # Standard as default
        form_layout.addWidget(compression_label)
        form_layout.addWidget(self.combo_compression)
        
        # Combined or Separate (Using Radio Buttons for maximum visibility)
        mode_label = QLabel("Dönüştürme Yöntemi:")
        mode_label.setStyleSheet("color: #475569; font-weight: 600; font-size: 12px; margin-top: 5px;")
        
        self.radio_combined = QRadioButton("Tümünü Tek Bir PDF'te Birleştir")
        self.radio_combined.setChecked(True)
        self.radio_combined.setCursor(Qt.CursorShape.PointingHandCursor)
        self.radio_combined.setStyleSheet("font-size: 12px; color: #334155; font-weight: 500;")
        
        self.radio_separate = QRadioButton("Her Görseli Ayrı PDF Olarak Kaydet")
        self.radio_separate.setCursor(Qt.CursorShape.PointingHandCursor)
        self.radio_separate.setStyleSheet("font-size: 12px; color: #334155; font-weight: 500;")
        
        # When "Separate PDF" is chosen, disable the PDF output name box to prevent confusion!
        self.radio_combined.toggled.connect(lambda: self.txt_pdf_name.setEnabled(True))
        self.radio_separate.toggled.connect(lambda: self.txt_pdf_name.setEnabled(False))
        
        form_layout.addWidget(mode_label)
        form_layout.addWidget(self.radio_combined)
        form_layout.addWidget(self.radio_separate)
        
        left_layout.addLayout(form_layout)
        left_layout.addStretch()
        
        # Convert Button
        self.btn_convert = QPushButton("PDF'e Dönüştür ve Masaüstüne Kaydet")
        self.btn_convert.setObjectName("convertBtn")
        self.btn_convert.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_convert.setEnabled(False)
        self.btn_convert.clicked.connect(self.convert_to_pdf)
        left_layout.addWidget(self.btn_convert)
        
        workspace_layout.addWidget(self.left_card, stretch=4)
        
        # --- RIGHT PANEL (Selected Files List) ---
        self.right_card = QFrame()
        self.right_card.setObjectName("RightCard")
        # Apply shadow
        shadow_right = QGraphicsDropShadowEffect()
        shadow_right.setBlurRadius(15)
        shadow_right.setColor(QColor(0, 0, 0, 15))
        shadow_right.setOffset(0, 4)
        self.right_card.setGraphicsEffect(shadow_right)
        
        right_layout = QVBoxLayout(self.right_card)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(12)
        
        self.right_title = QLabel("Seçilen Görseller (0)")
        self.right_title.setObjectName("CardTitle")
        right_layout.addWidget(self.right_title)
        
        # List and action buttons in a horizontal layout
        list_controls_layout = QHBoxLayout()
        list_controls_layout.setSpacing(10)
        
        # List Widget
        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list_widget.setObjectName("FileListWidget")
        list_controls_layout.addWidget(self.list_widget, stretch=5)
        
        # Move up/down, delete buttons panel
        btn_panel = QVBoxLayout()
        btn_panel.setSpacing(8)
        btn_panel.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.btn_up = QPushButton("▲")
        self.btn_up.setToolTip("Yukarı Taşı")
        self.btn_up.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_up.clicked.connect(self.move_item_up)
        
        self.btn_down = QPushButton("▼")
        self.btn_down.setToolTip("Aşağı Taşı")
        self.btn_down.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_down.clicked.connect(self.move_item_down)
        
        self.btn_remove = QPushButton("Kaldır")
        self.btn_remove.setStyleSheet("color: #ef4444; border-color: #fecaca;")
        self.btn_remove.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_remove.clicked.connect(self.remove_selected_item)
        
        self.btn_clear = QPushButton("Temizle")
        self.btn_clear.setStyleSheet("background-color: #f8fafc; color: #64748b;")
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self.clear_all_items)
        
        btn_panel.addWidget(self.btn_up)
        btn_panel.addWidget(self.btn_down)
        btn_panel.addWidget(self.btn_remove)
        btn_panel.addWidget(self.btn_clear)
        
        list_controls_layout.addLayout(btn_panel, stretch=1)
        right_layout.addLayout(list_controls_layout)
        
        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        right_layout.addWidget(self.progress_bar)
        
        workspace_layout.addWidget(self.right_card, stretch=5)
        
        main_layout.addWidget(workspace, stretch=1)
        
        # 3. Footer Banner
        self.footer_label = QLabel("Destek, Öneri ve İletişim İçin: emircantepecikk@icloud.com")
        self.footer_label.setObjectName("FooterLabel")
        self.footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.footer_label)
        
        # Apply QSS Styling
        self.apply_styles()
        
    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f8fafc;
            }
            
            QWidget#CentralWidget {
                background-color: #f8fafc;
            }
            
            /* Header styling */
            QLabel#HeaderLabel {
                background-color: #ffffff;
                border-bottom: 2px solid #d4af37;
                color: #1e293b;
                font-family: 'Times New Roman', 'Georgia', serif;
                font-size: 13px;
                font-weight: bold;
                letter-spacing: 1.5px;
                padding: 14px;
            }
            
            /* Footer styling */
            QLabel#FooterLabel {
                color: #64748b;
                font-family: 'Segoe UI', system-ui, sans-serif;
                font-size: 11px;
                padding: 12px;
                border-top: 1px solid #e2e8f0;
                background-color: #ffffff;
            }
            
            /* Cards */
            QFrame#LeftCard, QFrame#RightCard {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
            }
            
            /* Titles */
            QLabel#CardTitle {
                color: #0f172a;
                font-family: 'Segoe UI', system-ui, sans-serif;
                font-size: 16px;
                font-weight: bold;
                border-bottom: 1px solid #f1f5f9;
                padding-bottom: 8px;
                margin-bottom: 5px;
            }
            
            /* Drag & Drop Area */
            QFrame#DragDropZone {
                background-color: #f8fafc;
                border: 2px dashed #cbd5e1;
                border-radius: 10px;
            }
            
            QFrame#DragDropZone:hover {
                border-color: #d4af37;
                background-color: #fdfbf7;
            }
            
            /* Buttons */
            QPushButton {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                color: #334155;
                padding: 8px 14px;
                font-family: 'Segoe UI', system-ui, sans-serif;
                font-size: 12px;
                font-weight: 600;
            }
            
            QPushButton:hover {
                background-color: #f8fafc;
                border-color: #cbd5e1;
            }
            
            QPushButton#selectBtn {
                background-color: #0f172a;
                color: #ffffff;
                border: none;
                padding: 8px 20px;
                font-size: 12px;
                border-radius: 6px;
            }
            
            QPushButton#selectBtn:hover {
                background-color: #334155;
            }
            
            QPushButton#convertBtn {
                background-color: #d4af37;
                color: #ffffff;
                border: none;
                font-size: 14px;
                font-weight: bold;
                padding: 14px;
                border-radius: 8px;
            }
            
            QPushButton#convertBtn:hover {
                background-color: #c59b27;
            }
            
            QPushButton#convertBtn:disabled {
                background-color: #cbd5e1;
                color: #94a3b8;
            }
            
            /* Input & ComboBox */
            QLineEdit, QComboBox {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 8px;
                color: #0f172a;
                font-family: 'Segoe UI', system-ui, sans-serif;
                font-size: 12px;
            }
            
            QLineEdit:focus, QComboBox:focus {
                border-color: #d4af37;
                outline: none;
            }
            
            /* List Widget */
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 5px;
            }
            
            QListWidget::item {
                border-bottom: 1px solid #f1f5f9;
                padding: 10px;
                border-radius: 6px;
                color: #334155;
                font-size: 12px;
                font-family: 'Segoe UI', system-ui, sans-serif;
            }
            
            QListWidget::item:hover {
                background-color: #f8fafc;
            }
            
            QListWidget::item:selected {
                background-color: #fdfbf7;
                color: #0f172a;
                border-left: 3px solid #d4af37;
            }
            
            /* Progress Bar */
            QProgressBar {
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                background-color: #f1f5f9;
                text-align: center;
                color: #0f172a;
                font-weight: bold;
                font-size: 11px;
                height: 18px;
            }
            
            QProgressBar::chunk {
                background-color: #d4af37;
                border-radius: 5px;
            }
        """)

    def select_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Görsel Seç",
            "",
            "Resim Dosyaları (*.jpg *.jpeg *.png)"
        )
        if files:
            self.add_files(files)

    def add_files(self, files):
        for f in files:
            if f not in self.selected_files:
                self.selected_files.append(f)
                
                # Create List Item with file info
                filename = os.path.basename(f)
                size_mb = os.path.getsize(f) / (1024 * 1024)
                item_text = f"{filename}  ({size_mb:.2f} MB)"
                
                item = QListWidgetItem(item_text)
                item.setData(Qt.ItemDataRole.UserRole, f)
                # Icon representation
                item.setIcon(QIcon.fromTheme("image-x-generic"))
                
                self.list_widget.addItem(item)
                
        self.update_ui_state()

    def remove_selected_item(self):
        selected_row = self.list_widget.currentRow()
        if selected_row >= 0:
            item = self.list_widget.takeItem(selected_row)
            file_path = item.data(Qt.ItemDataRole.UserRole)
            if file_path in self.selected_files:
                self.selected_files.remove(file_path)
            self.update_ui_state()

    def clear_all_items(self):
        self.list_widget.clear()
        self.selected_files.clear()
        self.update_ui_state()

    def move_item_up(self):
        row = self.list_widget.currentRow()
        if row > 0:
            # Swap in UI list
            item = self.list_widget.takeItem(row)
            self.list_widget.insertItem(row - 1, item)
            self.list_widget.setCurrentRow(row - 1)
            
            # Swap in memory list
            self.selected_files[row], self.selected_files[row - 1] = \
                self.selected_files[row - 1], self.selected_files[row]

    def move_item_down(self):
        row = self.list_widget.currentRow()
        if row < self.list_widget.count() - 1 and row >= 0:
            # Swap in UI list
            item = self.list_widget.takeItem(row)
            self.list_widget.insertItem(row + 1, item)
            self.list_widget.setCurrentRow(row + 1)
            
            # Swap in memory list
            self.selected_files[row], self.selected_files[row + 1] = \
                self.selected_files[row + 1], self.selected_files[row]

    def update_ui_state(self):
        count = len(self.selected_files)
        self.right_title.setText(f"Seçilen Görseller ({count})")
        self.btn_convert.setEnabled(count > 0)

    def convert_to_pdf(self):
        if not self.selected_files:
            return
            
        desktop_path = get_desktop_path()
        output_name = self.txt_pdf_name.text().strip()
        if not output_name:
            output_name = "Birlesmis_Belge"
            
        # Clean extension if already provided
        if output_name.lower().endswith(".pdf"):
            output_name = output_name[:-4]
            
        compression_idx = self.combo_compression.currentIndex()
        is_combined = self.radio_combined.isChecked()
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        QApplication.processEvents()
        
        try:
            # Mode: Combine all into one PDF
            if is_combined:
                self.process_combined_pdf(desktop_path, output_name, compression_idx)
            # Mode: Separate PDF for each image
            else:
                self.process_separate_pdfs(desktop_path, compression_idx)
                
        except Exception as e:
            QMessageBox.critical(self, "Hata Oluştu", f"Dönüştürme işlemi sırasında bir hata oluştu:\n{str(e)}")
            self.progress_bar.setVisible(False)
            
    def process_combined_pdf(self, desktop_path, output_name, compression_idx):
        pdf_path = os.path.join(desktop_path, f"{output_name}.pdf")
        
        # Quality/Sizing parameters
        max_size = None
        quality = 95
        
        if compression_idx == 1: # Standard
            max_size = 2400
            quality = 85
        elif compression_idx == 2: # UYAP High Squeeze
            max_size = 1600
            quality = 60
            
        pil_images = []
        total = len(self.selected_files)
        
        for idx, file_path in enumerate(self.selected_files):
            img = Image.open(file_path)
            
            # Convert to RGB (PDF requires it)
            if img.mode != 'RGB':
                img = img.convert('RGB')
                
            # Compress / Downscale if needed
            if max_size:
                w, h = img.size
                if max(w, h) > max_size:
                    # Calculate new size maintaining aspect ratio
                    if w > h:
                        new_w = max_size
                        new_h = int((h / w) * max_size)
                    else:
                        new_h = max_size
                        new_w = int((w / h) * max_size)
                    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                    
            pil_images.append(img)
            
            # Update Progress
            progress_pct = int(((idx + 1) / total) * 90)
            self.progress_bar.setValue(progress_pct)
            QApplication.processEvents()
            
        # Save as multi-page PDF
        if pil_images:
            first_img = pil_images[0]
            first_img.save(
                pdf_path,
                save_all=True,
                append_images=pil_images[1:],
                quality=quality,
                optimize=True
            )
            
            self.progress_bar.setValue(100)
            
            # Show success message
            file_size_mb = os.path.getsize(pdf_path) / (1024 * 1024)
            QMessageBox.information(
                self,
                "İşlem Tamamlandı",
                f"Tebrikler! Belgeniz başarıyla oluşturuldu.\n\n"
                f"📁 Kayıt Yeri: Masaüstü\n"
                f"📄 Dosya Adı: {output_name}.pdf\n"
                f"⚖️ Dosya Boyutu: {file_size_mb:.2f} MB\n\n"
                "Dosyanız doğrudan bilgisayarınızın ana ekranına kaydedilmiştir."
            )
            
        self.progress_bar.setVisible(False)

    def process_separate_pdfs(self, desktop_path, compression_idx):
        total = len(self.selected_files)
        
        # Quality/Sizing parameters
        max_size = None
        quality = 95
        
        if compression_idx == 1:
            max_size = 2400
            quality = 85
        elif compression_idx == 2:
            max_size = 1600
            quality = 60
            
        for idx, file_path in enumerate(self.selected_files):
            img = Image.open(file_path)
            
            # Convert to RGB
            if img.mode != 'RGB':
                img = img.convert('RGB')
                
            # Resize
            if max_size:
                w, h = img.size
                if max(w, h) > max_size:
                    if w > h:
                        new_w = max_size
                        new_h = int((h / w) * max_size)
                    else:
                        new_h = max_size
                        new_w = int((w / h) * max_size)
                    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            pdf_path = os.path.join(desktop_path, f"{base_name}.pdf")
            
            img.save(pdf_path, quality=quality, optimize=True)
            
            # Update progress
            progress_pct = int(((idx + 1) / total) * 100)
            self.progress_bar.setValue(progress_pct)
            QApplication.processEvents()
            
        QMessageBox.information(
            self,
            "İşlem Tamamlandı",
            f"Tebrikler! {total} adet görsel başarıyla ayrı ayrı PDF'e dönüştürüldü ve Masaüstüne kaydedildi."
        )
        self.progress_bar.setVisible(False)


def main():
    app = QApplication(sys.argv)
    
    # Modern standard font settings
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
