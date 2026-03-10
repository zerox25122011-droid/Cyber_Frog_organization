import os
import time
import random
import subprocess
import ipaddress
 
def get_network_interface():
    try:
        output = subprocess.check_output(["ip", "link", "show"], universal_newlines=True)
        interfaces = [line.split(": ")[1] for line in output.splitlines() if "state UP" in line and "lo" not in line and "docker" not in line and "virbr" not in line]
        if interfaces:
            return interfaces[0]
        else:
            raise Exception("No active network interface found.")
    except subprocess.CalledProcessError as e:
        raise Exception(f"Error getting network interfaces: {e}")
 
def get_current_ip(interface):
    try:
        output = subprocess.check_output(["ip", "addr", "show", interface], universal_newlines=True)
        for line in output.splitlines():
            if "inet " in line and "scope global" in line:
                return line.split("/")[0].split()[1]
        return None
    except subprocess.CalledProcessError as e:
        raise Exception(f"Error getting current IP address: {e}")
 
def get_gateway():
    try:
        output = subprocess.check_output(["ip", "route"], universal_newlines=True)
        for line in output.splitlines():
            if "default via" in line:
                return line.split()[2]
        return None
    except subprocess.CalledProcessError as e:
        raise Exception(f"Error getting gateway: {e}")
 
def get_network_range_and_mask(interface):
    try:
        output = subprocess.check_output(["ip", "addr", "show", interface], universal_newlines=True)
        for line in output.splitlines():
            if "inet " in line and "scope global" in line:
                ip, mask = line.split("/")
                ip = ip.split()[1]
                mask = int(mask)
                return ipaddress.IPv4Network(f"{ip}/{mask}", strict=False)
        return None
    except subprocess.CalledProcessError as e:
        raise Exception(f"Error getting network range and mask: {e}")
 
def is_ip_available(interface, new_ip):
    try:
        # Check if the IP is within the network range
        network = get_network_range_and_mask(interface)
        if network and ipaddress.IPv4Address(new_ip) in network:
            return True
        return False
    except subprocess.CalledProcessError:
        return True
 
def add_new_ip(interface, new_ip, mask):
    try:
        subprocess.check_call(["sudo", "ip", "addr", "add", f"{new_ip}/{mask}", "dev", interface])
    except subprocess.CalledProcessError as e:
        raise Exception(f"Error adding new IP address: {e}")
 
def remove_old_ip(interface, old_ip, mask):
    try:
        subprocess.check_call(["sudo", "ip", "addr", "del", f"{old_ip}/{mask}", "dev", interface])
    except subprocess.CalledProcessError as e:
        raise Exception(f"Error removing old IP address: {e}")
 
def set_default_route(interface, gateway):
    try:
        subprocess.check_call(["sudo", "ip", "route", "add", "default", "via", gateway, "dev", interface])
    except subprocess.CalledProcessError as e:
        if "File exists" in str(e):
            print("Default route already exists.")
        else:
            raise Exception(f"Error setting default route: {e}")
 
if __name__ == "__main__":
    interface = get_network_interface()
    print(f"Using network interface: {interface}")
 
    while True:
        try:
            current_ip = get_current_ip(interface)
            gateway = get_gateway()
            if not gateway:
                raise Exception("Gateway not found.")
 
            network = get_network_range_and_mask(interface)
            if not network:
                raise Exception("Network range not found.")
 
            new_ip = str(random.choice(list(network.hosts())))
            add_new_ip(interface, new_ip, network.prefixlen)
            set_default_route(interface, gateway)
 
            if current_ip:
                remove_old_ip(interface, current_ip, network.prefixlen)
 
            print(f"IP address changed to: {new_ip}")
            time.sleep(60)
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(60)