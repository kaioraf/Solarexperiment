import csv
import sys
import warnings

import numpy as np
import pyqtgraph as pg
from PySide6 import QtWidgets
from PySide6.QtCore import Slot
from solar.gui.connect import ResourceManager

"""Program for a gui for the pythondaq experiment

"""

warnings.filterwarnings("ignore", category=UserWarning)

# PyQtGraph global options
pg.setConfigOption("background", "w")
pg.setConfigOption("foreground", "k")


class PrettySpinbox(QtWidgets.QGroupBox):
    """Class to standardize the spinboxes in the input tab
    """
    def __init__(self):
        super().__init__()

        vbox = QtWidgets.QVBoxLayout()
        self.label = QtWidgets.QLabel()
        self.input = QtWidgets.QSpinBox()
        vbox.addWidget(self.label)
        vbox.addWidget(self.input)
        self.setLayout(vbox) 
    
    def value(self):
        return self.input.value()

class InputTab(QtWidgets.QGroupBox):
    """Tab to handle input and scanning
    """
    def __init__(self, resource_manager):
        super().__init__()
        vbox = QtWidgets.QVBoxLayout()
        self.resource_manager = resource_manager

        self.voltages_group = PrettySpinbox()
        self.repeats_group = PrettySpinbox()
        self.min = QtWidgets.QDoubleSpinBox()
        self.max = QtWidgets.QDoubleSpinBox()
        self.scan_button = QtWidgets.QPushButton()
        self.label = QtWidgets.QLabel()

        vbox.addWidget(self.voltages_group)
        vbox.addWidget(self.repeats_group)
        vbox.addWidget(self.min)
        vbox.addWidget(self.max)
        vbox.addWidget(self.scan_button)
        vbox.addWidget(self.label)

        self.setLayout(vbox)    

        self.fill_content()
    
    def fill_content(self):
        self.voltages_group.label.setText("Number of measured voltages")
        self.voltages_group.input.setRange(2,1024)
        self.voltages_group.input.setValue(331)
        self.repeats_group.label.setText("Number of repeats per voltage")
        self.repeats_group.input.setRange(1,50)
        self.repeats_group.input.setValue(10)
        self.scan_button.setText("Scan")

        self.scan_button.clicked.connect(self.scan)

    @Slot()
    def scan(self):
        """Initialize the scan
        """
        voltage_counts = self.voltages_group.value()
        measure_counts = self.repeats_group.value()
        if self.resource_manager.is_connected:
            self.resource_manager.model.set_params(voltage_counts, measure_counts, self.max.value(), self.min.value())
            self.resource_manager.scan()
        else:
            self.label.setText("Please connect an Arduino PyVISA device!")
 
class ConnectionTab(QtWidgets.QGroupBox):
    """Tab to connect to the arduino, has a dropdown menu whch connects to the backend thread
    """
    def __init__(self, resource_manager):
        super().__init__()
        self.resource_manager = resource_manager
        self.resources = ()
        self.create_connection_tab()
        self.fill_content()
    
    def create_connection_tab(self):
        self.connect_vbox = QtWidgets.QVBoxLayout()

        self.port_selection = QtWidgets.QComboBox()
        self.connect_vbox.addWidget(self.port_selection)

        self.connect_button = QtWidgets.QPushButton()
        self.connect_vbox.addWidget(self.connect_button)

        self.is_connected_label = QtWidgets.QLabel()
        self.connect_vbox.addWidget(self.is_connected_label)

        self.setLayout(self.connect_vbox)

        self.connect_button.clicked.connect(self.connect_button_clicked)

    def connect_button_clicked(self):
        port = self.port_selection.currentText()
        is_connected = self.resource_manager.connect(port)
        if (is_connected):
            self.is_connected_label.setText("Connection Established!")
        else:
            self.is_connected_label.setText("Invalid resource!")  
        
    def fill_content(self):        
        self.connect_button.setText("Connect")
        self.is_connected_label.setText("Please connect an Arduino PyVisa device.")
    
    @Slot(tuple)
    def update_resources(self, resources):
        """Called from the background thread
        """
        if self.resources != resources:
            self.resources = resources 
            self.port_selection.clear()
            self.port_selection.addItems(resources)

class TabWidget(QtWidgets.QGroupBox):
    def __init__(self, resource_manager):
        super().__init__()

        tab_widget = QtWidgets.QTabWidget()
        
        self.connection_tab = ConnectionTab(resource_manager)
        tab_widget.addTab(self.connection_tab, "Connection")

        self.input_tab = InputTab(resource_manager)
        tab_widget.addTab(self.input_tab, "Input")


        main_layout = QtWidgets.QVBoxLayout()
        main_layout.addWidget(tab_widget)
        self.setLayout(main_layout)
               
class PlotWidget(QtWidgets.QTabWidget):
    """Widget with plotting functions and csv saving and loading
    """
    def __init__(self, resource_manager):
        super().__init__()

        self.resource_manager = resource_manager

        plot_widget = QtWidgets.QGroupBox()
        plot_vbox = QtWidgets.QVBoxLayout()
        plot_widget.setLayout(plot_vbox)

        debug_widget = QtWidgets.QGroupBox()
        debug_vbox = QtWidgets.QVBoxLayout()
        debug_widget.setLayout(debug_vbox)

        p_r_widget = QtWidgets.QGroupBox()
        p_r_vbox = QtWidgets.QVBoxLayout()
        p_r_widget.setLayout(p_r_vbox)

        self.addTab(plot_widget, "I-U")
        self.addTab(debug_widget, "U-U_input plot")
        self.addTab(p_r_widget, "Power-resistance plot")
        
        self.debug_widget = pg.PlotWidget()
        self.plot_widget = pg.PlotWidget()
        self.p_r_plot_widget = pg.PlotWidget()
        self.plot_button = QtWidgets.QPushButton()
        self.reset_button_1 = QtWidgets.QPushButton()
        self.reset_button_2 = QtWidgets.QPushButton()
        self.reset_button_3 = QtWidgets.QPushButton()
        self.save_button = QtWidgets.QPushButton()
        self.save_button.setEnabled(False)

        plot_vbox.addWidget(self.reset_button_1)
        plot_vbox.addWidget(self.plot_widget)
        plot_vbox.addWidget(self.plot_button)
        plot_vbox.addWidget(self.save_button)

        debug_vbox.addWidget(self.reset_button_2)
        debug_vbox.addWidget(self.debug_widget)

        p_r_vbox.addWidget(self.reset_button_3)
        p_r_vbox.addWidget(self.p_r_plot_widget)

        self.plot_button.clicked.connect(self.plot_from_csv)
        self.save_button.clicked.connect(self.write_csv)
        self.reset_button_1.clicked.connect(self.reset_plot)
        self.reset_button_2.clicked.connect(self.reset_plot)

        self.fill_content()
        
    def fill_content(self):
        self.save_button.setText("Save output to CSV")
        self.plot_button.setText("Plot from CSV File")
        self.reset_button_1.setText("Reset Plots")
        self.reset_button_2.setText("Reset Plots")
        self.reset_button_3.setText("Reset Plots")

    @Slot()
    def write_csv(self):
        filename, _ = QtWidgets.QFileDialog.getSaveFileName(filter="CSV files (*.csv)")
        print(filename, _)
        if filename is not None:
            u_avg = self.resource_manager.model.c1_u_avg
            u_err = self.resource_manager.model.c1_u_err
            led_current = self.resource_manager.model.led_current
            led_current_err = self.resource_manager.model.led_current_err
            voltage_counts = self.resource_manager.model.voltage_counts

            with open(filename, "w", newline="") as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['Voltage (V)', 'Voltage Error (V)', 'Current (A)', 'Current Error (A)'])
                for i in range(voltage_counts):
                    writer.writerow([u_avg[i], u_err[i], led_current[i], led_current_err[i]])
            self.label.setText("Measurement outputs saved to measurements.csv")

    @Slot()
    def reset_plot(self):
        self.plot_widget.clear()
        self.debug_widget.clear()
        self.p_r_plot_widget.clear()

    @Slot()
    def plot_from_model(self):
        self.save_button.setEnabled(True)

        c1_u_avg = self.resource_manager.model.c1_u_avg
        c1_u_err = self.resource_manager.model.c1_u_err
        led_current = self.resource_manager.model.resistor_current
        led_current_err = self.resource_manager.model.resistor_current_err
        device_id = self.resource_manager.device_id
        voltage_range = self.resource_manager.model.voltage_range
        c2_u_avg = self.resource_manager.model.c2_u_avg
        c2_u_err = self.resource_manager.model.c2_u_err
        
        self.plot(c1_u_avg * 3, c1_u_err * 3, led_current, led_current_err, device_id)
        self.debug_plot(voltage_range, c1_u_avg, c1_u_err, c2_u_avg, c2_u_err)

        self.P_R_plot(c1_u_avg * 3, c1_u_err *3, led_current, led_current_err)

    @Slot()
    def plot_from_csv(self):
        filename, _ = QtWidgets.QFileDialog.getOpenFileName(filter="CSV files (*.csv)")
        if filename == '':
            return
        u_avg = []
        u_err = []
        led_current = []
        led_current_err = []
        with open(filename, 'r') as csv:
            for i, row in enumerate(csv):
                if i == 0:
                    pass
                else:
                    split = row.split(',')
                    u_avg.append(float(split[0]))
                    u_err.append(float(split[1]))
                    led_current.append(float(split[2]))
                    led_current_err.append(float(split[3]))

        u_avg = np.array(u_avg)
        u_err = np.array(u_err)
        led_current = np.array(led_current)
        led_current_err = np.array(led_current_err)
        self.plot(u_avg, u_err, led_current, led_current_err, filename)

    def plot(self, u_avg, u_err, led_current, led_current_err, name):
        color = tuple(255 * np.random.rand(3))
        print(color)
        self.plot_widget.plot(u_avg, led_current, symbol='o', pen=None, symbolSize=5, symbolBrush=color, symbolPen='w', name=name)
        self.plot_widget.addItem(pg.ErrorBarItem(x=u_avg, y=led_current, width=u_err, height=led_current_err, symbolBrush=color))
        self.plot_widget.setLabel("left", "Current [A]")
        self.plot_widget.setLabel("bottom", "$U_{pv}$ [V]")
        self.plot_widget.addLegend()
    
    def debug_plot(self, voltage_range, c1_u_avg, c1_u_err, c2_u_avg, c2_u_err):
        self.debug_widget.plot(voltage_range, c1_u_avg, symbol='o', pen=None, symbolSize=5, symbolBrush=(255,0,0), symbolPen='w', name="Channel 1 voltage")
        self.debug_widget.plot(voltage_range, c2_u_avg, symbol='o', pen=None, symbolSize=5, symbolBrush=(0,0,255), symbolPen='w', name="Channel 2 voltage")
        self.debug_widget.setLabel("bottom", "Input Voltage [V]")
        self.debug_widget.setLabel("left", "Measured Voltage [V]")
        self.debug_widget.addLegend()

    def P_R_plot(self,u_avg, u_err, current_avg, current_err):
        P = u_avg * current_avg
        R = u_avg / current_avg
        self.p_r_plot_widget.plot(R, P, symbol='o', pen=None, symbolSize=5, symbolBrush=(255,0,0), symbolPen='w', name="P-R plot")
        self.p_r_plot_widget.setLabel("left", "P [W]")
        self.p_r_plot_widget.setLabel("bottom", "R (Ohms)")




class UserInterface(QtWidgets.QMainWindow):
    """Main window UI
    """
    def __init__(self):
        super().__init__()
        #each widget has a resource manager in order to connect with the model 
        self.resource_manager = ResourceManager(parent=self)
        self.central_widget = QtWidgets.QWidget()
        self.setCentralWidget(self.central_widget)
        self.create_layout()
        self.setWindowTitle("Pythondaq")

    def closeEvent(self, event):
        self.resource_manager.stop_threads()

    def create_layout(self):
        self.hbox = QtWidgets.QHBoxLayout()
        self.central_widget.setLayout(self.hbox)

        self.tab_widget = TabWidget(self.resource_manager)
        self.hbox.addWidget(self.tab_widget,1)

        self.plot_widget = PlotWidget(self.resource_manager)
        self.hbox.addWidget(self.plot_widget,4)

    @Slot(tuple)
    def add_resources(self, resources):
        self.tab_widget.connection_tab.update_resources(resources)


def main():
    app = QtWidgets.QApplication(sys.argv)
    ui = UserInterface()
    ui.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()  