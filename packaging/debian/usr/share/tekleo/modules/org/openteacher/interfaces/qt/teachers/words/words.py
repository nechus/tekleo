from pathlib import Path
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2013, Marten de Vries
#	Copyright 2011-2012, Cas Widdershoven
#	Copyright 2012, Milan Boers
#	Copyright 2026, Nelson Álvarez Sáez
#
#	This file is part of Tekleo.
#
#	Tekleo is free software: you can redistribute it and/or modify
#	it under the terms of the GNU General Public License as published by
#	the Free Software Foundation, either version 3 of the License, or
#	(at your option) any later version.
#
#	Tekleo is distributed in the hope that it will be useful,
#	but WITHOUT ANY WARRANTY; without even the implied warranty of
#	MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#	GNU General Public License for more details.
#
#	You should have received a copy of the GNU General Public License
#	along with Tekleo.  If not, see <http://www.gnu.org/licenses/>.

import datetime
import weakref
import contextlib
import collections

def installQtClasses():
	global TeachLessonWidget, TeachSettingsWidget, TeachWidget

	class TeachSettingsWidget(QtWidgets.QWidget):
		def __init__(self, settings, widgets, *args, **kwargs):
			super(TeachSettingsWidget, self).__init__(*args, **kwargs)

			self._settings = settings
			self._widgets = widgets

			# Begin every new study tab in the ordinary direction and original order.
			# Values are module identifiers, never translated labels.
			settings["listModifiers"]["value"] = []
			item_values = settings["itemModifiers"].get("value")
			settings["itemModifiers"]["value"] = [
				value for value in (item_values if isinstance(item_values, (list, tuple)) else [])
				if Path(str(value)).parent.name != "foreignKnown"
			]

			self.startLessonButton = QtWidgets.QPushButton()
			self.formLayout = QtWidgets.QFormLayout()

			self._settingsKeys = ["lessonType", "listModifiers", "itemModifiers"]#, "dontShowAgain"]
			for key in self._settingsKeys:
				setting = settings[key]
				try:
					widget = widgets[setting["type"]](setting)
				except KeyError:
					#shouldn't happen, just in case...
					widget = QtWidgets.QLabel()
				if key == 'lessonType':
					cb = widget if isinstance(widget, QtWidgets.QComboBox) else widget.findChild(QtWidgets.QComboBox)
					if cb is not None and cb.count() == 2:
						wrap = QtWidgets.QWidget(); hl = QtWidgets.QHBoxLayout(wrap)
						hl.setContentsMargins(0, 0, 0, 0); hl.setSpacing(16)
						rbs = []
						for idx in range(2):
							rb = QtWidgets.QRadioButton(cb.itemText(idx), wrap)
							rb.setChecked(idx == cb.currentIndex())
							rb.toggled.connect(lambda c, i=idx, combo=cb: combo.setCurrentIndex(i) if c else None)
							hl.addWidget(rb); rbs.append(rb)
						hl.addStretch(1); cb.hide()
						wrap._tk_cb = cb; wrap._tk_rbs = rbs
						idx_all = next(
							(i for i in range(cb.count())
							 if Path(str(cb.itemData(i))).parent.name == "allOnce"),
							 1
						)
						if len(rbs) == 2 and idx_all in (0, 1):
							other = 1 - idx_all
							rb_a, rb_b = rbs[idx_all], rbs[other]
							while hl.count(): hl.takeAt(0)
							hl.addWidget(rb_a); hl.addWidget(rb_b); hl.addStretch(1)
							wrap._tk_order = (idx_all, other)
							cb.setCurrentIndex(idx_all)
							rb_a.setChecked(True); rb_b.setChecked(False)
						_tk_all_once_first = True
						widget = wrap
				self.formLayout.addRow("placeholder", widget)
			if not getattr(self, '_tekleo_big_start_btn', False):
				_box = QtWidgets.QWidget(self)
				_hl = QtWidgets.QHBoxLayout(_box)
				_hl.setContentsMargins(0, 12, 0, 4)
				_hl.setSpacing(16)
				_btn = self.startLessonButton
				_btn.setText('')
				_btn.setFixedSize(88, 88)
				_icon_path = Path(__file__).resolve().parent / 'tekleo_start.png'
				if _icon_path.exists():
					_pm = QtGui.QPixmap(str(_icon_path)).scaled(88, 88, QtCore.Qt.KeepAspectRatioByExpanding, QtCore.Qt.SmoothTransformation)
					_rounded = QtGui.QPixmap(88, 88)
					_rounded.fill(QtCore.Qt.transparent)
					_painter = QtGui.QPainter(_rounded)
					_painter.setRenderHint(QtGui.QPainter.Antialiasing)
					_path = QtGui.QPainterPath()
					_path.addRoundedRect(QtCore.QRectF(0, 0, 88, 88), 14, 14)
					_painter.setClipPath(_path)
					_painter.drawPixmap(0, 0, _pm)
					_painter.end()
					_btn.setIcon(QtGui.QIcon(_rounded))
					_btn.setIconSize(QtCore.QSize(88, 88))
				_path_mask = QtGui.QPainterPath()
				_path_mask.addRoundedRect(QtCore.QRectF(0, 0, 88, 88), 14, 14)
				_btn.setMask(QtGui.QRegion(_path_mask.toFillPolygon().toPolygon()))
				_shadow = QtWidgets.QGraphicsDropShadowEffect(_btn)
				_shadow.setBlurRadius(14)
				_shadow.setOffset(0, 3)
				_shadow.setColor(QtGui.QColor(0, 0, 0, 90))
				_btn.setGraphicsEffect(_shadow)
				_btn.setStyleSheet('QPushButton { border: 2px solid #7ec8ff; border-radius: 14px; padding: 0px; background: transparent; } QPushButton:hover { border: 2px solid #2b7de9; } QPushButton:pressed { border: 2px solid #1558b0; }')
				_lbl = QtWidgets.QLabel('', _box)
				_f = _lbl.font(); _f.setPointSize(max(_f.pointSize() + 1, 11)); _lbl.setFont(_f)
				_hl.addStretch(1); _hl.addWidget(_lbl); _hl.addWidget(_btn)
				self._tekleo_start_lbl = _lbl
				self._tekleo_big_start_btn = True
				self.formLayout.addRow(_box)
			else:
				self.formLayout.addRow(self.startLessonButton)

			self.gb = QtWidgets.QGroupBox()
			self.gb.setLayout(self.formLayout)

			mainLayout = QtWidgets.QVBoxLayout()
			mainLayout.addWidget(self.gb)
			self.setLayout(mainLayout)

			self.retranslate()


		def _applyDefaultSplitterSizes(self):
			acc_w = getattr(self, "_accordion_width_px", 280)
			if hasattr(self, "sideWidget"):
				self.sideWidget.setMinimumWidth(acc_w)
				self.sideWidget.setMaximumWidth(16777215)
			if hasattr(self, "_teachLeftWidget"):
				self._teachLeftWidget.setMinimumWidth(260)
			for i in range(self.count()):
				self.setCollapsible(i, False)
				handle = self.handle(i)
				if handle is not None:
					handle.setEnabled(True)
			if self.count() == 3:
				sizes = self.sizes()
				total = sum(sizes) or max(self.width(), acc_w + 520)
				acc = min(acc_w, max(200, total // 3))
				right_w = sizes[2] if len(sizes) > 2 and sizes[2] > 0 else 0
				mid = max(260, total - acc - right_w)
				self.setSizes([acc, mid, right_w] if self.layoutDirection() == QtCore.Qt.RightToLeft else [right_w, mid, acc])

		def _clampAccordionSplitter(self, pos, index):
			if getattr(self, "_clamping_splitter", False) or not hasattr(self, "sideWidget") or self.count() != 3:
				return
			min_w, max_w, mid_min = 280, 380, 260
			rtl = self.layoutDirection() == QtCore.Qt.RightToLeft
			acc_idx = 0 if rtl else 2
			other_idx = 2 if rtl else 0
			sz = list(self.sizes())
			acc = max(min_w, min(max_w, sz[acc_idx]))
			other = sz[other_idx]
			total = sum(sz)
			mid = total - acc - other
			if mid < mid_min:
				acc = max(min_w, total - other - mid_min)
				mid = total - acc - other
			if acc != sz[acc_idx] or mid != sz[1]:
				sz[acc_idx], sz[1] = acc, mid
				self._clamping_splitter = True
				try:
					self.setSizes(sz)
				finally:
					self._clamping_splitter = False

		def commitSelections(self):
			# Another open study tab can share the settings dictionary.
			# Start this lesson with the values visible in this particular tab.
			for i, key in enumerate(self._settingsKeys):
				field = self.formLayout.itemAt(i, QtWidgets.QFormLayout.FieldRole)
				widget = field.widget() if field else None
				if widget is None:
					continue
				combo = getattr(widget, "_tk_cb", widget)
				if isinstance(combo, QtWidgets.QComboBox):
					self._settings[key]["value"] = combo.itemData(combo.currentIndex())
				elif hasattr(widget, "retranslateOptions"):
					self._settings[key]["value"] = list(widget.model().value)

		def _tekleo_enforce_exclusive_list_order(self):
			try:
				settings = getattr(self, "_settings", None)
				if not isinstance(settings, dict):
					return
				for i, key in enumerate(getattr(self, "_settingsKeys", [])):
					if key != "listModifiers":
						continue
					f = self.formLayout.itemAt(i, QtWidgets.QFormLayout.FieldRole)
					w = f.widget() if f else None
					if not w:
						continue
					views = [w] if isinstance(w, QtWidgets.QListView) else []
					views.extend(w.findChildren(QtWidgets.QListView))
					for lv in views:
						model = lv.model()
						if model is None or not hasattr(model, "active") or not hasattr(model, "options"):
							continue
						if getattr(model, "_tk_excl_connected", False):
							continue
						model._tk_excl_connected = True
						def _on_model_changed(tl, br, roles=None, m=model, s=settings):
							if getattr(m, "_tk_excl_busy", False):
								return
							if len(m.active) <= 1:
								return
							m._tk_excl_busy = True
							try:
								keep = None
								for r in range(tl.row(), br.row() + 1):
									if 0 <= r < len(m.options):
										opt = m.options[r]
										if opt in m.active:
											keep = opt
								if keep is None:
									for opt in reversed(m.options):
										if opt in m.active:
											keep = opt
											break
								m.active.clear()
								if keep is not None:
									m.active.add(keep)
								lm = s.get("listModifiers")
								if isinstance(lm, dict) and hasattr(m, "value"):
									lm["value"] = list(m.value)
								if m.rowCount() > 0:
									m.dataChanged.emit(m.index(0, 0), m.index(m.rowCount() - 1, 0))
							finally:
								m._tk_excl_busy = False
						model.dataChanged.connect(_on_model_changed)
			except Exception as e:
				print("TK_LIST_ORD_ERR:", repr(e))

		def retranslate(self):
			try:
				self.startLessonButton.setText("" if getattr(self, "_tekleo_big_start_btn", False) else _("Click the button to start the lesson!"))
				self.startLessonButton.setAccessibleName(_("Click the button to start the lesson!"))
				if hasattr(self, "_tekleo_start_lbl"):
					self._tekleo_start_lbl.setText(_("Click the button to start the lesson!"))
				self.gb.setTitle(_("Before you start, choose your preferences for this study session"))
				for i, key in enumerate(self._settingsKeys):
					setting = self._settings[key]
					l = self.formLayout.itemAt(i, QtWidgets.QFormLayout.LabelRole)
					if l and l.widget(): l.widget().setText(setting["name"])
					f = self.formLayout.itemAt(i, QtWidgets.QFormLayout.FieldRole)
					if f and f.widget() and getattr(f.widget(), '_tk_rbs', None):
						wrap = f.widget(); cb = wrap._tk_cb
						labels = {value: label for label, value in setting["options"]}
						for idx, rb in enumerate(wrap._tk_rbs):
							# Match stable lesson type identifiers, not translated labels.
							label = labels.get(cb.itemData(idx), cb.itemText(idx))
							cb.setItemText(idx, label)
							rb.setText(label)
						continue
					if f and f.widget():
						widget = f.widget()
						if hasattr(widget, "retranslateOptions"):
							widget.retranslateOptions(setting["options"])
						elif isinstance(widget, QtWidgets.QComboBox):
							labels = {value: label for label, value in setting["options"]}
							for idx in range(widget.count()):
								widget.setItemText(idx, labels.get(widget.itemData(idx), widget.itemText(idx)))
				self._tekleo_enforce_exclusive_list_order()
			except Exception as e:
				print("TSW_RETRANSLATE_ERR:", repr(e))
			try:
				if not getattr(self, '_tekleo_font_bumped', False):
					f = self.gb.font()
					if f.pointSize() > 0: f.setPointSize(f.pointSize() + 1); self.gb.setFont(f)
					self._tekleo_font_bumped = True
			except Exception as e:
				print('TSW_POLISH_ERR:', repr(e))
			for lw in self.findChildren(QtWidgets.QAbstractScrollArea):
				lw.setFrameShape(QtWidgets.QFrame.NoFrame)
				pal = lw.palette(); pal.setColor(QtGui.QPalette.Base, QtCore.Qt.transparent); lw.setPalette(pal)
				if lw.viewport(): lw.viewport().setAutoFillBackground(False)
			try:
				if hasattr(self, 'formLayout'):
					if hasattr(self.formLayout, 'setVerticalSpacing'):
						self.formLayout.setVerticalSpacing(54)
					for r in range(self.formLayout.rowCount()):
						for role in (QtWidgets.QFormLayout.LabelRole, QtWidgets.QFormLayout.FieldRole):
							it = self.formLayout.itemAt(r, role)
							if it is not None:
								it.setAlignment(QtCore.Qt.AlignVCenter)
								wg = it.widget()
								if wg is not None and wg.layout() is not None:
									_l = wg.layout()
									if hasattr(_l, 'setVerticalSpacing'):
										_l.setVerticalSpacing(9)
				if self.gb.layout() is not None:
					lay = self.gb.layout()
					for i in range(lay.count()):
						it = lay.itemAt(i)
						if it and it.layout():
							it.layout().setVerticalSpacing(54)
				self._tekleo_spacing_done = True
			except Exception as e:
				print('TK_SPACE_ERR:', repr(e))
			if not getattr(self, '_tekleo_top_pad', False) and hasattr(self, 'formLayout'):
				l, t, r, b = self.formLayout.getContentsMargins()
				self.formLayout.setContentsMargins(l, t + 20, r, b)
				self._tekleo_top_pad = True
			# Fit all order choices without oversized item padding. Recalculate
			# for the current font and style, including after a language change.
			it = self.formLayout.itemAt(1, QtWidgets.QFormLayout.FieldRole)
			fw = it.widget() if it else None
			if isinstance(fw, QtWidgets.QListView):
				fw.setSpacing(2)
				fw.doItemsLayout()
				rows = fw.model().rowCount()
				row_heights = [max(fw.sizeHintForRow(i), fw.fontMetrics().height()) for i in range(rows)]
				margins = fw.contentsMargins()
				height = sum(row_heights) + 2 * fw.spacing() * rows
				height += margins.top() + margins.bottom() + 2 * fw.frameWidth() + 4
				fw.setMinimumHeight(height)
			for w in [self, self.gb] + self.findChildren(QtWidgets.QWidget):
				w.updateGeometry(); w.repaint()
			if self.window(): self.window().repaint()
	class TeachLessonWidget(QtWidgets.QSplitter):
		def __init__(self, keyboardWidget, *args, **kwargs):
			super(TeachLessonWidget, self).__init__(*args, **kwargs)

			self.changeSettingsButton = QtWidgets.QPushButton()
			self.wordLabel = QtWidgets.QLabel()
			self.questionLabel = QtWidgets.QLabel()
			font = QtGui.QFont()
			font.setPointSize(16)
			self.questionLabel.setFont(font)
			self.questionLabel.setWordWrap(True)
			self.commentLabel = QtWidgets.QLabel()
			self.commentLabel.setWordWrap(True)
			if keyboardWidget is not None:
				self.keyboardWidget = keyboardWidget
				self.commentAfterAnsweringLabel = QtWidgets.QLabel()
				self.commentAfterAnsweringLabel.setWordWrap(True)
				self.nextButton = QtWidgets.QPushButton()
				self.teachTabWidget = QtWidgets.QTabWidget()
				self.progressBar = QtWidgets.QProgressBar()

				self.sideWidget = QtWidgets.QSplitter(QtCore.Qt.Vertical)
				self._accordion_width_px = 280
				self.sideWidget.setMinimumWidth(self._accordion_width_px)
				self.sideWidget.setMaximumWidth(16777215)

				leftLayout = QtWidgets.QVBoxLayout()
				leftLayout.addWidget(self.wordLabel)
				leftLayout.addWidget(self.questionLabel)
				leftLayout.addWidget(self.commentLabel)
				leftLayout.addStretch()
				self.hangmanTopLayout = QtWidgets.QVBoxLayout()
				leftLayout.addLayout(self.hangmanTopLayout)
				leftLayout.addWidget(self.teachTabWidget)
				leftLayout.addWidget(self.commentAfterAnsweringLabel)
				leftLayout.addWidget(self.nextButton)
				leftLayout.addWidget(self.progressBar)

				leftWidget = QtWidgets.QWidget()
				leftWidget.setMinimumWidth(260)
				leftWidget.setLayout(leftLayout)
				self._teachLeftWidget = leftWidget

				rightLayout = QtWidgets.QVBoxLayout()
				with contextlib.suppress(AttributeError):
					rightLayout.addWidget(self.keyboardWidget)
					rightLayout.addWidget(self.changeSettingsButton)

					rightWidget = QtWidgets.QWidget()
					rightWidget.setLayout(rightLayout)

					self.addWidget(self.sideWidget)
					self.addWidget(leftWidget)
					self.addWidget(rightWidget)

					#set stretch factor for widget indexes
					self.setStretchFactor(0, 1)
					self.setStretchFactor(1, 255)
					self.setStretchFactor(2, 1)
				QtCore.QTimer.singleShot(0, self._lockTwoAreasFixed280)

		def showEvent(self, event):
			super(TeachLessonWidget, self).showEvent(event)
			QtCore.QTimer.singleShot(0, self._lockTwoAreasFixed280)

		def _lockTwoAreasFixed280(self):
			acc_w = getattr(self, "_accordion_width_px", 280)
			side = getattr(self, "sideWidget", None)
			left = getattr(self, "_teachLeftWidget", None)
			if side is None or left is None:
				return
			kb = getattr(self, "keyboardWidget", None)
			if side.count() == 0 and kb is not None:
				if kb.parent() is not side:
					side.addWidget(kb)
				kb.show()
			rtl = self.layoutDirection() == QtCore.Qt.RightToLeft
			extra = [self.widget(i) for i in range(self.count()) if self.widget(i) not in (side, left)]
			for w in extra:
				if w is not None:
					w.hide()
			ordered = [side, left] if rtl else [left, side]
			for idx, w in enumerate(ordered):
				if self.indexOf(w) != idx:
					self.insertWidget(idx, w)
			side.setMinimumWidth(acc_w)
			side.setMaximumWidth(acc_w)
			for k in range(side.count()):
				sw = side.widget(k)
				if sw is not None:
					sw.setMinimumWidth(0)
					sw.setMaximumWidth(16777215)
					sw.show()
			side.setVisible(side.count() > 0)
			left.setMinimumWidth(260)
			left.setMaximumWidth(16777215)
			left.show()
			eff_acc = acc_w if side.isVisible() else 0
			total_w = max(self.width(), eff_acc + 260)
			left_w = max(260, total_w - eff_acc)
			sizes = [0] * self.count()
			for i in range(self.count()):
				w = self.widget(i)
				self.setCollapsible(i, False)
				h = self.handle(i)
				if h is not None:
					h.setEnabled(False)
				if w is side and side.isVisible():
					sizes[i] = acc_w
				elif w is left:
					sizes[i] = left_w
				else:
					sizes[i] = 0
			self.setSizes(sizes)
		def _lockAccordionSplitter(self):
			if hasattr(self, 'sideWidget'):
				min_w = getattr(self, '_accordion_width_px', 280)
				self.sideWidget.setMinimumWidth(min_w)
				self.sideWidget.setMaximumWidth(16777215)
			for i in range(self.count()):
				self.setCollapsible(i, False)
				handle = self.handle(i)
				if handle is not None:
					handle.setEnabled(True)

		def removeSideWidget(self, widget):
			if widget is not None:
				widget.setParent(None)

		def retranslate(self):
			self.changeSettingsButton.setText(_("Change lesson settings"))
			self.wordLabel.setText(_("Question:"))
			if hasattr(self, "nextButton"):
				self.nextButton.setText(_("Next"))

		def addSideWidget(self, widget):
			self.sideWidget.insertWidget(0, widget)
			min_w = getattr(self, '_accordion_width_px', 280)
			widget.setMinimumWidth(min_w)
			widget.setMaximumWidth(16777215)
			try:
				self.splitterMoved.disconnect(self._clampAccordionSplitter)
			except Exception:
				pass
			QtCore.QTimer.singleShot(0, self._lockTwoAreasFixed280)
		def addTopWidget(self, widget):
			if not hasattr(self, 'hangmanTopLayout'):
				return
			while self.hangmanTopLayout.count():
				item = self.hangmanTopLayout.takeAt(0)
				if item.widget():
					item.widget().setParent(None)
			widget.setMinimumHeight(140)
			widget.setMaximumHeight(155)
			widget.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
			self.hangmanTopLayout.addWidget(widget, 0, QtCore.Qt.AlignHCenter)
			widget.show()

		def removeTopWidget(self, widget):
			idx = self.hangmanTopLayout.indexOf(widget)
			if idx != -1:
				self.hangmanTopLayout.takeAt(idx)
			if widget.parent() is not None and widget.parent() != self:
				widget.setParent(None)

	class TeachWidget(QtWidgets.QStackedWidget):
		tabChanged = QtCore.pyqtSignal([object])
		lessonDone = QtCore.pyqtSignal()
		listChanged = QtCore.pyqtSignal([object])


		def __init__(self, compose, showResults, lessonTypeCreators, listModifiers, itemModifiers, settings, widgets, keyboardWidget, applicationActivityChanged, *args, **kwargs):
			super(TeachWidget, self).__init__(*args, **kwargs)

			self._compose = compose
			self._showResults = showResults
			self._lessonTypeCreators = lessonTypeCreators
			self._listModifiers = listModifiers
			self._itemModifiers = itemModifiers

			self._settings = settings
			self._applicationActivityChanged = applicationActivityChanged

			self._buildUi(keyboardWidget, widgets)
			self._connectSignals()

			self.inLesson = False

		def addSideWidget(self, widget):
			self._lessonWidget.addSideWidget(widget)

		def removeSideWidget(self, widget):
			self._lessonWidget.removeSideWidget(widget)

		def addTopWidget(self, widget):
			self._lessonWidget.addTopWidget(widget)

		def removeTopWidget(self, widget):
			self._lessonWidget.removeTopWidget(widget)

		def setTeachTypeWidgets(self, teachTypeWidgets):
			"""Should only be called one. Hope it can be refactored out
			   sometime. Should be called before startLesson() too.

			"""
			self._teachTypeWidgets = teachTypeWidgets
			for wid, module in self._teachTypeWidgets:
				self._lessonWidget.teachTabWidget.addTab(wid, module.name)

		def updateLesson(self, lesson):
			self.lesson = lesson

		def _showSettings(self):
			self.setCurrentWidget(self._settingsWidget)

		def _startLesson(self):
			items = self.lesson.list.get("items", [])
			if not items:
				QtWidgets.QMessageBox.critical(self, _("Not enough items"), _("You need to add items to your test first"))
				return
			if any(not item.get("questions") or not item.get("answers") for item in items):
				QtWidgets.QMessageBox.critical(self, _("Empty question or answer"), _("Please enter at least one question and one answer for every entry."))
				return
			self._settingsWidget.commitSelections()
			self.setCurrentWidget(self._lessonWidget)
			self._applicationActivityChanged.handle(self._activityChanged)

			path = self._settings["lessonType"]["value"]
			try:
				createLessonType = self._lessonTypeCreators[path]
			except KeyError:
				createLessonType = next(iter(self._lessonTypeCreators.values()))

			indexes = list(range(len(self.lesson.list["items"])))
			if len(self._settings["listModifiers"]["value"]) > 1:
				self._settings["listModifiers"]["value"] = [self._settings["listModifiers"]["value"][-1]]
			print("TK_LIST_MODS:", self._settings["listModifiers"]["value"], "KEYS:", list(self._listModifiers.keys()))
			for path in self._settings["listModifiers"]["value"]:
				try:
					modifyList = self._listModifiers[path]
				except KeyError:
					continue
				before_idx = list(indexes)
				indexes = modifyList(indexes, self.lesson.list)
				print("TK_IDX:", path, before_idx, "->", indexes)

			selectedItemModifiers = []
			for path in self._settings["itemModifiers"]["value"]:
				with contextlib.suppress(KeyError):
					selectedItemModifiers.append(self._itemModifiers[path])

			def modifyItem(item):
				#function that applies all item modifiers on an item and
				#returns the result at the end of the chain. Before that is
				#done, it makes a copy of the item since the item modifiers
				#may modify the item in place.
				result = item.copy()
				for modify in selectedItemModifiers:
					result = modify(result)
				return result

			self._lessonType = createLessonType(self.lesson.list, indexes, modifyItem)

			self._lessonType.newItem.handle(self._newItem)
			self._lessonType.lessonDone.handle(self.stopLesson)

			for widget, module in self._teachTypeWidgets:
				widget.updateLessonType(self._lessonType)

			self._lessonType.start()

			self.inLesson = True
			if hasattr(self._lessonWidget, 'hangmanTopLayout'):
				cur = self._lessonWidget.teachTabWidget.currentWidget()
				for i in range(self._lessonWidget.hangmanTopLayout.count()):
					w = self._lessonWidget.hangmanTopLayout.itemAt(i).widget()
					if w is not None:
						w.setVisible(cur is not None and 'hangman' in type(cur).__module__.lower())

		def _showCommentAfterAnswering(self, show):
			self._lessonWidget.commentAfterAnsweringLabel.setVisible(show)
			self._lessonWidget.nextButton.setVisible(show)
			self._lessonWidget.teachTabWidget.setVisible(not show)
			if hasattr(self._lessonWidget, 'hangmanTopLayout'):
				for i in range(self._lessonWidget.hangmanTopLayout.count()):
					w = self._lessonWidget.hangmanTopLayout.itemAt(i).widget()
					if w is not None:
						w.setVisible(not show)

		def _activityChanged(self, activity):
			if activity == "inactive":
				self._pauseStart = datetime.datetime.now()
			elif activity == "active":
				self._lessonType.addPause({
					"start": self._pauseStart,
					"end": datetime.datetime.now()
				})

		def _tellListAndLessonChange(self):
			"""Updates the GUI after some modifications have been made."""

			self.listChanged.emit(self.lesson.list)
			self.lesson.changed = True

		def _nextClicked(self):
			self._nextCallback()

		def _showAfterAnsweringCommentIfNecessary(self, nextCallback):
			"""Returns True if showing an answering comment, otherwise
			   False.

			"""
			try:
				commentAfterAnswering = self._currentItem["commentAfterAnswering"]
			except (AttributeError, KeyError):
				pass
			else:
				#next time don't show the after answering comment again.
				del self._currentItem

				self._nextCallback = nextCallback
				self._showCommentAfterAnswering(True)
				self._lessonWidget.commentAfterAnsweringLabel.setText(commentAfterAnswering)
				return True

			self._showCommentAfterAnswering(False)
			self._lessonWidget.commentAfterAnsweringLabel.clear()
			return False

		def _newItem(self, item):
			if self._showAfterAnsweringCommentIfNecessary(lambda: self._newItem(item)):
				return

			self._currentItem = item

			#update other parts of the GUI to changes made since the
			#last time _newItem was called.
			self._tellListAndLessonChange()

			self._lessonWidget.questionLabel.setText(self._compose(item["questions"]))
			try:
				self._lessonWidget.commentLabel.setText(item["comment"])
			except KeyError:
				self._lessonWidget.commentLabel.clear()
			self._updateProgress()

		def _updateProgress(self):
			items = self.lesson.list.get("items", []) if getattr(self, "lesson", None) and getattr(self.lesson, "list", None) else []
			total_entries = len(items)
			if total_entries > 0:
				test = getattr(self._lessonType, "_test", {}) or {}
				results = test.get("results", []) or []
				valid_ids = {it.get("id") for it in items if isinstance(it, dict) and "id" in it}
				answered_ids = {
					r.get("itemId")
					for r in results
					if isinstance(r, dict) and r.get("itemId") in valid_ids
				}
				if getattr(self._lessonType, "_test", {}).get("finished"):
					val = total_entries
				else:
					val = min(len(answered_ids), total_entries)
				self._lessonWidget.progressBar.setMaximum(total_entries)
				self._lessonWidget.progressBar.setValue(val)
			else:
				self._lessonWidget.progressBar.setMaximum(self._lessonType.totalItems)
				self._lessonWidget.progressBar.setValue(self._lessonType.askedItems)

		def stopLesson(self, showResults=True):
			if self._showAfterAnsweringCommentIfNecessary(lambda: self.stopLesson(showResults)):
				return

			#first update the GUI since modifications have been made.
			self._tellListAndLessonChange()

			self._applicationActivityChanged.unhandle(self._activityChanged)
			self._updateProgress()

			self._showSettings()

			tests = self.lesson.list.get("tests") or []
			if showResults and self._showResults is not None and tests:
				self._showResults(self.lesson.list, "words", tests[-1])

			self.inLesson = False

			self.lessonDone.emit()

		def retranslate(self):
			if hasattr(self, "_settingsWidget") and hasattr(self._settingsWidget, "retranslate"):
				self._settingsWidget.retranslate()
			if hasattr(self, "_lessonWidget") and hasattr(self._lessonWidget, "retranslate"):
				self._lessonWidget.retranslate()
				for widget, module in getattr(self, "_teachTypeWidgets", ()):
					tabs = self._lessonWidget.teachTabWidget
					index = tabs.indexOf(widget)
					if index >= 0:
						tabs.setTabText(index, module.name)

		def _buildUi(self, keyboardWidget, widgets):
			self._settingsWidget = TeachSettingsWidget(self._settings, widgets)
			self._lessonWidget = TeachLessonWidget(keyboardWidget)

			self.addWidget(self._settingsWidget)
			self.addWidget(self._lessonWidget)
			self._showSettings()

		def _connectSignals(self):
			#tab changed
			self._lessonWidget.teachTabWidget.currentChanged.connect(lambda i: self.tabChanged.emit(self._lessonWidget.teachTabWidget.currentWidget()))

			#start lesson button
			self._settingsWidget.startLessonButton.clicked.connect(self._startLesson)

			#change lesson settings button
			self._lessonWidget.changeSettingsButton.clicked.connect(self._showSettings)

			#next button
			self._lessonWidget.nextButton.clicked.connect(self._nextClicked)

class WordsTeacherModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(WordsTeacherModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "wordsTeacher"
		self.priorities = {
			"default": 506,
		}

		self.uses = (
			self._mm.mods(type="translator"),
			self._mm.mods(type="itemModifier"),
			self._mm.mods(type="listModifier"),
			self._mm.mods(type="resultsDialog"),
			self._mm.mods(type="settings"),
		)
		self.requires = (
			self._mm.mods(type="ui"),
			self._mm.mods(type="wordsStringComposer"),
			self._mm.mods(type="lessonType"),
			self._mm.mods(type="teachType"),
			self._mm.mods(type="settingsWidgets"),
		)
		self.filesWithTranslations = ("words.py",)

	_compose = property(lambda self: self._modules.default("active", type="wordsStringComposer").compose)

	@property
	def _showResults(self):
		with contextlib.suppress(IndexError):
			return self._modules.default("active", type="resultsDialog").showResults
		#explicit is better than implicit.
		return None

	def createWordsTeacher(self):
		lessonTypeCreators = collections.OrderedDict(
			(mod.__class__.__file__, mod.createLessonType)
			for mod in self._modules.sort("active", type="lessonType")
		)
		listModifiers = dict(
			(mod.__class__.__file__, mod.modifyList)
			for mod in self._modules.sort("active", type="listModifier")
		)
		itemModifiers = dict(
			(mod.__class__.__file__, mod.modifyItem)
			for mod in self._modules.sort("active", type="itemModifier")
		)

		keyboardWidget = self._charsKeyboard
		try:
			letterChosen = keyboardWidget.letterChosen
		except AttributeError:
			#replacement that does nothing
			letterChosen = self._modules.default(type="event").createEvent()

		tw = TeachWidget(
			self._compose,
			self._showResults,
			lessonTypeCreators,
			listModifiers,
			itemModifiers,
			self._settings,
			self._widgets,
			keyboardWidget,
			self._applicationActivityChanged
		)
		self._activeWidgets.add(weakref.ref(tw))
		self._retranslate()

		teachTypeWidgets = [
			(
				module.createWidget(tw.tabChanged, letterChosen, tw.addSideWidget, tw.removeSideWidget),
				module
			)
			for module in self._modules.sort("active", type="teachType")
			if module.dataType in ("all", "words")
		]
		tw.setTeachTypeWidgets(teachTypeWidgets)

		return tw

	@property
	def _widgets(self):
		return self._modules.default("active", type="settingsWidgets").widgets

	@property
	def _charsKeyboard(self):
		try:
			return self._modules.default(
				"active",
				type="charsKeyboard"
			).createWidget()
		except IndexError:
			return

	@property
	def _applicationActivityChanged(self):
		uiModule = set(self._mm.mods("active", type="ui")).pop()
		return uiModule.applicationActivityChanged

	def enable(self):
		global QtCore, QtGui, QtWidgets
		try:
			from PyQt5 import QtCore, QtGui, QtWidgets
		except ImportError:
			return
		installQtClasses()

		self._modules = set(self._mm.mods(type="modules")).pop()
		self._activeWidgets = set()

		try:
			registerSetting = self._modules.default(type="settings").registerSetting
		except IndexError:
			def registerSetting(name, **kwargs):
				kwargs["value"] = kwargs.pop("defaultValue")
				return kwargs

		modToOption = lambda mod: (mod.name, mod.__class__.__file__)
		lessonTypeOptions = __import__('builtins').list(map(modToOption, self._modules.sort("active", type="lessonType")))
		listModifierOptions = __import__('builtins').list(map(modToOption, self._modules.sort("active", type="listModifier")))
		itemModifierOptions = __import__('builtins').list(map(modToOption, self._modules.sort("active", type="itemModifier")))
		self._settings = {
			"lessonType": registerSetting(**{
				"internal_name": "org.openteacher.teachers.words.lessonType",
				"type": "option",
				"options": lessonTypeOptions,
				"defaultValue": lessonTypeOptions[0][1] if len(lessonTypeOptions) > 0 else None,
			}),
			"listModifiers": registerSetting(**{
				"internal_name": "org.openteacher.teachers.words.listModifiers",
				"type": "multiOption",
				"options": listModifierOptions,
				"defaultValue": listModifierOptions[0][1] if len(listModifierOptions) > 0 else None,
			}),
			"itemModifiers": registerSetting(**{
				"internal_name": "org.openteacher.teachers.words.itemModifiers",
				"type": "multiOption",
				"options": itemModifierOptions,
				"defaultValue": itemModifierOptions[0][1] if len(itemModifierOptions) > 0 else None,
			}),
#FIXME: make this actually work... :S
#			"dontShowAgain": registerSetting(**{
#				"internal_name": "org.openteacher.teachers.words.dontShowAgain",
#				"type": "boolean",
#				"defaultValue": False,
#			}),
		}

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChangeDone.handle(self._retranslate)
		self._retranslate()

		self.active = True

	def _retranslate(self):
		#Translations
		global _
		global ngettext

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda a, b, n: a if n == 1 else b
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)

		if hasattr(self, "_modules") and hasattr(self, "_settings"):
			for k, t in [("lessonType", "lessonType"), ("listModifiers", "listModifier"), ("itemModifiers", "itemModifier")]:
				if k in self._settings:
					self._settings[k]["options"] = [(m.name, m.__class__.__file__) for m in self._modules.sort("active", type=t)]

		self._settings["lessonType"]["name"] = _("Lesson type")
		self._settings["listModifiers"]["name"] = _("List entry order")
		self._settings["itemModifiers"]["name"] = ""
#		self._settings["dontShowAgain"]["name"] = _("Don't show this screen again when I start a lesson.")

		for setting in self._settings.values():
			setting.update({
				"category": _("Lesson"),
				"subcategory": "Lesson settings"
			})

		for widget in self._activeWidgets:
			r = widget()
			if r is not None:
				r.retranslate()

	def disable(self):
		self.active = False

		del self._modules
		del self._activeWidgets
		del self._settings

def init(moduleManager):
	return WordsTeacherModule(moduleManager)
