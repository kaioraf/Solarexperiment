import csv
import sys

import matplotlib.pyplot as plt
from pythondaq.diode_experiment import *

#run arduino_device.py to get a list of the available ports and change the following
PORT = "ASRL/dev/ttyACM0::INSTR"

def write_csv(led_U_avg, led_U_err, led_current, led_current_err, voltage_counts):
    """Write measurement results to an output csv file

    Args:
        led_U_avg (np.ndarray): averaged list of voltages over the led
        led_U_err (np.ndarray): error on the voltage array
        led_current (np.ndarray): list of currents through the led
        led_current_err (np.ndarray): error on the currents
        voltage_counts (int): amount of voltages measured
    """
    #Write the U-I graph results to a csv file
    with open("measurements.csv", "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Voltage (V)', 'Voltage Error (V)', 'Current (A)', 'Current Error (A)'])
        for i in range(voltage_counts):
            writer.writerow([led_U_avg[i], led_U_err[i], led_current[i], led_current_err[i]])
    print("Measurement outputs saved to measurements.csv")

def test_plot(voltage_range, led_U_avg, led_U_err, resistor_U_avg, resistor_U_err):
    """Graph a plot to verify the device is working correctly, comparing input voltage to measured voltage

    Args:
        voltage_range (array): array of the measured voltages
        led_U_avg (np.ndarray): averaged list of voltages
        led_U_err (np.ndarray): error on the voltage array
        resistor_U_avg (np.ndarray): averaged list of voltages over resistor
        resistor_U_err (np.ndarray): error on the resistor voltages
    """
    plt.title(label="Input voltage vs Measured voltage")
    plt.ylabel("Measured voltage (V)")
    plt.xlabel("Input voltage (V)")
    plt.errorbar(voltage_range, led_U_avg, yerr=led_U_err, fmt='.', label='Voltage over LED')
    plt.errorbar(voltage_range, resistor_U_avg, yerr=resistor_U_err, fmt='.', label='Voltage over resistor')
    plt.legend()
    plt.show()

def plot(led_U_avg, led_current, led_current_err, led_U_err):
    """Graph a plot of the I-U characteristic of the LED

    Args:
        led_U_avg (np.ndarray): averaged list of voltages
        led_U_err (np.ndarray): error on the voltage array
        led_current (np.ndarray): list of currents through the led
        led_current_err (np.ndarray): error on the currents
    """
    #graph the U-I figure
    plt.errorbar(led_U_avg, led_current, yerr=led_current_err, xerr=led_U_err, fmt='.')
    plt.title(label = "I-U curve of an LED")
    plt.xlabel(xlabel = "Voltage (V)")
    plt.ylabel(ylabel = "Current (A)")
    plt.show()

def main():
    """Run the experiment, asking user input for the measured voltages and repeats
    """
    # get available ports
    print(list_resources())
    try:
        voltage_counts = int(input("How many voltages between 0 and 3.3 do you want to check? (Min 2, Max 1024)"))
        measure_counts = int(input("How many repeats per voltage?"))
        port = str(input("What port to scan on?"))
        assert voltage_counts >= 2
        assert measure_counts >= 1
        model = DiodeExperiment(port)
        model.set_params(voltage_counts, measure_counts)
        model.scan(log_results=True)
        model.calc()
    except(AssertionError):
        print("Voltage counts must be at least 2 and measure counts must be positive!")
        sys.exit()

    plot(model.led_U_avg, model.led_current, model.led_current_err, model.led_U_err)
    test_plot(model.voltage_range, model.led_U_avg, model.led_U_err, model.resistor_U_avg, model.resistor_U_err)
    write_csv(model.led_U_avg, model.led_U_err, model.led_current, model.led_current_err, model.voltage_counts)

    
if __name__ == '__main__': main()
