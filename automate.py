import yaml
from netmiko import ConnectHandler, NetmikoTimeoutException, NetmikoAuthenticationException
import time
import os

# --- 1. LOAD INVENTORY ---
def load_devices():
    try:
        with open('devices.yaml', 'r') as file:
            return yaml.safe_load(file)
    except FileNotFoundError:
        print("Error: devices.yaml file not found.")
        return {}

# --- 2. CONNECT & SAVE CONFIG ---
def connect_and_configure(device_info, commands, action_type="config"):
    """
    Connects to device, sends commands, handles errors, and always saves config.
    """
    try:
        print(f"\nConnecting to {device_info['host']}...")
        net_connect = ConnectHandler(**device_info)
        net_connect.enable() # Go to privilege exec mode
        
        output = ""
        
        if action_type == "config":
            # Send configuration commands
            output = net_connect.send_config_set(commands)
            print("Configuration commands sent successfully.")
            
            # Technical Constraint: ALWAYS SAVE CONFIG
            print("Saving configuration (write memory)...")
            save_output = net_connect.send_command("write memory")
            print(save_output)
            
            # Technical Constraint: VERIFICATION
            print("Verifying changes...")
            # We run a generic show command to prove we are still connected
            verify_output = net_connect.send_command("show ip interface brief")
            print(verify_output)
            
        elif action_type == "command":
            # Just run a show command (Read operation)
            output = net_connect.send_command(commands[0])
            print(output)
            
        net_connect.disconnect()
        return True

    except NetmikoTimeoutException:
        print(f"ERROR: Connection timed out to {device_info['host']}. Is the IP reachable?")
    except NetmikoAuthenticationException:
        print(f"ERROR: Authentication failed for {device_info['username']}. Check password.")
    except Exception as e:
        print(f"An unknown error occurred: {e}")
    return False

# --- 3. CRUD OPERATIONS ---

def create_loopback(device_info, loop_num, ip_addr):
    print(f"--- CREATE: Loopback {loop_num} with IP {ip_addr} ---")
    commands = [
        f"interface Loopback{loop_num}",
        f"ip address {ip_addr} 255.255.255.255",
        "no shutdown",
        "description Created_by_Python"
    ]
    connect_and_configure(device_info, commands, "config")

def read_interfaces(device_info):
    print(f"--- READ: Show Interface Brief ---")
    commands = ["show ip interface brief"]
    connect_and_configure(device_info, commands, "command")

def update_interface_desc(device_info, interface, new_desc):
    print(f"--- UPDATE: Interface {interface} description ---")
    commands = [
        f"interface {interface}",
        f"description {new_desc}"
    ]
    connect_and_configure(device_info, commands, "config")

def delete_loopback(device_info, loop_num):
    print(f"--- DELETE: Loopback {loop_num} ---")
    commands = [
        f"no interface Loopback{loop_num}"
    ]
    connect_and_configure(device_info, commands, "config")

# --- 4. MAIN MENU (CLI) ---

def main():
    devices = load_devices()
    if not devices:
        return

    while True:
        print("\n=== AUTOMATED NETWORK TOOL ===")
        print("1. List Devices")
        print("2. CREATE: Add Loopback Interface")
        print("3. READ: Show Interface Status")
        print("4. UPDATE: Change Interface Description")
        print("5. DELETE: Remove Loopback Interface")
        print("6. Exit")
        
        choice = input("Enter choice (1-6): ")

        if choice == '6':
            break
            
        if choice == '1':
            for name, data in devices.items():
                print(f"- {name} ({data['host']})")
            continue

        # For other options, ask which device
        dev_name = input("Enter device name (e.g., R1): ")
        if dev_name not in devices:
            print("Device not found in inventory.")
            continue
        
        target_device = devices[dev_name]

        if choice == '2':
            # CREATE
            l_num = input("Enter Loopback Number (e.g., 99): ")
            ip = input("Enter IP Address (e.g., 1.1.1.1): ")
            create_loopback(target_device, l_num, ip)
            
        elif choice == '3':
            # READ
            read_interfaces(target_device)
            
        elif choice == '4':
            # UPDATE
            intf = input("Enter Interface name (e.g., GigabitEthernet0/1): ")
            desc = input("Enter new description: ")
            update_interface_desc(target_device, intf, desc)
            
        elif choice == '5':
            # DELETE
            l_num = input("Enter Loopback Number to delete: ")
            delete_loopback(target_device, l_num)
            
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()