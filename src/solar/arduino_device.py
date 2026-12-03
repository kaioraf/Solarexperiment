try:
      from nsp2visasim import sim_pyvisa as pyvisa
except ModuleNotFoundError:
      import pyvisa
      

def list_resources():
    """Return the currently available pyvisa resources

    Returns:
        tuple: list of ports
    """
    rm = pyvisa.ResourceManager("@py")
    ports = rm.list_resources()
    return ports

class ArduinoVISADevice:
    """class to handle communication with the arduinoVISA device
    """
    def __init__ (self, port):
        self.signal_to_U = 3.3/1023
        rm = pyvisa.ResourceManager("@py")
        self.device = rm.open_resource(port, read_termination="\r\n", write_termination="\n")
    
    def __del__(self):
        self.device.close()

    def get_identification(self):
        """Returns the identifier string of the connected device

        Returns:
            string: identifier
        """
        self.identification = self.device.query("*IDN?")
        return self.identification

    def set_output_value(self, value):
        """Set the output value of the LED on the connected device

        Args:
            value (int): value to send out

        Returns:
            int: new value of the circuit
        """
        value = int(value)
        self.device.query(f"OUT:CH0 {value}")
        return value

    def set_output_voltage(self, voltage):
        """Convert input voltage into output value

        Args:
            voltage (float): Voltage to send out

        Returns:
            float: New voltage of the circuit
        """
        return self.set_output_value(voltage / self.signal_to_U)

    def get_output_value(self):
        """return output value on the arduino

        Returns:
            float: value
        """
        return float(self.device.query("OUT:CH0?"))

    def get_output_voltage(self):
        """convert the get_output_value to a voltage

        Returns:
            float: output voltage
        """
        return self.get_output_value() * self.signal_to_U
    
    def get_input_value(self, channel):
        """query the current input value at a channel

        Args:
            channel (int): selected channel to query

        Returns:
            float: value of the voltmeter at the channel
        """
        channel = int(channel)
        return float(self.device.query(f"MEAS:CH{channel}?"))

    def get_input_voltage(self, channel):
        """convert get_input_value to a voltage

        Args:
            channel (int): selected channel to query

        Returns:
            float: voltage of the voltmeter at the channel
        """
        return self.get_input_value(channel) * self.signal_to_U


if __name__ == '__main__':
    # get available ports
    print(list_resources())
