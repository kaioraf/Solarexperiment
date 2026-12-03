from PySide6.QtCore import QObject, QThread, Signal, Slot
from pythondaq.diode_experiment import DiodeExperiment, list_resources

"""Resource manager class layer to connect with the model and multithreading utilities for the gui
"""

class ResourceManager:
    """connection layer to the model (Diodeexperiment)
    """
    def __init__(self, parent=None):
        super().__init__()
        self.parent = parent
        self.is_connected = False
        self.start_list_thread()

    def start_list_thread(self):
        """Thread to continually list the available resources
        """
        self.lister_thread = ResourceListerThread(self)
        self.lister_thread.start()

    def stop_threads(self):
        self.lister_thread.stop()
    
    @Slot(tuple)
    def scan(self):
        """Starts the thread to scan in the background
        """
        self.scan_thread = ScanThread(self, self.model)
        self.scan_thread.start()
        

    @Slot()
    def connect(self, port):
        """Connect to the device at the given port

        Args:
            port (str): port to connect to 

        Returns:
            Bool: Success or not
        """
        try:
            self.model = DiodeExperiment(port)
        except(AttributeError):
            self.is_connected = False
            return False
        except Exception as e:
            self.is_connected = False
            return False
        else:
            self.is_connected = True
            self.device_id = port
            return True

    @Slot(tuple)
    def add_resources(self, resources):
        """signal to send to the UI to update the resources in the dropdown

        Args:
            resources (Tuple): list of resources to display
        """
        self.parent.add_resources(resources)
    
class ScanThread(QThread):
    """Thread for scanning the diode experiment
    """
    def __init__(self, parent=None, model=None):
        super().__init__()
        self.parent = parent
        self.signal = TupleSignal()
        self.signal.signal_tuple.connect(parent.add_resources)
        self.model = model

    def stop(self):
        self.quit()

    def run(self):
        self.model.scan(log_results=True)
        self.model.calc()
        plot_signal = BoolSignal()
        plot_signal.signal_bool.connect(self.parent.parent.plot_widget.plot_from_model)
        plot_signal.signal_bool.emit(True)
        self.stop()

class ResourceListerThread(QThread):
    """thread to list resources in the background
    """
    def __init__(self, parent=None):
        super().__init__()
        self.signal = TupleSignal()
        self.signal.signal_tuple.connect(parent.add_resources)
        self.running = True

    def stop(self):
        self.running = False
        self.quit()
        self.wait()

    def run(self):
        while self.running:
            resources = list_resources()
            self.signal.signal_tuple.emit(resources)

#signal to use in threads
class TupleSignal(QObject):
    """helper class to encapsulate a signal
    """
    signal_tuple = Signal(tuple)

class BoolSignal(QObject):
    """helper class to encapsulate a signal
    """
    signal_bool = Signal(bool)

            