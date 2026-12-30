# -*- coding: utf-8 -*-

"""
Tests for the time series trace settings.

Copyright (c) 2026, the qudi developers. See the AUTHORS.md file at the top-level directory of this
distribution and on <https://github.com/Ulm-IQO/qudi-iqo-modules/>

This file is part of qudi.

Qudi is free software: you can redistribute it and/or modify it under the terms of
the GNU Lesser General Public License as published by the Free Software Foundation,
either version 3 of the License, or (at your option) any later version.

Qudi is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY;
without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
See the GNU Lesser General Public License for more details.

You should have received a copy of the GNU Lesser General Public License along with qudi.
If not, see <https://www.gnu.org/licenses/>.
"""

import pytest
from PySide6 import QtCore, QtGui, QtTest

from qudi.gui.time_series.main_window import TraceSettingsDockWidget


@pytest.mark.parametrize('field', [
    'trace_length_spinbox', 'data_rate_spinbox', 'oversampling_spinbox', 'moving_average_spinbox'
])
@pytest.mark.parametrize('edited', [False, True])
def test_trace_settings_window_deactivation(qt_app, field, edited):
    dock = TraceSettingsDockWidget()
    spinbox = getattr(dock, field)
    finished = QtTest.QSignalSpy(spinbox.editingFinished)

    def lose_focus(reason):
        event = QtGui.QFocusEvent(QtCore.QEvent.Type.FocusOut, reason)
        qt_app.sendEvent(spinbox, event)

    if edited:
        spinbox.selectAll()
        QtTest.QTest.keyClicks(spinbox, '7')
    expected = 7 if edited else spinbox.value()
    lose_focus(QtCore.Qt.FocusReason.ActiveWindowFocusReason)
    assert finished.count() == 0

    assert spinbox.isEnabled()
    assert spinbox.value() == expected
    lose_focus(QtCore.Qt.FocusReason.TabFocusReason)
    assert finished.count() == 1
    assert spinbox.value() == expected
