import csv
import sys
import click
import warnings

import matplotlib.pyplot as plt

from pythondaq.diode_experiment import *


warnings.filterwarnings("ignore", category=UserWarning)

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

@click.group()
def cli():
    """CLI for an Arduino pyVISA experiment to get the Current-Voltage graph of an LED.
    """
    pass

@cli.command()
@click.argument("port", required=True, help="Given port")
@click.option("-n", default=331, type=int, help="Number of measurements (Min 2, Max 1024)")
@click.option("-r", "--repeats", default=10, type=int, help="Number of repeats per voltage (Min 2)")
@click.option("-l", "--log-results", is_flag=True, default=False, help="Decide whether or not to log the results")
@click.option("-s", '--save-csv', is_flag=True, default=False, help="Decide whether or not to log the outputs to a csv file")
@click.option("-g", "--graph/--no-graph", default=True, help="Decide whether or not to show the main graph")
@click.option("--debug-graph/--no-debug-graph", default=False, help="Decide whether or not to show the debug graph")
def scan(port, n, repeats, log_results, save_csv, graph, debug_graph):
    """Run the led experiment on the given PORT. Use 'diode list' to obtain the correct PORT, for example "ASRL/dev/ttyACM0::INSTR"
    """
    try:
        assert n >= 2
        assert repeats >= 1
        model = DiodeExperiment(port)
        model.set_params(n, repeats)
        model.scan(log_results=log_results)
        model.calc()
    except(AssertionError):
        print("Voltage counts must be at least 2 and measure counts must be positive!")
        sys.exit()    

    if graph:
        plot(model.led_U_avg, model.led_current, model.led_current_err, model.led_U_err)
    if debug_graph:
        test_plot(model.voltage_range, model.led_U_avg, model.led_U_err, model.resistor_U_avg, model.resistor_U_err)
    if save_csv:
        write_csv(model.led_U_avg, model.led_U_err, model.led_current, model.led_current_err, model.voltage_counts)

@cli.command()
def list():
    """List the available ports in order to find the arduino pyVISA.
    """
    l = list_resources()
    for i in l:
        print(i, end='\n')  

@cli.command()
@click.argument("port", required=True, help="Given port")
def info(port):
    """Print the info for the arduino at the given port
    """
    device = ArduinoVISADevice(port)
    print(device.get_identification())


