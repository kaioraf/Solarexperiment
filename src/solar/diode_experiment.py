import numpy as np
import pyvisa


from solar.arduino_device import list_resources, ArduinoVISADevice


class DiodeExperiment:
    """
    Class to handle the scanning of the LED, stores relevant variables to be analysed later
    """
    def __init__(self, port):
        self.device = ArduinoVISADevice(port=port)
        self.identification = self.device.get_identification()
    
    def set_params(self, voltage_counts, measure_counts, u_max=1.95, u_min=1.65, conductivity=1/4.7):
        self.conductivity = conductivity

        self.voltage_counts = voltage_counts
        self.measure_counts = measure_counts
        self.u_max = u_max
        self.u_min = u_min
        self.step = (self.u_max - self.u_min) / (self.voltage_counts - 1)
        self.voltage_range = list(np.arange(u_min, self.u_max + self.step, step=self.step))
        assert len(self.voltage_range) == self.voltage_counts

        self.c1_u_avg = np.zeros(self.voltage_counts)
        self.c1_u_std = np.zeros(self.voltage_counts)
        self.c2_u_avg = np.zeros(self.voltage_counts)
        self.c2_u_std = np.zeros(self.voltage_counts)

    def scan(self, log_results=False):
        """Performs the experiment, running through the voltage_range and repeating each measurement measure_counts times.

        Args:
            log_results (bool, optional): Decide whether to print each averaged voltage. Defaults to False.
        """
        try:
            for i, voltage in enumerate(self.voltage_range):
                c1_measurements = []
                c2_measurements = []
                
                #average N measrements for the total U and the U over the resistor
                for N in range(self.measure_counts):
                    self.device.set_output_voltage(voltage)
                    channel_1_measurement = self.device.get_input_voltage(channel=1)
                    channel_2_measurement = self.device.get_input_voltage(channel=2)
                    c1_measurements.append(channel_1_measurement)
                    c2_measurements.append(channel_2_measurement)

                self.c1_u_avg[i] = sum(c1_measurements)/ self.measure_counts
                self.c1_u_std[i] = np.std(c1_measurements, mean=self.c1_u_avg[i])

                self.c2_u_avg[i] = sum(c2_measurements) / self.measure_counts
                self.c2_u_std[i] = np.std(c2_measurements, mean=self.c2_u_avg[i])
                if log_results:
                    print(f"Input voltage: {voltage}, Averaged voltage: {self.c1_u_avg[i]} ± {self.c1_u_std[i] / np.sqrt(self.measure_counts)}")
        finally:
            #Turn off in case something crashes
            self.device.set_output_value(0)
        
    def calc(self):
        """Calculates the current with errrors through the resistor and led, and gets the errror on the voltages earlier obtained
        """
        #v=ir i=v/r -> c2avg curr/resistor ohms
        self.resistor_current = self.c2_u_avg * self.conductivity        #calculate current through the resistor
        self.resistor_current_std = self.c2_u_std * self.conductivity    #propagation of errors
        # I_l = I + I_0(e)
        I_0 = 5e-3
        n = 12
        e = 1.602e-19
        U = self.c2_u_avg
        k = 1.381e-23 
        t = 293
        self.led_current = self.resistor_current + I_0 * (np.exp((n * e * U)/(n * k * t)) - 1)  
        print(self.led_current)                          #the current is the same through the led as through the resistor
        self.led_current_std = self.resistor_current_std


        
        sqrt_N = np.sqrt(self.measure_counts)                                  #from std deviation to error on the average
        self.led_current_err = self.led_current_std / sqrt_N     
        self.resistor_current_err = self.resistor_current_std / sqrt_N     
        self.c1_u_err = self.c1_u_std / sqrt_N
        self.c2_u_err = self.c2_u_std / sqrt_N