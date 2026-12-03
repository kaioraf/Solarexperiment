import numpy as np
import pyvisa


from pythondaq.arduino_device import list_resources, ArduinoVISADevice


class DiodeExperiment:
    """
    Class to handle the scanning of the LED, stores relevant variables to be analysed later
    """
    def __init__(self, port):
        self.device = ArduinoVISADevice(port=port)
        self.identification = self.device.get_identification()
    
    def set_params(self, voltage_counts, measure_counts, u_max=3.3, conductivity=1/220):
        self.conductivity = conductivity

        self.voltage_counts = voltage_counts
        self.measure_counts = measure_counts
        self.u_max = u_max
        self.step = self.u_max / (self.voltage_counts - 1)
        self.voltage_range = list(np.arange(0, self.u_max + self.step, step=self.step))
        assert len(self.voltage_range) == self.voltage_counts

        self.led_U_avg = np.zeros(self.voltage_counts)
        self.led_U_std = np.zeros(self.voltage_counts)
        self.resistor_U_avg = np.zeros(self.voltage_counts)
        self.resistor_U_std = np.zeros(self.voltage_counts)

    def scan(self, log_results=False):
        """Performs the experiment, running through the voltage_range and repeating each measurement measure_counts times.

        Args:
            log_results (bool, optional): Decide whether to print each averaged voltage. Defaults to False.
        """
        try:
            for i, voltage in enumerate(self.voltage_range):
                led_U_measurements = []
                resistor_U_measurements = []
                
                #average N measrements for the total U and the U over the resistor
                for N in range(self.measure_counts):
                    self.device.set_output_voltage(voltage)
                    total_U_measurement = self.device.get_input_voltage(channel=1)
                    resistor_U_measurement = self.device.get_input_voltage(channel=2)
                    resistor_U_measurements.append(resistor_U_measurement)

                    #the voltage over the led is the difference between the total voltage and the voltage over the resistor
                    led_U_measurements.append(total_U_measurement - resistor_U_measurement)

                self.led_U_avg[i] = sum(led_U_measurements)/ self.measure_counts
                self.led_U_std[i] = np.std(led_U_measurements, mean=self.led_U_avg[i])

                self.resistor_U_avg[i] = sum(resistor_U_measurements) / self.measure_counts
                self.resistor_U_std[i] = np.std(resistor_U_measurements, mean=self.resistor_U_avg[i])
                if log_results:
                    print(f"Input voltage: {voltage}, Averaged voltage: {self.led_U_avg[i]} ± {self.led_U_std[i] / np.sqrt(self.measure_counts)}")
        finally:
            #Turn off in case something crashes
            self.device.set_output_value(0)
        
    def calc(self):
        """Calculates the current with errrors through the resistor and led, and gets the errror on the voltages earlier obtained
        """
        self.resistor_current = self.resistor_U_avg * self.conductivity        #calculate current through the resistor
        self.resistor_current_std = self.resistor_U_std * self.conductivity    #propagation of errors
        self.led_current = self.resistor_current                               #the current is the same through the led as through the resistor
        self.led_current_std = self.resistor_current_std

        sqrt_N = np.sqrt(self.measure_counts)                                  #from std deviation to error on the average
        self.led_current_err = self.led_current_std / sqrt_N                          
        self.led_U_err = self.led_U_std / sqrt_N
        self.resistor_U_err = self.resistor_U_std / sqrt_N